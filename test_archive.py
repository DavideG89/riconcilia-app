import io,json,tempfile,unittest,base64
from pathlib import Path
from unittest.mock import patch
from archive import Archive,ArchiveError,ArchiveNotFound
import server
from core import InputError,read_document,parse_pos,pdf
from errors import explain_error
from pypdf import PdfWriter

def sample():return {'rows':[],'daily':[{'date':'2026-07-06','count':0,'pos':0,'matched':0,'difference':0,'shift':0,'unmatched':0}],'counts':{'matched':0,'review':0},'files':[],'warnings':[],'note_dates':['2026-07-06'],'unmatched_notes':[],'excluded':0,'total':0,'matched_total':0}
def request(path,data):
 h=object.__new__(server.Handler);body=json.dumps(data).encode();h.path='/api/'+path;h.headers={'X-Local-Token':server.TOKEN,'Content-Length':str(len(body))};h.rfile=io.BytesIO(body);calls=[];h.send=lambda *a:calls.append(a);h.do_POST();return calls[0]
class ArchiveTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'archive.sqlite3';self.a=Archive(self.path)
 def tearDown(self):self.tmp.cleanup()
 def test_survives_restart(self):
  source=sample();info=self.a.save(source);restored,meta=Archive(self.path).get(info['id']);self.assertEqual(restored,source);self.assertEqual(meta['id'],info['id'])
 def test_rename_delete_only_selected(self):
  one=self.a.save(sample());two=self.a.save(sample());self.a.rename(one['id'],'Luglio – Studio');self.assertEqual(self.a.get(one['id'])[1]['title'],'Luglio – Studio');self.a.delete(one['id']);self.assertEqual(len(self.a.list()),1);self.assertEqual(self.a.list()[0]['id'],two['id'])
  with self.assertRaises(ArchiveNotFound):self.a.get(one['id'])
 def test_independent_comparisons(self):
  self.a.save(sample());self.a.save(sample());self.assertEqual(len(self.a.list()),2)
 def test_sql_injection_is_data(self):
  info=self.a.save(sample());self.a.rename(info['id'],"' ; DROP TABLE comparisons; --");self.assertEqual(len(self.a.list()),1)
 def test_corrupt_database(self):
  self.path.write_bytes(b'broken database')
  with self.assertRaises(ArchiveError):self.a.list()
 def test_save_failure_preserves_result(self):
  with patch.object(server,'ARCHIVE',self.a),patch.object(self.a,'save',side_effect=ArchiveError('Disco pieno')),patch.object(server,'RESULTS',{}):
   result=server.remember(sample());self.assertIsNone(result['archive']);self.assertIn('Disco pieno',result['archive_warning']);self.assertEqual(server.get_result(result['session'])['total'],0)
 def test_api_restore_export_delete(self):
  with patch.object(server,'ARCHIVE',self.a),patch.object(server,'RESULTS',{}):
   saved=server.remember(sample());key=saved['archive']['id'];server.RESULTS.clear()
   self.assertEqual(request('archive/list',{})[1]['items'][0]['id'],key)
   self.assertEqual(request('archive/open',{'id':key})[1]['daily'],sample()['daily'])
   response=request('export',{'session':key});self.assertEqual(response[0],200);self.assertTrue(response[1].startswith(b'PK'))
   self.assertEqual(request('archive/rename',{'id':key,'title':'Nuovo nome'})[0],200)
   self.assertEqual(request('archive/delete',{'id':key})[0],200)
   self.assertEqual(request('archive/open',{'id':key})[0],404)
 def test_document_error_has_filename_and_action(self):
  result=request('analyze',{'files':[{'role':'pos','name':'errore.csv','content':base64.b64encode(b'Importo;Data;Stato\nabc;06/07/2026;Contabilizzata').decode()}]})
  self.assertEqual(result[0],400);self.assertEqual(result[1]['file'],'errore.csv');self.assertEqual(result[1]['code'],'IMPORTO_NON_VALIDO');self.assertIn('riga 2',result[1]['detail']);self.assertTrue(result[1]['action'])
 def test_encrypted_pdf_error(self):
  w=PdfWriter();w.add_blank_page(100,100);w.encrypt('secret');b=io.BytesIO();w.write(b)
  with self.assertRaises(InputError) as err:pdf(b.getvalue())
  self.assertEqual(explain_error(err.exception)['code'],'PDF_PROTETTO')
 def test_wrong_columns(self):
  with self.assertRaises(InputError) as err:read_document(parse_pos,'wrong.csv',b'Foo;Bar\nx;y')
  response=explain_error(err.exception);self.assertEqual(response['code'],'COLONNE_POS');self.assertEqual(response['file'],'wrong.csv')
