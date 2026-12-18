# Changelog

[Italiano](#italiano) · [English](#english)

## Italiano

### Non rilasciato: preparazione open source

- Licenza MIT per il codice; provenienza dei file documentata in `NOTICE.md`.
- Ritagli reali di terzi sostituiti con campioni sintetici nei test e nel benchmark (`tools/make_synthetic_samples.py`). I controlli sui dati reali restano disponibili in `test_private_data.py`.
- Variabile opzionale `ZEROTEORIA_OUTPUT_DIR` per la cartella di output. Senza la variabile il comportamento è invariato.
- Codice formattato con black, senza modifiche alla logica. Documentazione in italiano e inglese.

### 1.6

- Correzione geometrica del lettore dell'indicatore scuro. Quando il filtro centrale non trova un contorno, il programma cerca un singolo contorno ovale nel ritaglio, lo ricentra e riprova con le soglie originali. Se non trova un indicatore affidabile, mantiene il trattino.
- Calibrazione, secondo motore e riferimento S17 invariati.

### 1.5

- Il pannello live mostra un riferimento condizionale S17 calcolato dai due numeri letti.
- Split, raddoppio e resa sono indicati come alternative condizionali.
- OCR invariato rispetto alla 1.4.

### 1.4

- Grafica Broadcast con simboli vettoriali rasterizzati, stati OCR e valori DEALER/TU.
- Strategy Lab: simulatore separato con 24 mani sintetiche predefinite, profilo S17.
- OCR invariato.

### 1.3

- Il doppio classificatore dell'Archivio 1.3 è integrato nel lettore live e nel report.
- Area di analisi dell'indicatore scuro allineata al riquadro fisso.

## English

### Unreleased: open-source preparation

- MIT license for the code; file provenance documented in `NOTICE.md`.
- Third-party real crops replaced with synthetic samples in tests and benchmark (`tools/make_synthetic_samples.py`). The real-data checks remain available in `test_private_data.py`.
- Optional `ZEROTEORIA_OUTPUT_DIR` variable for the output folder. Without it, behaviour is unchanged.
- Code formatted with black, with no logic changes. Documentation in Italian and English.

### 1.6

- Geometric fix for the dark-indicator reader. When the central filter finds no outline, the program looks for a single oval outline in the crop, recentres it and retries with the original thresholds. If no reliable indicator is found, the dash is kept.
- Calibration, second engine and S17 reference unchanged.

### 1.5

- The live panel shows a conditional S17 reference computed from the two values read.
- Split, double and surrender are shown as conditional alternatives.
- OCR unchanged from 1.4.

### 1.4

- Broadcast graphics with rasterised vector symbols, OCR states and DEALER/TU values.
- Strategy Lab: separate simulator with 24 predefined synthetic hands, S17 profile.
- OCR unchanged.

### 1.3

- The dual classifier from Archive 1.3 is integrated into the live reader and the report.
- Dark-indicator analysis area aligned with the fixed box.
