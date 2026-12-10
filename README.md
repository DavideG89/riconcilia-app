# Riconcilia POS

Applicazione locale per confrontare POS e prima nota ed esportare Excel.

## Windows senza installazioni

Aprire Actions, selezionare l’ultima esecuzione riuscita di **Crea programma Windows** e scaricare **RiconciliaPOS-Windows**. Estrarre tutto lo ZIP e aprire **RiconciliaPOS.exe**. La cartella `_internal` deve restare accanto all’eseguibile. Non occorrono Python o Internet per usare il programma.

La compilazione prova l’eseguibile Windows con documenti sintetici e verifica anche l’export Excel.

## Documenti e riservatezza

Questo repository contiene solo codice e test sintetici. Nessun documento contabile, anagrafica o risultato reale è incluso. I file caricati nell’app sono elaborati sul computer locale.

## Sviluppo

Python 3.12, `pip install -r requirements.txt`, `python server.py --open`. Test: `python -m unittest -v test_core.py`.

PDF testuali nel formato supportato; scansioni e file XLS non supportati. Preautorizzate da verificare. L’Excel fotografa il confronto; le modifiche manuali non rieseguono le associazioni.

## Aggiornamento date

La data viene letta dalla posizione nell’intestazione, anche quando aggiunta successivamente al PDF. Sono accettati anni a due o quattro cifre; gli anni a due cifre indicano 2000–2099. Prima del confronto viene mostrata la verifica delle date. Le conferme manuali sono riportate negli avvisi e nell’Excel. Il nome del file non determina automaticamente la data.

## Archivio locale

Ogni confronto completato viene salvato automaticamente. La sidebar Archivio permette ricerca, riapertura, rinomina e cancellazione con conferma. La riapertura permette di esportare nuovamente Excel senza ricaricare gli originali. L’archivio memorizza i risultati e i riferimenti ai file, non i documenti originali.

Nel sorgente Mac i dati risiedono in `data/archivio.sqlite3` accanto a `server.py`. Non eliminare la cartella data durante gli aggiornamenti; per un backup, chiudere l’app e copiare la cartella. Nel programma Windows i dati sono in `%LOCALAPPDATA%/RiconciliaPOS/archivio.sqlite3`, quindi restano disponibili quando si cambia cartella dell’eseguibile. `RICONCILIA_DATA_DIR` permette di scegliere una cartella diversa. Nessun dato viene inviato su GitHub.

I risultati precedenti a questa funzione non vengono recuperati automaticamente: è necessario rieseguire una volta i confronti. In caso di errore di salvataggio, l’app lo segnala e permette di esportare l’Excel o riprovare il salvataggio.

Gli errori indicano il file, il dettaglio (pagina/riga quando disponibile), un suggerimento operativo e un codice identificativo.
