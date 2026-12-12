# Nuvibù Studio

![Banner Nuvibù](brand/nuvibu-youtube-banner-2560x1440.png)

Console autonoma per progettare, produrre, revisionare e misurare **canzoni e cartoni originali per un canale YouTube made-for-kids**. Il progetto non è collegato a British Institutes o Digital Campus.

L’identità pubblica è **Nuvibù** e la serie principale è **Emma & Friends**. Emma, cartoonizzata dalle reference familiari approvate, è la protagonista fissa di ogni episodio; la nuvola Nuvi è la sua spalla ricorrente. La Character Bible rende immutabili volto, occhi, capelli, silhouette e gerarchia del cast. Il guardaroba è limitato a diciannove look ufficiali precaricati: ogni episodio ne usa esattamente uno, senza cambi d’abito tra le scene. Nome, handle e marchio devono comunque essere verificati prima del lancio pubblico.

## Creare un episodio

Nella pagina iniziale scrivi cosa fa Emma oppure scegli **La fattoria**, **Nanna arcobaleno** o **Tennis con Ace**. Le tre storie includono un testo modificabile in italiano o in inglese, una sequenza di azioni, il look e le immagini degli amici e dell’ambiente. Cambiando l’idea si passa alla creazione libera. In **Opzioni** puoi incollare un testo tuo, scegliere il genere o modificare la durata.

1. **Testo**. Leggi la bozza. Con **Approva e prepara le scene** avvii la preparazione gratuita dello storyboard.
2. **Scene**. Apri le singole scene per modificare l’azione, il verso e la durata. Il totale si aggiorna mentre scrivi. Fino alla produzione musicale puoi anche riaprire il testo. Salvare un testo modificato elimina lo storyboard precedente.
3. **Musica**. In produzione, controlla il costo e conferma la generazione del brano.
4. **Video**. Ascolta il brano e verifica le immagini. Scegli un set pronto o carica amici e sfondo. Il video richiede una seconda conferma di spesa.
5. **Revisione**. Guarda video e Short, scegli la copertina e controlla l’esito delle verifiche. La pubblicazione su YouTube richiede un’azione separata.

Le lavorazioni in corso si aggiornano automaticamente. I dettagli tecnici e i singoli file sono in fondo alla pagina dell’episodio. Gli episodi e i collegamenti esistenti restano validi.

Il rilascio ordinario con `deploy/cloud-run.sh` non importa episodi. Il vecchio import di Wimbledon è disponibile solo impostando esplicitamente `IMPORT_WIMBLEDON_EPISODE=1`. I caratteri Nunito e DM Sans sono distribuiti con le licenze OFL nella cartella `app/static/fonts`.

## Stato del progetto

### Implementato

- brief episodio con età, tema, hook, parole target, durata, BPM e ritmo visivo;
- motore editoriale v2 con sei format realmente distinti e dieci archetipi narrativi;
- quattro concept interni per episodio, valutati per originalità, cantabilità, energia e coerenza;
- memoria del catalogo recente per ritornelli, frasi, verbi, rime, strutture, archetipi e gag;
- blacklist dinamica delle formule abusate e controllo di similarità sugli ultimi episodi;
- revisione metrica, ritornello specifico e storyboard costruito sulla progressione selezionata;
- varianti musicali e adattatore ElevenLabs Music;
- storyboard automatico in scene;
- adattatore Google Veo dual backend (Gemini API o Vertex AI) con character reference;
- catalogo bloccato di diciannove look di Emma, scelti tramite anteprima cliccabile e fissati per episodio;
- copia della reference scelta salvata con l’episodio e inviata a Veo come immagine 1;
- modalità mock offline e senza crediti;
- montaggio FFmpeg 16:9;
- Short verticale 9:16;
- thumbnail, QC e approvazione umana;
- asset ledger con provider, modello, variante, costo e file;
- upload YouTube inizialmente privato e marcato `made for kids`;
- raccolta metriche e Growth Lab;
- SQLite locale, PostgreSQL/Neon in produzione;
- worker separato per i job lunghi;
- login amministratore con sessione firmata e cookie sicuro in produzione;
- approvazioni separate di testo e storyboard prima di usare provider a pagamento;
- conferma esplicita del costo per musica e render;
- ripresa delle operazioni Veo e ledger incrementale per evitare duplicazioni di costo;
- deploy ripetibile su Cloud Run con service account separati.

### Da validare con gli account reali

- generazione musicale con la chiave del provider;
- generazione video con il progetto Google effettivo;
- consistenza di Emma e degli amici su un episodio completo;
- OAuth, upload e Analytics del canale YouTube;
- costi reali per episodio;
- disponibilità legale del nome Nuvibù.

## Direzione visiva

| Asset | Percorso |
|---|---|
| Avatar canale | `brand/nuvibu-avatar-800.png` |
| Banner YouTube | `brand/nuvibu-youtube-banner-2560x1440.png` |
| Key art Emma & Friends | `brand/source/nuvibu-key-art.png` |
| Diciannove reference look Emma | `brand/source/emma-looks/*-v1.png` |
| Alias Emma per compatibilità | `brand/source/emma-character-sheet.png` |
| Reference Nuvi, la nuvola | `brand/source/nuvi-cloud-key-art.png` |
| Concept “Pulcini Arcobaleno” | `brand/concepts/pulcini-arcobaleno.png` |
| Concept “Cucù dietro la nuvola” | `brand/concepts/cucu-dietro-la-nuvola.png` |
| Character Bible | `data/character_bible_template.json` |

![Concept Pulcini Arcobaleno](brand/concepts/pulcini-arcobaleno.png)

La modalità mock usa queste immagini approvate per creare preview animate con pan e zoom. È un test della pipeline, **non un sostituto della generazione video live**.

### Selezione del look di Emma

Nel Reference pack l’editor sceglie il look dalla griglia
**“Scegli il look di Emma”**, cliccando una delle diciannove anteprime ufficiali.
Non è possibile caricare una reference Emma arbitraria. La scelta viene
registrata sull’episodio e resta la stessa per tutte le scene, i retry, il
video, lo Short e la thumbnail.

Il look di base è **Rosa confetto**. Le storie illustrate e le ninne nanne hanno un look dedicato. Per compatibilità,
un episodio esistente privo di una scelta registrata usa
**Classico Nuvibù**. Appena la produzione video inizia, il look è bloccato.
La piattaforma conserva una copia specifica della reference con l’episodio e
la invia a Veo come immagine 1; amici e mondo restano rispettivamente le
immagini 2 e 3.

## Pipeline

```text
Brief
  → testo e metadati
  → revisione e approvazione testo
  → storyboard
  → revisione e approvazione storyboard
  → conferma costo e musica
  → scelta di uno dei 19 look Emma + amici + mondo
  → conferma costo e scene AI
  → copia del look salvata per l’episodio
  → scene AI con quella copia di Emma obbligatoria come image 1
  → video 16:9
  → Short 9:16 + thumbnail
  → QC automatico
  → approvazione umana
  → upload privato YouTube
  → revisione in YouTube Studio
  → Analytics e nuovo esperimento
```

## Avvio rapido senza chiavi API

Requisiti: Python 3.11+, FFmpeg e `pip`.

```bash
cp .env.example .env
python -m pip install -r requirements-dev.txt
python scripts/seed_demo.py --render
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Aprire `http://localhost:8000`.

Il mock genera musica strumentale originale e una preview in movimento da concept approvati. Ogni frame porta l'indicazione **PREVIEW TECNICA • NON PUBBLICARE**.

## Attivare i provider live

```dotenv
PROVIDER_MODE=live

ELEVENLABS_API_KEY=...
ELEVENLABS_MUSIC_MODEL=music_v2

VEO_BACKEND=vertex
VEO_MODEL=veo-3.1-generate-001
GOOGLE_CLOUD_PROJECT=nuvibu
GOOGLE_CLOUD_LOCATION=us-central1
VEO_OUTPUT_GCS_URI=gs://nome-bucket/veo-output/
```

Vertex su Cloud Run usa automaticamente l'identità del servizio (Application
Default Credentials): non servono né una chiave Gemini né una chiave JSON
permanente. La chiave ElevenLabs va in Secret Manager e soltanto nel worker.
Nessun segreto deve entrare nel repository o nell'immagine container.

Gemini Developer API resta disponibile come backend opzionale esplicito:

```dotenv
VEO_BACKEND=gemini
VEO_MODEL=veo-3.1-fast-generate-preview
GEMINI_API_KEY=...
```

Anche la chiave Gemini opzionale va salvata in Secret Manager, mai nel
repository o nell'immagine.

### Guardrail costi

```dotenv
MAX_ESTIMATED_COST_USD_PER_EPISODE=40
MAX_DAILY_ESTIMATED_COST_USD=0
MAX_MUSIC_VARIANTS=1
MAX_SCENE_RETRIES=0
```

La pipeline interrompe il job quando la stima supera il tetto per episodio.
Impostando `MAX_DAILY_ESTIMATED_COST_USD=0`, Cloud Run continua a registrare
spese e prenotazioni senza applicare un tetto mobile sulle 24 ore. Un valore
maggiore di zero riattiva il limite giornaliero. Cloud Run consente episodi fino
a 180 secondi e mantiene un tetto di 40 USD per episodio. Il formato editoriale
consigliato parte da 75 secondi. Musica e render partono soltanto dopo una
conferma esplicita nella console. I costi registrati vanno riconciliati con i
pannelli dei provider. Con il limite giornaliero attivo, la soglia comprende
anche la spesa prenotata dai job attivi; un esito provider ambiguo conserva job
e prenotazione finché la stessa operazione non viene ripresa o riconciliata.

## Collegare YouTube

1. Creare il canale dall'account Google proprietario.
2. Abilitare YouTube Data API e YouTube Analytics API.
3. Creare credenziali OAuth.
4. Salvare il client JSON come `secrets/youtube-client-secret.json`.
5. Eseguire:

```bash
python scripts/youtube_auth.py
```

6. Approvare l'episodio nella console.
7. Caricarlo come privato.
8. Controllare integralmente video, audio, thumbnail, audience e metadati in YouTube Studio.
9. Programmare o rendere pubblico manualmente.

## Worker

```bash
python scripts/run_worker.py
```

Una sola esecuzione:

```bash
python scripts/run_worker.py --once
```

In produzione il worker acquisisce un singolo job PostgreSQL con locking
`SKIP LOCKED`; ogni esecuzione Cloud Run Job riceve l'ID esatto del job e usa
`--once`. Operazioni e asset già completati vengono ripresi invece di rigenerati.

## Deploy Cloud Run

Nel progetto Google Cloud `nuvibu`:

```bash
./deploy/cloud-run.sh
```

Il comando usa Vertex AI, `us-central1`, ADC e
`veo-3.1-generate-001`. Per selezionare esplicitamente il backend Gemini:

```bash
VEO_BACKEND=gemini ./deploy/cloud-run.sh
```

La procedura completa, inclusi nomi dei segreti e verifica finale, è in
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Test

```bash
pytest
python -m compileall app scripts tests
```

I test coprono autenticazione, approvazioni editoriali, guardrail di spesa,
ripresa sicura dei job, integrità media, memoria anti-riciclo, selezione dei
quattro concept, coerenza testo/storyboard e pipeline mock completa con render,
Short, thumbnail e report QC.

## Docker

```bash
cp .env.example .env
docker compose up --build
```

## Struttura

```text
app/        FastAPI, UI, provider e pipeline
brand/      avatar, banner, key art e concept
data/       profilo canale, Character Bible e piano editoriale
 demo/      output tecnico portabile
 docs/      lancio, deployment e checklist
 scripts/   seed, worker, OAuth e derivazione asset
 tests/     test automatici
```

## Limiti dichiarati

- Il progetto non copia testi, melodie, personaggi, grafiche o titoli di altri canali.
- Nessun algoritmo garantisce visualizzazioni o monetizzazione.
- Il QC automatico verifica struttura e regole, non sostituisce la revisione umana.
- I concept inclusi definiscono la qualità visiva; la consistenza seriale usa un solo look Emma bloccato per episodio e, per produzioni più lunghe, può beneficiare di un rig/modello dedicato.
- La pubblicazione automatica in pubblico resta disabilitata per scelta progettuale.
