# Avvio rapido

Questo repository contiene **Nuvibù Studio**, la console standalone del canale YouTube **Nuvibù – Emma & Friends**.

## 1. Prova locale senza crediti

```bash
cp .env.example .env
python -m pip install -r requirements-dev.txt
python scripts/seed_demo.py --render
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Su Windows è disponibile `start-local.bat`.

## 2. Cosa vedrai

- dashboard e scheda episodio;
- testo, storyboard e metadati;
- varianti musicali mock;
- preview 16:9 e Short 9:16;
- thumbnail e report QC;
- Growth Lab.

Le preview mock usano concept di qualità ma non contengono vera animazione dei personaggi. Sono marcate **NON PUBBLICARE**.

### Importare un cartone per Veo

Dalla pagina Episodi scegli **Importa un episodio**, seleziona lo ZIP e premi **Importa bozza**. Troverai il testo, la regia delle scene e le tre immagini per l’animazione. Puoi cambiare il look di Emma o rivedere le azioni. Prima di generare la canzone e il video in produzione, lo Studio chiede due conferme di spesa separate.

Lo ZIP della versione 2 contiene `episodio.json`, `reference/friends.png` e `reference/world.png`. Usa le stesse proprietà `episode`, `lyrics` e `scenes` descritte sotto, con `version` 2 e `emma_look_id` dal catalogo ufficiale. Le due immagini 16∶9 indicano il cast di supporto e la scenografia vuota. Lo Studio recupera Emma dal catalogo. Non includere fotografie personali o file nella cartella `scene`.

### Aprire un vecchio pacchetto fotografico

Dalla pagina Episodi apri **Importa un episodio**, seleziona lo ZIP e premi **Importa bozza**. Puoi controllare la galleria, rivedere il testo e poi modificare le scene. L’importazione lascia tutte le approvazioni in sospeso. Dopo aver scelto la musica, **Monta la storia** usa le fotografie fisse per la durata di ogni scena. La generazione della canzone in modalità produzione richiede la conferma della spesa. Le immagini vengono elaborate nello Studio senza invio a Veo.

Lo ZIP può contenere fino a 30 MB. Nella radice serve un file `episodio.json` con `version` 1, `episode` nel formato `EpisodeCreate`, `lyrics`, `cover` (numero della scena da mostrare come copertina, a partire da 1) e `scenes`. Per ogni scena indica `word`, `action`, `shot` e `lyric_cue` (un verso del testo). Aggiungi un PNG 16∶9 per scena in `scene/01.png`, `scene/02.png` e così via, fino a 6 MB ciascuno. Il numero di scene è la durata in secondi divisa per otto, arrotondata per eccesso. Studio importa solo il manifesto e le immagini. Conserva i pacchetti personali fuori dal repository.

## 3. Per produrre un episodio reale

Compilare `.env` con provider musicali e video e avviare il worker. Creare un
test di 20–30 secondi con una sola parola target: prima revisionare e approvare
testo e storyboard gratuiti, poi confermare separatamente i costi di musica e
render. Emma è già caricata come reference ufficiale; prima delle scene vanno
aggiunte le immagini degli amici e del mondo dell’episodio. Solo dopo
l'approvazione di voce, movimento e consistenza si estende il render
all'episodio intero.

## 4. YouTube

La creazione del canale e il consenso OAuth devono provenire dall'account Google proprietario. Nuvibù Studio carica inizialmente i video come privati, così il passaggio in pubblico resta sotto controllo umano.
