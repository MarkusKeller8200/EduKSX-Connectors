@echo off
rem Anwendung im lokalen Docker bauen und starten (Windows, #328). Doppelklick genuegt.
rem   start-docker.bat             Image bauen, starten, Browser oeffnen (auch nach Aenderungen am Code)
rem   start-docker.bat stop        beenden
rem   start-docker.bat protokoll   Meldungen der Anwendung zeigen (Ctrl+C beendet nur die Anzeige)
rem Neusten Stand holen und Container ersetzen: docker-aktualisieren.bat
rem Anderer Port: vorher "set EDUKSX_PORT=8097"
setlocal
cd /d "%~dp0"
if not defined EDUKSX_PORT set "EDUKSX_PORT=8096"
set "COMPOSE=docker compose -f server\compose.lokal.yaml"

where docker >nul 2>nul
if errorlevel 1 (
  echo Docker fehlt. Bitte Docker Desktop installieren: https://www.docker.com/products/docker-desktop/
  goto :fehler
)

docker info >nul 2>nul
if not errorlevel 1 goto :bereit
if not exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" goto :nicht_bereit
echo Docker Desktop wird gestartet ...
start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
for /l %%i in (1,1,60) do (
  ping -n 4 127.0.0.1 >nul
  docker info >nul 2>nul && goto :bereit
)
:nicht_bereit
echo Docker laeuft nicht. Bitte Docker Desktop starten, warten bis es bereit ist, dann erneut versuchen.
goto :fehler

:bereit
if /i "%~1"=="stop" goto :stop
if /i "%~1"=="protokoll" goto :protokoll
if not "%~1"=="" (
  echo Unbekannt: %~1 - moeglich sind "stop" und "protokoll".
  goto :fehler
)

echo Image wird gebaut und gestartet. Der erste Lauf dauert einige Minuten ...
%COMPOSE% up -d --build --force-recreate --wait
if errorlevel 1 (
  echo.
  echo Start fehlgeschlagen. Meldungen zeigt: .\start-docker.bat protokoll
  echo Ist der Port %EDUKSX_PORT% besetzt, zuerst "set EDUKSX_PORT=8097" eingeben und erneut starten.
  goto :fehler
)
rem Vom Neubau abgeloeste Images dieser Anwendung entfernen, andere bleiben
docker image prune -f --filter "label=ch.eduksx.lokal=connectors" >nul 2>nul
echo.
echo Bereit: http://localhost:%EDUKSX_PORT%
echo Beenden: .\start-docker.bat stop
start "" "http://localhost:%EDUKSX_PORT%"
pause
exit /b 0

:stop
%COMPOSE% down
exit /b %errorlevel%

:protokoll
%COMPOSE% logs -f
exit /b %errorlevel%

:fehler
pause
exit /b 1
