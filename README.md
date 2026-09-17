# Music Organizer

Pipeline di script Python per classificare per genere e riorganizzare una
libreria musicale `.mp3`. Il genere viene letto **prima dai tag ID3 del file**
(via `mutagen`); solo se manca, un LLM (Gemini o OpenRouter) prova a
indovinarlo dal nome del file. Ogni spostamento è tracciato in `move_log.csv`
per poter essere annullato in modo affidabile, e i duplicati (stesso
contenuto) vengono messi da parte invece di essere copiati due volte.

## Come funziona
1. `1-music_genre_analyzer.py` — scansiona la libreria, legge il genere dai
   tag del file o (in mancanza) lo chiede all'LLM, salva in `all-music.csv`.
2. `3-normalize-genres.py` — raggruppa le centinaia di sotto-generi in poche
   categorie ombrello (Pop, Rock, Metal, ...), salva in `test_normalized.csv`.
3. `2-csv-analyzer.py` — conta quante canzoni per genere normalizzato, salva
   in `genre_counts1.csv`.
4. `4-file-mover.py` — sposta fisicamente i file in `~/Music/<genere>/`,
   evitando i duplicati (instradati in `~/Music/_Duplicates_Review/`) e
   registrando ogni mossa in `move_log.csv`.
5. `5-file-remover.py` — riporta i file alla posizione originale leggendo
   `move_log.csv`.
6. `6-dedupe-library.py` — trova ed isola (senza cancellare) i duplicati già
   presenti in una libreria organizzata in precedenza.

## Setup
```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt
```

Crea un file `.env` nella root con:
```
API_TO_USE=gemini        # oppure "openrouter"
GEMINI_API_KEY=...
OPENROUTER_API_KEY=...
OR_MODEL=...
```

Facoltativo: `MUSIC_DIR` per puntare a una libreria diversa da `~/Music`.

## Uso
```bash
python 1-music_genre_analyzer.py           # genera/aggiorna all-music.csv
python 3-normalize-genres.py               # genera test_normalized.csv
python 2-csv-analyzer.py                   # genera genre_counts1.csv

python 4-file-mover.py --dry-run           # anteprima, nessuna modifica
python 4-file-mover.py                     # sposta i file in ~/Music/<genere>/

python 5-file-remover.py --dry-run         # anteprima dell'annullamento
python 5-file-remover.py                   # annulla l'ultimo spostamento

python 6-dedupe-library.py --dry-run       # trova duplicati già in ~/Music
python 6-dedupe-library.py                 # li isola in _Duplicates_Review/
```

## Da sapere
- Per i file **senza** tag genere, la classificazione resta un suggerimento
  dell'LLM basato sul nome del file: può essere sbagliata. Verifica prima di
  fidarti ciecamente per generi rari o brani con nomi ambigui.
- `4-file-mover.py` sposta (non copia) i file, ma ogni mossa è ora loggata in
  `move_log.csv`, quindi `5-file-remover.py` può annullarla in modo affidabile
  anche se il CSV dei generi cambia in seguito.
- I duplicati non vengono mai cancellati automaticamente: finiscono in
  `~/Music/_Duplicates_Review/` per una revisione manuale.

## Stato della libreria (aggiornato 2026-09-17)
Confrontando i tag ID3 reali con la classificazione LLM precedente sono stati
riclassificati 897 file (850 mal classificati + 47 consolidati da micro-cartelle
create nel primo giro). `move_log.csv` è ora tracciato in git come audit trail
e permette di annullare tutto con `python 5-file-remover.py`.

Vedi `CLAUDE.md` per il dettaglio dei bug storici e dei fix applicati.
