#!/bin/sh
# Startet kleinanzeigen-reinsert.
#   macOS: Doppelklick auf diese Datei
#   Linux: ./start.sh   (oder: sh start.command)
# Beim ersten Start wird alles Noetige automatisch eingerichtet.

cd "$(dirname "$0")" || exit 1

# Fenster offen halten, wenn per Doppelklick (ohne Argumente) gestartet
finish() {
  if [ "$ARGS" -eq 0 ]; then
    printf '\nEnter druecken zum Schliessen ... '
    read -r dummy
  fi
  exit "$1"
}
ARGS=$#

PY=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 &&
     "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then
    PY="$candidate"
    break
  fi
done
if [ -z "$PY" ]; then
  echo "Python 3.9 oder neuer wird benoetigt: https://www.python.org/downloads/"
  finish 1
fi

if [ ! -x .venv/bin/python ]; then
  echo "Erste Einrichtung (einmalig) ..."
  "$PY" -m venv .venv || {
    echo "Die Python-Umgebung konnte nicht erstellt werden."
    echo "Unter Debian/Ubuntu hilft: sudo apt install python3-venv"
    finish 1
  }
fi

if [ ! -f .venv/.deps-installed ] || [ requirements.txt -nt .venv/.deps-installed ]; then
  echo "Installiere Abhaengigkeiten (einmalig) ..."
  .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt || {
    echo "Installation fehlgeschlagen. Bitte Internetverbindung pruefen."
    finish 1
  }
  touch .venv/.deps-installed
fi

.venv/bin/python kleinanzeigen_reinsert.py "$@"
finish $?
