# SchemaCAD e Simulazione — Specifica

## 1. Obiettivo

Programma per Windows per disegnare e, in una fase successiva, simulare schemi elettrici
di comando, potenza e automazione. Le funzioni sono quelle di CADe_SIMU, con
un'interfaccia simile (chi conosce CADe_SIMU deve ritrovarsi subito), ma il nome,
la grafica e il codice sono originali.

- **Utenti:** alunni e studenti di scuola elementare, media e superiore (uso didattico in
  laboratorio e a casa). Il programma si adatta alla scuola con i **livelli di utilizzo** (sezione 5).
- **Lingue:** italiano e inglese.
- **Piattaforma:** Windows 10/11.

## 2. Fasi del progetto

Progettazione e simulazione sono separate e si sviluppano in fasi successive.

| Fase | Contenuto | Stato |
|------|-----------|-------|
| 1 — Progettazione | Editor di schemi: simboli, fili, fogli, salvataggio, stampa | Completata (v1.0.0) |
| 2 — Simulazione | Funzionamento del circuito disegnato | Completata (v1.1.0) |
| 3 — Livelli di utilizzo | Menu Livello e livello Scuola elementare | Completata (v1.2.0; suoni, luce rotante ed etichette in v1.3.0) |
| 4 — Livello Scuola media | Simboli tecnici, alimentatori e batterie, calcolo con volt e ohm | Completata (v1.4.0; animazioni, campanello e tubo fluorescente in v1.6.0) |

Le sezioni 3 e 4 descrivono il programma completo, che corrisponde al livello
**Scuola superiore**.

La fase 1 deve produrre un modello dello schema (componenti, morsetti, collegamenti,
nomi dei dispositivi) che sia già adatto alla simulazione, così che la fase 2 non
richieda di ristrutturare l'editor.

---

## 3. Fase 1 — Progettazione

### 3.1 Interfaccia

- **Splash screen** all'avvio, nella lingua usata l'ultima volta, con i crediti: nome e versione del
  programma, autore (Claudio Ferrero), "Programma generato con Claude Opus (Anthropic)" e una fila
  di simboli dei tre livelli. Resta circa 3 secondi; un clic lo chiude prima.
- **Saluto alla chiusura**: chiuso il programma (dopo l'eventuale "Salvare le modifiche?"), compare
  per circa 2,5 secondi una finestra nello stesso stile, nella lingua in uso, che ringrazia ("Grazie
  per aver usato SchemaCAD e Simulazione!") e saluta ("Arrivederci e buon lavoro con i tuoi
  circuiti."); un clic la chiude prima.

- Layout simile a CADe_SIMU:
  - barra dei menu;
  - barra degli strumenti con i comandi generali;
  - sotto, una **barra a categorie**: un pulsante per categoria che apre il menu dei simboli di quella categoria.
- Area di disegno con zoom (rotella del mouse) e spostamento della vista.
- Barra di stato con le coordinate del cursore, lo stato dello snap e il passo della griglia.
- Schede in basso per passare da un foglio all'altro dello stesso progetto.
- **Suggerimenti** (tooltip) passando il mouse su pulsanti, categorie e voci dei menu dei simboli:
  nome in grassetto, tasto rapido tra parentesi e una frase che spiega a cosa serve. Per i simboli
  dei livelli elementare e media la frase spiega come funziona l'oggetto; i testi seguono la
  lingua e il livello (es. "Prova" nell'elementare).
- La finestra **Informazioni** (menu Aiuto) mostra nome, versione e autore del programma
  (Claudio Ferrero) e indica che il programma è stato generato con Claude Opus.

### 3.2 Simboli

Simboli conformi alla norma **IEC 60617 (CEI EN 60617)**, versione aggiornata.

Ogni simbolo ha **morsetti** con un numero (es. 13-14, A1-A2, 1-2/3-4/5-6) che cadono
sempre su punti della griglia, in qualunque rotazione.

Categorie della prima versione:

**Alimentazioni**
- Linee L1, L2, L3, N, PE
- Alimentazione trifase con neutro, monofase L-N, continua +/− (es. 24 V)

**Protezione e sezionamento**
- Fusibili unipolari e tripolari
- Interruttori magnetotermici unipolari, bipolari e tripolari
- Sezionatori
- Relè termico (parte di potenza e contatti 95-96 / 97-98)
- Salvamotore

**Comando**
- Pulsanti NA e NC
- Selettori a 2 o 3 posizioni
- Fungo di emergenza
- Finecorsa NA e NC

**Contattori e relè**
- Bobina di contattore o relè
- Contatti ausiliari NA e NC
- Contatti principali di potenza tripolari

**Temporizzatori**
- Bobine ritardate all'eccitazione e alla diseccitazione
- Bobina pausa-lavoro (intermittenza con tempo di pausa e tempo di lavoro), dalla v1.6.0
- Contatti temporizzati NA e NC (ritardati all'eccitazione, alla diseccitazione, pausa-lavoro)

**Utilizzatori e segnalazione**
- Lampade di segnalazione (con colore)
- Sirena e cicalino
- Motori: trifase, trifase a 6 morsetti (stella-triangolo), monofase, in corrente continua
- Resistenza

**Sensori**
- Sensori induttivo, capacitivo e fotoelettrico (2 e 3 fili, PNP/NPN)
- Pressostato
- Termostato
- Galleggiante

**PLC e attuatori**
- Moduli di ingressi e uscite PLC (morsetti numerati I0.0…, Q0.0…)
- Elettrovalvola

**Collegamenti**
- Morsetto e morsettiera
- Nodo di giunzione
- Rimando ad altro foglio

### 3.3 Nomi e riferimenti dei dispositivi

- **Numerazione automatica** al posizionamento, in base alla categoria (KM1, KM2, KT1, S1, F1, M1, H1…).
- **Stesso nome = stesso dispositivo:** un contatto chiamato KM1 appartiene alla bobina KM1, anche su fogli diversi. Questo legame sarà usato dalla simulazione.

### 3.4 Griglia

- Griglia visibile sul foglio, attivabile e disattivabile da menu e da tasto rapido.
- Passo regolabile: 2,5 o 5 mm. Il passo di 10 mm è escluso perché i morsetti dei simboli sono distanziati di 5 mm e non cadrebbero sulla griglia.
- Lo **snap alla griglia** è attivo di norma:
  - si disattiva da menu;
  - si sospende temporaneamente tenendo premuto un tasto (es. Alt) durante il posizionamento.
- I morsetti dei simboli cadono sempre su punti della griglia.

### 3.5 Fili

**Disegno**
- **Modalità automatica (predefinita):** clic sul morsetto di partenza e su quello di arrivo; il programma crea un percorso ortogonale a L o a Z.
- **Modalità a punti:** durante il disegno l'utente può aggiungere angoli con clic intermedi. I tratti restano solo orizzontali o verticali.

**Snap a oggetto** durante il disegno dei fili, con un indicatore visivo del punto agganciato. Il filo si aggancia a:
- morsetti dei simboli;
- estremi di altri fili;
- punti intermedi di un filo esistente: crea una derivazione con il nodo di giunzione (pallino);
- morsetti di morsettiera e nodi.

**Spostamento di oggetti collegati**
- I fili restano collegati ai morsetti.
- Il filo segue l'oggetto **in modo elastico diretto**: il tratto collegato si allunga, anche in obliquo, e poi l'utente lo può sistemare.

**Collegamento elettrico:** un filo è un collegamento elettrico vero tra morsetti, non solo una linea disegnata.

### 3.6 Comandi di modifica

- Seleziona, sposta, elimina, ruota (90°), specchia.
- Copia, taglia, incolla, annulla e ripeti (più livelli).
- Selezione multipla con riquadro e con Ctrl+clic; spostamento di gruppi mantenendo i collegamenti.
- Annotazioni: testi liberi, linee, rettangoli, cerchi.
- **Proprietà del simbolo** (doppio clic):
  - nome (es. KM1);
  - descrizione;
  - numerazione dei morsetti;
  - colore della lampada;
  - tempo del temporizzatore;
  - tensione dell'alimentazione o della bobina;
  - stato iniziale (aperto/chiuso) di magnetotermici, sezionatori e salvamotori, usato dalla simulazione;
  - tasto della tastiera associato al comando, usato dalla simulazione e mostrato vicino al simbolo.

### 3.7 Fogli

- Formati A4 e A3, verticale o orizzontale, con cornice.
- **Cartiglio** compilabile: titolo, autore, classe, scuola, data, numero della tavola.
- **Più fogli per progetto** (es. potenza e comando), gestiti con schede: aggiungi, rinomina, elimina, riordina.

### 3.8 File

- Formato di progetto proprio (estensione `.scs`), associato al programma dall'installer.
- Stampa diretta ed esportazione in **PDF** in scala, con cornice e cartiglio.
- Nuovo, Apri, Salva, Salva con nome, file recenti.
- **Esportazione in formati aperti** (solo livello Scuola superiore), dal menu
  *File → Esporta in altri formati*; un file per foglio (`nome.ext`, oppure `nome_1.ext`,
  `nome_2.ext`… con più fogli):
  - **DXF** (AutoCAD R12, il più compatibile): si apre con AutoCAD, LibreCAD, DraftSight e si
    importa in KiCad come grafica. Unità mm, origine nell'angolo in basso a sinistra del foglio,
    livelli CORNICE, SIMBOLI, FILI, NODI, TESTI, FORME; i testi restano testi modificabili;
  - **SVG** (formato aperto per disegni vettoriali) in scala 1:1, con lo stesso aspetto della
    stampa: si apre con Inkscape, i browser e LibreOffice;
  - **Schema KiCad** (`.kicad_sch`, KiCad 8 o successivo): ogni componente diventa un simbolo
    con i suoi morsetti, i fili restano collegati (la netlist di KiCad è quella dello schema), le
    linee di alimentazione danno il nome alla rete (L1, N, +…), i rimandi ad altro foglio
    diventano etichette globali, i dati del cartiglio vanno nel cartiglio di KiCad. Bobina e
    contatti con lo stesso nome (es. KM1) restano lo stesso dispositivo: KiCad li segnala come
    errore di annotazione, ma li collega correttamente.
- **CADe_SIMU**: non è possibile salvare file compatibili, perché il formato `.cad` di CADe_SIMU
  è chiuso e non documentato, e CADe_SIMU non importa altri formati.

### 3.9 Lingua

- Italiano e inglese, scelta dal menu.
- Il cambio è **immediato**, senza riavviare il programma.
- La scelta viene ricordata. Alla prima esecuzione la lingua segue quella di Windows.

### 3.10 Distribuzione

- **Installer** (Setup.exe) con:
  - collegamenti nel menu Start e sul desktop;
  - associazione dei file `.scs`;
  - disinstallazione.
- **Versione portable** (cartella o .exe unico avviabile da chiavetta, senza diritti di amministratore).

### 3.11 Tecnologia

Python + Qt (PySide6), impacchettato con PyInstaller. L'installer si crea con Inno Setup.

### 3.12 Escluso dalla fase 1 (versioni future)

- Simulazione (fase 2).
- Import dei file CADe_SIMU (`.cad`): il formato non è documentato; servirà fornire file di esempio.
- Esportazione PNG (l'SVG c'è dalla v1.5.0).
- Simboli per impianti civili.
- Documenti generati automaticamente: distinta materiali, numerazione dei fili, controllo errori.

### 3.13 Criteri di accettazione della fase 1

1. Uno studente disegna un teleavviamento con autoritenuta (circuito di potenza e di comando su due fogli) usando solo mouse e barra a categorie.
2. Tutti i fili terminano su morsetti, nodi o altri fili, con lo snap a oggetto.
3. Spostando un contattore, i fili restano attaccati ai suoi morsetti.
4. Il progetto salvato e riaperto è identico.
5. Il PDF stampato è in scala e ha il cartiglio compilato.
6. Il passaggio italiano/inglese aggiorna subito tutta l'interfaccia.
7. Installer e versione portable funzionano su un PC Windows 10/11 senza Python installato.

---

## 4. Fase 2 — Simulazione

### 4.1 Principio di funzionamento

- La simulazione è **logica**, come in CADe_SIMU:
  - ogni contatto è aperto o chiuso;
  - ogni punto del circuito è in tensione oppure no, con la fase o la polarità di provenienza (L1, L2, L3, N, +, −);
  - non si calcolano valori di tensione o corrente.
- Un utilizzatore (bobina, lampada, sirena, motore…) è **alimentato** quando i suoi morsetti
  ricevono due potenziali diversi che formano un circuito chiuso (es. L1–N, L1–L2, +/−).
- **Le tensioni nominali vengono ignorate:** una bobina a 24 V collegata a 230 V funziona lo stesso.
- I contatti seguono il dispositivo con lo **stesso nome**: la bobina KM1 eccitata chiude i contatti NA KM1 e apre gli NC KM1, anche su altri fogli.
- Il circuito si ricalcola fino a uno stato stabile dopo ogni azione. Gli autoritenuti e gli interblocchi devono funzionare correttamente.

### 4.2 Avvio e arresto

- **Modalità separata**, come l'originale:
  - il pulsante **Simula** blocca lo schema: non si modifica, si interagisce solo con i comandi;
  - il pulsante **Stop** torna all'editor.
- **Controlli prima dell'avvio:**
  - contatti senza la bobina corrispondente (es. contatto KM3 senza bobina KM3);
  - estremi di filo non collegati;
  - due bobine con lo stesso nome.
- Se i controlli trovano problemi, il programma **avvisa e chiede:**
  - mostra l'elenco dei problemi;
  - con un clic su un problema si va al punto dello schema;
  - si sceglie tra *Avvia comunque* e *Annulla*; se ci sono fili scollegati c'è anche
    **Collega i fili e avvia** (proposto per primo), che li collega da solo e parte.
- **Fili scollegati, in tutti i livelli** (dalla v1.6.0):
  - mentre si disegna, ogni estremo di filo non collegato ha un **marker rosso con "!"**;
  - sopra il disegno, in alto a sinistra, compare il pulsante rosso **"Fili scollegati: n —
    Collega"** (con il numero di estremi liberi del foglio); sparisce quando sono tutti collegati
    e durante la simulazione;
  - *Collega* unisce ogni estremo libero all'oggetto più vicino entro 15 mm, preferendo nell'ordine
    un morsetto libero, un nodo o l'estremo libero di un altro filo, un morsetto già usato, il
    tratto di un altro filo (che viene diviso con un nodo); il filo si allunga con tratti
    orizzontali e verticali. Si può annullare (Ctrl+Z);
  - gli estremi troppo lontani da tutto restano con il marker e la barra di stato lo dice.
- **Pausa:** congela la simulazione, compresi i temporizzatori, per spiegare lo stato del circuito.
- **Allo Stop tutto torna a riposo:** lo schema torna come disegnato.

### 4.3 Azionamento dei comandi

| Elemento | Azionamento |
|----------|-------------|
| Pulsanti NA/NC | **A impulso:** azionati finché si tiene premuto il mouse o il tasto |
| Selettori, finecorsa | **A scatto:** un clic cambia lo stato, che resta |
| Fungo di emergenza | A scatto: un clic lo aziona, un altro clic lo sblocca |
| Sensori (induttivo, capacitivo, fotoelettrico, pressostato, termostato, galleggiante) | A scatto |
| Magnetotermici, sezionatori, salvamotori | A scatto (apre/chiude); all'avvio partono nello stato iniziale impostato nelle proprietà |
| Relè termico | **Intervento manuale:** un clic lo fa scattare (contatti 95-96 aperto, 97-98 chiuso), un altro clic lo riarma |
| Uscite PLC | Forzate a mano con un clic (vedi 4.6) |

- **Tastiera:**
  - a ogni comando si può associare un tasto nelle proprietà del simbolo;
  - più tasti si possono tenere premuti insieme (es. per provare gli interblocchi);
  - un tasto su un pulsante funziona a impulso, su un selettore a scatto.

### 4.4 Visualizzazione dello stato

- **Fili in tensione colorati per fase:**
  - L1 marrone, L2 nero, L3 grigio, N blu, + rosso, − blu;
  - i fili senza tensione restano del colore normale.
- **Corrente che scorre:** si evidenziano con un tratto più spesso o animato i percorsi in cui circola corrente, cioè quelli che chiudono un circuito attraverso un utilizzatore alimentato. Non basta che siano in tensione.
- **Simboli animati:**
  - contatti che si chiudono e si aprono;
  - bobine eccitate evidenziate;
  - lampade accese del loro colore;
  - sirene e cicalini attivi;
  - elettrovalvole eccitate;
  - motori che girano.

### 4.5 Temporizzatori

- Scorrono in **tempo reale**: un timer da 5 s impiega 5 s.
- Accanto al temporizzatore attivo si vede il **conto alla rovescia** del tempo residuo.
- In simulazione dentro la bobina compare una **clessidra animata**: la sabbia scende mentre il
  tempo scorre (granelli che cadono), è tutta sotto a tempo finito; nella pausa-lavoro si
  capovolge a ogni cambio di fase. Fuori dalla simulazione la bobina resta il simbolo IEC.
- Comportamento dei tre tipi:
  - **ritardato all'eccitazione:** i contatti temporizzati commutano trascorso il tempo dall'eccitazione della bobina;
  - **ritardato alla diseccitazione:** i contatti commutano subito all'eccitazione e tornano a riposo trascorso il tempo dalla diseccitazione;
  - **pausa-lavoro:** finché la bobina è alimentata alterna una pausa (contatti a riposo) e un
    lavoro (contatti commutati), ognuno con il suo tempo; si comincia con la pausa. Tolta
    l'alimentazione i contatti tornano subito a riposo.
- Se la bobina perde alimentazione prima della fine del tempo, il conteggio si azzera.

### 4.6 PLC

- In simulazione non c'è programmazione: il PLC non esegue programmi.
- Gli **ingressi** mostrano se sono in tensione (acceso/spento).
- Le **uscite** si forzano a mano con un clic e chiudono il loro contatto verso il comune delle uscite.

### 4.7 Motori

- **Verso di rotazione:** una freccia indica il verso, che dipende dalla sequenza delle fasi. Invertendo due fasi la freccia si inverte.
- **Motore a 6 morsetti:** gira se gli avvolgimenti sono alimentati, sia a stella sia a triangolo.
- **Motore in continua:** il verso dipende dalla polarità.

### 4.8 Errori durante la simulazione

- **Cortocircuito:** due potenziali diversi collegati direttamente, senza un utilizzatore in mezzo. Esempi:
  - fase su neutro;
  - L1 su L2;
  - + su −;
  - i due contattori di un'inversione di marcia chiusi insieme.
- In caso di cortocircuito:
  - compare il **messaggio "Cortocircuito"**;
  - il percorso del cortocircuito viene evidenziato;
  - **la simulazione si ferma.**
- Fusibili e magnetotermici non intervengono da soli: sono solo conduttori, il secondo si apre e si chiude a mano.

### 4.9 Escluso dalla fase 2 (versioni future)

- Calcolo di tensioni e correnti, strumenti di misura virtuali.
- Verifica che la tensione nominale corrisponda a quella applicata.
- Intervento automatico delle protezioni per cortocircuito o sovraccarico.
- Programmazione del PLC (Ladder).
- Velocità di simulazione regolabile.
- Segnalazione della mancanza di una fase e indicazione del collegamento a stella o a triangolo.

### 4.10 Criteri di accettazione della fase 2

1. **Teleavviamento con autoritenuta:**
   - premendo il pulsante di marcia, KM1 si eccita e resta eccitato al rilascio;
   - premendo l'arresto si diseccita;
   - il motore gira e il percorso della corrente è evidenziato.
2. **Inversione di marcia con interblocco:**
   - il motore cambia verso di rotazione;
   - togliendo l'interblocco e chiudendo i due contattori insieme compare "Cortocircuito" e la simulazione si ferma.
3. **Avviamento stella-triangolo** con temporizzatore da 5 s:
   - il conto alla rovescia è visibile;
   - la commutazione avviene dopo 5 s reali;
   - la Pausa congela il conteggio.
4. Lo scatto manuale del relè termico ferma il motore; il riarmo permette di ripartire.
5. Un contatto KM3 senza bobina genera un avviso prima dell'avvio, con la scelta tra *Avvia comunque* e *Annulla*.
6. Dopo lo Stop lo schema torna esattamente come disegnato.

---

## 5. Fase 3 — Livelli di utilizzo

### 5.1 Menu Livello

- Un unico programma serve tre scuole. Il menu **Livello** offre:
  - **Scuola elementare**;
  - **Scuola media** (fase 4, sezione 6);
  - **Scuola superiore**: il programma completo descritto nelle sezioni 3 e 4, senza cambiamenti.
- Chiunque può cambiare livello, senza password.
- Il cambio è **immediato**, come per la lingua: barra a categorie, menu e strumenti si aggiornano subito.
  Poiché simboli e funzioni cambiano, si passa a un progetto nuovo e vuoto del nuovo livello
  (prima il programma chiede se salvare le modifiche).
- **All'avvio il programma chiede il livello:**
  - a ogni avvio, dopo lo splash, compare una finestra con un pulsante grande per ogni livello
    disponibile;
  - in alto un selettore **Italiano / English** (già scelta la lingua usata l'ultima volta): la
    finestra mostra una sola lingua e al clic cambia subito domanda, nomi e descrizioni dei livelli;
  - la lingua scelta vale per tutto il programma dopo la scelta del livello e resta salvata (si può
    sempre cambiare dal menu);
  - è già evidenziato il livello usato l'ultima volta (alla prima esecuzione *Scuola superiore*);
  - se il programma si avvia aprendo un file `.scs` (doppio clic sul file), non chiede nulla e usa il livello salvato nel progetto.
- **Il livello è salvato nel progetto** (`.scs`):
  - aprendo un progetto fatto con un altro livello, il programma chiede se passare al livello del progetto;
  - se l'utente rifiuta, il progetto non si apre.
- Il livello attivo si vede nella barra di stato.

### 5.2 Scuola elementare — Funzioni disponibili

Numero limitato di funzioni, per bambini che costruiscono i primi circuiti.

**Restano disponibili**
- Disegno dei fili (automatico e a punti) con snap a oggetto e nodi di giunzione.
- Griglia e snap alla griglia.
- Nomi dei dispositivi con numerazione automatica (es. B1, S1, H1).
- **Etichetta modificabile** per ogni componente (es. "Luce del garage"), con *F2*, doppio clic o
  *Cambia etichetta…* nel menu Modifica e nel menu del tasto destro:
  - si scrive in una finestrella con un solo campo, al massimo 24 caratteri;
  - è mostrata al posto del nome automatico; lasciandola vuota torna il nome (es. S1);
  - il nome automatico resta per il tasto della prova (S1 → tasto 1), che si vede sotto l'etichetta;
  - si salva nel progetto e si annulla con *Annulla*.
- Seleziona, sposta, elimina, ruota, specchia, copia, taglia, incolla, annulla e ripeti.
- Nuovo, Apri, Salva, Salva con nome, file recenti.
- Stampa e PDF, senza cartiglio.
- Lingua italiano/inglese.

**Non disponibili**
- Più fogli: il progetto ha **un solo foglio**, senza schede, senza cornice e senza cartiglio.
- Annotazioni: testi liberi, linee, rettangoli, cerchi.
- Finestra delle proprietà del simbolo: il doppio clic apre solo l'etichetta.
- Tutte le categorie di simboli del livello superiore.

### 5.3 Scuola elementare — Simboli

- Simboli disegnati in **stile cartoon**: colorati, con linee spesse, riconoscibili come gli oggetti reali. Non seguono la norma IEC 60617.
- Ogni simbolo ha due morsetti, che cadono sui punti della griglia come nel livello superiore.
- La barra a categorie mostra solo queste categorie:

| Categoria | Simboli | Note |
|-----------|---------|------|
| Batteria | Batteria generica | Morsetti **+** e **−**, nessuna tensione indicata |
| Comandi | Pulsante | A impulso: chiuso finché si tiene premuto |
| | Interruttore | A scatto: un clic lo chiude, un altro lo apre |
| Carichi | Lampadina | Si accende (luce gialla) quando è alimentata |
| | Ventilatore | Le pale girano quando è alimentato |
| | Cicalino | Si anima (onde sonore disegnate) e suona quando è alimentato |
| | Luce rotante | Arancione, lampeggia e il riflettore gira (fascio di luce) quando è alimentata |

### 5.4 Scuola elementare — Simulazione

- Funziona come nel livello superiore:
  - il pulsante **Prova** blocca lo schema e permette di usare pulsanti e interruttori;
  - il pulsante **Stop** torna al disegno e riporta tutto a riposo.
- Un carico funziona quando è collegato al + e al − della batteria in un circuito chiuso.
- I fili percorsi da corrente si evidenziano: + rosso, − blu.
- Controllo prima della prova: solo gli **estremi di filo non collegati**. Il messaggio è semplice; si sceglie tra *Collega i fili e avvia*, *Prova comunque* e *Annulla*. Marker e pulsante *Collega* come nella sezione 4.
- Pulsanti e interruttori funzionano anche con un tasto della tastiera associato in automatico, preso dal numero del nome (S1 → 1, S2 → 2… fino a 9), mostrato vicino al simbolo.

**Cortocircuito**
- Si ha quando il + e il − della batteria sono collegati senza un carico in mezzo.
- Compare una **nuvoletta** in stile cartoon (fumo, con la scritta "Cortocircuito!") sopra la batteria.
- Il percorso del cortocircuito viene evidenziato e la prova si ferma: i comandi non rispondono
  finché non si preme **Stop**, che toglie la nuvoletta e torna al disegno.

**Suoni**
- Cortocircuito: suono di **esplosione**, una sola volta, quando compare la nuvoletta.
- Cicalino: **tono continuo e morbido** (nota sol, volume basso, leggero tremolo) finché almeno un
  cicalino è alimentato. Si ferma quando il cicalino si spegne, al cortocircuito e con **Stop**.
- I suoni si attivano e si disattivano con la voce **Suoni** del menu Simulazione oppure con il
  **pulsante con l'altoparlante** in fondo alla barra principale, ben visibile (onde verdi: suoni
  attivi; X rossa: suoni spenti), anche durante la prova; la scelta viene ricordata.
- I suoni sono generati dal programma: nessun file audio esterno. Se il computer non ha l'audio il
  programma funziona lo stesso, senza suoni.

### 5.5 Escluso dalla fase 3 (versioni future)

- Livello Scuola media (fase 4).
- Password dell'insegnante per bloccare il livello.
- Altri simboli per l'elementare (motore, LED…).
- Più batterie in serie: oggi il + di una batteria collegato al − di un'altra viene visto come cortocircuito.

### 5.6 Criteri di accettazione della fase 3

1. Dal menu **Livello** si passa da *Scuola superiore* a *Scuola elementare* e ritorno: l'interfaccia cambia subito.
2. All'avvio compare la scelta del livello, con evidenziato quello usato l'ultima volta; aprendo un file `.scs` con doppio clic la scelta non compare.
3. Il livello *Scuola superiore* funziona esattamente come la v1.1.0.
4. In *Scuola elementare* un bambino disegna batteria, interruttore e lampadina; premendo **Prova** e chiudendo l'interruttore la lampadina si accende.
5. Pulsante con ventilatore: il ventilatore gira solo finché si tiene premuto il pulsante.
6. Collegando il + al − senza carichi compare la nuvoletta "Cortocircuito!" e la prova si ferma.
7. Un progetto *elementare* salvato e riaperto è identico; aprendolo in *superiore* il programma chiede di cambiare livello.
8. La luce rotante arancione, collegata con un interruttore, lampeggia e gira quando l'interruttore è chiuso.
9. Il cicalino acceso suona di continuo e smette quando si spegne; il cortocircuito fa il suono dell'esplosione una sola volta e zittisce il cicalino; i suoni si possono disattivare.
10. Ogni componente ha un'etichetta modificabile: si cambia, si annulla, si salva nel progetto e non cambia il tasto della prova.

---

## 6. Fase 4 — Livello Scuola media

### 6.1 Funzioni disponibili

- Interfaccia del livello superiore: più fogli, cornice e **cartiglio**, annotazioni, finestra delle proprietà (doppio clic), pausa della simulazione.
- La barra a categorie mostra solo le categorie della Scuola media (6.2).
- Dal livello elementare restano la **nuvoletta** e i **suoni** (esplosione, cicalino che suona, voce *Suoni* nel menu Simulazione e pulsante nella barra).

### 6.2 Simboli

Aspetto **tecnico ma non professionale**: disegni al tratto come quelli dei libri di tecnologia, con pochi colori (corpo delle pile, colore del LED, bande della resistenza), morsetti a pallino, valori scritti vicino al simbolo. I morsetti cadono sulla griglia come negli altri livelli.

| Categoria | Simbolo | Proprietà | Funzionamento |
|-----------|---------|-----------|---------------|
| Alimentazione | Alimentatore 230 V → 5 V | — | Uscita 5 V in continua, morsetti + e − |
| | Alimentatore 230 V → 9 V | — | Uscita 9 V |
| | Alimentatore 230 V → 12 V | — | Uscita 12 V |
| | Portabatterie stilo AA 1,5 V | Numero di pile: 1–10 | Pile in serie: tensione = n × 1,5 V (es. 4 × 1,5 V = 6 V) |
| | Portabatterie al litio 3,6 V | Numero di elementi: 1–5 | Tensione = n × 3,6 V |
| | Batteria al gel 12 V | — | 12 V |
| Interruttori | Pulsante | Tasto | Chiuso finché si tiene premuto |
| | Interruttore | Tasto | Un clic chiude, un altro apre |
| | Deviatore | Tasto | Comune C collegato all'uscita 1 oppure 2; un clic scambia |
| | Commutatore | Tasto | Ingresso L, uscite 1 e 2; a ogni clic: 0 → 1 → 1+2 → 2 → 0 |
| | Invertitore | Tasto | 4 morsetti: dritto (A–C, B–D) oppure incrociato (A–D, B–C); un clic scambia |
| | Selettore 0-1 | Tasto | Selettore rotativo a 2 posizioni: 0 aperto, 1 chiuso |
| | Selettore 1-0-2 | Tasto | 3 posizioni: 1 (C–1), 0 (aperto), 2 (C–2) |
| | Selettore 0-1-2 | Tasto | 3 posizioni: 0 (aperto), 1 (C–1), 2 (C–2) |
| | Interruttore a leva SX-0-DX | Tasto | Leva a 3 posizioni stabili: SX (C–SX), 0 (aperto), DX (C–DX) |
| Carichi | LED | Colore: rosso, giallo, verde, blu, bianco | Si accende se è polarizzato giusto (+ verso l'anodo); vedi 6.3 |
| | Resistenza | Valore (serie da 10 Ω a 100 kΩ) | Bande colorate secondo il codice dei colori e valore scritto |
| | Lampadina | Tensione nominale | Luminosità secondo la tensione |
| | Motorino con ventola | Tensione nominale | Gira più o meno veloce secondo la tensione; il verso dipende dalla polarità |
| | Cicalino | Tensione nominale | Suona (tono continuo) quando è alimentato; vibra e mostra "bzz" |
| | Campanello din-don | Tensione nominale | "Din" (nota acuta) quando arriva la corrente, "don" (nota grave) quando manca: suono e animazione del pistoncino che colpisce le due barre, con la notina e la scritta; volume moderato (dimezzato nella v1.6.0) |
| | Luce rotante | Tensione nominale | Arancione, lampeggia e gira quando è alimentata |
| | Tubo fluorescente | Tensione nominale | All'accensione sfarfalla per circa 1 secondo con i filamenti accesi, poi luce bianca fissa con alone |
| Temporizzatori | Temporizzatore TON | Tempo (0,5–60 s), tensione nominale | Modulo con bobina A1-A2 e contatto di scambio 15 (comune), 16 (NC), 18 (NA): con la bobina alimentata la clessidra scorre e, finito il tempo, il contatto passa da 15-16 a 15-18; tolta la corrente torna subito a riposo |
| | Temporizzatore TOFF | Tempo, tensione nominale | Il contatto passa a 15-18 subito con la bobina alimentata; tolta la corrente la clessidra scorre e, finito il tempo, torna a 15-16 |
| | Temporizzatore pausa-lavoro | Tempo di pausa, tempo di lavoro, tensione nominale | Con la bobina alimentata alterna pausa (15-16) e lavoro (15-18); la clessidra si capovolge a ogni cambio |

- **Animazioni** in simulazione:
  - alimentatori e batterie che erogano corrente: un fulmine giallo che pulsa e pallini arancioni
    che escono dal + e rientrano dal − (il verso convenzionale della corrente); ferme se il circuito
    è aperto;
  - lampadina accesa: alone che tremola e raggi che girano e si allungano;
  - motorino, cicalino, campanello, luce rotante e tubo come nella tabella.

- Selettori 1-0-2, 0-1-2 e leva: in simulazione un clic sulla **metà sinistra** del simbolo sposta di una posizione verso sinistra, un clic sulla **metà destra** verso destra. Con il tasto associato le posizioni si scorrono in ordine.
- Nomi automatici: G (alimentazione), S (comandi), D (LED), R (resistenze), H (lampadina, luce rotante, tubo fluorescente), M (motorino), HA (cicalino, campanello), KT (temporizzatori). Il tasto della prova si ricava dal nome come nell'elementare (S1 → 1) oppure si sceglie nelle proprietà.
- Tensioni nominali dei carichi: 1,5 – 3 – 4,5 – 6 – 9 – 12 V (predefinita 12 V). Un carico funziona quando ha almeno metà della sua tensione nominale.

### 6.3 Simulazione con volt e ohm

- Il programma calcola davvero **tensioni e correnti** (legge di Ohm e leggi di Kirchhoff):
  - fili e contatti chiusi sono conduttori ideali;
  - alimentatori e batterie sono generatori con una piccola resistenza interna;
  - resistenze e carichi hanno la loro resistenza (i carichi la ricavano dalla tensione e dalla potenza nominali);
  - il LED ha una tensione di soglia (rosso 1,8 V, giallo 2,0 V, verde 2,2 V, blu e bianco 3,0 V); sotto la soglia o al contrario resta spento.
- Si possono collegare più alimentazioni in serie (es. due portabatterie): le tensioni si sommano.
- I fili si colorano secondo la tensione della loro rete: rosso il punto più alto, blu il più basso (0 V), arancione le tensioni intermedie; i tratti percorsi da corrente sono più spessi.
- **LED**:
  - luminosità proporzionale alla corrente, piena a 20 mA;
  - oltre **40 mA** il LED si brucia: suono dell'esplosione, nuvoletta "LED bruciato!" sopra il LED, che diventa nero; la simulazione si ferma finché si preme **Stop**;
  - così un LED senza resistenza in serie si brucia sempre; si brucia anche con una resistenza troppo piccola;
  - la barra di stato spiega cosa è successo, con la corrente calcolata (es. "Il LED D1 si è bruciato: 290 mA, massimo 40 mA. Metti una resistenza in serie.").
- **Cortocircuito**: + e − della stessa alimentazione collegati senza niente in mezzo, oppure una corrente oltre 5 A in un'alimentazione (es. due alimentazioni diverse in parallelo). Suono dell'esplosione, nuvoletta "Cortocircuito!" sopra l'alimentazione, percorso evidenziato, simulazione ferma fino a **Stop**.
- Controllo prima della simulazione: solo gli estremi di filo non collegati, come nell'elementare.

### 6.4 Escluso dalla fase 4 (versioni future)

- Strumenti di misura (voltmetro, amperometro) e lettura dei valori sui fili.
- Resistenze che si scaldano o bruciano per la potenza; lampadine e motori che si bruciano per la tensione troppo alta.
- Pile che si scaricano nel tempo.
- Resistenze con valore libero (fuori dalla serie proposta).

### 6.5 Criteri di accettazione della fase 4

1. Il menu **Livello** e la finestra di avvio offrono *Scuola media*; il progetto salva il livello.
2. La barra a categorie mostra Alimentazione, Interruttori, Carichi e Temporizzatori con tutti i simboli della tabella 6.2; c'è il cartiglio.
3. Alimentatore 9 V, resistenza da 330 Ω e LED rosso: il LED si accende (circa 21 mA).
4. Stesso circuito senza resistenza: il LED si brucia, si sente l'esplosione e compare la nuvoletta "LED bruciato!".
5. Portabatterie con 4 stilo: 6 V; con 10 stilo 15 V; più di 10 pile (o più di 5 al litio) non si possono impostare.
6. Ogni comando collega i morsetti giusti in ogni posizione (deviatore, commutatore, invertitore, selettori, leva).
7. Due lampadine con un deviatore: si accende l'una o l'altra; un invertitore fa cambiare il verso di rotazione del motorino.
8. + e − di un alimentatore collegati direttamente: nuvoletta "Cortocircuito!" ed esplosione.
9. Campanello comandato da un pulsante: premendo si sente "din", lasciando "don".
10. Con il circuito chiuso alimentatori e batterie mostrano l'animazione dell'energia, la lampadina accesa
    è animata, il cicalino vibra e suona, il tubo fluorescente sfarfalla e poi resta acceso.
11. All'avvio compaiono lo splash con i crediti e poi la scelta del livello con il selettore della
    lingua: con English la finestra passa subito in inglese e poi tutto il programma è in inglese.
12. Interruttore sulla bobina di un TON da 2 s con una lampadina su 15-18: la lampadina si accende
    2 s dopo la chiusura e la clessidra mostra il tempo che passa; con un pausa-lavoro la lampadina
    lampeggia con i tempi impostati.

