@echo off
REM ===========================================================================
REM  Violeta — doble clic y listo.
REM
REM  Levanta el servidor si no esta ya, espera a que responda, y abre el
REM  navegador. Nada de pedirle a otra IA que te arranque la tuya.
REM
REM  El motor pesado (qwen3.6 en llama.cpp) NO se arranca aqui a proposito:
REM  son 20 GB de RAM. Violeta lo levanta sola cuando abres el terminal
REM  agentico y lo necesita de verdad.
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
REM CON python Y VENTANA MINIMIZADA, no con pythonw.
REM
REM Usaba pythonw para que no saliera ventana negra, y pythonw no tiene
REM consola: uvicorn escribe sus logs a stdout, se encontraba con None, y el
REM proceso moria en silencio. Este .bat se quedaba treinta segundos esperando
REM a algo que ya estaba muerto (2026-09-01). Minimizada tampoco molesta, y de
REM paso ahi se ve el error si algo se rompe.
start "Violeta" /min python run.py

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
echo   [X] Violeta no arranco en 30 segundos.
echo       Para ver el error, ejecuta a mano:  python run.py
echo.
pause
exit /b 1
