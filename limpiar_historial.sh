#!/usr/bin/env bash
# Saca los datos personales de Alfa del HISTORIAL de git, no solo del presente.
#
# El 2026-09-02, preparando la venta, se encontró esto: el repositorio era
# PÚBLICO y en `data/` estaba el nombre legal completo de Alfa, su hardware,
# su profesión y sus notas. Ocho commits de `biblioteca.json`.
#
# Dejar de rastrear los archivos —que ya está hecho— arregla el presente. El
# historial sigue teniéndolos: `git show <commit>:data/memory.backup...json`
# los saca igual. Para quitarlos hay que reescribir los 104 commits.
#
# ESTO REESCRIBE EL HISTORIAL Y OBLIGA A UN PUSH FORZADO. Por eso va en un
# script aparte y no lo ejecuté yo: es la clase de cosa que se decide, no que
# se hereda de un asistente. En este repo el riesgo es bajo —un solo autor,
# sin colaboradores, sin forks— pero la decisión sigue siendo de Alfa.
#
#     bash limpiar_historial.sh
#
# ANTES: pon el repositorio en PRIVADO. Reescribir el historial de un repo
# público no borra lo que ya se llevó quien lo clonara; privado primero corta
# la hemorragia, y esto limpia lo que quede.

set -euo pipefail
cd "$(dirname "$0")"

echo
echo "  Repositorio: $(git remote get-url origin 2>/dev/null || echo 'sin remoto')"
echo "  Commits a reescribir: $(git rev-list --all --count)"
echo "  Autores: $(git log --all --format='%an' | sort -u | tr '\n' ' ')"
echo
read -r -p "  Esto reescribe el historial y necesitara push --force. Seguir? (escribe SI) " ok
[ "$ok" = "SI" ] || { echo "  Cancelado."; exit 1; }

# Una copia entera del repo antes de tocar nada. Reescribir historial sin red
# de seguridad no se hace.
COPIA="../Escarlatia-copia-$(date +%Y%m%d_%H%M%S)"
echo "  Copia de seguridad en $COPIA ..."
cp -r . "$COPIA"
echo "  Hecha."

# git-filter-repo es la herramienta buena, pero es un paquete de pip que
# puede no estar. filter-branch viene con git y hace el trabajo; es lento
# —minutos con 104 commits— y a cambio no hay nada que instalar.
if command -v git-filter-repo >/dev/null 2>&1; then
    echo "  Usando git-filter-repo..."
    git filter-repo --path data/ --invert-paths --force
else
    echo "  Usando git filter-branch (mas lento; git-filter-repo no esta)..."
    FILTER_BRANCH_SQUELCH_WARNING=1 git filter-branch --force \
        --index-filter 'git rm -r --cached --ignore-unmatch data/' \
        --prune-empty --tag-name-filter cat -- --all

    # filter-branch deja las referencias viejas apuntando a los commits
    # originales: sin esto, los datos siguen ahi y `git gc` no los tira.
    rm -rf .git/refs/original
    git reflog expire --expire=now --all
    git gc --prune=now --aggressive
fi

echo
echo "  Comprobando que no queda nada:"
if git log --all --diff-filter=A --name-only --format="" | grep -q "^data/"; then
    echo "  ATENCION: todavia hay rutas data/ en el historial."
    git log --all --diff-filter=A --name-only --format="" | grep "^data/" | sort -u | head
    exit 1
fi
echo "  Limpio: ni un archivo de data/ en el historial."
echo
echo "  Falta subirlo (esto reescribe lo que hay en GitHub):"
echo "      git push --force --all"
echo "      git push --force --tags"
echo
echo "  Si algo sale mal, el repo entero esta en $COPIA"
