# Kleinanzeigen neu einstellen

Stellt deine aktiven Anzeigen auf [kleinanzeigen.de](https://www.kleinanzeigen.de) mit **genau
demselben Inhalt und denselben Bildern** neu ein. Danach steht die Anzeige wieder ganz oben in den
Suchergebnissen, kostenlos und ohne dass du alles von Hand neu eingeben musst.

Läuft unter **Windows, macOS und Linux**. Du brauchst keine Programmierkenntnisse.

> *English: A small tool that re-posts your active kleinanzeigen.de ads with identical text, category,
> price, shipping and photos (and deletes the old ones), so they appear at the top of the search
> results again. German-language site, so the tool and this guide are in German.*

---

## Wozu das Ganze?

Auf Kleinanzeigen rutschen Anzeigen mit der Zeit immer weiter nach unten. „Hochschieben" kostet Geld.
Wenn du eine Anzeige löschst und neu einstellst, steht sie wieder oben. Das ist aber mühsam: Text,
Kategorie, Preis, Versand und alle Bilder müssten neu eingegeben werden. Dieses Programm erledigt das
für dich, auch für mehrere Anzeigen hintereinander.

## Schnellstart

### 1. Voraussetzungen

Du brauchst nur zwei Dinge, die du wahrscheinlich schon hast oder in wenigen Minuten installiert
hast. **Die genaue Anleitung für Windows, macOS und Linux steht unten unter
[Installation im Detail](#installation-im-detail).**

- **Python 3.9 oder neuer** (empfohlen: die aktuelle Version). Prüfen: siehe
  [Installation im Detail](#installation-im-detail).
- **Ein Browser:** Chrome, Brave oder Edge. Hast du keinen davon, bietet das Programm beim ersten
  Start an, einen eigenen Browser herunterzuladen (ca. 150 MB).
- Ein Kleinanzeigen-Konto mit mindestens einer aktiven Anzeige.

### 2. Programm herunterladen

Hier auf GitHub auf den grünen Knopf **„Code" → „Download ZIP"** klicken und die ZIP-Datei in einen
beliebigen Ordner entpacken. (Wer Git kennt: `git clone` geht natürlich auch.)

### 3. Datei öffnen, fertig

| System | So startest du |
|---|---|
| **Windows** | Doppelklick auf **`start.bat`** |
| **macOS** | Doppelklick auf **`start.command`**. Beim ersten Mal ggf. Rechtsklick → „Öffnen" → „Öffnen" bestätigen. |
| **Linux** | Im Terminal im Ordner: `./start.sh` |

**Ab jetzt läuft alles von selbst:**

1. **Einrichtung (nur beim allerersten Start):** Das Programm richtet sich selbst ein (ca. 1 Minute,
   Internet nötig).
2. **Einloggen:** Es öffnet sich ein **privates Browserfenster** (wie ein Inkognito-Tab, ohne deine
   Cookies und Konten). **Logge dich dort ganz normal ein** (ggf. erst das Cookie-Banner wegklicken).
   Dein Passwort tippst du nur dort ein, das Programm sieht und speichert es nicht. Das Programm wartet
   bis zu 10 Minuten und **macht danach automatisch weiter**. Nach dem Lauf ist nichts gespeichert, beim
   nächsten Start loggst du dich neu ein. Willst du das nicht, starte mit `--keep-login` (siehe Cheat Sheet).
3. **Countdown:** Das Programm zeigt, welche Anzeigen es neu einstellen wird, und zählt **15 Sekunden**
   herunter. Wer das nicht möchte, bricht jetzt mit **Strg+C** ab oder schließt das Fenster. Es ist dann
   nichts passiert.
4. **Neu einstellen:** Alle aktiven Anzeigen werden nacheinander neu eingestellt, die alten jeweils
   danach gelöscht. Pro Anzeige dauert das etwa 2 bis 3 Minuten. Am Ende steht im Terminal
   „Fertig: … erfolgreich".

**Lass das Browserfenster offen und klicke währenddessen nicht darin herum.** Du kannst das Fenster
einfach in den Hintergrund legen.

#### Lieber erst vorsichtig ausprobieren?

Ein **Probelauf** füllt alles aus und vergleicht es mit deinem Original, veröffentlicht aber **nichts**
und löscht nichts. Das geht ohne Doppelklick, im Terminal im Programmordner:

```bash
./start.sh auto --dry-run        # Windows: start.bat auto --dry-run
```

Mehr Kontrolle (einzelne Anzeigen auswählen, nur sichern …) bietet das **Menü**: `./start.sh menu`
(Windows: `start.bat menu`). Alle Befehle stehen im [Cheat Sheet](#cheat-sheet).

---

## Installation im Detail

### Das wird benötigt

| Was | Wofür | Anforderung |
|---|---|---|
| **Python** | führt das Programm aus | **mindestens Version 3.9**, empfohlen die aktuelle Version (3.12 oder neuer) |
| **Browser** | wird vom Programm bedient | **Chrome, Brave, Edge oder Chromium** (Firefox und Safari werden nicht unterstützt). Fehlt einer, lädt das Programm auf Wunsch einen eigenen Chromium (ca. 150 MB). |
| **Internet** | Einrichtung und Kleinanzeigen | beim ersten Start für die Einrichtung, danach nur für Kleinanzeigen |
| **Bildschirm / Desktop** | das Browserfenster ist sichtbar und muss bedienbar sein | eine normale grafische Oberfläche (reiner Server ohne Desktop reicht nicht) |
| *Git* | nur zum Herunterladen per `git clone` | **optional**, die ZIP-Datei genügt |

Alles Weitere (eine eigene Python-Umgebung im Ordner `.venv` und das Python-Paket
[Playwright](https://playwright.dev/python/)) installieren die Startdateien **automatisch**. Du musst
dafür nichts von Hand eingeben. Es sind keine Administratorrechte für das Programm selbst nötig.

Die Startdateien prüfen die Python-Version automatisch: Ist Python zu alt oder fehlt es, bekommst du
eine verständliche Meldung.

### Windows (10 und 11)

1. **Python installieren.** Lade den Installer von <https://www.python.org/downloads/> und starte ihn.
   Setze im ersten Fenster unten den Haken bei **„Add python.exe to PATH"** (wichtig!) und klicke auf
   **„Install Now"**.
   *Alternative:* In der Eingabeaufforderung `winget install Python.Python.3.12`.
2. **Prüfen** (Eingabeaufforderung oder PowerShell öffnen):
   ```
   py --version
   ```
   Es muss `Python 3.9` oder höher erscheinen.
3. **Browser:** **Microsoft Edge ist unter Windows schon installiert** und wird automatisch gefunden.
   Du musst nichts weiter installieren. Chrome oder Brave gehen ebenso.
4. ZIP entpacken und **`start.bat`** doppelklicken (siehe Schnellstart).

> **Hinweis:** Öffnet sich beim Eingeben von `python` der **Microsoft Store**, ist das nur eine
> Platzhalter-Verknüpfung von Windows. Installiere Python dann wie in Schritt 1 von python.org.
> Unter Windows meldet SmartScreen beim ersten Start von `start.bat` evtl. „Der Computer wurde durch
> Windows geschützt": **„Weitere Informationen" → „Trotzdem ausführen"**.

### macOS

1. **Prüfen, ob Python schon da ist.** Öffne das *Terminal* (Programme → Dienstprogramme → Terminal) und gib ein:
   ```bash
   python3 --version
   ```
   Zeigt es `Python 3.9` oder höher, bist du fertig. Beim ersten Aufruf bietet macOS evtl. an, die
   „Command Line Tools" zu installieren, das passt ebenfalls (sie enthalten ein passendes Python).
2. **Sonst Python installieren**, eine der beiden Möglichkeiten:
   - Installer von <https://www.python.org/downloads/> (`.pkg` laden und durchklicken), oder
   - mit [Homebrew](https://brew.sh): `brew install python`
3. **Browser:** Installiere Chrome, Brave oder Edge, falls noch nicht vorhanden. **Safari geht nicht.**
   Alternativ lädt das Programm auf Wunsch einen eigenen Chromium.
4. **`start.command`** doppelklicken. Beim ersten Mal ggf. Rechtsklick → „Öffnen" → „Öffnen".
   Meldet macOS „Zugriff verweigert", hat die Datei kein Ausführrecht. Dann im Terminal im
   Programmordner `chmod +x start.command start.sh` eingeben und erneut starten.

### Linux (Ubuntu, Debian, Mint, Fedora, Arch, openSUSE …)

1. **Python 3.9+ und das Venv-Modul installieren** (die meisten Distributionen bringen Python 3 schon
   mit, `python3 --version` zeigt es):

   | Distribution | Befehl |
   |---|---|
   | Ubuntu, Debian, Linux Mint | `sudo apt update && sudo apt install python3 python3-venv` |
   | Fedora | `sudo dnf install python3` |
   | Arch, Manjaro | `sudo pacman -S python` |
   | openSUSE | `sudo zypper install python3` |

   > Das Paket **`python3-venv`** (bei Debian/Ubuntu separat) ist wichtig. Ohne es schlägt die
   > automatische Einrichtung mit der Meldung fehl, dass die Python-Umgebung nicht erstellt werden konnte.
2. **Browser installieren**, falls keiner vorhanden ist: Google Chrome, Chromium, Brave oder Microsoft
   Edge aus der Paketverwaltung bzw. von der Herstellerseite. Alternativ lädt das Programm auf Wunsch
   einen eigenen Chromium.
   *Tipp:* Chromium als **Snap** oder **Flatpak** kann sich wegen der Abschottung nicht immer von
   Programmen steuern lassen. Funktioniert es nicht, nimm Chrome (`.deb`/`.rpm`) oder den vom Programm
   geladenen Chromium.
3. **Starten:** Im Terminal im Programmordner:
   ```bash
   ./start.sh
   ```
   Meldet das System „Permission denied", gib einmal `chmod +x start.sh start.command` ein, oder starte
   mit `sh start.sh`.
4. **Fehlen Systembibliotheken** (Meldung beim Browserstart, typisch bei einem minimalen System und dem
   vom Programm geladenen Chromium), installiere sie einmalig mit:
   ```bash
   sudo ./.venv/bin/python -m playwright install-deps chromium
   ```

### Ohne Startdateien installieren (für Fortgeschrittene)

Funktioniert überall gleich, wenn du es lieber selbst machst:

```bash
# im Programmordner
python3 -m venv .venv                          # Windows: py -3 -m venv .venv
.venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip install -r requirements.txt
.venv/bin/python kleinanzeigen_reinsert.py     # Windows: .venv\Scripts\python kleinanzeigen_reinsert.py
```

Hast du keinen der genannten Browser: `.venv/bin/python -m playwright install chromium`
(Windows: `.venv\Scripts\python -m playwright install chromium`).

### Aktualisieren und entfernen

- **Aktualisieren:** Neue ZIP-Datei herunterladen und entpacken. Deine bisherigen Ordner
  `backup/` (und, falls du `--keep-login` nutzt, `.browser-profile/`) kannst du in den neuen Ordner
  kopieren. Mit Git: `git pull`.
- **Entfernen:** Den Programmordner löschen, mehr ist nicht installiert. (Python selbst bleibt
  natürlich bestehen und kann wie jedes Programm deinstalliert werden.)

---

## Was passiert genau?

Für jede Anzeige, in dieser Reihenfolge:

1. Die Anzeige wird gelesen und **als Backup gesichert** (Text + Originalbilder im Ordner `backup/`).
2. Eine **neue Anzeige** wird im Formular angelegt.
3. Das ausgefüllte Formular wird mit dem Original **verglichen**. Gibt es *irgendeinen* Unterschied,
   wird abgebrochen, bevor etwas veröffentlicht wird.
4. Die neue Anzeige wird veröffentlicht und muss in „Meine Anzeigen" auftauchen.
5. **Erst dann** wird die alte Anzeige gelöscht.

Bei jedem Fehler bleibt die alte Anzeige bestehen.

### Was wird übernommen?

| Wird übernommen | Wird **nicht** übernommen |
|---|---|
| Titel und Beschreibung | Besucher- und Merklisten-Zähler (die Anzeige ist technisch neu) |
| Kategorie und alle Eigenschaften (Zustand, Farbe, Größe …) | Bezahlte Extras (Highlight, Galerie, Top-Anzeige) |
| Preis und Preisart (Festpreis, VB, zu verschenken) | Anzeigen-ID und Link (ändern sich) |
| Versandoptionen, „Direkt kaufen" ein/aus | Pausierte und reservierte Anzeigen (werden übersprungen) |
| Ort (PLZ), Kontaktname, Adresse sichtbar/unsichtbar | |
| Alle Bilder in derselben Reihenfolge | |

---

## Wichtig zu wissen

- **Nicht jede Kategorie ist getestet:** Geprüft wurden bisher nur **Haus & Garten** und **Elektronik**
  (mit Versand). Bei **Autos, Immobilien, Jobs und Dienstleistungen** gibt es viele Spezialfelder. Das
  Programm vergleicht deshalb vor dem Absenden **alle** Felder des Formulars mit dem Original. Weicht
  etwas ab, bricht es ab, **bevor** etwas veröffentlicht oder gelöscht wird. Beginne in solchen Kategorien
  mit **einer** Anzeige (`auto --dry-run --ad ID`, dann `auto --ad ID`) und sieh nach, ob das Ergebnis
  stimmt. Ein Feld, das bewusst abweichen darf, nimmst du mit `--ignore-field NAME` vom Vergleich aus.
- **Gemerkte Anzeigen:** Wer deine Anzeige auf der Merkliste hat, hat danach einen Link auf die
  gelöschte Anzeige.
- **Nicht zu oft, nicht wiederholt testen:** Stelle Anzeigen nur dann neu ein, wenn es nötig ist, nicht
  täglich. Jeder Lauf (auch ein Probelauf) ruft viele Seiten von Kleinanzeigen ab. **Mehrere Läufe
  hintereinander können dazu führen, dass Kleinanzeigen deinen IP-Bereich vorübergehend sperrt**
  („IP-Bereich vorübergehend gesperrt"). Zwischen zwei Anzeigen wartet das Programm automatisch etwa
  30 Sekunden.
- **Bei einer Sperre stoppt das Programm sofort** und startet für 2 Stunden nicht mehr von selbst
  (Rückgabewert 2). Warte, bis `kleinanzeigen.de` in deinem normalen Browser wieder funktioniert.
  Infos von Kleinanzeigen: [themen.kleinanzeigen.de/ip-eingeschraenkt](https://themen.kleinanzeigen.de/ip-eingeschraenkt).
- **Probelauf-Entwürfe:** Ein Probelauf lädt die Bilder hoch. Bei Kleinanzeigen kann dadurch ein
  **Entwurf** übrig bleiben, den du in „Meine Anzeigen" bei Bedarf löschen kannst.
- **Bilder** werden von Kleinanzeigen beim Hochladen neu komprimiert, sie sehen aber gleich aus.
- **Kleinanzeigen kann die Webseite ändern.** Dann kann das Programm aufhören zu funktionieren. Es
  bricht in so einem Fall ab, **bevor** etwas gelöscht wird.

---

## Probleme und Lösungen

**„Python wird benötigt"** – Python (3.9+) installieren, siehe Schritt 1. Unter Windows „Add python.exe
to PATH" ankreuzen und danach `start.bat` erneut starten.

**Es öffnet sich kein Browser / „Browser nicht gefunden"** – Chrome, Brave oder Edge installieren, oder
das Angebot zum Herunterladen eines eigenen Browsers bestätigen. Einen bestimmten Browser erzwingen:
Umgebungsvariable `KLEINANZEIGEN_BROWSER` auf den Pfad der Programmdatei setzen.

**Das Programm wartet ewig auf den Login** – Im geöffneten privaten Browserfenster einloggen. Siehst du eine Seite „Ich bin
kein Roboter" oder ein Cookie-Banner, dort bestätigen bzw. entscheiden. Das Programm wartet bis zu 10 Minuten.

**„Das Browserfenster wurde geschlossen"** – Das Fenster darf während eines Laufs nicht geschlossen
werden. Einfach neu starten. Die alte Anzeige ist in diesem Fall nicht verloren.

**„STOPP: Kleinanzeigen verweigert den Zugriff"** – Kleinanzeigen hat deinen IP-Bereich vorübergehend
gesperrt. Das Programm hat sofort aufgehört. Nichts wurde gelöscht. Warte einige Stunden, prüfe im
normalen Browser, ob `kleinanzeigen.de` wieder geht, und starte erst dann neu. Das Programm weigert sich
2 Stunden lang, von selbst zu starten (nur mit `--ignore-block`, davon rate ich ab).

**„Neues Formular weicht vom Original ab"** – Das Programm hat einen Unterschied zwischen deiner
Anzeige und dem neuen Formular gefunden (typisch bei Kategorien mit Spezialfeldern) und deshalb
abgebrochen. Die alte Anzeige ist unverändert. Die Meldung nennt die betroffenen Felder. Bitte als
*Issue* melden (ohne persönliche Daten), damit die Kategorie unterstützt werden kann.

**Es kam eine Fehlermeldung** – Sie steht im Terminal, dazu gibt es einen Screenshot im Ordner
`screenshots/`. Die **alte Anzeige wurde dann nicht gelöscht.** Steht dort „Bitte Meine Anzeigen
prüfen", schau im Browser nach, ob die Anzeige evtl. doppelt vorhanden ist.

**Die neue Anzeige ist da, die alte noch nicht gelöscht** – Das Programm sagt es dir. Lösche die alte
Anzeige dann selbst unter „Meine Anzeigen".

**Eine Anzeige ist verschwunden** – Dein Backup liegt in `backup/<Anzeigen-ID>-<Datum>/`: `ad.json`
(alle Angaben) und `images/` (alle Bilder). Daraus kannst du sie notfalls von Hand neu einstellen.

---

## Cheat Sheet

Startdatei: **Windows** `start.bat`, **macOS/Linux** `./start.sh` (macOS auch `start.command`). Die
Beispiele nutzen `./start.sh`, unter Windows einfach `start.bat` schreiben.

### Befehle

| Aufruf | Was passiert | Ändert etwas? |
|---|---|---|
| *nur Datei öffnen* = `auto` | Login → Liste → 15 s Countdown → **alle** aktiven Anzeigen neu einstellen | **ja** |
| `auto --dry-run` | wie `auto`, aber nur Probelauf | nein (evtl. ein Entwurf) |
| `menu` | interaktives Menü (auswählen, sichern, Probelauf, neu einstellen) | je nach Auswahl |
| `login` | einloggen und den Login dauerhaft speichern (wie `--keep-login`) | nein |
| `list` | aktive Anzeigen mit ID anzeigen | nein |
| `backup` | Text und Bilder nach `backup/` sichern | nein (nur lokale Dateien) |
| `reinsert` | neu einstellen, **fragt vor jeder Anzeige** nach | **ja** |

### Optionen

| Option | Gilt für | Wirkung | Standard |
|---|---|---|---|
| `--ad ID` | `auto`, `backup`, `reinsert` | nur diese Anzeige (mehrfach möglich: `--ad 1 --ad 2`) | alle aktiven |
| `--limit N` | `auto`, `reinsert` | höchstens N Anzeigen | keine Grenze |
| `--dry-run` | `auto`, `reinsert` | Probelauf, nichts wird veröffentlicht oder gelöscht | aus |
| `--keep-old` | `auto`, `reinsert` | alte Anzeige **nicht** löschen | aus |
| `--wait N` | `auto` | Countdown in Sekunden vor dem Start, `0` = sofort | 15 |
| `--delay N` | `auto`, `reinsert` | Pause in Sekunden zwischen zwei Anzeigen (plus 0 bis 10 s zufällig) | 30 |
| `--yes` | `reinsert` | nicht vor jeder Anzeige nachfragen | fragt nach |
| `--ignore-field NAME` | `auto`, `reinsert` | dieses Formularfeld beim Vergleich mit dem Original ignorieren (mehrfach möglich) | keins |
| `--ignore-block` | alle (**vor** dem Befehl) | 2-Stunden-Wartezeit nach einer Sperre durch Kleinanzeigen übergehen (nicht empfohlen) | aus |
| `--keep-login` | alle (**vor** dem Befehl) | Login dauerhaft in `.browser-profile/` speichern, statt bei jedem Start im privaten Fenster neu einzuloggen | aus (privat) |
| `--browser-path PFAD` | alle (**vor** dem Befehl) | bestimmten Browser verwenden; alternativ Umgebungsvariable `KLEINANZEIGEN_BROWSER` | automatisch |
| `-h`, `--help` | alle | Hilfe anzeigen | |

### Häufige Aufrufe

```bash
./start.sh                          # Standard: einloggen, dann alles automatisch
./start.sh auto --dry-run           # erst nur ausprobieren, nichts wird verändert
./start.sh list                     # IDs und Titel ansehen
./start.sh auto --ad 1234567890     # nur diese eine Anzeige
./start.sh auto --wait 0            # ohne Countdown sofort starten
./start.sh auto --keep-old          # neu einstellen, alte Anzeigen behalten
./start.sh auto --limit 3 --delay 60
./start.sh backup                   # nur sichern
./start.sh menu                     # Menü
./start.sh --keep-login             # Login dauerhaft merken (kein privates Fenster)
./start.sh reinsert --ad 1234567890 --yes
./start.sh --browser-path "/Pfad/zum/Browser" list
```

Direkt mit Python (nach der Einrichtung, ohne Startdatei): `.venv/bin/python kleinanzeigen_reinsert.py <Befehl>`,
unter Windows `.venv\Scripts\python kleinanzeigen_reinsert.py <Befehl>`.

### Ergebnisse und Rückgabewerte

- **Backups:** `backup/<Anzeigen-ID>-<Datum>/` mit `ad.json` und `images/`
- **Protokoll:** `reinsert-log.jsonl` (Ereignisse `published`, `deleted`, `error`), **Screenshots** bei
  Fehlern in `screenshots/`
- **Rückgabewert** (für eigene Skripte): `0` = alles gut, `1` = mindestens ein Fehler, `2` = von Kleinanzeigen gesperrt (Lauf sofort beendet), `130` = per Strg+C abgebrochen

## Dateien und Datenschutz

| Datei / Ordner | Zweck |
|---|---|
| `start.bat`, `start.command`, `start.sh` | Starter für Windows / macOS / Linux |
| `kleinanzeigen_reinsert.py` | das eigentliche Programm |
| `requirements.txt` | benötigtes Paket ([Playwright](https://playwright.dev/python/)) |
| `.browser-profile/` | **deine Login-Session**, nur mit `--keep-login` oder `login` angelegt |
| `backup/` | Sicherungen deiner Anzeigen (Text + Bilder) |
| `screenshots/`, `reinsert-log.jsonl` | Fehlerbilder und Protokoll |
| `.blocked` | Zeitstempel einer Sperre durch Kleinanzeigen (wird bei Erfolg wieder gelöscht) |

Alles läuft **lokal auf deinem Rechner**. Es gibt keinen Server und keine Weitergabe von Daten, das
Programm kommuniziert nur mit kleinanzeigen.de. Dein Passwort wird nicht gespeichert, nur die
Browser-Session, und die nur, wenn du `--keep-login` nutzt. Alle lokalen Ordner/Dateien stehen in der
`.gitignore`. **Gib den Ordner `.browser-profile/` niemals weiter**, denn wer ihn hat, ist in deinem
Konto eingeloggt.

## Technik in Kürze

Das Programm steuert über [Playwright](https://playwright.dev/python/) einen echten Browser. Es liest das
vorausgefüllte „Bearbeiten"-Formular deiner Anzeige generisch aus (alle Felder, auch
kategorieabhängige), füllt damit das Formular für eine neue Anzeige aus und prüft vor dem Absenden,
dass beide übereinstimmen. Es nutzt keine inoffizielle Kleinanzeigen-API.

## Status

Entwickelt und getestet mit einem privaten Konto auf **macOS (Brave)**, Kategorien **Haus & Garten** und
**Elektronik**. **Autos und Immobilien sind nicht getestet.** Windows und Linux sind vorbereitet, aber
noch nicht ausgiebig getestet. **Rückmeldungen und Fehlerberichte sind willkommen**
(bitte als *Issue* auf GitHub, am besten mit der Fehlermeldung aus dem Terminal und dem Screenshot,
nach dem Entfernen persönlicher Daten). Noch nicht getestet: Konten mit mehr als einer Seite „Meine
Anzeigen" und Gewerbekonten.

## Haftungsausschluss

Dies ist ein **inoffizielles, privates Projekt** und steht in keiner Verbindung zu Kleinanzeigen
(kleinanzeigen.de GmbH / Marktplaats B.V.). Es automatisiert die Bedienung der Webseite in deinem
eigenen Konto. Ob und wie weit das mit den Nutzungsbedingungen von Kleinanzeigen vereinbar ist, musst
du selbst prüfen; die Nutzung erfolgt **auf eigene Verantwortung**. Es wird keine Haftung für
gelöschte Anzeigen, verlorene Zähler, Kontosperren oder sonstige Folgen übernommen. Nutze das
Programm maßvoll.

## Lizenz

[MIT](LICENSE). Du darfst das Programm frei nutzen, ändern und weitergeben, ohne jede Gewährleistung.
