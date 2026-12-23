@echo off
rem Neusten Stand von main auschecken, Image neu bauen und den Container "eduksx-connectors" ersetzen (Windows, #331).
rem Doppelklick genuegt. Liegt die Datei ausserhalb des Projektordners, nimmt sie den Unterordner EduKSX-Connectors
rem und laedt ihn beim ersten Mal herunter. Nicht versionierte Dateien wie apis\escola\.env bleiben unveraendert;
rem eigene Aenderungen am Code werden nie verworfen, das Skript haelt dann an.
setlocal

rem Aus einer Kopie weiterlaufen: Das Auschecken kann diese Datei ersetzen, waehrend sie laeuft.
if not "%~1"=="--kopie" (
  copy /y "%~f0" "%TEMP%\eduksx-docker-aktualisieren.bat" >nul || (echo Kopie nach %TEMP% nicht moeglich. & pause & exit /b 1)
  "%TEMP%\eduksx-docker-aktualisieren.bat" --kopie "%~dp0."
)

where git >nul 2>nul
if errorlevel 1 (
  echo Git fehlt. Bitte installieren: https://git-scm.com/download/win
  goto :fehler
)

cd /d "%~2" || goto :fehler
if exist ".git" goto :pruefen
if exist "EduKSX-Connectors\.git" goto :unterordner
echo Projekt wird heruntergeladen nach %CD%\EduKSX-Connectors ...
git clone https://github.com/MarkusKeller8200/EduKSX-Connectors.git EduKSX-Connectors
if errorlevel 1 goto :fehler
:unterordner
cd EduKSX-Connectors || goto :fehler

:pruefen
echo Neuster Stand wird geholt ...
git fetch origin main
if errorlevel 1 (
  echo Herunterladen fehlgeschlagen. Internetverbindung pruefen und erneut versuchen.
  goto :fehler
)
git diff --quiet --ignore-cr-at-eol HEAD --
if errorlevel 1 (
  echo.
  echo Im Projektordner gibt es eigene Aenderungen, darum wurde nichts aktualisiert:
  git status --short --untracked-files=no
  echo.
  echo Aenderungen zuerst einchecken oder mit "git stash" beiseitelegen, dann erneut starten.
  echo Den jetzigen Stand mit den Aenderungen startet start-docker.bat.
  goto :fehler
)
rem Hier unterscheiden sich hoechstens noch Zeilenenden; sie wuerden das Auschecken blockieren.
git reset -q --hard HEAD
if errorlevel 1 goto :fehler
git checkout -q main
if errorlevel 1 goto :fehler
git -c advice.diverging=false merge -q --ff-only origin/main
if errorlevel 1 (
  echo Der lokale Branch main hat eigene Commits oder eine Datei ist im Weg, siehe Meldung oben. Nichts wurde verworfen.
  goto :fehler
)
echo Ausgecheckt:
git --no-pager log -1 --format="  %%h  %%cs  %%s"
echo.
call .\start-docker.bat
exit /b %errorlevel%

:fehler
pause
exit /b 1
