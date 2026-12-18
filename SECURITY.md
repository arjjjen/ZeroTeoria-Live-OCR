# Sicurezza / Security

[Italiano](#italiano) · [English](#english)

## Italiano

### Versioni supportate

Le correzioni di sicurezza vengono applicate solo all'ultima versione.

| Versione | Supportata |
|---|---|
| 1.6.x | Sì |
| < 1.6 | No |

### Segnalare una vulnerabilità

Non aprire issue pubbliche per le vulnerabilità. Usa la segnalazione privata di GitHub: scheda **Security** del repository → **Report a vulnerability**.

Nella segnalazione indica:

- versione del software, versione di Windows e di Python;
- descrizione del problema e del suo impatto;
- passaggi o file minimi per riprodurlo. Non allegare registrazioni che contengono dati personali.

Le segnalazioni vengono gestite su base volontaria, senza tempi di risposta garantiti. Dopo la correzione, il problema può essere descritto in un advisory pubblico del repository.

### Ambito

ZeroTeoria è un'applicazione desktop locale: non apre porte di rete, non usa account e non invia dati a servizi esterni. Gli aspetti più rilevanti sono:

- **File in ingresso.** Archivio e strumenti da riga di comando aprono video e immagini con OpenCV e FFmpeg. Apri solo file di provenienza affidabile.
- **Dati salvati.** Video e report contengono immagini dello schermo e vengono salvati in chiaro nella cartella di output (`ZEROTEORIA_OUTPUT_DIR`, di default `%USERPROFILE%\Videos\ZeroTeoria`). Lo schermo registrato può contenere notifiche, nomi utente o altri dati personali.
- **Dipendenze.** Le vulnerabilità di NumPy, OpenCV, Pillow o FFmpeg vanno segnalate ai rispettivi progetti. Qui sono rilevanti se richiedono di aggiornare `requirements.txt`. Per un controllo puoi usare `pip-audit -r requirements.txt`.

L'accuratezza dell'OCR e i suggerimenti di strategia non sono problemi di sicurezza: i loro limiti sono descritti nel [README](README.md#limitazioni-conosciute).

## English

### Supported versions

Security fixes are applied to the latest version only.

| Version | Supported |
|---|---|
| 1.6.x | Yes |
| < 1.6 | No |

### Reporting a vulnerability

Do not open public issues for vulnerabilities. Use GitHub private vulnerability reporting: the repository's **Security** tab → **Report a vulnerability**.

Please include:

- software version, Windows and Python versions;
- a description of the problem and its impact;
- minimal steps or files to reproduce it. Do not attach recordings that contain personal data.

Reports are handled on a best-effort basis, with no guaranteed response time. Once fixed, the issue may be described in a public repository advisory.

### Scope

ZeroTeoria is a local desktop application: it opens no network ports, uses no accounts and sends no data to external services. The most relevant areas are:

- **Input files.** The Archive and command-line tools open videos and images with OpenCV and FFmpeg. Only open files from trusted sources.
- **Stored data.** Videos and reports contain screen images and are stored unencrypted in the output folder (`ZEROTEORIA_OUTPUT_DIR`, by default `%USERPROFILE%\Videos\ZeroTeoria`). The recorded screen may contain notifications, user names or other personal data.
- **Dependencies.** Vulnerabilities in NumPy, OpenCV, Pillow or FFmpeg should be reported to those projects. They are relevant here only if `requirements.txt` needs updating. You can check with `pip-audit -r requirements.txt`.

OCR accuracy and strategy suggestions are not security issues; their limits are described in the [README](README_EN.md#known-limitations).
