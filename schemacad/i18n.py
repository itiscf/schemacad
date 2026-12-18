"""Traduzioni italiano / inglese. Il cambio lingua è immediato."""
from PySide6.QtCore import QLocale

_LANG = "it"

S = {
    # generali
    "ok": ("OK", "OK"),
    "cancel": ("Annulla", "Cancel"),
    "close": ("Chiudi", "Close"),
    "clear": ("Cancella", "Clear"),
    "none": ("(nessuno)", "(none)"),
    "on": ("attivo", "on"),
    "off": ("disattivo", "off"),
    "untitled": ("Senza titolo", "Untitled"),
    "today": ("Oggi", "Today"),
    "bold": ("Grassetto", "Bold"),
    "file_filter": ("Progetti SchemaCAD (*.scs);;Tutti i file (*.*)",
                    "SchemaCAD projects (*.scs);;All files (*.*)"),
    # menu
    "menu_file": ("&File", "&File"),
    "menu_recent": ("File &recenti", "&Recent files"),
    "menu_edit": ("&Modifica", "&Edit"),
    "menu_view": ("&Visualizza", "&View"),
    "menu_grid_step": ("Passo della griglia", "Grid step"),
    "menu_draw": ("&Disegno", "&Draw"),
    "menu_symbols": ("Simboli", "Symbols"),
    "menu_sheet": ("F&oglio", "&Sheet"),
    "menu_lang": ("&Lingua", "&Language"),
    "menu_help": ("&Aiuto", "&Help"),
    "tb_main": ("Strumenti", "Tools"),
    "tb_categories": ("Simboli", "Symbols"),
    # azioni
    "act_new": ("Nuovo", "New"),
    "act_open": ("Apri…", "Open…"),
    "act_save": ("Salva", "Save"),
    "act_save_as": ("Salva con nome…", "Save as…"),
    "act_project": ("Dati del cartiglio…", "Title block data…"),
    "act_print": ("Stampa…", "Print…"),
    "act_pdf": ("Esporta PDF…", "Export PDF…"),
    "act_exit": ("Esci", "Exit"),
    "act_undo": ("Annulla", "Undo"),
    "act_redo": ("Ripeti", "Redo"),
    "act_cut": ("Taglia", "Cut"),
    "act_copy": ("Copia", "Copy"),
    "act_paste": ("Incolla", "Paste"),
    "act_delete": ("Elimina", "Delete"),
    "act_select_all": ("Seleziona tutto", "Select all"),
    "act_rotate": ("Ruota", "Rotate"),
    "act_mirror": ("Specchia", "Mirror"),
    "act_properties": ("Proprietà…", "Properties…"),
    "act_edit_text": ("Modifica testo…", "Edit text…"),
    "act_straighten": ("Raddrizza filo", "Straighten wire"),
    "act_zoom_in": ("Ingrandisci", "Zoom in"),
    "act_zoom_out": ("Riduci", "Zoom out"),
    "act_zoom_fit": ("Adatta alla finestra", "Fit to window"),
    "act_grid": ("Mostra griglia", "Show grid"),
    "act_snap": ("Aggancio alla griglia", "Snap to grid"),
    "act_sheet_add": ("Nuovo foglio", "New sheet"),
    "act_sheet_setup": ("Impostazioni foglio…", "Sheet settings…"),
    "act_sheet_delete": ("Elimina foglio", "Delete sheet"),
    "act_sheet_left": ("Sposta foglio a sinistra", "Move sheet left"),
    "act_sheet_right": ("Sposta foglio a destra", "Move sheet right"),
    "act_help_keys": ("Comandi e tasti rapidi", "Commands and shortcuts"),
    "act_about": ("Informazioni", "About"),
    "mode_select": ("Seleziona", "Select"),
    "mode_wire": ("Filo", "Wire"),
    "mode_junction": ("Nodo di giunzione", "Junction node"),
    "mode_text": ("Testo", "Text"),
    "mode_line": ("Linea", "Line"),
    "mode_rect": ("Rettangolo", "Rectangle"),
    "mode_ellipse": ("Cerchio / ellisse", "Circle / ellipse"),
    # suggerimenti nella barra di stato
    "hint_select": ("Clic per selezionare, trascina per spostare, doppio clic per le proprietà. "
                    "Rotella: zoom, tasto centrale: sposta la vista.",
                    "Click to select, drag to move, double-click for properties. "
                    "Wheel: zoom, middle button: pan."),
    "hint_wire": ("Filo: clic sul punto di partenza (morsetto, nodo o filo).",
                  "Wire: click the start point (terminal, node or wire)."),
    "hint_wire_drawing": ("Clic sull'arrivo per chiudere il filo, clic su un punto libero per un "
                          "angolo; doppio clic/tasto destro: termina; Esc: annulla.",
                          "Click the target to finish, click an empty point to add a corner; "
                          "double-click/right-click: end; Esc: cancel."),
    "hint_place": ("Clic per posizionare; R ruota, M specchia; Alt: posizione libera; "
                   "Esc o tasto destro: termina.",
                   "Click to place; R rotate, M mirror; Alt: free position; "
                   "Esc or right-click: done."),
    "hint_text": ("Clic nel punto in cui inserire il testo.", "Click where to insert the text."),
    "hint_line": ("Trascina per disegnare una linea (Maiusc: orizzontale/verticale).",
                  "Drag to draw a line (Shift: horizontal/vertical)."),
    "hint_rect": ("Trascina per disegnare un rettangolo.", "Drag to draw a rectangle."),
    "hint_ellipse": ("Trascina per disegnare un cerchio o un'ellisse.",
                     "Drag to draw a circle or an ellipse."),
    "st_grid": ("Griglia", "Grid"),
    "st_snap": ("Aggancio", "Snap"),
    # categorie
    "cat_supply": ("Alimentazioni", "Power supplies"),
    "cat_supply_short": ("Alimentaz.", "Supplies"),
    "cat_protect": ("Protezione e sezionamento", "Protection and isolation"),
    "cat_protect_short": ("Protezioni", "Protection"),
    "cat_command": ("Comando", "Control devices"),
    "cat_command_short": ("Comandi", "Controls"),
    "cat_relay": ("Contattori e relè", "Contactors and relays"),
    "cat_relay_short": ("Contattori", "Contactors"),
    "cat_timer": ("Temporizzatori", "Timers"),
    "cat_timer_short": ("Timer", "Timers"),
    "cat_loads": ("Utilizzatori e segnalazione", "Loads and signalling"),
    "cat_loads_short": ("Utilizzatori", "Loads"),
    "cat_sensors": ("Sensori", "Sensors"),
    "cat_sensors_short": ("Sensori", "Sensors"),
    "cat_plc": ("PLC e attuatori", "PLC and actuators"),
    "cat_plc_short": ("PLC", "PLC"),
    "cat_conn": ("Collegamenti", "Connections"),
    "cat_conn_short": ("Collegamenti", "Connections"),
    # proprietà
    "dlg_props_title": ("Proprietà - {name}", "Properties - {name}"),
    "p_name": ("Nome (sigla)", "Name (tag)"),
    "p_label": ("Etichetta", "Label"),
    "p_name_slave_hint": ("Stesso nome della bobina = stesso dispositivo.",
                          "Same name as the coil = same device."),
    "p_name_master_hint": ("I contatti con lo stesso nome appartengono a questo dispositivo.",
                           "Contacts with the same name belong to this device."),
    "p_desc": ("Descrizione", "Description"),
    "p_key": ("Tasto (simulazione)", "Key (simulation)"),
    "p_init": ("Stato iniziale", "Initial state"),
    "p_pot": ("Potenziale", "Potential"),
    "p_voltage": ("Tensione", "Voltage"),
    "p_coil_voltage": ("Tensione bobina", "Coil voltage"),
    "p_poles": ("Numero di poli", "Number of poles"),
    "p_time": ("Tempo", "Time"),
    "p_pause": ("Tempo di pausa (s)", "Pause time (s)"),
    "p_work": ("Tempo di lavoro (s)", "Work time (s)"),
    "cat_m_timers": ("Temporizzatori", "Timers"),
    "cat_m_timers_short": ("Temporizzatori", "Timers"),
    "p_color": ("Colore", "Colour"),
    "p_stype": ("Tipo di sensore", "Sensor type"),
    "p_out": ("Uscita", "Output"),
    "p_ct": ("Contatto", "Contact"),
    "p_io": ("Numero di canali", "Number of channels"),
    "p_num": ("Numero morsetto", "Terminal number"),
    "p_count": ("Numero di morsetti", "Number of terminals"),
    "p_dest": ("Destinazione (es. foglio 2, colonna 3)", "Destination (e.g. sheet 2, column 3)"),
    "p_terminals": ("Numerazione dei morsetti", "Terminal numbering"),
    "p_term_default": ("Predefinito", "Default"),
    "p_term_label": ("Numero mostrato", "Displayed number"),
    # testo
    "dlg_text_title": ("Testo", "Text"),
    "text_size": ("Altezza", "Height"),
    # foglio
    "dlg_sheet_title": ("Impostazioni foglio", "Sheet settings"),
    "sheet_name": ("Nome", "Name"),
    "sheet_format": ("Formato", "Format"),
    "sheet_orient": ("Orientamento", "Orientation"),
    "landscape": ("Orizzontale", "Landscape"),
    "portrait": ("Verticale", "Portrait"),
    "sheet_default": ("Foglio {n}", "Sheet {n}"),
    # cartiglio
    "dlg_project_title": ("Dati del cartiglio", "Title block data"),
    "tb_title": ("Titolo", "Title"),
    "tb_author": ("Autore", "Author"),
    "tb_school": ("Scuola", "School"),
    "tb_class": ("Classe", "Class"),
    "tb_date": ("Data", "Date"),
    "tb_sheet": ("Foglio", "Sheet"),
    "tb_drawing": ("Tavola n.", "Drawing no."),
    # messaggi
    "msg_save_changes": ("Il progetto è stato modificato. Salvare le modifiche?",
                         "The project has been modified. Save changes?"),
    "msg_open_error": ("Impossibile aprire il file:\n{path}\n\n{err}",
                       "Cannot open the file:\n{path}\n\n{err}"),
    "msg_save_error": ("Impossibile salvare il file:\n{path}\n\n{err}",
                       "Cannot save the file:\n{path}\n\n{err}"),
    "msg_saved": ("Salvato: {path}", "Saved: {path}"),
    "msg_pdf_ok": ("PDF esportato: {path}", "PDF exported: {path}"),
    "menu_export": ("Esporta in altri formati", "Export to other formats"),
    "act_export_dxf": ("DXF (AutoCAD)…", "DXF (AutoCAD)…"),
    "act_export_svg": ("SVG (disegno vettoriale)…", "SVG (vector drawing)…"),
    "act_export_kicad": ("Schema KiCad…", "KiCad schematic…"),
    "msg_export_ok": ("Esportati {n} file in {path}", "{n} file(s) exported to {path}"),
    "msg_export_error": ("Impossibile esportare:\n{path}\n\n{err}",
                         "Cannot export:\n{path}\n\n{err}"),
    "msg_pdf_error": ("Impossibile creare il PDF:\n{path}", "Cannot create the PDF:\n{path}"),
    "msg_print_error": ("Impossibile avviare la stampa.", "Cannot start printing."),
    "msg_last_sheet": ("Il progetto deve avere almeno un foglio.",
                       "The project must have at least one sheet."),
    "msg_delete_sheet": ("Eliminare il foglio \"{name}\" con tutto il suo contenuto?",
                         "Delete sheet \"{name}\" and all its content?"),
    # simulazione
    "menu_sim": ("&Simulazione", "&Simulation"),
    "sim_start": ("Simula", "Simulate"),
    "sim_pause": ("Pausa", "Pause"),
    "sim_stop": ("Stop", "Stop"),
    "sim_running": ("SIMULAZIONE", "SIMULATION"),
    "sim_paused": ("PAUSA", "PAUSED"),
    "sim_short": ("Cortocircuito!\n\nSono collegati direttamente {pots} senza un utilizzatore in "
                  "mezzo. Il percorso è evidenziato in viola.\n\nLa simulazione viene fermata.",
                  "Short circuit!\n\n{pots} are connected directly without a load in between. "
                  "The path is highlighted in purple.\n\nThe simulation is stopped."),
    "hint_sim": ("Simulazione: clic sui comandi per azionarli (i pulsanti restano premuti finché "
                 "si tiene premuto il mouse); si possono usare i tasti associati. F6: pausa, "
                 "Maiusc+F5: stop.",
                 "Simulation: click the controls to operate them (pushbuttons stay pressed while "
                 "the mouse button is held); assigned keys can be used. F6: pause, Shift+F5: stop."),
    "chk_title": ("Controllo dello schema", "Diagram check"),
    "chk_intro": ("Sono stati trovati {n} problemi. Clic su un problema per vederlo nello schema.",
                  "{n} problems were found. Click a problem to see it in the diagram."),
    "chk_run": ("Avvia comunque", "Start anyway"),
    "btn_connect": ("⚠  Fili scollegati: {n}  —  Collega", "⚠  Loose wires: {n}  —  Connect"),
    "btn_connect_title": ("Collega", "Connect"),
    "btn_connect_dlg": ("Collega i fili e avvia", "Connect wires and start"),
    "msg_connect_ok": ("Collegati {n} estremi di filo.", "{n} wire ends connected."),
    "msg_connect_left": ("Collegati {n} estremi di filo; {left} sono troppo lontani da tutto: "
                         "collegali a mano (marker rosso).",
                         "{n} wire ends connected; {left} are too far from everything: connect "
                         "them by hand (red marker)."),
    "chk_no_coil": ("Contatto {name} senza bobina {name} ({sheet})",
                    "Contact {name} without coil {name} ({sheet})"),
    "chk_duplicate": ("Due dispositivi con lo stesso nome {name} ({sheet})",
                      "Two devices with the same name {name} ({sheet})"),
    "chk_free_wire": ("Filo con un estremo non collegato ({sheet})",
                      "Wire with an unconnected end ({sheet})"),
    # guida
    "help_keys_title": ("Comandi e tasti rapidi", "Commands and shortcuts"),
    "help_keys_html": (
        "<table cellpadding=3>"
        "<tr><td><b>S</b></td><td>Seleziona</td></tr>"
        "<tr><td><b>W</b></td><td>Disegna filo (clic su morsetto di partenza e di arrivo; "
        "clic su punti liberi per gli angoli; doppio clic o tasto destro per terminare)</td></tr>"
        "<tr><td><b>J</b></td><td>Nodo di giunzione</td></tr>"
        "<tr><td><b>T / L</b></td><td>Testo / Linea</td></tr>"
        "<tr><td><b>R / M</b></td><td>Ruota / Specchia (anche durante il posizionamento)</td></tr>"
        "<tr><td><b>Canc</b></td><td>Elimina la selezione</td></tr>"
        "<tr><td><b>F2</b> o doppio clic</td><td>Proprietà del simbolo</td></tr>"
        "<tr><td><b>Frecce</b></td><td>Sposta la selezione di un passo di griglia</td></tr>"
        "<tr><td><b>Alt</b> (tenuto premuto)</td><td>Sospende l'aggancio alla griglia</td></tr>"
        "<tr><td><b>F7 / F9</b></td><td>Mostra griglia / Aggancio alla griglia</td></tr>"
        "<tr><td><b>Ctrl+Z / Ctrl+Y</b></td><td>Annulla / Ripeti</td></tr>"
        "<tr><td><b>Ctrl+C / X / V</b></td><td>Copia / Taglia / Incolla</td></tr>"
        "<tr><td><b>Rotella</b></td><td>Zoom; <b>tasto centrale</b>: sposta la vista</td></tr>"
        "<tr><td><b>Ctrl+0</b></td><td>Adatta il foglio alla finestra</td></tr>"
        "<tr><td><b>Esc</b></td><td>Annulla l'operazione / torna a Seleziona</td></tr>"
        "<tr><td><b>F5 / F6 / Maiusc+F5</b></td><td>Simula / Pausa / Stop</td></tr>"
        "</table><p>Trascinando un filo selezionato si sposta il suo tratto. "
        "Doppio clic su un filo: lo raddrizza. "
        "Contatti e bobine con lo stesso nome (es. KM1) sono lo stesso dispositivo.</p>",
        "<table cellpadding=3>"
        "<tr><td><b>S</b></td><td>Select</td></tr>"
        "<tr><td><b>W</b></td><td>Draw wire (click start and end terminal; click empty points "
        "for corners; double-click or right-click to finish)</td></tr>"
        "<tr><td><b>J</b></td><td>Junction node</td></tr>"
        "<tr><td><b>T / L</b></td><td>Text / Line</td></tr>"
        "<tr><td><b>R / M</b></td><td>Rotate / Mirror (also while placing)</td></tr>"
        "<tr><td><b>Del</b></td><td>Delete selection</td></tr>"
        "<tr><td><b>F2</b> or double-click</td><td>Symbol properties</td></tr>"
        "<tr><td><b>Arrows</b></td><td>Move selection by one grid step</td></tr>"
        "<tr><td><b>Alt</b> (hold)</td><td>Suspend grid snap</td></tr>"
        "<tr><td><b>F7 / F9</b></td><td>Show grid / Snap to grid</td></tr>"
        "<tr><td><b>Ctrl+Z / Ctrl+Y</b></td><td>Undo / Redo</td></tr>"
        "<tr><td><b>Ctrl+C / X / V</b></td><td>Copy / Cut / Paste</td></tr>"
        "<tr><td><b>Wheel</b></td><td>Zoom; <b>middle button</b>: pan</td></tr>"
        "<tr><td><b>Ctrl+0</b></td><td>Fit sheet to window</td></tr>"
        "<tr><td><b>Esc</b></td><td>Cancel operation / back to Select</td></tr>"
        "<tr><td><b>F5 / F6 / Shift+F5</b></td><td>Simulate / Pause / Stop</td></tr>"
        "</table><p>Dragging a selected wire moves its segment. "
        "Double-click a wire to straighten it. "
        "Contacts and coils with the same name (e.g. KM1) are the same device.</p>"),
    "about_html": (
        "<h3>{app}</h3><p>Versione {ver}</p>"
        "<p>Autore: <b>{author}</b></p>"
        "<p>Programma generato con Claude Opus (Anthropic).</p>"
        "<p>Disegno di schemi elettrici e simulazione del loro funzionamento, su tre livelli: "
        "Scuola elementare, Scuola media e Scuola superiore (simboli IEC 60617).</p>"
        "<p>Software libero con licenza <b>MIT</b> - Copyright © 2026 {author}.<br>"
        "Usa Qt e PySide6 (licenza LGPL v3), FFmpeg (LGPL) e Python (licenza PSF): "
        "vedi il file THIRD_PARTY_NOTICES.txt.<br>"
        "Codice sorgente: https://github.com/itiscf/schemacad</p>",
        "<h3>{app}</h3><p>Version {ver}</p>"
        "<p>Author: <b>{author}</b></p>"
        "<p>Program generated with Claude Opus (Anthropic).</p>"
        "<p>Drawing of electrical circuit diagrams and simulation of their operation, on "
        "three levels: primary, middle and high school (IEC 60617 symbols).</p>"
        "<p>Free software under the <b>MIT</b> license - Copyright © 2026 {author}.<br>"
        "Uses Qt and PySide6 (LGPL v3 license), FFmpeg (LGPL) and Python (PSF license): "
        "see the THIRD_PARTY_NOTICES.txt file.<br>"
        "Source code: https://github.com/itiscf/schemacad</p>"),
    # livelli di utilizzo
    "menu_level": ("Li&vello", "Le&vel"),
    "level_elementare": ("Scuola elementare", "Primary school"),
    "level_media": ("Scuola media", "Middle school"),
    "level_superiore": ("Scuola superiore", "High school"),
    "level_elementare_desc": ("Batteria, pulsanti, interruttori,\nlampadine, ventilatori e cicalini.",
                              "Battery, buttons, switches,\nbulbs, fans and buzzers."),
    "level_superiore_desc": ("Schemi di comando, potenza e\nautomazione (simboli IEC 60617).",
                             "Control, power and automation\ndiagrams (IEC 60617 symbols)."),
    "st_level": ("Livello", "Level"),
    "splash_version": ("Versione {version}", "Version {version}"),
    "splash_subtitle": ("Schemi elettrici e simulazione", "Circuit diagrams and simulation"),
    "splash_author": ("Autore:  {author}", "Author:  {author}"),
    "splash_generated": ("Programma generato con Claude Opus (Anthropic)",
                         "Program generated with Claude Opus (Anthropic)"),
    "splash_click": ("Clic per continuare", "Click to continue"),
    "goodbye_title": ("Grazie per aver usato SchemaCAD e Simulazione!",
                      "Thank you for using SchemaCAD e Simulazione!"),
    "goodbye_text": ("Arrivederci e buon lavoro con i tuoi circuiti.",
                     "Goodbye, and have fun with your circuits."),
    "goodbye_click": ("Clic per chiudere", "Click to close"),
    "dlg_level_language": ("Lingua:", "Language:"),
    "dlg_level_title": ("Scegli il livello", "Choose the level"),
    "dlg_level_text": ("Per quale scuola vuoi usare il programma?",
                       "Which school do you want to use the program for?"),
    "msg_level_file": ("Questo progetto è stato fatto per il livello «{lvl}».\n\n"
                       "Passare al livello «{lvl}» per aprirlo?",
                       "This project was made for the \"{lvl}\" level.\n\n"
                       "Switch to the \"{lvl}\" level to open it?"),
    # categorie del livello elementare
    "cat_k_battery": ("Batteria", "Battery"),
    "cat_k_battery_short": ("Batteria", "Battery"),
    "cat_k_commands": ("Pulsanti e interruttori", "Buttons and switches"),
    "cat_k_commands_short": ("Comandi", "Controls"),
    "cat_k_loads": ("Lampadine e altri carichi", "Bulbs and other loads"),
    "cat_k_loads_short": ("Carichi", "Loads"),
    "short_cloud": ("Cortocircuito!", "Short circuit!"),
    "sim_short_label": ("CORTOCIRCUITO!", "SHORT CIRCUIT!"),
    "hint_short": ("Cortocircuito! Premi Stop per tornare al disegno.",
                   "Short circuit! Press Stop to go back to drawing."),
    # livello Scuola media
    "level_media_desc": ("Alimentatori e batterie, interruttori,\nLED e resistenze (volt e ohm).",
                         "Power supplies and batteries, switches,\nLEDs and resistors (volts and ohms)."),
    "cat_m_supply": ("Alimentazione", "Power supply"),
    "cat_m_supply_short": ("Alimentazione", "Supply"),
    "cat_m_switches": ("Interruttori", "Switches"),
    "cat_m_switches_short": ("Interruttori", "Switches"),
    "cat_m_loads": ("Carichi", "Loads"),
    "cat_m_loads_short": ("Carichi", "Loads"),
    "p_vout": ("Tensione di uscita", "Output voltage"),
    "p_cells": ("Numero di pile (in serie)", "Number of cells (in series)"),
    "p_cells_li": ("Numero di elementi (in serie)", "Number of cells (in series)"),
    "p_res": ("Valore", "Value"),
    "p_led_color": ("Colore", "Colour"),
    "p_vn": ("Tensione nominale", "Rated voltage"),
    "cloud_led": ("LED bruciato!", "LED burnt out!"),
    "sim_led_label": ("LED BRUCIATO!", "LED BURNT OUT!"),
    "sim_short_label_m": ("CORTOCIRCUITO!", "SHORT CIRCUIT!"),
    "hint_led_burnt": ("Il LED {name} si è bruciato: {ma} mA, massimo {max} mA. Metti una "
                       "resistenza in serie (o una più grande). Premi Stop per tornare al disegno.",
                       "LED {name} burnt out: {ma} mA, maximum {max} mA. Put a resistor in series "
                       "(or a bigger one). Press Stop to go back to drawing."),
    "hint_short_m": ("Cortocircuito su {name}: il + e il − sono collegati senza niente in mezzo. "
                     "Premi Stop per tornare al disegno.",
                     "Short circuit on {name}: + and − are connected with nothing in between. "
                     "Press Stop to go back to drawing."),
    "hint_overcurrent_m": ("Cortocircuito su {name}: corrente di {a} A, troppo alta. "
                           "Premi Stop per tornare al disegno.",
                           "Short circuit on {name}: {a} A, current too high. "
                           "Press Stop to go back to drawing."),
    "act_sound": ("Suoni", "Sounds"),
    "dlg_label_title": ("Etichetta", "Label"),
    "dlg_label_prompt": ("Scrivi il nome da mostrare vicino al disegno\n"
                         "(lascia vuoto per usare {name}):",
                         "Type the name to show next to the drawing\n"
                         "(leave empty to use {name}):"),
    # testi del livello elementare (variante @k)
    "sim_start@k": ("Prova", "Try it"),
    "act_properties@k": ("Cambia etichetta…", "Change label…"),
    "sim_running@k": ("PROVA", "TRYING"),
    "sim_short_label@k": ("CORTOCIRCUITO!", "SHORT CIRCUIT!"),
    "hint_select@k": ("Clic per selezionare, trascina per spostare. Rotella: zoom.",
                      "Click to select, drag to move. Wheel: zoom."),
    "hint_wire@k": ("Filo: clic su un morsetto (pallino) e poi su un altro.",
                    "Wire: click a terminal (dot) and then another one."),
    "hint_place@k": ("Clic per mettere il componente sul foglio; R lo ruota. "
                     "Esc o tasto destro: basta così.",
                     "Click to put the component on the sheet; R rotates it. "
                     "Esc or right-click: done."),
    "hint_sim@k": ("Prova: clic su pulsanti e interruttori per usarli (il pulsante resta premuto "
                   "finché tieni premuto il mouse). Puoi usare anche i tasti 1, 2, 3… "
                   "Stop: torna al disegno.",
                   "Try it: click buttons and switches to use them (a button stays pressed while "
                   "you hold the mouse button). You can also use keys 1, 2, 3… "
                   "Stop: back to drawing."),
    "hint_short@k": ("Cortocircuito! Il + e il − della batteria sono collegati senza niente in "
                     "mezzo. Premi Stop per tornare al disegno.",
                     "Short circuit! The + and − of the battery are connected with nothing in "
                     "between. Press Stop to go back to drawing."),
    "chk_intro@k": ("Attenzione: ci sono {n} fili con un estremo non collegato. "
                    "Clic su una riga per vedere il filo.",
                    "Watch out: {n} wires have an unconnected end. Click a line to see the wire."),
    "chk_run@k": ("Prova comunque", "Try anyway"),
    "chk_free_wire@k": ("Filo con un estremo non collegato", "Wire with an unconnected end"),
    "help_keys_html@k": (
        "<table cellpadding=3>"
        "<tr><td><b>S</b></td><td>Seleziona</td></tr>"
        "<tr><td><b>W</b></td><td>Filo: clic su un morsetto e poi su un altro</td></tr>"
        "<tr><td><b>R / M</b></td><td>Ruota / Specchia</td></tr>"
        "<tr><td><b>Canc</b></td><td>Elimina</td></tr>"
        "<tr><td><b>F2 / doppio clic</b></td><td>Cambia etichetta</td></tr>"
        "<tr><td><b>Ctrl+Z / Ctrl+Y</b></td><td>Annulla / Ripeti</td></tr>"
        "<tr><td><b>Rotella</b></td><td>Zoom</td></tr>"
        "<tr><td><b>F5 / Maiusc+F5</b></td><td>Prova / Stop</td></tr>"
        "<tr><td><b>1, 2, 3…</b></td><td>Durante la prova: pulsante o interruttore S1, S2, S3…</td></tr>"
        "</table><p>Una lampadina si accende quando è collegata al <b>+</b> e al <b>−</b> della "
        "batteria e il circuito è chiuso.</p>",
        "<table cellpadding=3>"
        "<tr><td><b>S</b></td><td>Select</td></tr>"
        "<tr><td><b>W</b></td><td>Wire: click a terminal and then another one</td></tr>"
        "<tr><td><b>R / M</b></td><td>Rotate / Mirror</td></tr>"
        "<tr><td><b>Del</b></td><td>Delete</td></tr>"
        "<tr><td><b>F2 / double-click</b></td><td>Change label</td></tr>"
        "<tr><td><b>Ctrl+Z / Ctrl+Y</b></td><td>Undo / Redo</td></tr>"
        "<tr><td><b>Wheel</b></td><td>Zoom</td></tr>"
        "<tr><td><b>F5 / Shift+F5</b></td><td>Try it / Stop</td></tr>"
        "<tr><td><b>1, 2, 3…</b></td><td>While trying: button or switch S1, S2, S3…</td></tr>"
        "</table><p>A bulb lights up when it is connected to the <b>+</b> and <b>−</b> of the "
        "battery and the circuit is closed.</p>"),
}

# suggerimenti (tooltip) di pulsanti, categorie e simboli
from .tips import TIPS  # noqa: E402

S.update(TIPS)

_VARIANT = ""


def set_variant(v):
    """Variante dei testi (es. "k" = livello Scuola elementare): chiave@variante ha la precedenza."""
    global _VARIANT
    _VARIANT = v or ""


def tr(key, **kw):
    v = S.get(key + "@" + _VARIANT) if _VARIANT else None
    if v is None:
        v = S.get(key)
    if v is None:
        return key
    s = v[0] if _LANG == "it" else v[1]
    return s.format(**kw) if kw else s


def both(key):
    """Lo stesso testo in italiano e in inglese: (it, en)."""
    v = S.get(key)
    return (v[0], v[1]) if v else (key, key)


def language():
    return _LANG


def set_language(lang):
    global _LANG
    _LANG = "en" if lang == "en" else "it"


def system_language():
    return "it" if QLocale.system().language() == QLocale.Italian else "en"
