"""Actionable error messages, without exposing traces or server internals."""
def explain_error(exc,filename=None):
    detail=str(exc);low=detail.lower();code='DOCUMENTO_NON_LEGGIBILE';title='Il documento non può essere elaborato';action='Controlla il file indicato e caricalo di nuovo.'
    if 'stato' in low:code='STATO_POS';action='Controlla la colonna Stato delle transazioni POS.'
    if 'data' in low or 'date' in low:
        code='DATA_NON_VALIDA';title='La data richiede una verifica';action='Controlla la data nell’intestazione e confermala nella schermata di controllo delle date.'
    if 'importo' in low or 'centesimo' in low:
        code='IMPORTO_NON_VALIDO';title='Un importo non è leggibile';action='Controlla la riga indicata: usa un importo numerico con al massimo due decimali, ad esempio 1.234,56.'
    if 'intestazioni' in low or 'tabella pos' in low:
        code='COLONNE_POS';title='Non riconosco le colonne del file POS';action='Usa un CSV, XLSX o PDF testuale con intestazioni Data e Importo. Aggiungi Stato per distinguere contabilizzate e negate.'
    if 'senza testo' in low or 'scansioni' in low:
        code='PDF_SCANSIONE';title='Il PDF non contiene testo estraibile';action='Esporta il PDF dal gestionale come testo, oppure usa una versione con riconoscimento OCR. Una scansione fotografica non è supportata.'
    if 'protetto' in low or 'password' in low:
        code='PDF_PROTETTO';title='Il PDF è protetto da password';action='Aprilo con la password ed esporta una copia non protetta, poi ricaricala.'
    if 'formato' in low or 'xlsx' in low:
        code='FORMATO_FILE';title='Il formato del file non è supportato o è danneggiato';action='Per i POS usa CSV, XLSX o PDF testuale; per prima nota e anagrafica usa PDF. Riesporta il documento dal programma originale.'
    if 'codici clienti' in low:
        code='ANAGRAFICA';title='Non riconosco i codici dell’anagrafica';action='Carica il PDF Codici Clienti nel formato dello studio. Puoi anche proseguire senza anagrafica e verificare i nomi successivamente.'
    if 'carica almeno' in low:
        code='DOCUMENTI_MANCANTI';title='Mancano i documenti per il confronto';action='Carica almeno un file Transazioni POS e una Prima nota.'
    return dict(error=detail,title=title,detail=detail,file=filename or getattr(exc,'filename',None),action=action,code=code)
