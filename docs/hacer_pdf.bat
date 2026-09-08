@echo off
REM ---------------------------------------------------------------------------
REM Convierte los HTML de docs/ en PDF sin anadir ni una dependencia.
REM
REM La regla 7 del SPEC son cinco dependencias: fastapi, uvicorn, requests,
REM pydantic y aiohttp. reportlab o weasyprint serian la sexta, y para dos
REM documentos no vale la pena. Edge ya esta en cualquier Windows 11 y sabe
REM imprimir a PDF en modo headless, asi que el PDF sale del mismo motor que
REM pinta la aplicacion: lo que se ve en pantalla es lo que sale en papel.
REM ---------------------------------------------------------------------------
setlocal
set EDGE=C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe
if not exist "%EDGE%" set EDGE=C:\Program Files\Microsoft\Edge\Application\msedge.exe
if not exist "%EDGE%" set EDGE=C:\Program Files\Google\Chrome\Application\chrome.exe

cd /d "%~dp0"
for %%F in (GUIA_VISUAL VISION_CELESTIA) do (
  if exist "%%F.html" (
    echo Generando %%F.pdf ...
    "%EDGE%" --headless=new --disable-gpu --no-pdf-header-footer ^
             --print-to-pdf="%~dp0%%F.pdf" "%~dp0%%F.html"
  )
)
echo Listo.
endlocal
