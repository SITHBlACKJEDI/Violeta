# Saca los datos personales de Alfa del HISTORIAL de git, no solo del presente.
#
# Version de PowerShell, porque la de bash no le funciono a Alfa y ahora se por
# que: en PowerShell, `bash` resuelve a C:\WINDOWS\system32\bash.exe, que es el
# de WSL (Linux) y no el de Git. Ahi dentro C:\AI\ESCARLATIA es
# /mnt/c/AI/ESCARLATIA y puede que ni haya git instalado.
#
# QUE HACE. Dejar de rastrear los archivos --que ya esta hecho-- arregla el
# presente. El historial sigue teniendolos: `git show <commit>:data/memory...`
# los saca igual. Esto reescribe los 104 commits para que no esten.
#
# YA NO ES URGENTE: el repositorio esta en privado desde hoy, asi que nadie de
# fuera puede leerlos. Esto importa si algun dia lo vuelves publico, o si le
# das acceso a alguien --un socio, un comprador mirando el codigo--.
#
# COMO SE USA. Abre PowerShell, y:
#
#     cd C:\AI\ESCARLATIA
#     .\limpiar_historial.ps1
#
# Si Windows se queja de que no ejecuta scripts, esa vez usa:
#
#     powershell -ExecutionPolicy Bypass -File .\limpiar_historial.ps1

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

Write-Host ""
Write-Host "  LIMPIAR EL HISTORIAL DE GIT" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Carpeta:  $PSScriptRoot"
try { Write-Host "  Repo:     $(git remote get-url origin)" } catch { Write-Host "  Repo:     (sin remoto)" }
Write-Host "  Commits:  $(git rev-list --all --count)"
Write-Host "  Autores:  $((git log --all --format='%an' | Sort-Object -Unique) -join ', ')"
Write-Host ""
Write-Host "  Esto REESCRIBE el historial y despues hace falta un push forzado." -ForegroundColor Yellow
Write-Host ""

$ok = Read-Host "  Para seguir escribe SI (en mayusculas)"
if ($ok -ne "SI") { Write-Host "  Cancelado. No se ha tocado nada."; exit 1 }

# Una copia entera del repo antes de tocar nada. Reescribir historial sin red
# de seguridad no se hace.
$copia = Join-Path (Split-Path $PSScriptRoot -Parent) ("Escarlatia-copia-" + (Get-Date -Format "yyyyMMdd_HHmmss"))
Write-Host ""
Write-Host "  Copiando el repo entero a $copia ..."
Copy-Item -Path $PSScriptRoot -Destination $copia -Recurse -Force
Write-Host "  Copia hecha." -ForegroundColor Green

# git-filter-repo es la herramienta buena, pero es un paquete de pip que puede
# no estar. filter-branch viene con git y hace el trabajo; es lento --minutos
# con 104 commits-- y a cambio no hay nada que instalar.
Write-Host ""
$tieneFilterRepo = $null -ne (Get-Command git-filter-repo -ErrorAction SilentlyContinue)

if ($tieneFilterRepo) {
    Write-Host "  Usando git-filter-repo..."
    git filter-repo --path data/ --invert-paths --force
} else {
    Write-Host "  Usando git filter-branch. Tarda unos minutos; no cierres la ventana." -ForegroundColor Yellow
    $env:FILTER_BRANCH_SQUELCH_WARNING = "1"
    git filter-branch --force --index-filter "git rm -r --cached --ignore-unmatch data/" --prune-empty --tag-name-filter cat -- --all

    # filter-branch deja las referencias viejas apuntando a los commits
    # originales: sin esto los datos siguen ahi y `git gc` no los tira.
    Write-Host "  Borrando las referencias viejas..."
    if (Test-Path ".git\refs\original") { Remove-Item -Recurse -Force ".git\refs\original" }
    git reflog expire --expire=now --all
    git gc --prune=now --aggressive
}

Write-Host ""
Write-Host "  Comprobando que no queda nada de data/ en el historial..."
$quedan = git log --all --diff-filter=A --name-only --format="" | Where-Object { $_ -like "data/*" } | Sort-Object -Unique

if ($quedan) {
    Write-Host "  ATENCION: todavia hay rutas de data/ en el historial:" -ForegroundColor Red
    $quedan | Select-Object -First 10 | ForEach-Object { Write-Host "      $_" }
    Write-Host "  El repo original esta intacto en $copia"
    exit 1
}

Write-Host "  Limpio: ni un archivo de data/ en el historial." -ForegroundColor Green
Write-Host ""
Write-Host "  FALTA SUBIRLO. Esto reescribe lo que hay en GitHub:" -ForegroundColor Cyan
Write-Host "      git push --force --all"
Write-Host "      git push --force --tags"
Write-Host ""
Write-Host "  Si algo sale mal, el repo entero de antes esta en:"
Write-Host "      $copia"
Write-Host ""
