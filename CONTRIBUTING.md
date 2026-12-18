# Contribuire

[Italiano](#italiano) · [English](#english)

## Italiano

Segnalazioni di bug, correzioni e miglioramenti della documentazione sono benvenuti. Per una modifica importante, apri prima una issue per discuterne.

### Ambiente di sviluppo

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install black
```

### Prima di aprire una pull request

1. Esegui i test e verifica che passino tutti:

   ```powershell
   .\.venv\Scripts\python.exe -m unittest discover -p "test_*.py"
   ```

2. Formatta il codice Python come il resto del progetto:

   ```powershell
   .\.venv\Scripts\python.exe -m black -l 100 -t py311 .
   ```

3. Descrivi nella pull request cosa cambia e come l'hai verificato.

### Modifiche ai lettori OCR

- I test sui campioni sintetici confrontano conteggi esatti, cioè un'istantanea del comportamento attuale. Se una modifica li cambia, aggiorna i valori attesi e spiega nella pull request perché il nuovo risultato è migliore.
- Una modifica non deve aumentare le letture errate: il programma deve preferire un trattino a un numero sbagliato.
- Se hai accesso ai dati reali privati, esegui anche `test_private_data.py` (vedi il [README](README.md#test-e-risultati)).
- Per rigenerare i campioni sintetici installa matplotlib ed esegui `tools\make_synthetic_samples.py`. Lo script sovrascrive `test_data/*.json`, `samples/crop-*.png` e `samples/labels.json`.

### Cosa non includere

- Registrazioni, screenshot o ritagli di siti e giochi di terzi. Usa campioni sintetici.
- Dati personali, nomi utente, percorsi locali o credenziali.
- File generati: `.venv/`, `output/`, video, report (vedi `.gitignore`).

### Ambito del progetto

ZeroTeoria legge lo schermo e mostra un riferimento. Le pull request che aggiungono puntate automatiche, clic o altre interazioni con siti di gioco non rientrano nell'ambito del progetto.

### Licenza

Inviando un contributo accetti che venga distribuito con la licenza [MIT](LICENSE) del progetto.

## English

Bug reports, fixes and documentation improvements are welcome. For larger changes, please open an issue first to discuss them.

### Development setup

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install black
```

### Before opening a pull request

1. Run the tests and make sure they all pass:

   ```powershell
   .\.venv\Scripts\python.exe -m unittest discover -p "test_*.py"
   ```

2. Format Python code like the rest of the project:

   ```powershell
   .\.venv\Scripts\python.exe -m black -l 100 -t py311 .
   ```

3. Describe in the pull request what changes and how you verified it.

### Changes to the OCR readers

- The synthetic-sample tests compare exact counts, i.e. a snapshot of current behaviour. If a change alters them, update the expected values and explain in the pull request why the new result is better.
- A change must not increase wrong readings: the program should prefer a dash to a wrong number.
- If you have access to the private real data, also run `test_private_data.py` (see the [README](README_EN.md#tests-and-results)).
- To regenerate the synthetic samples, install matplotlib and run `tools\make_synthetic_samples.py`. The script overwrites `test_data/*.json`, `samples/crop-*.png` and `samples/labels.json`.

### What not to include

- Recordings, screenshots or crops of third-party sites and games. Use synthetic samples.
- Personal data, user names, local paths or credentials.
- Generated files: `.venv/`, `output/`, videos, reports (see `.gitignore`).

### Project scope

ZeroTeoria reads the screen and shows a reference. Pull requests that add automated betting, clicking or other interaction with gaming sites are out of scope.

### License

By submitting a contribution you agree that it is distributed under the project's [MIT](LICENSE) license.
