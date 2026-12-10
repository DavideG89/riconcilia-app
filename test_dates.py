import io,json,base64,unittest
from reportlab.pdfgen import canvas
from core import inspect_note_dates,parse_notes,InputError
from server import Handler,TOKEN

def note(date_text='06/07/2026',late=False,body_date=None,second_header=None,pos_refund=None):
    out=io.BytesIO();c=canvas.Canvas(out)
    c.drawString(30,800,'AZIENDA DEMO DATA')
    if not late and date_text:c.drawString(240,800,date_text)
    c.drawString(430,800,'FOGLIO N. 1')
    c.drawString(30,700,'020102 800101 100,00 CD 123 PAG A MZ POS')
    if pos_refund:c.drawString(30,650,'020102 04-2160 258,96 ORTOMERCATO SUD '+pos_refund+' 4475')
    if body_date:c.drawString(30,600,'Riferimento pagamento '+body_date)
    if late and date_text:c.drawString(240,800,date_text)
    if second_header is not None:
        c.showPage();c.drawString(30,800,'AZIENDA DEMO DATA '+second_header);c.drawString(30,700,'020102 800101 50,00 CD 124 PAG A MZ POS')
    c.save();return out.getvalue()
class Dates(unittest.TestCase):
    def test_short_year(self):self.assertEqual(inspect_note_dates('x.pdf',note('06/07/26'))[0]['date'],'2026-07-06')
    def test_long_year(self):self.assertEqual(inspect_note_dates('x.pdf',note())[0]['date'],'2026-07-06')
    def test_late_overlay(self):
        rows,dates,_=parse_notes('x.pdf',note(late=True));self.assertEqual(dates,{'2026-07-06'});self.assertEqual(rows[0]['amount'],10000)
    def test_pos_label_with_separator_variations(self):
        for label in ('RIMB\\CRED A MZ POS','RIMB\\CRED\\ A MZ POS','RIMB CRED A-MZ POS'):
            with self.subTest(label=label):
                rows,_,_=parse_notes('x.pdf',note(pos_refund=label))
                refund=[r for r in rows if r['amount']==25896]
                self.assertEqual(len(refund),1)
                self.assertEqual(refund[0]['customer'],'ORTOMERCATO SUD')
    def test_body_date_not_used(self):
        self.assertIsNone(inspect_note_dates('060726.pdf',note(None,body_date='08/07/2026'))[0]['date'])
        with self.assertRaises(InputError):parse_notes('060726.pdf',note(None,body_date='08/07/2026'))
    def test_invalid_calendar_date(self):self.assertIsNone(inspect_note_dates('x.pdf',note('31/02/26'))[0]['date'])
    def test_multiple_candidates(self):self.assertIsNone(inspect_note_dates('x.pdf',note('06/07/26 08/07/26'))[0]['date'])
    def test_manual_audit(self):
        _,dates,ww=parse_notes('x.pdf',note(None),{'1':'2026-07-06'});self.assertEqual(dates,{'2026-07-06'});self.assertIn('manualmente',ww[0])
    def test_invalid_override_rejected(self):
        with self.assertRaises(InputError):inspect_note_dates('x.pdf',note(),{'1':'2026-02-31'})
    def test_new_header_not_inherited(self):
        rows=inspect_note_dates('x.pdf',note(second_header=''));self.assertEqual(rows[0]['date'],'2026-07-06');self.assertIsNone(rows[1]['date'])
    def test_preview_endpoint(self):
        request={'files':[dict(role='notes',name='x.pdf',content=base64.b64encode(note(late=True)).decode())]}
        payload=json.dumps(request).encode();h=object.__new__(Handler);h.path='/api/inspect-dates';h.headers={'X-Local-Token':TOKEN,'Content-Length':str(len(payload))};h.rfile=io.BytesIO(payload);calls=[];h.send=lambda *a:calls.append(a);h.do_POST()
        self.assertEqual(calls[0][0],200);self.assertEqual(calls[0][1]['documents'][0]['pages'][0]['date'],'2026-07-06')
