import argparse,base64,json,secrets,threading,webbrowser
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse
from core import analyze,export_excel,InputError,inspect_note_dates,read_document
from archive import Archive,ArchiveError,ArchiveNotFound
from errors import explain_error
ARCHIVE=Archive()
ROOT=Path(__file__).resolve().parent
TOKEN=secrets.token_urlsafe(24)
RESULTS={}
LOCK=threading.Lock()
def remember(result):
    info=None
    try:info=ARCHIVE.save(result)
    except ArchiveError as e:result=dict(result,archive_warning=str(e))
    key=info['id'] if info else secrets.token_urlsafe(16)
    if len(RESULTS)>=8:RESULTS.pop(next(iter(RESULTS)))
    RESULTS[key]=result
    return dict(result,session=key,archive=info)

def get_result(key):
    if key in RESULTS:return RESULTS[key]
    result,_=ARCHIVE.get(key)
    return result

class Handler(BaseHTTPRequestHandler):
    def send(self,status,data,mime='application/json'):
        if isinstance(data,dict):data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(data)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/api/config':return self.send(200,{'token':TOKEN})
        if path=='/':path='/index.html'
        allowed={'/index.html':'text/html; charset=utf-8','/app.js':'text/javascript; charset=utf-8','/style.css':'text/css; charset=utf-8'}
        if path not in allowed:return self.send(404,{'error':'Non trovato'})
        self.send(200,(ROOT/'static'/path[1:]).read_bytes(),allowed[path])
    def do_POST(self):
        if self.headers.get('X-Local-Token')!=TOKEN:return self.send(403,{'error':'Il programma è stato riavviato o la sessione è scaduta.','title':'Ricarica la pagina','action':'Ricarica il browser. I confronti salvati restano disponibili in Archivio.','code':'SESSIONE_SCADUTA'})
        size=int(self.headers.get('Content-Length','0'))
        if size>50*1024*1024:return self.send(413,{'error':'I file caricati superano il limite di 35 MB.','title':'Caricamento troppo grande','action':'Rimuovi alcuni documenti e confronta un periodo più breve.','code':'LIMITE_FILE'})
        try:
            data=json.loads(self.rfile.read(size));path=urlparse(self.path).path
            if path in ('/api/analyze','/api/inspect-dates'):
                files=[]
                for f in data.get('files',[]):
                    if f['role'] not in ['pos','notes','clients']:raise InputError('Tipo documento non valido.')
                    files.append({'name':Path(f['name']).name,'role':f['role'],'data':base64.b64decode(f['content'],validate=True),'date_overrides':f.get('date_overrides',{})})
                if path=='/api/inspect-dates':
                    documents=[]
                    for i,f in enumerate(files):
                        if f['role']=='notes':documents.append({'index':i,'name':f['name'],'pages':read_document(inspect_note_dates,f['name'],f['data'],f['date_overrides'])})
                    return self.send(200,{'documents':documents})
                with LOCK:
                    result=remember(analyze(files))
                return self.send(200,result)
            if path=='/api/demo':
                parent=ROOT.parent
                names={'pos':sorted(parent.glob('*Transazioni*.csv')), 'notes':sorted(set(parent.glob('prima nota*.pdf')) | set(parent.glob('pn-*.pdf'))), 'clients':sorted(parent.glob('codici CLIENTI*.pdf'))}
                files=[{'name':path.name,'role':role,'data':path.read_bytes()} for role,paths in names.items() for path in paths if path.is_file()]
                with LOCK:
                    result=remember(analyze(files))
                return self.send(200,result)
            if path=='/api/archive/list':
                return self.send(200,{'items':ARCHIVE.list(),'location':str(ARCHIVE.path.parent)})
            if path=='/api/archive/open':
                result,info=ARCHIVE.get(data.get('id',''))
                return self.send(200,dict(result,session=info['id'],archive=info))
            if path=='/api/archive/rename':
                ARCHIVE.rename(data.get('id',''),str(data.get('title','')))
                return self.send(200,{'ok':True})
            if path=='/api/archive/delete':
                key=data.get('id','');ARCHIVE.delete(key);RESULTS.pop(key,None)
                return self.send(200,{'ok':True})
            if path=='/api/archive/save':
                result=get_result(data.get('session',''))
                result={k:v for k,v in result.items() if k!='archive_warning'}
                with LOCK:result=remember(result)
                return self.send(200,result)
            if path=='/api/export':
                result=get_result(data.get('session',''))
                return self.send(200,export_excel(result),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            return self.send(404,{'error':'Non trovato'})
        except ArchiveNotFound as e:self.send(404,{'error':str(e),'title':'Confronto non disponibile','action':'Aggiorna l’elenco nell’Archivio.','code':'ARCHIVIO_NON_TROVATO'})
        except ArchiveError as e:self.send(500,{'error':str(e),'title':'Problema nell’archivio locale','action':'Controlla lo spazio e i permessi della cartella dati. Nessun documento originale è stato modificato.','code':'ARCHIVIO_ERRORE'})
        except InputError as e:self.send(400,explain_error(e))
        except (ValueError,KeyError,TypeError) as e:self.send(400,{'error':'Il caricamento ricevuto è incompleto o non valido.','title':'Caricamento da ripetere','action':'Ricarica la pagina, seleziona nuovamente i documenti e riprova.','code':'RICHIESTA_NON_VALIDA'})
        except Exception as e:
            print('Errore:',type(e).__name__,str(e),flush=True)
            self.send(500,{'error':'Si è verificato un problema inatteso durante l’elaborazione.','title':'Elaborazione interrotta','action':'Riprova con un documento alla volta. Se il problema persiste, comunica il codice errore e il nome del file che lo provoca.','code':'ERRORE_INTERNO_'+type(e).__name__})
    def log_message(self,*args):pass
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--port',type=int,default=8765);ap.add_argument('--open',action='store_true');args=ap.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    url=f'http://127.0.0.1:{args.port}';print('Riconcilia POS: '+url,flush=True)
    if args.open:threading.Timer(.7,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
