# Smart Inspector

Smart Inspector prüft eine Home-Assistant-Anlage auf typische Sicherheitslücken. Das Ergebnis ist ein Bericht mit Punktzahl, Ampel, Befunden und Maßnahmen.

- Die Prüfung liest nur.
- Geändert wird erst, wenn ein Befund über **Beheben** einzeln bestätigt wurde.
- Am Router und an Geräten ändert die App nichts.
- In der Werkseinstellung verlässt nichts das Gerät.

### Erste Schritte

1. In der Seitenleiste von Home Assistant **Smart Inspector** öffnen. → Die Übersicht erscheint.
2. Unter [Einstellungen](#einstellungen) die Fragen zur Anlage beantworten und den Umfang wählen, dann **Speichern**. → Die Angaben gelten für jede weitere Prüfung.
3. In der [Übersicht](#uebersicht) **Prüfung starten** drücken. → Nach einigen Minuten ist die Prüfung abgeschlossen; **Bericht öffnen** zeigt den Bericht. Danach prüft die App jeden Tag von selbst, siehe [Automatische Prüfung](#automatische-pruefung).
4. Befunde im [Bericht](#bericht) ansehen und, wo angeboten, **Beheben** oder **Anleitung** drücken.

### Umstieg von Security Check

Bis Version 0.8.12 hieß die App „Security Check“. Smart Inspector ist eine eigene App und wird neu installiert.

1. Smart Inspector installieren und starten. → Er beginnt neu: Berichte, Einstellungen, der Stand des Wächters und Markierungen der alten App werden nicht übernommen. Nur die Versionen 0.9.0 und 0.9.1 haben sie beim ersten Start übernommen.
2. Unter [Einstellungen](#einstellungen) die Angaben, den Umfang und den [Router-Zugang](#router-zugang) neu eingeben.
3. Eigene Automationen auf das Ereignis `habitron_security_check_alert` auf `smart_inspector_alert` umstellen. Das alte Ereignis gibt es nicht mehr.
4. Die alte App Security Check entfernen.

## Bedienung

Links steht das Menü. Am Telefon klappt es über ☰ in der Kopfleiste auf.

| Eintrag | Inhalt |
|---|---|
| Übersicht | Security Score der letzten Prüfung, Live Score des Wächters, neue Prüfung starten |
| Bericht | der neueste Bericht |
| Archiv | die letzten 30 Berichte |
| Wächter | Meldungen, wenn an der Anlage etwas neu ist |
| Einstellungen | Angaben zur Anlage, Umfang, automatische Prüfung, Wächter, Router-Zugang |
| Dokumentation | dieses Handbuch und die [Lizenzinformation](#lizenzinformation) |

### Dokumentation

**Dokumentation** im Menü öffnet eine kurze Seite mit der Karte „Handbücher“. **Smart Inspector** öffnet dieses Handbuch, **Lizenzinformation** die Lizenzen der Open-Source-Pakete in der App.

### Lizenzinformation

Eine Tabelle nennt die Python-Pakete der App mit Name, Version, Lizenz, Autor und URL. Ein Klick auf **Name** oder **Lizenz** im Kopf der Tabelle sortiert danach. Ein Klick auf die Lizenz eines Pakets zeigt den Lizenztext. Diese Seiten haben kein Menü: **Schließen** führt vom Text zur Tabelle und von der Tabelle zurück zur Dokumentation. Die Tabelle entsteht beim Bau der App; die App fragt dafür nichts im Internet ab.

### Hilfe

**?** oben rechts (am PC auch <kbd>F1</kbd>) öffnet dieses Handbuch neben der Seite, an der Stelle, die zur Seite oder Karte passt. Noch einmal **?**, <kbd>Esc</kbd> oder ein Klick neben die Hilfe schließt sie. Oben in der Hilfe stehen Pfad, Suche und Inhalt; ein Knopf druckt das Handbuch, ein anderer öffnet es in einem eigenen Tab.

### Blättern ohne Menü

Wer am Ende einer Seite weiterscrollt, kommt zur nächsten Seite des Menüs, am Anfang zur vorigen. Die Seite gibt erst etwas nach, ein kurzer Zug federt zurück.

### Nicht gespeichert

Wer Einstellungen ändert und die Seite verlässt, ohne zu speichern, wird gefragt, ob die Änderungen verworfen werden sollen. **Zurück** bleibt auf der Seite. Ohne Änderung fragt die App nicht.

### Warten auf ein Ergebnis

Dauert ein Vorgang länger, etwa der Test des Router-Zugangs, zeigt ein Dialog, dass er läuft. **Schließen** ist grau, bis das Ergebnis da ist. Dann steht es im Dialog, und **Schließen** führt zurück zur Seite. Kommt keine Antwort, steht dort „Fehlgeschlagen. Bitte erneut versuchen.“

### Tastatur

Am PC:

- <kbd>Tab</kbd>: zum nächsten Feld, Knopf oder in eine Liste
- <kbd>↑</kbd> <kbd>↓</kbd> <kbd>Pos1</kbd> <kbd>Ende</kbd>: in einer Liste die Zeile wählen
- <kbd>Enter</kbd>: Zeile öffnen, Abschnitt auf- oder zuklappen, Knopf drücken
- <kbd>↑</kbd> <kbd>↓</kbd> am Anfang oder Ende einer Seite: zur vorigen oder nächsten Seite
- <kbd>Esc</kbd>: Dialog oder Hilfe schließen
- <kbd>F1</kbd>: Hilfe zur Seite oder Karte

### Am Telefon

Die App läuft auch am Telefon und in der Home-Assistant-App. Karten stehen untereinander, die Hilfe deckt die Seite ganz ab. Zum Herunterladen von Berichten besser den Browser nehmen.

<!-- bild-telefon: uebersicht-telefon | Übersicht am Telefon -->
<!-- bild-telefon: bericht-telefon | Bericht am Telefon -->

## Übersicht

In der App: Menü › Übersicht

Zwei Kacheln nebeneinander, in schmalen Fenstern untereinander:

- **Security Score**: das Ergebnis der letzten Prüfung. Punktzahl im Schild, daneben ein kurzer Text und darunter die Teilwerte Extern und Intern. Unten die Zahl der Befunde je Schweregrad.
- **Live Score**: wie es seit der letzten Prüfung aussieht, aus den Meldungen des Wächters, siehe [Live Score](#live-score).

<!-- bild: uebersicht | Übersicht mit Security Score und Live Score -->

- Ein farbiges Feld mit Zahl im Security Score öffnet im Bericht den ersten Befund dieser Stufe.
- **Bericht öffnen** rechts unten in der Karte Security Score zeigt den ganzen Bericht.
- **Anmerkungen** klappt auf und zeigt, was geprüft wurde, ob die automatische Prüfung an ist, etwa „Automatische Prüfung: täglich 03:00“, und welcher Stand des [Regelwerks](#regelwerk) gilt.

### Prüfung starten

1. **Prüfung starten** drücken. → Der Dialog „Prüfung läuft“ zeigt mit einem Balken, wie weit die Prüfung ist, und den aktuellen Schritt. Bis zum Ende ist die Seite gesperrt.
2. Warten, bis die Prüfung fertig ist. → Der Dialog heißt jetzt „Prüfung abgeschlossen“.
3. **Bericht öffnen** zeigt den neuen Bericht, **Schließen** die Übersicht mit dem neuen Ergebnis.

<!-- bild: pruefung | Dialog Prüfung läuft -->

Geht etwas schief, heißt der Dialog „Prüfung fehlgeschlagen“ und nennt den Grund.

Was geprüft wird, steht unter [Umfang](#umfang). Ohne Knopfdruck prüft die App einmal am Tag zur eingestellten Uhrzeit, siehe [Automatische Prüfung](#automatische-pruefung).

Ist der [Wächter](#waechter) eingeschaltet, läuft er bei der Prüfung mit. Er nimmt, was die Prüfung gelesen hat, aber nur so weit, wie [seine Einstellungen](#waechter-einschalten) es erlauben. Neue Meldungen erscheinen dann sofort im Wächter und im Live Score.

## Punktzahl

Die Punktzahl reicht von 0 bis 100. Je mehr und je schwerere Befunde, desto weniger Punkte. Hinweise kosten nichts. Bei gleichem Umfang lassen sich Anlagen damit vergleichen.

Die Ampel färbt das Schild:

- **Grün**: 90 Punkte und mehr.
- **Gelb**: 75 bis 89 Punkte oder ein Befund „hoch“.
- **Rot**: unter 75 Punkte oder ein Befund „kritisch“.
- **Grau**: nicht alles geprüft, etwa ohne Router-Abfrage. Die Kachel nennt, wie viele Punkte fehlen. Gelb und Rot gelten trotzdem.

### Extern und Intern

Der Bericht zeigt zwei Teilwerte mit eigener Ampel. Jeder Befund trägt das Etikett „extern“ oder „intern“.

- **Extern**: was durch den Router oder über das Internet erreichbar ist, etwa Fernzugriff, Portfreigaben, Router-Firmware, Sprachassistenten, KI-Dienste und Hersteller-Clouds.
- **Intern**: was ein Gerät oder eine App im Heimnetz ausnutzen kann, etwa Konten und Anmeldung, Apps, Integrationen, Zugangsdaten in Dateien, offene Ports und Geräte im Heimnetz.

### Gesamtwert

Der Gesamtwert fasst beide Teilwerte zusammen. Extern wiegt schwerer, denn was aus dem Internet erreichbar ist, kann jeder angreifen. Backups, Diagnosedaten und die Größe der Anlage zählen nur im Gesamtwert. Ist Extern grün und vollständig geprüft, wirkt ein interner Befund auf die Ampel des Gesamtwerts eine Stufe milder.

### Schweregrade

Jeder Befund trägt eine von fünf Stufen, überall in derselben Farbe.

| Stufe | Farbe | Bedeutung |
|---|---|---|
| Kritisch | Dunkelrot | sofort handeln; die Ampel ist rot |
| Hoch | Orange | bald beheben; die Ampel ist höchstens gelb |
| Mittel | Gelb | beheben, wenn Zeit ist |
| Niedrig | Blau | kleines Risiko |
| Hinweis | Grau | Auffälligkeit ohne Abzug |

## Live Score

In der App: Menü › Übersicht, Kachel rechts

Der Live Score zeigt, wie es zwischen zwei Prüfungen steht. Er zählt die offenen Meldungen des [Wächters](#waechter) aus den letzten 7 Tagen.

- Er beginnt bei 100 Punkten. Jede offene Meldung zieht ab wie ein Befund: kritisch 10, hoch 6, mittel 3, Hinweise nichts. Je Stufe zieht er höchstens so viel ab, wie das [Regelwerk](#regelwerk) erlaubt.
- Als bekannt markierte Meldungen zählen sofort nicht mehr, Meldungen älter als 7 Tage auch nicht.

Die Ampel färbt das Schild:

- **Grün**: 90 Punkte und mehr, keine kritische und keine hohe Meldung.
- **Gelb**: eine hohe Meldung offen oder 75 bis 89 Punkte.
- **Rot**: eine kritische Meldung offen oder unter 75 Punkte.
- **Grau** mit Strich: Der Wächter ist aus, oder er war noch nicht im Einsatz. Der erste Lauf lernt nur den Stand.

Der Text neben dem Schild nennt den Grund, etwa „Kritische Meldungen offen“ oder „Keine neuen Meldungen“. Darunter steht, wann der Wächter zuletzt gelaufen ist. Die farbigen Felder und **Wächter öffnen** führen zum Wächter.

## Bericht

In der App: Menü › Bericht

<!-- bild: bericht | Bericht mit der Karte Änderungen der App und aufgeklappter Zusammenfassung -->

Hat die App aus diesem Bericht heraus etwas geändert, steht darüber die Karte „Änderungen der App“, siehe [Änderungen](#aenderungen).

Der Bericht besteht aus Abschnitten. Ein Klick auf die Überschrift klappt einen Abschnitt auf oder zu; zuerst ist die Zusammenfassung offen.

| Abschnitt | Inhalt |
|---|---|
| Zusammenfassung | Gesamtwert, Zahl der Befunde, je Seite Teilwert und die wichtigsten Befunde |
| Befunde | je Befund eine Karte mit Beleg, Risiko und Maßnahme |
| Hinweise | Auffälligkeiten ohne Abzug |
| Maßnahmen | alles zum Abhaken: sofort, diese Woche, dieses Quartal |
| Ohne Befund | geprüfte Punkte, die in Ordnung sind |
| Vom Betreiber bestätigt | Punkte, die nach einer Angabe in den Einstellungen als bestanden gelten, siehe [Firewall wird extern verwaltet](#router-zugang) |
| Nicht geprüft | Punkte, die nicht bewertet wurden, mit Grund |
| Inventar | Konten, Integrationen, Geräte, Apps, Ports, Heimnetz, Portfreigaben |
| Methodik und Grenzen | Stand von Programm und Regelwerk, Umfang, was die Prüfungen nicht erkennen |

Im Inventar lassen sich die Tabellen Konten, Geräte, Apps und Geräte im Heimnetz sortieren: Ein Klick auf eine Spaltenüberschrift (oder Enter) sortiert, ein zweiter dreht die Reihenfolge um. Das geht nur in der App, nicht in der heruntergeladenen HTML-Datei.

In der Tabelle Geräte im Heimnetz steht der Hersteller. Die App nimmt ihn aus einer Liste, die sie mitbringt (das öffentliche Verzeichnis der IEEE), ohne Abruf im Internet. Fehlt er dort, steht die Hersteller-Kennung.

### Ein Befund

<!-- bild: befund | Karte eines Befunds -->

- **Beleg**: was die App gefunden hat.
- **Betrifft**: welche Konten, Geräte oder Apps.
- **Risiko**: was passieren kann.
- **Maßnahme**: was zu tun ist.
- **Beheben** oder **Anleitung** führt zur Seite des Befunds, siehe [Beheben](#beheben). Hat die App den Befund geändert, heißt der Knopf **Änderung**.

Die Haken bei den Maßnahmen merkt sich der Browser. An der Anlage ändern sie nichts.

### Drucken und Herunterladen

Unten stehen **Drucken**, **HTML** und **JSON**. Beim Drucken sind alle Abschnitte aufgeklappt. Die HTML-Datei ist derselbe Bericht als eine Datei, ohne die Knöpfe zum Beheben.

Ein Bericht beschreibt den Aufbau der Anlage. Er gehört nicht in öffentliche Foren.

## Archiv

In der App: Menü › Archiv

Die letzten 30 Berichte, der neueste oben. Der Punkt vor dem Datum zeigt die Ampel. Die Spalte „Änderungen der App“ zählt, was die App aus diesem Bericht heraus geändert hat, sonst steht dort „keine“.

<!-- bild: archiv | Archiv mit einem Bericht -->

- Doppelklick auf eine Zeile oder **Öffnen** zeigt den Bericht.
- Am PC: mit <kbd>Tab</kbd> in die Liste, mit <kbd>↑</kbd> <kbd>↓</kbd> die Zeile wählen, <kbd>Enter</kbd> öffnet.
- **Löschen** entfernt einen Bericht nach einer Rückfrage, mit seinen [Änderungen](#aenderungen).

## Beheben

Befunde, die sich in der App ändern oder mit einer Anleitung abarbeiten lassen, haben in ihrer Karte **Beheben** oder **Anleitung**. Einen Knopf für alles gibt es nicht.

### Selbst ändern

<!-- bild: beheben | Seite eines Befunds mit Vorher, Nachher und Folgen -->

1. Im Bericht beim Befund **Beheben** drücken. → Die Seite zeigt, was vorher und nachher eingestellt ist, und die Folgen.
2. Auswählen, was geändert werden soll, und den Haken bei „Ich habe die Änderung und ihre Folgen gelesen“ setzen.
3. **Jetzt ändern** drücken. → Ein Dialog zeigt, dass die Änderung läuft, dann ihr Ergebnis. Die App prüft gleich nach.
4. **Schließen** drücken. → Die Seite des Befunds bleibt offen. Unter dem Befund steht jetzt die Karte „Änderung der App“, siehe [Änderungen](#aenderungen).

Die App ändert selbst:

| Befund | Änderung | Rücknahme |
|---|---|---|
| Keine Anmeldesperre | Sperre nach einigen Fehlversuchen | Home Assistant nimmt sie zurück, wenn sie nicht bestätigt wird |
| Backup-Ziel unverschlüsselt | Verschlüsselung für alle Ziele | ja |
| Zu viele Administratoren | ausgewählte Konten werden Benutzer | ja |
| Installateur-Konto noch aktiv | Konto nur im Heimnetz oder abgeschaltet | ja |
| SSH mit Passwort | Zugang nur mit Schlüssel | nein |
| Samba ohne Passwort oder für ganze Netze offen | Passwort und erlaubte Adressen | Adressen ja, Passwort nein |

Gut zu wissen:

- **Anmeldesperre**: Home Assistant startet neu. Danach die App öffnen und auf der Seite des Befunds innerhalb von fünf Minuten **Bestätigen** drücken.
- **Backups**: geht nur, wenn in Home Assistant ein Schlüssel für Backups festgelegt ist. Gilt für neue Backups.
- **Administratoren**: Der Besitzer und das eigene Konto stehen nicht zur Auswahl.
- **SSH**: geht nur, wenn in der SSH-App ein Schlüssel hinterlegt ist. Die SSH-App startet neu.
- **Samba**: Das Passwort wird eingegeben und nicht gespeichert. Die Samba-App startet neu.

### Anleitung

<!-- bild: anleitung | Anleitung zu einem Befund -->

Für die meisten übrigen Befunde gibt es eine Anleitung mit Schritten und Knöpfen zur passenden Stelle: zur Seite in Home Assistant, zur Oberfläche des Routers oder zum betroffenen Gerät. Die Menüs des Routers sind für die Fritz!Box beschrieben.

**Erneut prüfen** sieht sofort nach, ob der Befund weg ist, wenn er nur Home Assistant betrifft. Sonst zeigt es die nächste Prüfung.

### Geräte als unproblematisch markieren

Manche Befunde listen einzelne Einträge auf:

- im Heimnetz die Geräte, etwa mit Weboberfläche ohne Anmeldung,
- am Home-Assistant-Gerät die Ports: „Steuer-Port am Host offen“, „Steuer-Port am Host offen, App veraltet“, „Offene Ports am Host ohne Zuordnung“, „Weboberfläche am Host ohne Anmeldung“ und „Weboberfläche am Host, Anmeldung nicht erkennbar“.

In der Anleitung steht dafür die Karte „Als unproblematisch markieren“, mit einem Haken je Eintrag.

1. Den Haken bei einem Eintrag setzen, der so offen sein darf, zum Beispiel eine Website für alle, und **Speichern** drücken. → Der Bericht wird neu bewertet. Der Eintrag zählt nicht mehr für Punktzahl und Ampel und steht im Bericht unter „Zählt nicht“.
2. Den Haken wieder entfernen und speichern. → Der Eintrag zählt wieder.

Ein Haken gilt für Adresse und Ports, an denen er gesetzt wurde. Antwortet das Gerät woanders, zählt es wieder. „Wechselnde Ports am Host offen“ lässt sich nicht markieren. Bei älteren Berichten geht das Markieren erst nach einer neuen Prüfung.

Alle Markierungen stehen unter Einstellungen in der Karte [Als unproblematisch markiert](#als-unproblematisch-markiert), auch solche, die die Prüfung gerade nicht findet.

### Änderungen

In der App: im Bericht beim Befund **Änderung**

<!-- bild: aenderungen | Seite eines Befunds mit der Änderung der App -->

Unter dem Befund steht die Karte „Änderung der App“: wann geändert wurde, der Stand und je Einstellung Vorher und Nachher. Passwörter und Schlüssel stehen dort nie.

| Stand | Bedeutung |
|---|---|
| geändert | die Änderung gilt |
| wartet auf Bestätigung | **Bestätigen** drücken, sonst nimmt Home Assistant sie zurück |
| zurückgenommen | mit **Rückgängig** zurückgenommen |
| von Home Assistant zurückgenommen | nicht rechtzeitig bestätigt |

- **Rückgängig** nimmt die Änderung nach einer Rückfrage zurück. Danach steht dort wieder das Formular zum Ändern. Geht das nicht, steht in der Karte „Lässt sich hier nicht zurücknehmen.“
- Wartet eine Änderung auf Bestätigung, steht oben auf jeder Seite „Eine Änderung wartet auf Bestätigung.“ **Zum Befund** führt hin.
- Im Bericht steht über dem Bericht die Karte „Änderungen der App“ mit ihrer Zahl. Je Änderung zeigt sie Befund, Zeit und Stand; **Öffnen** führt zur Seite des Befunds. Die Karte ist zu, außer eine Änderung wartet auf Bestätigung.
- Der behobene Befund trägt im Bericht den Vermerk „behoben am“. Die Punktzahl ändert sich erst mit einer neuen Prüfung.
- Eine Änderung wird mit ihrem Bericht gelöscht, von Hand im [Archiv](#archiv) oder wenn er aus den letzten 30 Berichten fällt. Zurücknehmen geht danach nur noch von Hand in Home Assistant.

## Wächter

In der App: Menü › Wächter

<!-- bild: waechter | Wächter mit offenen Meldungen -->

Der Wächter meldet, was an der Anlage neu ist, auch zwischen zwei Prüfungen. Er ist zuerst aus; eingeschaltet wird er unter [Wächter einschalten](#waechter-einschalten). Der erste Lauf lernt nur den Stand und meldet nichts.

| Wann | Was der Wächter vergleicht |
|---|---|
| alle 15 Minuten | Konten, langlebige Token, Apps, Geräteliste |
| einmal je Nacht, zwischen 2 und 5 Uhr | offene Ports am Home-Assistant-Gerät; fällt die [automatische Prüfung](#automatische-pruefung) in diese Zeit, wartet der Wächter auf sie |
| nachts, mit Zustimmung | Geräte im Heimnetz und ihre Dienste; Portfreigaben am Router, mit Router-Zugang auch dessen Geräteliste |

Gemeldet wird zum Beispiel ein neues Konto, ein neuer Administrator, ein entfernter zweiter Faktor, ein neues Token, eine neue App oder eine App mit mehr Rechten, ein abgeschalteter Schutzmodus, ein neues Gerät, ein neuer offener Port oder eine neue Portfreigabe. Ein neues Gerät meldet er erst, wenn es beim nächsten Lauf noch da ist. Fehlt der Name eines neuen Geräts, fragt er auch tagsüber den Router danach, höchstens einmal je Stunde; das geht nur mit **Router einbeziehen** und [Router-Zugang](#router-zugang). Die Ports eines neuen Geräts merkt er sich ohne eigene Meldung; erst ein Port, der später dazukommt, wird gemeldet. Wechselnde Ports ab 32768 am Home-Assistant-Gerät, die zu keinem bekannten Dienst und keiner App gehören, meldet er nicht; der Bericht führt sie als Hinweis „Wechselnde Ports am Host offen“.

### Meldungen

Die Tabelle zeigt je Meldung einen Farbpunkt für die [Stufe](#schweregrade), die Zeit und den Text. Ein Klick auf eine Meldung öffnet ihre Karte unter **Details**. Kennen Router oder Heimnetz den Namen eines Geräts, nennt die Meldung ihn, etwa „Neues Gerät im Heimnetz: tv-wohnzimmer“. Sonst stehen dort Adresse und Hersteller, etwa „Neues Gerät im Heimnetz: 192.168.1.64 (Samsung Electronics Co.,Ltd)“. Den Hersteller nimmt die App aus einer Liste, die sie mitbringt, ohne Abruf im Internet; fehlt er dort, steht die Hersteller-Kennung. Die Karte zeigt Name, Adresse, Hersteller und Hersteller-Kennung.

1. Meldung prüfen. War die Änderung gewollt, bei **Bekannt** einen Haken setzen.
2. **Speichern** drücken. → Die Meldung wandert nach „Als bekannt markiert“.

**Alle bekannt** erledigt alle offenen Meldungen auf einmal. Was der Wächter einmal gesehen hat, meldet er nicht wieder. Meldungen bleiben 90 Tage, höchstens 500.

### Benachrichtigung

Ab einer wählbaren Stufe, zuerst „Hoch“, schickt der Wächter eine Benachrichtigung in Home Assistant, mehrere Meldungen zusammengefasst. Für eigene Automationen löst jede Meldung außerdem das Ereignis `smart_inspector_alert` aus, mit `kind`, `level`, `text` und `time`.

Wie viel die offenen Meldungen wiegen, zeigt der [Live Score](#live-score) in der Übersicht. Der Wächter ändert nichts an der Anlage und nichts am Gesamtwert. Es verlässt nichts das Haus. Anmeldungen an Home Assistant und die Protokolle von SSH-App und Fritz!Box wertet er noch nicht aus.

## Einstellungen

In der App: Menü › Einstellungen

<!-- bild: einstellungen | Einstellungen -->

Alles hier gilt für jede weitere Prüfung, bis es geändert wird. **Speichern** unten sichert die ganze Seite: Angaben, Umfang, automatische Prüfung, Wächter, Router-Zugang und die Markierungen.

Die Einstellungen stehen in sieben Karten. Beim Öffnen der Seite sind alle zu. Ein Klick auf die Überschrift klappt eine Karte auf, die zuvor offene klappt zu. In der Überschrift steht der Stand, etwa 4/4 beantwortete Fragen, ob der Wächter an ist oder ob Zugangsdaten gespeichert sind.

### Angaben zur Anlage

Fünf Fragen, etwa ob andere Haushalte betroffen sind, ob es Kameras in Wohnräumen gibt und ob Zugriff von unterwegs gebraucht wird. „unbekannt“ ist erlaubt und wird vorsichtig bewertet. Die Antworten bestimmen, wie schwer ein Befund wiegt.

### Umfang

Immer geprüft werden die Konfiguration von Home Assistant, Konten und Anmeldung, Apps und ihre Rechte, Updates, Backups, Fernzugriff, die Ports am Home-Assistant-Gerät und die Geräte und Integrationen gegen das Regelwerk.

Mit Haken zusätzlich:

- **Heimnetz prüfen**: sucht Geräte im eigenen Netz und prüft, welche Dienste sie anbieten. Keine Anmeldeversuche. Nur im eigenen Netz ausführen.
- **Router nach Portfreigaben fragen**: fragt den Router über UPnP, ohne Anmeldung, nur lesend. Ist UPnP am Router aus, bleibt der Punkt „nicht geprüft“.
- **Namen im Bericht kürzen**: Konten, Geräte und Apps erscheinen nur als Kürzel. Für Berichte, die weitergegeben werden.

Kennt Home Assistant ein Gerät, nennt der Befund seine Art: Haustechnik, Kamera oder Unterhaltungsgerät. Befunde an Fernsehern und Lautsprechern zählen höchstens als niedrig.

### Automatische Prüfung

<!-- bild: automatik | Karte Automatische Prüfung in den Einstellungen -->

Mit dem Haken **Täglich prüfen** startet die App die Prüfung einmal am Tag zur gewählten Uhrzeit von selbst, mit den Angaben und dem Umfang von dieser Seite. Ohne eigene Einstellung ist sie eingeschaltet, um 03:00.

- Der Bericht kommt ins Archiv, die Übersicht zeigt den neuen Security Score.
- Sinkt der Security Score gegenüber dem Bericht davor, erscheint in Home Assistant die Benachrichtigung „Smart Inspector: Security Score“. Sie kommt zusätzlich zu den Benachrichtigungen des Wächters.
- Läuft die App zur gewählten Uhrzeit nicht, holt sie die Prüfung bis drei Stunden danach nach, sonst am nächsten Tag.
- Die Überschrift der Karte zeigt, ob die automatische Prüfung an oder aus ist.

### Wächter einschalten

<!-- bild: waechter-einstellen | Karte Wächter in den Einstellungen -->

- **Wächter einschalten**: alle 15 Minuten Konten, Token, Apps und Geräteliste, einmal je Nacht die offenen Ports am Home-Assistant-Gerät.
- **Heimnetz einbeziehen**: Einmal je Nacht sucht der Wächter Geräte im eigenen Netz und ihre Dienste, wie bei der Prüfung. Der Haken ist eine dauerhafte Zustimmung, bis er entfernt wird.
- **Router einbeziehen**: Einmal je Nacht liest der Wächter die Portfreigaben, mit Router-Zugang auch die Geräteliste. Auch das ist eine dauerhafte Zustimmung.
- **Benachrichtigung in Home Assistant ab Stufe**: ab welcher Stufe Home Assistant benachrichtigt wird.

Was der Wächter meldet, steht unter [Wächter](#waechter).

### Router-Zugang

Mit Benutzername und Kennwort der Fritz!Box liest die App alle Portfreigaben und die Namen der Geräte.

1. An der Fritz!Box „Zugriff für Anwendungen zulassen“ einschalten.
2. Benutzername und Kennwort eintragen. Verlangt die Fritz!Box nur ein Kennwort, bleibt der Benutzername leer.
3. **Speichern und testen** drücken. → Die App sichert die ganze Seite und testet dann. Ein Dialog zeigt, ob der Zugriff klappt, sonst den Grund. **Speichern** unten sichert ohne Test.

Steht ein Benutzername ohne Kennwort da und sind noch keine Zugangsdaten gespeichert, sichert die App den Rest der Seite und meldet „Bitte ein Kennwort eingeben.“

Die Zugangsdaten liegen verschlüsselt auf dem Gerät und gehen nur an den Router. In Backups sind sie nicht lesbar; nach dem Einspielen eines Backups neu eintragen. **Zugangsdaten löschen** entfernt sie.

**Firewall wird extern verwaltet**: Haken setzen, wenn die Firewall außerhalb des Routers verwaltet wird und von außen keine Portfreigaben bestehen, dann unten **Speichern**. Liest die App den Router nicht, weil er nicht antwortet oder **Router nach Portfreigaben fragen** aus ist, gelten die Prüfungen zu Portfreigaben als bestanden. Sie stehen im Bericht unter „Vom Betreiber bestätigt“, mit dem Datum der Angabe, und die Zusammenfassung nennt, wie viele Punkte nach Angabe des Betreibers als bestanden gelten. Liest die App den Router, gilt, was sie dort findet.

Für einen vorhandenen Bericht holt die Karte **Router mit Zugangsdaten abfragen** im Bericht die Abfrage nach: **Abfragen und Bericht ergänzen** drücken, ein Dialog zeigt das Ergebnis.

### Als unproblematisch markiert

<!-- bild: markiert | Karte Als unproblematisch markiert in den Einstellungen -->

Die Karte listet alle Geräte und Ports am Home-Assistant-Gerät, die in einer Anleitung als unproblematisch markiert wurden, siehe [Geräte als unproblematisch markieren](#geraete-als-unproblematisch-markieren). Jede Zeile nennt Eintrag, Befund und Datum, auch wenn die Prüfung den Eintrag gerade nicht findet. Die Überschrift zeigt die Anzahl.

1. Den Haken bei einem Eintrag entfernen und unten **Speichern** drücken. → Der Eintrag zählt wieder. War der neueste Bericht betroffen, wird er sofort neu bewertet.

### Optionen der App

Diese Optionen stehen in der Konfiguration der App in Home Assistant; die Seite zeigt ihren Stand.

| Option | Bedeutung |
|---|---|
| `report_language` | Sprache des Berichts |
| `rules_update` | neues Regelwerk holen, siehe [Regelwerk aktualisieren](#regelwerk-aktualisieren). Standard: aus |
| `online_checks` | neueste Version eigener Integrationen abfragen, siehe [Online-Abfragen](#online-abfragen). Standard: aus |

### Online-Abfragen

Integrationen aus einem Store prüft die App ohne Internet. Für Integrationen ohne Store fragt `online_checks` die Projektseite bei GitHub. Gesendet wird nur der Name des Projekts.

## Regelwerk

Das Regelwerk enthält Schwellen, Portlisten und Tabellen bekannter Lücken von Geräten und Routern, Hersteller-Clouds und Werkspasswörter. Es kommt mit der App; eine eigene Seite dafür gibt es nicht.

Welcher Stand gilt und woher er kommt, steht in der [Übersicht](#uebersicht) unter **Anmerkungen**, etwa „Regelwerk 2026.12.14 (mit der App geliefert)“, und im Bericht unter „Methodik und Grenzen“.

### Regelwerk aktualisieren

Die App bringt einen Stand mit. Mit der Option `rules_update`, siehe [Optionen der App](#optionen-der-app), holt sie beim Start und vor einer Prüfung einen neueren, höchstens einmal am Tag. Ob das geklappt hat, steht im Protokoll der App; einen neuen Stand zeigen die Anmerkungen in der Übersicht.

- Gesendet wird nur der Abruf der Datei, keine Daten der Anlage.
- Das Regelwerk ist signiert. Die App nimmt nur echte und neuere Stände an, sonst bleibt der bisherige.
- Ein Update ändert nur Daten, nie das Programm.

## Datenschutz

- Ohne die beiden Online-Optionen verlässt nichts das Gerät. Es gibt keine Telemetrie.
- Kennwörter, Token und Schlüssel kommen nicht in den Bericht; vermerkt wird nur, ob eines gesetzt ist.
- Die App speichert ein einziges Kennwort: das des Routers, wenn es eingetragen wurde, verschlüsselt.
- Berichte und Haken liegen im Datenordner der App.

## Rechte der App

| Recht | Wofür |
|---|---|
| Supervisor-Rolle `manager` | Einstellungen der Samba- und SSH-App lesen; beim Beheben ändern und die App neu starten |
| Zugriff auf Home Assistant | nur beim Beheben: Anmeldesperre, Backup-Verschlüsselung, Konten |
| Host-Netz | Ports so prüfen, wie andere Geräte im Heimnetz sie sehen |
| Konfigurationsordner, nur lesend | Konten, Backups und Dateien auswerten |

Die Oberfläche ist nur über Home Assistant erreichbar. Die App schreibt nie in Dateien von Home Assistant.

## Grenzen

- Ein Punkt ohne Befund ist kein Beweis für Sicherheit. Der Bericht nennt je Prüfung, was sie nicht erkennt.
- Weboberflächen, die erst nach einem Klick eine Anmeldung verlangen, können als „ohne Anmeldung“ erscheinen.
- UDP-Dienste und IPv6-Freigaben werden nicht erfasst.
- Die Tabelle der Geräte-Lücken ist ein Ausschnitt. Ein Gerät ohne Treffer kann trotzdem Lücken haben.
- `secrets.yaml` wird nie geöffnet.
- Beheben ändert nur die genannte Einstellung. Zugangsdaten, die schon in Backups oder Kopien standen, beim Anbieter erneuern.

## Glossar

- **2FA** (zweiten Faktor, zweiter Faktor): Anmeldung mit Passwort und zusätzlich einem Code aus einer App.
- **Befund** (Befunde, Befunds): Eine gefundene Schwachstelle mit Schweregrad.
- **Fernzugriff**: Zugang zu Home Assistant von unterwegs, über das Internet.
- **Heimnetz**: Das eigene Netz hinter dem Router.
- **Hinweis** (Hinweise): Auffälligkeit ohne Abzug.
- **Portfreigabe** (Portfreigaben): Einstellung am Router, die einen Dienst im Haus aus dem Internet erreichbar macht.
- **Regelwerk**: Schwellen und Tabellen, nach denen die App bewertet.
- **Samba**: App für Netzlaufwerke, über die Dateien von Home Assistant im Netz sichtbar sind.
- **SSH**: Zugang zur Kommandozeile des Geräts.
- **UPnP**: Verfahren, mit dem Geräte den Router nach Portfreigaben fragen oder sie anlegen.
