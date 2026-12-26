@echo off
rem Anwendung im lokalen Docker bauen und starten (Windows, #328). Doppelklick genuegt.
rem   start-docker.bat             Image bauen, starten, Browser oeffnen (auch nach Aenderungen am Code)
rem   start-docker.bat stop        beenden
rem   start-docker.bat protokoll   Meldungen der Anwendung zeigen (Ctrl+C beendet nur die Anzeige)
rem Der Ablauf steht in docker\lokal.sh und laeuft in der Git Bash (kommt mit Git fuer Windows, #346).
rem Neusten Stand holen und Container ersetzen: docker-aktualisieren.bat
rem Anderer Port: vorher "set EDUKSX_PORT=8097"
setlocal
chcp 65001 >nul
cd /d "%~dp0"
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

rem Git Bash ueber den Ordner von Git suchen: "bash" allein waere unter Windows oft WSL.
set "GITBASH="
for /f "delims=" %%i in ('git --exec-path 2^>nul') do set "GITBASH=%%~fi\..\..\..\bin\bash.exe"
if not defined GITBASH goto :kein_git
if not exist "%GITBASH%" goto :kein_git

"%GITBASH%" docker/lokal.sh --ohne-pull
if errorlevel 1 (
  echo.
  echo Meldungen der Anwendung zeigt: .\start-docker.bat protokoll
  echo Ist der Port besetzt, zuerst "set EDUKSX_PORT=8097" eingeben und erneut starten.
  goto :fehler
)
echo Beenden: .\start-docker.bat stop
for /f "tokens=2 delims=:" %%p in ('docker port eduksx-connectors 8080') do start "" "http://localhost:%%p"
pause
exit /b 0

:stop
%COMPOSE% down
exit /b %errorlevel%

:protokoll
%COMPOSE% logs -f
exit /b %errorlevel%

:kein_git
echo Git Bash fehlt. Bitte Git fuer Windows installieren: https://git-scm.com/download/win

:fehler
pause
exit /b 1
