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

- **Python 3.9 oder neuer.** Download: <https://www.python.org/downloads/>
  - **Windows:** Beim Installieren unbedingt **„Add python.exe to PATH"** ankreuzen.
- **Ein Browser:** Chrome, Brave oder Edge. Hast du keinen davon, bietet das Programm beim ersten
  Start an, einen eigenen Browser herunterzuladen (ca. 150 MB).
- Ein Kleinanzeigen-Konto mit mindestens einer aktiven Anzeige.

### 2. Programm herunterladen

Hier auf GitHub auf den grünen Knopf **„Code" → „Download ZIP"** klicken und die ZIP-Datei in einen
beliebigen Ordner entpacken. (Wer Git kennt: `git clone` geht natürlich auch.)

### 3. Starten

| System | So startest du |
|---|---|
| **Windows** | Doppelklick auf **`start.bat`** |
| **macOS** | Doppelklick auf **`start.command`**. Beim ersten Mal ggf. Rechtsklick → „Öffnen" → „Öffnen" bestätigen. |
| **Linux** | Im Terminal im Ordner: `./start.sh` |

Beim allerersten Start richtet sich das Programm selbst ein (ca. 1 Minute, Internet nötig). Danach
startet es sofort.

### 4. Einloggen (nur beim ersten Mal)

Es öffnet sich ein Browserfenster mit der Kleinanzeigen-Anmeldung. **Logge dich dort ganz normal ein**
(ggf. erst das Cookie-Banner wegklicken). Dein Passwort tippst du nur dort ein, das Programm sieht und
speichert es nicht. Das Fenster dann **offen lassen**: Das Programm arbeitet darin.

Beim nächsten Start bist du automatisch eingeloggt.

### 5. Das Menü benutzen

Im Terminal-Fenster erscheint dieses Menü:

```
==============================================
 Kleinanzeigen neu einstellen
==============================================
  1  Meine aktiven Anzeigen anzeigen
  2  Anzeigen sichern (Text + Bilder, ändert nichts)
  3  Probelauf (alles ausfüllen und prüfen, NICHTS veröffentlichen)
  4  Anzeigen neu einstellen (alte Anzeige wird danach gelöscht)
  0  Beenden
```

**Empfohlener Ablauf:**

1. **3 – Probelauf** mit einer Anzeige. Das Programm füllt das neue Formular komplett aus und
   vergleicht es mit deinem Original. Es wird **nichts veröffentlicht**.
2. **4 – Neu einstellen.** Nummern der Anzeigen eingeben (z. B. `1,3`) oder einfach Enter für alle,
   mit `j` bestätigen. Fertig.

Pro Anzeige dauert das etwa 2 bis 3 Minuten. **Das Browserfenster nicht schließen und nicht darin
herumklicken**, bis „Fertig" im Terminal steht.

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

- **Gemerkte Anzeigen:** Wer deine Anzeige auf der Merkliste hat, hat danach einen Link auf die
  gelöschte Anzeige.
- **Nicht zu oft:** Stelle Anzeigen nur dann neu ein, wenn es nötig ist, nicht täglich. Zwischen zwei
  Anzeigen wartet das Programm automatisch etwa 30 Sekunden.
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

**Das Programm wartet ewig auf den Login** – Im Browserfenster einloggen. Siehst du eine Seite „Ich bin
kein Roboter" oder ein Cookie-Banner, dort bestätigen bzw. entscheiden. Das Programm wartet bis zu 10 Minuten.

**„Das Browserfenster wurde geschlossen"** – Das Fenster darf während eines Laufs nicht geschlossen
werden. Einfach neu starten. Die alte Anzeige ist in diesem Fall nicht verloren.

**Es kam eine Fehlermeldung** – Sie steht im Terminal, dazu gibt es einen Screenshot im Ordner
`screenshots/`. Die **alte Anzeige wurde dann nicht gelöscht.** Steht dort „Bitte Meine Anzeigen
prüfen", schau im Browser nach, ob die Anzeige evtl. doppelt vorhanden ist.

**Die neue Anzeige ist da, die alte noch nicht gelöscht** – Das Programm sagt es dir. Lösche die alte
Anzeige dann selbst unter „Meine Anzeigen".

**Eine Anzeige ist verschwunden** – Dein Backup liegt in `backup/<Anzeigen-ID>-<Datum>/`: `ad.json`
(alle Angaben) und `images/` (alle Bilder). Daraus kannst du sie notfalls von Hand neu einstellen.

---

## Für Fortgeschrittene: Befehle

Statt des Menüs lassen sich alle Schritte per Kommandozeile steuern, z. B. für Skripte. Unter Windows
`start.bat`, sonst `./start.sh` davorschreiben:

```bash
./start.sh list                       # aktive Anzeigen mit ID anzeigen
./start.sh backup                     # alle Anzeigen sichern (ändert nichts)
./start.sh reinsert --dry-run         # Probelauf für alle Anzeigen
./start.sh reinsert                   # neu einstellen (fragt vor jeder Anzeige nach)
./start.sh reinsert --ad 1234567890   # nur diese Anzeige (--ad mehrfach möglich)
./start.sh reinsert --limit 3 --yes   # höchstens 3 Anzeigen, ohne Rückfrage
./start.sh reinsert --keep-old        # alte Anzeige NICHT löschen
./start.sh reinsert --delay 60        # 60 s Pause zwischen den Anzeigen
./start.sh login                      # nur einloggen
./start.sh --browser-path "/Pfad/zum/Browser" list
```

## Dateien und Datenschutz

| Datei / Ordner | Zweck |
|---|---|
| `start.bat`, `start.command`, `start.sh` | Starter für Windows / macOS / Linux |
| `kleinanzeigen_reinsert.py` | das eigentliche Programm |
| `requirements.txt` | benötigtes Paket ([Playwright](https://playwright.dev/python/)) |
| `.browser-profile/` | **deine Login-Session** (wie ein normales Browserprofil) |
| `backup/` | Sicherungen deiner Anzeigen (Text + Bilder) |
| `screenshots/`, `reinsert-log.jsonl` | Fehlerbilder und Protokoll |

Alles läuft **lokal auf deinem Rechner**. Es gibt keinen Server und keine Weitergabe von Daten, das
Programm kommuniziert nur mit kleinanzeigen.de. Dein Passwort wird nicht gespeichert, nur die
Browser-Session. Die vier lokalen Ordner/Dateien stehen in der `.gitignore`. **Gib den Ordner
`.browser-profile/` niemals weiter**, denn wer ihn hat, ist in deinem Konto eingeloggt.

## Technik in Kürze

Das Programm steuert über [Playwright](https://playwright.dev/python/) einen echten Browser. Es liest das
vorausgefüllte „Bearbeiten"-Formular deiner Anzeige generisch aus (alle Felder, auch
kategorieabhängige), füllt damit das Formular für eine neue Anzeige aus und prüft vor dem Absenden,
dass beide übereinstimmen. Es nutzt keine inoffizielle Kleinanzeigen-API.

## Status

Entwickelt und getestet mit einem privaten Konto auf **macOS (Brave)**. Windows und Linux sind
vorbereitet, aber noch nicht ausgiebig getestet. **Rückmeldungen und Fehlerberichte sind willkommen**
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
