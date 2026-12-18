<p align="center">
  <img src="logo.png" alt="Logo ZeroTeoria" width="320">
</p>

<h1 align="center">ZeroTeoria — Live OCR</h1>

<p align="center">
  Lettura locale dei punteggi di un tavolo di blackjack e riferimento di strategia base S17.<br>
  Un esperimento: vediamo se funziona davvero.
</p>

<p align="center">
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/versione-1.6-c50000" alt="Versione 1.6"></a>
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white" alt="Python 3.11">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6" alt="Windows 10 e 11">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licenza-MIT-2ea44f" alt="Licenza MIT"></a>
</p>

<p align="center">
  <strong>Italiano</strong> · <a href="README_EN.md">English</a>
</p>

---

ZeroTeoria Live OCR è un'applicazione desktop per Windows. Durante una partita mostrata sullo schermo legge due indicatori numerici: il punteggio del banco e quello della mano del giocatore. Dai due valori ricava l'azione suggerita dalla strategia base. La sessione viene registrata in MP4 e alla fine il programma produce un report che permette di controllare ogni lettura.

L'elaborazione avviene solo in locale, con template matching e un classificatore lineare. Il software non usa modelli di intelligenza artificiale generativa né servizi remoti. Non effettua puntate e non interagisce con il sito di gioco.

> [!WARNING]
> Progetto sperimentale. Le letture non sono verificate e la strategia base non elimina il vantaggio del banco. Leggi il [disclaimer](#disclaimer) prima dell'uso.

## Indice

- [Il progetto e l'esperimento](#il-progetto-e-lesperimento)
- [Video YouTube](#video-youtube)
- [Funzionalità](#funzionalità)
- [Screenshot](#screenshot)
- [Architettura](#architettura)
- [Requisiti di sistema](#requisiti-di-sistema)
- [Installazione su Windows](#installazione-su-windows)
- [Utilizzo](#utilizzo)
- [Come funziona](#come-funziona)
- [Struttura delle cartelle](#struttura-delle-cartelle)
- [Test e risultati](#test-e-risultati)
- [Limitazioni conosciute](#limitazioni-conosciute)
- [Disclaimer](#disclaimer)
- [Licenza e attribuzioni](#licenza-e-attribuzioni)

## Il progetto e l'esperimento

ZeroTeoria nasce per un esperimento pubblicato su YouTube. La domanda è semplice: un programma che guarda lo schermo può leggere in tempo reale i numeri di un tavolo live e applicare la strategia base senza errori?

Il software è costruito per rendere verificabile la risposta:

- ogni sessione viene registrata;
- il report finale mostra, per ogni secondo, il ritaglio analizzato e il valore letto;
- quando una lettura è incerta, il programma mostra un trattino invece di indovinare.

I risultati misurati finora sono riportati in [Test e risultati](#test-e-risultati), insieme ai limiti della loro validità.

## Video YouTube

<!-- Inserire qui il link al video quando sarà pubblicato, per esempio:
[![Guarda il video](docs/images/control.png)](https://www.youtube.com/watch?v=ID_VIDEO) -->

Il link al video verrà aggiunto qui dopo la pubblicazione.

## Funzionalità

- **Live OCR.** Calibrazione manuale di due zone, DEALER e TU, su un'immagine dello schermo. Durante la registrazione le zone vengono lette circa ogni 200 ms.
- **Pannello Broadcast.** Finestra sempre in primo piano con i due valori letti e l'azione suggerita (PESCA, STAI, RADDOPPIA, DIVIDI, RESA), accompagnata dalle condizioni in cui vale.
- **Registrazione e report.** Il monitor principale viene salvato in MP4 (H.264 tramite FFmpeg). Allo STOP il video viene rianalizzato e salvato in `audit.html`, `results.json` e `results.csv`.
- **Archivio.** Applicazione separata per analizzare un video già salvato. Le zone, al massimo due, si selezionano a mano.
- **Strategy Lab.** Simulatore con 24 mani sintetiche predefinite, utile per mostrare il pannello e la tabella di strategia senza leggere lo schermo.
- **Strumenti da riga di comando.** Analisi di un video (`archive.py`), benchmark e analisi di cartelle di immagini (`local_ocr.py`).

## Screenshot

Immagini catturate dall'applicazione con dati sintetici: scena disegnata appositamente e mani generate dal simulatore.

<table>
  <tr>
    <td align="center"><img src="docs/images/control.png" alt="Finestra di controllo" width="300"><br><sub>Finestra di controllo</sub></td>
    <td align="center"><img src="docs/images/broadcast.png" alt="Pannello Broadcast" width="440"><br><sub>Pannello Broadcast: DEALER 10, TU 16</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/images/strategy-lab.png" alt="Strategy Lab" width="400"><br><sub>Strategy Lab</sub></td>
    <td align="center"><img src="docs/images/calibration.png" alt="Calibrazione delle zone" width="440"><br><sub>Calibrazione delle zone su un'immagine sintetica</sub></td>
  </tr>
</table>

## Architettura

```mermaid
flowchart TB
    SCREEN[("Monitor principale")]

    subgraph LIVE["live_app.py"]
        CAL["calibration.py<br/>zone DEALER e TU"]
        REC["core.Recorder<br/>cattura a 15 fps"]
        WRK["live.LiveWorker<br/>circa ogni 200 ms"]
        RD["live.Reader"]
        HINT["conditional_strategy.hint"]
        PANEL["broadcast.Broadcast"]
    end

    subgraph OCR["Lettori OCR"]
        DUAL["dual_archive.DualArchiveOCR<br/>indicatore scuro"]
        PRES["presence_ocr.ArchivedBadgeOCR<br/>lowres.npz"]
        RIDGE["classificatore ridge<br/>ridge_offline.npz"]
        NAT["native.DarkOCR<br/>native_templates.npz"]
        NORM["archive.normal_read<br/>altri indicatori"]
        DET["oval_ocr + badge_ocr + local_ocr<br/>templates.npz, samples/badge-*.png"]
    end

    SCREEN --> CAL
    CAL -->|zone| RD
    SCREEN --> REC
    REC -->|fotogrammi| FF["FFmpeg libx264"] --> MP4[("MP4")]
    REC -->|frame_callback| WRK --> RD
    RD -->|zona dark| DUAL
    DUAL --> PRES --> NAT
    DUAL --> RIDGE
    RD -->|zona normal| NORM --> DET
    RD -->|valori| HINT --> PANEL
    MP4 --> AN["archive.analyze<br/>1 campione al secondo"] --> REP[("audit.html<br/>results.json<br/>results.csv")]
    AN --> DUAL
    AN --> NORM
```

`app.py` (Archivio) usa direttamente `archive.analyze`. `broadcast_lab.py` (Strategy Lab) usa `strategy_lab.py` e il pannello `broadcast.py`, senza OCR e senza cattura dello schermo.

## Requisiti di sistema

| Requisito | Dettagli |
|---|---|
| Sistema operativo | Windows 10 o 11. La cattura usa `PIL.ImageGrab` sul monitor principale. |
| Python | 3.11, versione usata per i test (richiesto almeno 3.10). |
| Dipendenze | NumPy, OpenCV, Pillow, imageio-ffmpeg (contiene l'eseguibile FFmpeg), elencate in `requirements.txt`. |
| Spazio su disco | Circa 45 MB per il progetto, più le dipendenze e i video registrati. |

## Installazione su Windows

I comandi seguenti sono per PowerShell e vanno eseguiti nella cartella del progetto.

**1. Verifica Python.** Se il comando non trova Python 3.11, installalo da [python.org](https://www.python.org/downloads/windows/).

```powershell
py -3.11 --version
```

**2. Scarica il progetto.** Sostituisci `OWNER` con l'account GitHub che ospita il repository, oppure usa *Code → Download ZIP* ed estrai l'archivio.

```powershell
git clone https://github.com/arjjjen/ZeroTeoria-Live-OCR.git
Set-Location ZeroTeoria-OpenSource
```

**3. Crea l'ambiente virtuale e installa le dipendenze.**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**4. Avvia l'applicazione.**

```powershell
.\.venv\Scripts\python.exe live_app.py
```

In alternativa puoi usare gli script `AVVIA.cmd` (Live OCR) e `ARCHIVIO.cmd` (Archivio). Creano l'ambiente `.venv` e installano le dipendenze se mancano, ma richiedono che il comando `python` sia disponibile nel `PATH`.

```powershell
.\AVVIA.cmd
```

### Cartella di output (opzionale)

Registrazioni e report vengono salvati in `%USERPROFILE%\Videos\ZeroTeoria`, nelle sottocartelle `Live` e `Archivio`. Per usare un'altra cartella imposta `ZEROTEORIA_OUTPUT_DIR` (vedi `.env.example`). Il programma non legge file `.env`.

```powershell
# Solo per la sessione corrente di PowerShell
$env:ZEROTEORIA_OUTPUT_DIR = "D:\ZeroTeoria"
.\.venv\Scripts\python.exe live_app.py

# In modo permanente per l'utente corrente (vale per le nuove finestre)
[Environment]::SetEnvironmentVariable("ZEROTEORIA_OUTPUT_DIR", "D:\ZeroTeoria", "User")
```

## Utilizzo

### Live OCR

1. Apri la sorgente sul **monitor principale**, possibilmente in una modalità dimostrativa senza puntate.
2. Premi **AVVIA**. La finestra si nasconde e il programma acquisisce un'immagine dello schermo.
3. Seleziona **1 DEALER** e clicca al centro dell'indicatore del banco. Il riquadro rosso ha dimensione fissa di 61 × 45 px.
4. Seleziona **2 TU** e clicca al centro dell'indicatore della mano. Puoi regolare il riquadro blu con `+`/`−` o con la rotellina e spostarlo di un pixel con le frecce.
5. Controlla le anteprime e premi **CONFERMA ZONE**. Si apre il pannello Broadcast. Il trattino (`—`) indica una lettura mancante o più vecchia di un secondo.
6. Premi **STOP**. Il programma salva il video e il report e apre `audit.html` nel browser.

Non spostare né ridimensionare la sorgente durante la registrazione. Se la risoluzione dello schermo cambia, la registrazione si interrompe e la calibrazione va ripetuta.

### Archivio

Avvia `app.py` (oppure `ARCHIVIO.cmd`) e apri un video MP4. Scegli il fotogramma con lo slider e trascina un rettangolo sull'indicatore; un clic singolo apre un ingrandimento per una selezione più precisa. Scegli `dark` per l'indicatore scuro del banco e `normal` per gli altri, poi premi **ANALIZZA**.

### Riga di comando

L'analisi di un video richiede un file JSON con le zone, in coordinate `[x0, y0, x1, y1]` del video:

```powershell
'[{"name": "DEALER", "mode": "dark", "roi": [790, 706, 851, 751]}, {"name": "TU", "mode": "normal", "roi": [831, 802, 879, 838]}]' | Set-Content regions.json -Encoding ascii
.\.venv\Scripts\python.exe archive.py "C:\percorso\sessione.mp4" --regions regions.json --out report --interval 1
```

Benchmark dell'OCR sui campioni in `samples/`, oppure su una cartella di immagini:

```powershell
.\.venv\Scripts\python.exe local_ocr.py --out output
.\.venv\Scripts\python.exe local_ocr.py --folder "C:\percorso\immagini" --out output
```

## Come funziona

### Riconoscimento

Non viene usato un OCR generico. Ogni lettore cerca la forma dell'indicatore, ne normalizza il contenuto e lo confronta con template pre-calcolati. La similarità usata è quella del coseno, un indice di somiglianza e non una probabilità.

**Zona DEALER (indicatore scuro).** Dalla zona si ricava un ritaglio in scala di grigi di 61 × 45 px.

1. `presence_ocr.py` prova una serie di ellissi vicine al centro del ritaglio. Cerca un bordo chiaro con l'interno scuro nella maggior parte delle direzioni. Sotto un punteggio di presenza di 0,78 non legge nulla.
2. L'interno dell'ellisse viene normalizzato in un vettore di 24 × 100 valori e confrontato con 14.112 template di `lowres.npz`. Il valore è accettato se la similarità è almeno 0,85 e supera di almeno 0,015 quella della seconda etichetta più simile. Per i totali "soft" con similarità più bassa serve la conferma del lettore di riserva `native.py`.
3. `dual_archive.py` classifica lo stesso interno con un modello ridge (`ridge_offline.npz`, 42 etichette). Il risultato vale solo se lo scarto tra le prime due etichette supera la soglia salvata nel modello. Se i due metodi danno valori diversi, la lettura viene scartata; se ne risponde uno solo, viene usato il suo valore.
4. Se non trova un contorno affidabile, il programma cerca un unico ovale chiaro nel ritaglio, lo porta al centro e ripete i passi precedenti con le stesse soglie.

**Zona TU (altri indicatori).** Nella zona si cercano candidati con quattro metodi:

- template matching degli indicatori completi `1/11` e `10/20` (`badge_ocr.py`, correlazione normalizzata ≥ 0,91);
- indicatori verdi ovali o rotondi, individuati dal colore in HSV (`oval_ocr.py`);
- cerchi di Hough e contorni chiusi (`local_ocr.py`).

Ogni candidato viene letto confrontandolo con i template di `templates.npz` (similarità ≥ 0,88). I valori impossibili vengono scartati: sono ammessi i totali da 1 a 31 e le coppie soft da `1/11` a `11/21`. Il valore finale è accettato solo se tutti i candidati validi della zona concordano.

I template OCR sono rendering sintetici di cifre generati da font; il modello ridge è addestrato su quei template. I dettagli sono in [NOTICE.md](NOTICE.md).

### Strategia

La strategia base indica, per ogni combinazione di mano del giocatore e carta scoperta del banco, l'azione con il valore atteso più alto secondo le regole del tavolo. `conditional_strategy.py` applica la tabella per 4–8 mazzi con queste regole: il banco sta sul soft 17 (S17), il raddoppio dopo la divisione è ammesso (DAS), il banco controlla il blackjack (peek) ed è ammessa la resa tardiva. Il riferimento è la tabella pubblicata da [Wizard of Odds](https://wizardofodds.com/games/blackjack/strategy/4-decks/).

Il programma conosce solo due numeri, quindi:

- `1/11` o `A` per il banco è un asso; da `2` a `10` sono le altre carte;
- `7/17` per il giocatore è un totale soft, `15` un totale hard;
- una coppia non si può dedurre dal totale: con `16` contro `10` il suggerimento è PESCA, con la nota "Se 8+8: DIVIDI; altrimenti RESA se ammessa";
- raddoppio e resa vengono proposti con la loro alternativa ("Solo se ammesso; altrimenti STAI");
- totali oltre 21 e uguali a 21 vengono segnalati senza suggerimento.

La strategia base riduce il vantaggio del banco ma non lo elimina, e non tiene conto delle carte già uscite.

## Struttura delle cartelle

```
ZeroTeoria-OpenSource/
├── live_app.py              finestra principale Live OCR
├── calibration.py           posizionamento delle zone DEALER e TU
├── core.py                  registrazione schermo -> FFmpeg, cartella di output
├── live.py                  lettura live delle due zone su thread separato
├── archive.py               analisi di un video salvato (anche da riga di comando)
├── app.py                   interfaccia Archivio
├── presence_ocr.py          lettore dell'indicatore scuro: ellisse + template
├── dual_archive.py          lettore scuro combinato con il classificatore ridge
├── native.py                lettore scuro di riserva
├── local_ocr.py             OCR degli altri indicatori, benchmark da riga di comando
├── oval_ocr.py              rilevamento degli indicatori verdi
├── badge_ocr.py             template matching degli indicatori completi
├── conditional_strategy.py  suggerimento S17 dai due valori
├── strategy_lab.py          tabella di strategia e mani sintetiche
├── broadcast.py             pannello grafico
├── broadcast_lab.py         finestra Strategy Lab
├── *.npz                    template OCR e modello ridge
├── broadcast_icons/         icone del pannello (SVG e PNG)
├── samples/                 riferimenti di badge_ocr e campioni del benchmark
├── test_data/               campioni sintetici e funzioni di supporto per i test
├── tools/                   generatore dei campioni sintetici
├── docs/images/             screenshot della documentazione
├── test_*.py                test unitari
├── AVVIA.cmd, ARCHIVIO.cmd  avvio rapido su Windows
└── requirements.txt
```

## Test e risultati

```powershell
.\.venv\Scripts\python.exe -m unittest discover -p "test_*.py"
```

### Verificati per questa versione

Ambiente: Windows 11, Python 3.11.9, NumPy 2.4.6, opencv-python 5.1.0.95, Pillow 13.0.0, imageio-ffmpeg 0.8.2.

- **32 test.** Dal repository pubblico se ne eseguono 29, tutti superati; gli altri 3 vengono saltati perché richiedono dati privati. Con i dati privati passano tutti e 32.
- **Campioni sintetici** (`test_data/`). I conteggi sono un'istantanea di regressione: servono a rilevare modifiche al comportamento, non misurano l'accuratezza su sorgenti reali.

| Lettore | Campioni | Corretti | Assenze riconosciute | Mancanti | Errati |
|---|---|---|---|---|---|
| `native.DarkOCR` | 60 | 40 | 20 | 0 | 0 |
| `presence_ocr` | 90 | 57 | 30 | 3 | 0 |
| `dual_archive` | 90 | 57 | 30 | 1 | 2 |
| `dual_archive`, indicatori decentrati | 14 | 11 | 0 | 1 | 2 |
| `local_ocr` (benchmark `samples/`) | 16 | 16 | 0 | 0 | 0 |

- **Ritagli reali privati.** Sono 349 ritagli da registrazioni di sviluppo, in 4 file, non inclusi nel repository per motivi di diritti. Si eseguono con `test_private_data.py`.

| Lettore | Campioni | Corretti | Assenze riconosciute | Mancanti | Errati |
|---|---|---|---|---|---|
| `native.DarkOCR` | 78 | 31 | 45 | 2 | 0 |
| `presence_ocr` | 159 | 68 | 86 | 5 | 0 |
| `dual_archive` | 159 | 68 | 86 | 5 | 0 |
| `dual_archive` | 36 | 14 | 20 | 2 | 0 |
| `dual_archive`, filmato v1.6 | 76 | 35 | 37 | 4 | 0 |

Per eseguire i test privati:

```powershell
$env:ZEROTEORIA_PRIVATE_DATA = "C:\percorso\dati-privati"
.\.venv\Scripts\python.exe -m unittest test_private_data -v
```

Il filmato v1.6 è stato usato anche per sviluppare la correzione di ricentramento, quindi quel risultato non è una validazione indipendente.

### Riportati nelle note della v1.6 (non ripetuti)

Su un replay in Linux dello stesso filmato, 152/152 valori sono risultati identici tra lettore live e report.

## Limitazioni conosciute

- **Letture non verificate.** I valori letti sono proposte. Le similarità non sono probabilità.
- **Validazione limitata.** I dati reali disponibili sono pochi, provengono da poche sessioni e sono stati usati anche per lo sviluppo.
- **Errori fuori dalle condizioni previste.** Con immagini diverse da quelle previste (sfondo più chiaro, sfocatura, bordo più spesso, font diverso), il classificatore ridge può dare un valore sbagliato invece di astenersi. Succede anche sui campioni sintetici (tabella sopra).
- **Cattura su Windows non validata.** L'accuratezza con la cattura reale dello schermo su Windows non è stata misurata.
- **Dipendenza dalla grafica.** Il riconoscimento funziona solo con indicatori simili ai template e ai riferimenti inclusi. Un cambio di grafica, scala o risoluzione può renderlo inutilizzabile.
- **Contesto di gioco non verificato.** Il programma non sa se è il turno del giocatore, se la zona TU corrisponde alla mano giusta, se il banco ha una sola carta scoperta né quali regole valgano al tavolo.
- **Regole fisse.** Solo strategia base S17 per 4–8 mazzi. Nessun conteggio delle carte, nessuna indicazione sulle puntate.
- **Frequenza non garantita.** Se l'analisi è più lenta della cattura, i fotogrammi intermedi vengono scartati.
- **Un solo monitor, nessun audio.** Viene catturato solo il monitor principale.
- **Privacy.** Video e report contengono immagini dello schermo e sono salvati in chiaro.

## Disclaimer

Questo software è un progetto sperimentale a scopo di studio. È fornito "così com'è", senza garanzie (vedi [LICENSE](LICENSE)). Gli autori non sono responsabili per perdite economiche o altri danni derivanti dal suo uso.

- **Non usarlo per decisioni con denaro reale.** Nessun software può garantire vincite. La strategia base riduce il vantaggio del banco ma non lo elimina: nel lungo periodo il giocatore perde in media.
- **Il gioco d'azzardo comporta rischi** di perdite economiche e di dipendenza ed è vietato ai minori. Se il gioco ti sta creando problemi, chiedi aiuto. In Italia il Telefono Verde Nazionale per le problematiche legate al gioco d'azzardo dell'Istituto Superiore di Sanità risponde al numero **800 558 822**.
- **Termini di servizio e leggi.** Molti operatori vietano software di assistenza o cattura durante il gioco. Rispettare i termini della piattaforma e le leggi del proprio Paese è responsabilità dell'utente.
- Il progetto non è affiliato ad alcun operatore di gioco o fornitore di giochi live.

## Licenza e attribuzioni

Il codice è distribuito con licenza [MIT](LICENSE), © 2026 Arjen.

Alcuni file sono esclusi dalla licenza MIT: i ritagli di riferimento `samples/badge-*.png`, provenienti da materiale di terzi, e il nome e il logo ZeroTeoria. Provenienza dei file e attribuzioni sono in [NOTICE.md](NOTICE.md).

Dipendenze (installate da PyPI, non incluse nel repository):

| Pacchetto | Licenza |
|---|---|
| [NumPy](https://numpy.org) | BSD-3-Clause |
| [opencv-python](https://github.com/opencv/opencv-python) | Apache-2.0; il pacchetto include componenti con altre licenze |
| [Pillow](https://python-pillow.org) | MIT-CMU |
| [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) | BSD-2-Clause; l'eseguibile FFmpeg incluso ha una propria licenza (GPL/LGPL) |
| [matplotlib](https://matplotlib.org), solo per `tools/` | Licenza basata su PSF; fornisce il font DejaVu Sans |

Altri documenti: [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md) · [NOTICE.md](NOTICE.md)
