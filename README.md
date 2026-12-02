# kleinanzeigen-reinsert

Stellt deine aktiven Kleinanzeigen-Anzeigen mit **identischem Inhalt** (Titel, Beschreibung,
Kategorie, Eigenschaften, Preis, Versand, Ort, Bilder) neu ein und löscht danach die alte
Anzeige. So steht die Anzeige wieder ganz oben, ohne dass du für „Hochschieben" zahlst.

Funktioniert für **jeden Account**: Es gibt keine fest eingebauten Zugangsdaten, das Script
speichert kein Passwort. Du loggst dich einmal selbst im Browserfenster ein, die Session bleibt im
lokalen Profil `.browser-profile/` (liegt nur auf deinem Rechner und ist per `.gitignore`
ausgeschlossen – **nie teilen oder committen**, es enthält deine Login-Session).

## Installation

Voraussetzung: Python 3.9+ und ein Chromium-basierter Browser (Chrome, Brave oder Edge;
wird automatisch gefunden).

```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
```

Ohne installierten Chrome/Brave/Edge einmalig: `./.venv/bin/playwright install chromium`.
Anderen Browser nutzen: `--browser-path /Pfad/zum/Browser` oder Umgebungsvariable
`KLEINANZEIGEN_BROWSER`.

## Benutzung

```bash
# 1. Einloggen (einmalig; das Fenster bleibt offen, bis du eingeloggt bist)
./.venv/bin/python kleinanzeigen_reinsert.py login

# 2. Aktive Anzeigen anzeigen
./.venv/bin/python kleinanzeigen_reinsert.py list

# 3. Nur sichern (Text + Bilder nach ./backup/), ändert nichts
./.venv/bin/python kleinanzeigen_reinsert.py backup

# 4. Probelauf: füllt das neue Formular aus und vergleicht es mit dem Original, sendet NICHT ab
./.venv/bin/python kleinanzeigen_reinsert.py reinsert --dry-run

# 5. Echt neu einstellen (fragt vor jeder Anzeige nach)
./.venv/bin/python kleinanzeigen_reinsert.py reinsert

# Varianten
./.venv/bin/python kleinanzeigen_reinsert.py reinsert --ad 1234567890      # nur diese Anzeige
./.venv/bin/python kleinanzeigen_reinsert.py reinsert --limit 3 --yes      # max. 3, ohne Rückfrage
./.venv/bin/python kleinanzeigen_reinsert.py reinsert --keep-old           # alte Anzeige behalten
```

## Was passiert pro Anzeige

1. Das vorausgefüllte „Bearbeiten"-Formular wird generisch ausgelesen (alle Felder, auch
   kategorieabhängige Eigenschaften) und die Originalbilder werden nach `backup/` gesichert.
2. Eine neue Anzeige wird per Formular angelegt. Danach wird das ausgefüllte Formular mit dem
   Original **verglichen**. Bei jeder Abweichung wird abgebrochen.
3. Nach dem Veröffentlichen muss die neue Anzeige in „Meine Anzeigen" auftauchen.
4. **Erst dann** wird die alte Anzeige gelöscht. Bei jedem Fehler bleibt die alte Anzeige
   unangetastet.

Ergebnisse stehen in `reinsert-log.jsonl`, Screenshots bei Fehlern in `screenshots/`.

## Wichtig zu wissen

- **Besucher- und Merklisten-Zähler der alten Anzeige gehen verloren** (es ist technisch eine
  neue Anzeige). Gemerkte Anzeigen anderer Nutzer verweisen auf die gelöschte Anzeige.
- **Bezahlte Extras** (Highlight, Galerie, Top-Anzeige) werden *nicht* übernommen.
- **Pausierte und reservierte Anzeigen** werden übersprungen.
- Der Dry-Run lädt Bilder hoch; dabei kann bei Kleinanzeigen ein **Entwurf** übrig bleiben.
- Hochgeladene Bilder werden von Kleinanzeigen neu komprimiert (andere Dateigröße, gleicher Inhalt).
- Das Script bedient die Website per Browser-Automatisierung. Ob das mit den
  Nutzungsbedingungen von Kleinanzeigen vereinbar ist, prüfe selbst, und nutze es sparsam
  (nicht stündlich, Pause zwischen Anzeigen ist eingebaut, `--delay`).
- Wenn Kleinanzeigen die Seite ändert, kann das Script brechen. Es bricht dann ab, bevor etwas
  gelöscht wird.
- Nicht getestet: Konten mit mehr als einer Seite „Meine Anzeigen" (Blättern ist
  Best-Effort), Anzeigenkategorien mit exotischen Feldern, Gewerbekonten.

## Dateien

| Datei | Zweck |
|---|---|
| `kleinanzeigen_reinsert.py` | das komplette Script |
| `requirements.txt` | Abhängigkeiten (Playwright) |
| `backup/`, `reinsert-log.jsonl`, `screenshots/`, `.browser-profile/` | lokale Daten, nicht im Git |
