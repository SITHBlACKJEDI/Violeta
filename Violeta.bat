@echo off
REM ===========================================================================
REM  Violeta — doble clic y listo.
REM
REM  Levanta el servidor si no esta ya, espera a que responda, y abre el
REM  navegador. Nada de pedirle a otra IA que te arranque la tuya.
REM
REM  El motor de llama.cpp lo levanta VIOLETA al arrancar, en segundo plano.
REM  Aqui no se toca. Antes decia que no se arrancaba "porque son 20 GB", y
REM  con un servidor de un modelo era verdad; con el router de llama.cpp el
REM  servidor abre en menos de un segundo y con cero modelos dentro. Los 20 GB
REM  se pagan en el primer mensaje, no al abrir.
REM ===========================================================================
setlocal
cd /d "%~dp0"

echo.
echo   VIOLETA
echo   ---------------------------------------------
echo.

REM Ollama es un proceso del sistema; si no esta, avisamos pero seguimos:
REM el chat puede funcionar con otro backend.
curl -s -o nul --max-time 2 http://localhost:11434/api/tags
if errorlevel 1 (
    echo   [ ] Ollama no responde. Intento arrancarlo...
    start "" /b ollama serve >nul 2>&1
) else (
    echo   [OK] Ollama en marcha
)

REM Si Violeta ya esta escuchando, no lanzamos otra.
curl -s -o nul --max-time 2 http://127.0.0.1:8000/api/health
if not errorlevel 1 (
    echo   [OK] Violeta ya estaba en marcha
    goto abrir
)

echo   [..] Arrancando Violeta...
REM SIN VENTANA cuando funciona, CON ventana cuando falla.
REM
REM pythonw no tiene consola, y uvicorn escribia sus logs a un stdout que era
REM None: el proceso moria en silencio y este .bat esperaba treinta segundos a
REM algo ya muerto (2026-09-01). Arreglado en run.py, pythonw funciona y no
REM deja ventana en la barra.
REM
REM Si no responde, se reintenta con python VISIBLE: sin ventana no hay donde
REM ver el error, y fue justo lo que hizo falta para diagnosticar esto.
start "" /b pythonw run.py

REM Esperar a que responda, hasta 30 segundos.
set /a intentos=0
:esperar
set /a intentos+=1
if %intentos% gtr 30 goto fallo
timeout /t 1 /nobreak >nul
curl -s -o nul --max-time 2 http://127.0.0.1:8000/api/health
if errorlevel 1 goto esperar
echo   [OK] Violeta responde

:abrir
echo.
echo   Abriendo http://127.0.0.1:8000
start "" http://127.0.0.1:8000
timeout /t 2 /nobreak >nul
exit /b 0

:fallo
echo.
echo   [ ] No respondio en 30 segundos. Lo abro con ventana para ver el error.
echo.
start "Violeta (error)" python run.py
timeout /t 8 /nobreak >nul
curl -s -o nul --max-time 3 http://127.0.0.1:8000/api/health
if not errorlevel 1 (
    echo   [OK] Ahora si. Abriendo...
    start "" http://127.0.0.1:8000
    exit /b 0
)
echo.
echo   [X] Violeta no arranca. El error esta en la ventana "Violeta (error)"
echo       y tambien en:  data\servidor.log
echo.
pause
exit /b 1
