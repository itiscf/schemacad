"""Testi dei suggerimenti (tooltip) di pulsanti, categorie e simboli: (italiano, inglese).

Le chiavi entrano nel dizionario delle traduzioni di i18n: "tip_<azione>" per le azioni,
"tip_sym_<simbolo>" per i simboli. Il suffisso @k vale nel livello Scuola elementare.
"""

TIPS = {
    # ---------------------------------------------------------------- file
    "tip_act_new": ("Inizia un progetto nuovo e vuoto.", "Start a new, empty project."),
    "tip_act_open": ("Apre un progetto salvato (file .scs).", "Open a saved project (.scs file)."),
    "tip_act_save": ("Salva il progetto. La prima volta chiede il nome del file.",
                     "Save the project. The first time it asks for a file name."),
    "tip_act_save_as": ("Salva il progetto con un altro nome o in un'altra cartella.",
                        "Save the project with another name or in another folder."),
    "tip_act_project": ("Scuola, classe, autore, titolo e data scritti nel cartiglio.",
                        "School, class, author, title and date written in the title block."),
    "tip_act_print": ("Stampa i fogli del progetto in scala 1:1.",
                      "Print the project sheets at 1:1 scale."),
    "tip_act_pdf": ("Salva i fogli in un file PDF da consegnare o stampare.",
                    "Save the sheets as a PDF file to hand in or print."),
    "tip_act_export_dxf": ("Salva i fogli in formato DXF, che si apre con AutoCAD, LibreCAD, "
                           "DraftSight e si importa in KiCad. Un file per foglio.",
                           "Save the sheets as DXF, which opens in AutoCAD, LibreCAD, DraftSight "
                           "and imports into KiCad. One file per sheet."),
    "tip_act_export_svg": ("Salva i fogli come disegno vettoriale SVG (formato aperto): si apre "
                           "con Inkscape, i browser, LibreOffice e si importa in KiCad.",
                           "Save the sheets as an SVG vector drawing (open format): opens in "
                           "Inkscape, browsers, LibreOffice and imports into KiCad."),
    "tip_act_export_kicad": ("Salva uno schema KiCad (.kicad_sch) con simboli, morsetti e fili "
                             "collegati, da aprire e modificare in KiCad 8 o successivo.",
                             "Save a KiCad schematic (.kicad_sch) with symbols, pins and connected "
                             "wires, to open and edit in KiCad 8 or later."),
    "tip_act_exit": ("Chiude il programma (chiede se salvare le modifiche).",
                     "Close the program (asks to save changes)."),
    # ---------------------------------------------------------------- modifica
    "tip_act_undo": ("Annulla l'ultima modifica.", "Undo the last change."),
    "tip_act_redo": ("Rifà la modifica appena annullata.", "Redo the change just undone."),
    "tip_act_cut": ("Sposta gli oggetti selezionati negli appunti.",
                    "Move the selected objects to the clipboard."),
    "tip_act_copy": ("Copia gli oggetti selezionati negli appunti.",
                     "Copy the selected objects to the clipboard."),
    "tip_act_paste": ("Incolla gli oggetti copiati; i nomi vengono rinumerati.",
                      "Paste the copied objects; names are renumbered."),
    "tip_act_delete": ("Elimina gli oggetti selezionati.", "Delete the selected objects."),
    "tip_act_select_all": ("Seleziona tutti gli oggetti del foglio.",
                           "Select every object on the sheet."),
    "tip_act_rotate": ("Ruota di 90° gli oggetti selezionati o quello che stai posando.",
                       "Rotate the selected objects, or the one being placed, by 90°."),
    "tip_act_mirror": ("Capovolge da sinistra a destra gli oggetti selezionati.",
                       "Flip the selected objects left to right."),
    "tip_act_properties": ("Nome, descrizione, valori e morsetti del simbolo selezionato "
                           "(anche con doppio clic).",
                           "Name, description, values and terminals of the selected symbol "
                           "(also by double-clicking)."),
    "tip_act_properties@k": ("Scrivi un nome a scelta per l'oggetto selezionato "
                             "(anche con doppio clic).",
                             "Type a name of your choice for the selected object "
                             "(also by double-clicking)."),
    # ---------------------------------------------------------------- visualizza
    "tip_act_zoom_in": ("Ingrandisce il disegno (anche con la rotella del mouse).",
                        "Zoom in (also with the mouse wheel)."),
    "tip_act_zoom_out": ("Rimpicciolisce il disegno (anche con la rotella del mouse).",
                         "Zoom out (also with the mouse wheel)."),
    "tip_act_zoom_fit": ("Mostra tutto il foglio nella finestra.",
                         "Show the whole sheet in the window."),
    "tip_act_grid": ("Mostra o nasconde i punti della griglia.", "Show or hide the grid dots."),
    "tip_act_snap": ("Fa cadere simboli e fili sui punti della griglia.",
                     "Make symbols and wires land on the grid points."),
    # ---------------------------------------------------------------- disegno
    "tip_mode_select": ("Clic per selezionare, trascina per spostare.",
                        "Click to select, drag to move."),
    "tip_mode_wire": ("Disegna un filo: clic su un morsetto e poi su un altro.",
                      "Draw a wire: click a terminal and then another one."),
    "tip_mode_junction": ("Mette un nodo di giunzione su un filo.",
                          "Put a junction dot on a wire."),
    "tip_mode_text": ("Scrive un testo libero sul foglio.", "Write free text on the sheet."),
    "tip_mode_line": ("Disegna una linea (non è un filo elettrico).",
                      "Draw a line (not an electrical wire)."),
    "tip_mode_rect": ("Disegna un rettangolo, per esempio per raggruppare una parte dello schema.",
                      "Draw a rectangle, e.g. to group part of the diagram."),
    "tip_mode_ellipse": ("Disegna un cerchio o un'ellisse.", "Draw a circle or an ellipse."),
    # ---------------------------------------------------------------- fogli
    "tip_act_sheet_add": ("Aggiunge un foglio al progetto.", "Add a sheet to the project."),
    "tip_act_sheet_setup": ("Nome, formato e orientamento del foglio.",
                            "Sheet name, size and orientation."),
    "tip_act_sheet_delete": ("Elimina il foglio corrente.", "Delete the current sheet."),
    "tip_act_sheet_left": ("Sposta il foglio di un posto a sinistra.",
                           "Move the sheet one place to the left."),
    "tip_act_sheet_right": ("Sposta il foglio di un posto a destra.",
                            "Move the sheet one place to the right."),
    # ---------------------------------------------------------------- simulazione
    "tip_sim_start": ("Fa funzionare il circuito: clic sui comandi per azionarli.",
                      "Run the circuit: click the controls to operate them."),
    "tip_sim_start@k": ("Prova il circuito: clic su pulsanti e interruttori, o tasti 1, 2, 3…",
                        "Try the circuit: click buttons and switches, or keys 1, 2, 3…"),
    "tip_sim_pause": ("Ferma il tempo della simulazione (temporizzatori e animazioni).",
                      "Freeze simulation time (timers and animations)."),
    "tip_sim_stop": ("Ferma la simulazione e torna al disegno.",
                     "Stop the simulation and go back to drawing."),
    "tip_btn_connect": ("Gli estremi di filo con il marker rosso non sono collegati a niente. "
                        "Clic: ognuno viene collegato al morsetto, nodo o filo più vicino (entro "
                        "15 mm).",
                        "Wire ends with the red marker are not connected to anything. Click: each "
                        "one is connected to the nearest terminal, node or wire (within 15 mm)."),
    "tip_act_sound": ("Attiva o disattiva i suoni (esplosione, cicalino, campanello). Con la X "
                      "rossa sull'altoparlante i suoni sono spenti.",
                      "Turn sounds on or off (explosion, buzzer, doorbell). A red X on the "
                      "speaker means sounds are off."),
    # ---------------------------------------------------------------- aiuto
    "tip_act_help_keys": ("Elenco dei tasti e dei comandi del mouse.",
                          "List of keys and mouse commands."),
    "tip_act_about": ("Versione e autore del programma.", "Program version and author."),
    # ---------------------------------------------------------------- barra e stato
    "tip_category": ("Clic per scegliere un simbolo, poi clic sul foglio per posarlo.",
                     "Click to choose a symbol, then click on the sheet to place it."),
    "tip_symbol": ("Nome automatico: {prefix}1, {prefix}2… Clic qui, poi clic sul foglio.",
                   "Automatic name: {prefix}1, {prefix}2… Click here, then on the sheet."),
    "tip_place": ("Clic qui, poi clic sul foglio per posarlo.",
                  "Click here, then on the sheet to place it."),
    "tip_level": ("Livello attivo: si cambia dal menu Livello.",
                  "Active level: change it from the Level menu."),
    "tip_sheet_add": ("Aggiunge un foglio al progetto.", "Add a sheet to the project."),
    # ---------------------------------------------------------------- simboli: elementare
    "tip_sym_k_battery": ("Dà la corrente al circuito: collega il + e il − alle due estremità "
                          "del circuito.",
                          "Powers the circuit: connect + and − to the two ends of the circuit."),
    "tip_sym_k_button": ("Chiude il circuito solo mentre lo tieni premuto.",
                         "Closes the circuit only while you hold it down."),
    "tip_sym_k_switch": ("Un clic lo chiude, un altro clic lo apre.",
                         "One click closes it, another click opens it."),
    "tip_sym_k_bulb": ("Si accende quando passa la corrente.", "Lights up when current flows."),
    "tip_sym_k_fan": ("Le pale girano quando passa la corrente.",
                      "The blades turn when current flows."),
    "tip_sym_k_buzzer": ("Suona quando passa la corrente.", "Buzzes when current flows."),
    "tip_sym_k_beacon": ("Luce arancione che gira e lampeggia quando passa la corrente.",
                         "Orange light that turns and flashes when current flows."),
    # ---------------------------------------------------------------- simboli: media
    "tip_sym_m_psu": ("Trasforma i 230 V della presa nella tensione continua scritta sul "
                      "simbolo (5, 9 o 12 V).",
                      "Turns the 230 V of the socket into the DC voltage written on the symbol "
                      "(5, 9 or 12 V)."),
    "tip_sym_m_aa": ("Pile stilo da 1,5 V in serie: nelle proprietà scegli quante (da 1 a 10).",
                     "1.5 V AA cells in series: choose how many in the properties (1 to 10)."),
    "tip_sym_m_li": ("Elementi al litio da 3,6 V in serie: nelle proprietà scegli quanti "
                     "(da 1 a 5).",
                     "3.6 V lithium cells in series: choose how many in the properties (1 to 5)."),
    "tip_sym_m_gel": ("Batteria ricaricabile al gel da 12 V.", "12 V rechargeable gel battery."),
    "tip_sym_m_button": ("Chiude il contatto solo mentre lo tieni premuto.",
                         "Closes the contact only while you hold it down."),
    "tip_sym_m_switch": ("Un clic chiude il contatto, un altro lo apre.",
                         "One click closes the contact, another opens it."),
    "tip_sym_m_dev": ("Collega il comune C all'uscita 1 oppure all'uscita 2. Con due deviatori "
                      "si accende una lampada da due punti.",
                      "Connects common C to output 1 or output 2. Two of them switch a lamp "
                      "from two places."),
    "tip_sym_m_comm": ("Ingresso L e due uscite: a ogni clic 0 → 1 → 1+2 → 2. Serve per esempio "
                       "per un lampadario a due accensioni.",
                       "Input L and two outputs: each click 0 → 1 → 1+2 → 2. Used e.g. for a "
                       "chandelier with two switchings."),
    "tip_sym_m_inv": ("Scambia i collegamenti: dritto (A–C, B–D) o incrociato (A–D, B–C). "
                      "Inverte il verso di un motorino o comanda una lampada da tre punti.",
                      "Swaps the connections: straight (A–C, B–D) or crossed (A–D, B–C). "
                      "Reverses a motor or switches a lamp from three places."),
    "tip_sym_m_sel01": ("Selettore rotativo: 0 aperto, 1 chiuso.",
                        "Rotary selector: 0 open, 1 closed."),
    "tip_sym_m_sel102": ("Selettore a 3 posizioni: 1 collega C con 1, 0 apre, 2 collega C con 2. "
                         "Clic a sinistra o a destra per girarlo.",
                         "3-position selector: 1 connects C to 1, 0 opens, 2 connects C to 2. "
                         "Click left or right to turn it."),
    "tip_sym_m_sel012": ("Selettore a 3 posizioni: 0 apre, 1 collega C con 1, 2 collega C con 2. "
                         "Clic a sinistra o a destra per girarlo.",
                         "3-position selector: 0 opens, 1 connects C to 1, 2 connects C to 2. "
                         "Click left or right to turn it."),
    "tip_sym_m_lever": ("Leva a 3 posizioni stabili: SX, 0 (aperto), DX. Clic a sinistra o a "
                        "destra per spostarla.",
                        "Lever with 3 stable positions: L, 0 (open), R. Click left or right "
                        "to move it."),
    "tip_sym_m_led": ("Si accende se la corrente entra dal + (anodo). Mettilo sempre in serie a "
                      "una resistenza: oltre 40 mA si brucia.",
                      "Lights up if current enters at + (anode). Always put a resistor in "
                      "series: above 40 mA it burns out."),
    "tip_sym_m_res": ("Limita la corrente. Il valore si sceglie nelle proprietà; le bande "
                      "colorate seguono il codice dei colori.",
                      "Limits the current. Choose the value in the properties; the coloured "
                      "bands follow the colour code."),
    "tip_sym_m_lamp": ("Si accende con almeno metà della sua tensione nominale (proprietà).",
                       "Lights up with at least half of its rated voltage (properties)."),
    "tip_sym_m_motor": ("Gira quando è alimentato; invertendo + e − gira al contrario.",
                        "Turns when powered; swapping + and − makes it turn the other way."),
    "tip_sym_m_buzzer": ("Suona quando la corrente entra dal +.",
                         "Buzzes when current enters at +."),
    "tip_sym_m_chime": ("Campanello: fa \"din\" quando arriva la corrente e \"don\" quando "
                        "la corrente manca, come quello di casa con il pulsante.",
                        "Doorbell: goes \"ding\" when current arrives and \"dong\" when it "
                        "stops, like the one at home with a push button."),
    "tip_sym_m_fluo": ("Tubo fluorescente (neon): all'accensione sfarfalla per un attimo, poi "
                       "fa una luce bianca e fissa.",
                       "Fluorescent tube: flickers for a moment when switched on, then gives a "
                       "steady white light."),
    "tip_sym_m_ton": ("Temporizzatore TON: quando la bobina A1-A2 è alimentata la clessidra "
                      "scorre; finito il tempo il contatto passa da 15-16 a 15-18.",
                      "TON timer: when coil A1-A2 is powered the hourglass runs; when the time is "
                      "up the contact switches from 15-16 to 15-18."),
    "tip_sym_m_toff": ("Temporizzatore TOFF: il contatto 15-18 si chiude subito con la bobina "
                       "alimentata e si riapre solo quando, tolta la corrente, è passato il tempo.",
                       "TOFF timer: contact 15-18 closes as soon as the coil is powered and opens "
                       "again only when the time has passed after the power is removed."),
    "tip_sym_m_tpl": ("Temporizzatore pausa-lavoro: con la bobina alimentata alterna pausa "
                      "(15-16) e lavoro (15-18); la clessidra si capovolge a ogni cambio.",
                      "Pause-work timer: while the coil is powered it alternates pause (15-16) "
                      "and work (15-18); the hourglass flips at every change."),
    "tip_sym_m_beacon": ("Luce arancione rotante e lampeggiante.",
                         "Rotating, flashing orange light."),
}
