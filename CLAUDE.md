# CLAUDE.md - Contesto del progetto

## Cosa fa questo progetto
Pipeline in 6 script Python numerati che analizza una libreria musicale (.mp3)
e la organizza in sottocartelle per genere dentro `~/Music`. Il genere viene
letto **prima di tutto dai tag ID3 del file stesso** (via `mutagen`); solo se
il tag manca si chiede a un LLM (Gemini o OpenRouter) di indovinarlo dal nome
del file. Ogni spostamento viene registrato in `move_log.csv` per poter
essere annullato in modo affidabile, e i file duplicati (stesso contenuto,
per hash) vengono messi da parte per la revisione invece di essere duplicati
silenziosamente nella libreria.

## Pipeline (ordine di esecuzione)
1. `1-music_genre_analyzer.py` — cammina `MUSIC_DIR` (default `~/Music`,
   sovrascrivibile con la variabile d'ambiente `MUSIC_DIR`), per ogni `.mp3`
   non ancora processato legge prima il genere dai tag audio (`mutagen`); se
   assente, chiama l'API (Gemini di default, o OpenRouter se
   `API_TO_USE=openrouter`) passando il nome del file diviso in
   `titolo - artista`. Scrive `filename,path,genre` in `all-music.csv`
   (append incrementale a batch di 10). Esiste anche
   `1-music_genre_analyzer-copy.py`, una variante che vincola la risposta a
   una whitelist fissa di generi (`ALLOWED_GENRES`) e legge la cartella con
   `os.listdir` invece di `os.walk` (non ricorsiva) — stessi fix applicati.
2. `2-csv-analyzer.py` — conta le occorrenze per genere da `test_normalized.csv`
   (colonna `normalized_genre`) e scrive `genre_counts1.csv`.
3. `3-normalize-genres.py` — legge `all-music.csv`, applica una mappa statica di
   ~250 sotto-generi verso generi ombrello (`genre_mapping`), scrive
   `test_normalized.csv` (o il path passato con `--output_path`).
4. `4-file-mover.py` — legge `all-music-new.csv` (filename, path, genere
   normalizzato) e sposta ogni file in `~/Music/<genere>/<filename>`.
   Prima di ogni spostamento calcola l'hash MD5 del file sorgente e lo
   confronta con un indice di tutto ciò che è già in `~/Music`: se il
   contenuto esiste già altrove, il file viene instradato in
   `~/Music/_Duplicates_Review/<genere>/` invece di creare un secondo
   duplicato nella cartella genere. Ogni riga elaborata (spostata, duplicata,
   sorgente mancante, errore) viene appesa a `move_log.csv` con timestamp,
   percorso originale, percorso di destinazione e hash. Supporta `--dry-run`
   (nessuna modifica al filesystem, solo stampa cosa farebbe) e `--csv-file`.
5. `5-file-remover.py` — annulla gli spostamenti leggendo `move_log.csv`
   (non più `all-music.csv`) e rimuovendo i file da `destination_path` a
   `original_path` esattamente come registrato, in ordine inverso. Supporta
   `--dry-run` e `--move-log`.
6. `6-dedupe-library.py` (nuovo) — scansiona una libreria già organizzata,
   trova file `.mp3` con contenuto identico (hash) in cartelle diverse, tiene
   la prima copia trovata e sposta le altre in `~/Music/_Duplicates_Review/`
   (mai cancellazione), scrivendo un report in `duplicates_report.csv`.
   Supporta `--dry-run`, `--music-dir`, `--report-file`.

## Bug corretti (fix applicati il 2026-09-17)
1. **Percorsi hardcoded con utente sbagliato**: la venv e gli script erano
   stati creati quando l'utente si chiamava `ddy` (non `ddy1`); i CSV
   contenevano percorsi tipo `/home/ddy/Music` inesistenti su questa
   macchina. La venv è stata ricreata da zero; `MUSIC_DIR` e `CSV_FILE` ora
   usano `os.path.expanduser`/`os.environ` invece di stringhe hardcoded.
2. **`5-file-remover.py` non corrispondeva a `4-file-mover.py`**: lo
   spostamento usava i generi normalizzati di `all-music-new.csv`,
   l'annullamento cercava nei generi grezzi di `all-music.csv` → cartelle
   diverse, undo silenziosamente fallito. Risolto facendo leggere a
   `5-file-remover.py` i percorsi esatti da `move_log.csv` scritto da
   `4-file-mover.py`, invece di ricalcolarli dal genere.
3. **Classificazione non deterministica e duplicati**: prima del fix, il
   genere veniva indovinato solo dal nome file via LLM, senza cache per
   contenuto — la stessa canzone poteva ricevere generi diversi in run
   diverse. Esempio reale trovato sul disco: `Memories - The Howling EP.mp3`
   era finita duplicata in `~/Music/Pop/` **e** `~/Music/Rock/` (classificata
   "Dream Pop" in un run, "Indie Rock" in un altro). Risolto alla radice
   leggendo i tag ID3 reali quando presenti, e mitigato per i file già
   organizzati con `6-dedupe-library.py` (usato per correggere anche questo
   caso specifico e un secondo duplicato non correlato,
   `Won't Get Fooled Again - Live at Charlton 1974 (1).mp3`, entrambi ora in
   `~/Music/_Duplicates_Review/`). `4-file-mover.py` ora previene nuovi
   duplicati allo stesso modo, in modo proattivo, ad ogni run.
4. **Nessuno script rinomina i titoli dei brani.** Confermato per tutta la
   pipeline, prima e dopo il fix: il nome del file resta identico, viene solo
   spostato in una cartella diversa.

## Riclassificazione di massa (2026-09-17, seconda sessione)
Confrontando il tag ID3 reale di ogni file con la cartella genere in cui si
trovava (assegnata in precedenza solo dall'LLM), sono stati trovati 850 file
mal classificati (37 in "Unknown"/"Other" con tag specifico disponibile, 813
con tag di famiglia diversa dalla cartella). Spostati tutti con
`4-file-mover.py` (loggati in `move_log.csv`, annullabili con
`5-file-remover.py`).

Questo ha rivelato un bug nella funzione di dedup di `4-file-mover.py`:
indicizzando l'intera libreria (compresi i file da spostare, gia' presenti
nella loro posizione attuale) *prima* di elaborare le righe del CSV, ogni
file veniva riconosciuto come "duplicato di se stesso". Corretto escludendo
dal controllo duplicati il caso in cui il percorso gia' indicizzato coincide
col percorso sorgente della riga corrente.

Ha anche prodotto una forte frammentazione (68 cartelle genere, 41 con 1-2
file soli, incluso un doppione "Childrens"/"Children's music") perche' la
mappa di normalizzazione di `3-normalize-genres.py` copriva solo i generi
grezzi gia' visti dall'LLM, non tutti i possibili tag ID3 reali. Estesa la
mappa con ~37 nuove voci e consolidati 47 file dalle micro-cartelle nelle
categorie ombrello gia' esistenti nella mappa (Jazz, Rock, Pop, Hip Hop,
ecc.), lasciando intatte le categorie con piu' file anche se non
originariamente presenti (Folk, Blues, Country, Electro, Eurodance, ecc.),
per non perdere segnale reale in nome di un consolidamento eccessivo.

**Incidente**: durante la pulizia di un test, un `rm -f move_log.csv`
lanciato per rimuovere le righe di un dry-run ha cancellato per errore anche
le 850 righe reali del primo spostamento (nessun file musicale toccato, solo
il log andato perso). Ricostruito confrontando i CSV intermedi ancora
disponibili con lo stato reale su disco (verificate tutte le 850+47 righe,
0 discrepanze). Le righe ricostruite hanno `status=moved_reconstructed` (non
`moved`) e timestamp/hash approssimati o assenti, per essere distinguibili
dalle righe scritte direttamente dagli script. `5-file-remover.py` le tratta
comunque come valide da annullare (controlla lo status, non lo ignora).
Lezione: non cancellare mai `move_log.csv` "per pulizia" senza prima
verificarne il contenuto — ora viene anche committato in git per avere una
copia di sicurezza fuori dalla sola directory di lavoro.

## Note operative
- Le chiavi API sono in `.env` (correttamente in `.gitignore`, mai committate).
- Dipendenze in `requirements.txt`: `pandas`, `openai`, `google-genai`,
  `python-dotenv`, `mutagen`. Venv in `venv/` (ricreata il 2026-09-17).
- La cartella `Music/` dentro il repo è un piccolo set di prova, separato
  dalla libreria reale in `~/Music`.
- `move_log.csv` e `duplicates_report.csv` vengono generati in root al primo
  utilizzo di `4-file-mover.py` / `6-dedupe-library.py` — non sono ancora nel
  `.gitignore`: valutare se tracciarli (utile come audit trail) o escluderli.
