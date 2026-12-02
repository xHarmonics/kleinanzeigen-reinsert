@echo off
rem Startet kleinanzeigen-reinsert unter Windows (Doppelklick genuegt).
rem Beim ersten Start wird alles Noetige automatisch eingerichtet.
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto :nopython

%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
if errorlevel 1 goto :nopython

if not exist ".venv\Scripts\python.exe" (
  echo Erste Einrichtung ^(einmalig^) ...
  %PY% -m venv .venv
  if errorlevel 1 goto :end
)

if not exist ".venv\.deps-installed" (
  echo Installiere Abhaengigkeiten ^(einmalig^) ...
  ".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
  if errorlevel 1 (
    echo Installation fehlgeschlagen. Bitte Internetverbindung pruefen.
    goto :end
  )
  echo ok> ".venv\.deps-installed"
)

".venv\Scripts\python.exe" kleinanzeigen_reinsert.py %*
goto :end

:nopython
echo Python 3.9 oder neuer wird benoetigt: https://www.python.org/downloads/
echo Bei der Installation unbedingt "Add python.exe to PATH" ankreuzen.

:end
if "%~1"=="" pause
endlocal
