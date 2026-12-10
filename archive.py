"""Local, transactional result archive. Original documents are never copied here."""
import json,os,sqlite3,sys,uuid
from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path

class ArchiveError(Exception):pass
class ArchiveNotFound(ArchiveError):pass

def default_path():
    if os.environ.get('RICONCILIA_DATA_DIR'):return Path(os.environ['RICONCILIA_DATA_DIR'])/'archivio.sqlite3'
    if getattr(sys,'frozen',False):
        if sys.platform=='win32':base=Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData'/'Local'))/'RiconciliaPOS'
        else:base=Path.home()/'Library'/'Application Support'/'RiconciliaPOS'
    else:base=Path(__file__).resolve().parent/'data'
    return base/'archivio.sqlite3'

class Archive:
    def __init__(self,path=None):self.path=Path(path) if path else default_path()
    @contextmanager
    def connect(self):
        db=None
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            db=sqlite3.connect(self.path,timeout=10)
            db.row_factory=sqlite3.Row
            db.execute('CREATE TABLE IF NOT EXISTS comparisons (id TEXT PRIMARY KEY, title TEXT NOT NULL, created TEXT NOT NULL, start_date TEXT, end_date TEXT, summary TEXT NOT NULL, result TEXT NOT NULL)')
            yield db
            db.commit()
        except (sqlite3.Error,OSError) as exc:
            if db:db.rollback()
            raise ArchiveError('Impossibile leggere o scrivere l’archivio locale. Controlla lo spazio disponibile e i permessi della cartella dati.') from exc
        finally:
            if db:db.close()
    def save(self,result):
        key=uuid.uuid4().hex;created=datetime.now(timezone.utc).isoformat();dates=sorted(d['date'] for d in result['daily'])
        start=dates[0] if dates else '';end=dates[-1] if dates else ''
        title='Confronto '+(start if start==end else start+' – '+end)
        summary=dict(result.get('counts',{}),total=result.get('total',0),matched_total=result.get('matched_total',0),files=len(result.get('files',[])))
        with self.connect() as db:db.execute('INSERT INTO comparisons VALUES (?,?,?,?,?,?,?)',(key,title,created,start,end,json.dumps(summary),json.dumps(result,ensure_ascii=False)))
        return dict(id=key,title=title,created=created,start_date=start,end_date=end)
    def list(self):
        with self.connect() as db:rows=db.execute('SELECT id,title,created,start_date,end_date,summary FROM comparisons ORDER BY created DESC').fetchall()
        try:return [dict(r,summary=json.loads(r['summary'])) for r in rows]
        except (ValueError,TypeError) as e:raise ArchiveError('Una voce dell’archivio non è leggibile. Conserva una copia della cartella dati e richiedi assistenza.') from e
    def get(self,key):
        with self.connect() as db:r=db.execute('SELECT * FROM comparisons WHERE id=?',(key,)).fetchone()
        if r is None:raise ArchiveNotFound('Confronto non trovato: potrebbe essere stato eliminato. Aggiorna l’archivio.')
        try:result=json.loads(r['result'])
        except (ValueError,TypeError) as e:raise ArchiveError('Questo confronto salvato non è leggibile. Ripeti il confronto dai documenti originali.') from e
        return result,dict(id=r['id'],title=r['title'],created=r['created'],start_date=r['start_date'],end_date=r['end_date'])
    def rename(self,key,title):
        title=title.strip()
        if not title or len(title)>120:raise ArchiveError('Inserisci un nome tra 1 e 120 caratteri.')
        with self.connect() as db:
            if db.execute('UPDATE comparisons SET title=? WHERE id=?',(title,key)).rowcount==0:raise ArchiveNotFound('Confronto non trovato. Aggiorna l’archivio.')
    def delete(self,key):
        with self.connect() as db:
            if db.execute('DELETE FROM comparisons WHERE id=?',(key,)).rowcount==0:raise ArchiveNotFound('Confronto già eliminato o non trovato. Aggiorna l’archivio.')
