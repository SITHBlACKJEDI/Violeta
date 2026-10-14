"""Shell seguro para Violeta — whitelist de comandos, cwd confinado, timeout.

NO usa `shell=True` para evitar inyección. Comandos se parsean por tokens.
Operaciones destructivas fuera de la whitelist requieren confirmación.
"""
from __future__ import annotations

import os
import subprocess
import shlex
import sys
from pathlib import Path
from typing import List, Optional

from .filesystem import is_path_allowed, _normalize


# Whitelist de comandos permitidos (primer token)
# Solo comandos que existen como ejecutables en Windows
ALLOWED_COMMANDS = {
    # sistema info
    "whoami", "hostname", "systeminfo",
    # python (ejecutar scripts)
    "python", "pip",
    # git (lectura y operaciones comunes)
    "git",
    # curl para red (con timeout corto)
    "curl",
    # fc (comparar archivos)
    "fc",
    # find/findstr (busqueda)
    "find", "findstr",
    # tree (estructura de directorios)
    "tree",
    # where (buscar ejecutables)
    "where",
    # more (paginador)
    "more",
    # mkdir (crear directorio)
    "mkdir",
}

# Comandos explícitamente prohibidos
FORBIDDEN_COMMANDS = {
    "rm", "del", "format", "rd", "rmdir",  # borrado -> forzar via filesystem
    "shutdown", "restart", "taskkill", "taskkill",  # sistema
    "reg", "regedit", "net", "sc",  # sistema/configuración
    "powershell", "pwsh",  # demasiado poder
    "cmd", "bash", "sh",  # shells anidados
}

# Timeout máximo
DEFAULT_TIMEOUT = 30
MAX_TIMEOUT = 300


def parse_command(cmd_str: str) -> List[str]:
    """Parte el comando en tokens: sin comillas, y con las barras intactas.

    AQUÍ HABÍA UN FALLO QUE PARECÍA UN ÉXITO, hasta el 15 de septiembre de 2026.

    Estaba `shlex.split(cmd_str, posix=(sys.platform != "win32"))`, o sea
    `posix=False` en Windows. Esa mitad es un instinto correcto: con
    `posix=True` la barra invertida es un escape y `C:\\Users\\Alfa` llega
    destrozado. Pero `posix=False` **deja las comillas pegadas al token**:

        python -c "import os; print(2+2)"
          posix=False  ->  ['python', '-c', '"import os; print(2+2)"']

    Python recibe entonces `"import os; print(2+2)"` —con las comillas— que es
    una cadena literal perfectamente válida. La evalúa, no imprime nada, y
    **devuelve exit 0**. No hay error, no hay aviso: sale bien y no hace nada.

    Lo encontró Alfa el 15 de septiembre mirando una tanda del agente. Violeta
    intentó `python -c "..."`, le salió un error de sintaxis raro, y dedujo
    —razonablemente y en falso— que la culpa era de las barras de Windows. La
    culpa era de esta línea, y lleva aquí desde el principio: **cualquier
    comando con un argumento entrecomillado estaba roto**, incluidos
    `git commit -m "..."` y `findstr "dos palabras"`.

    Se arregla pidiendo las dos cosas por separado, que se puede: `posix=True`
    quita las comillas, y `escape = ''` hace que la barra invertida sea un
    carácter más. Probado con los cinco casos que importan aquí.
    """
    lex = shlex.shlex(cmd_str, posix=True)
    lex.whitespace_split = True
    lex.escape = ""
    return list(lex)


def is_command_allowed(tokens: List[str]) -> bool:
    """Verifica si el primer token está en la whitelist."""
    if not tokens:
        return False
    cmd = tokens[0].lower()
    base = cmd.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    if base in FORBIDDEN_COMMANDS:
        return False
    if base not in ALLOWED_COMMANDS:
        return False
    return True


def run_command(cmd_str: str, cwd: Optional[str] = None, timeout: int = DEFAULT_TIMEOUT,
                confirm: bool = False) -> dict:
    """Ejecuta un comando de forma segura.

    - Requiere que el comando esté en la whitelist
    - cwd confinado a paths del sandbox si se especifica
    - timeout máximo de 5 minutos
    - Operaciones marcadas requieren confirm=True
    """
    if not cmd_str or not cmd_str.strip():
        return {"success": False, "error": "Comando vacío"}

    try:
        tokens = parse_command(cmd_str)
    except ValueError as e:
        return {"success": False, "error": f"Error de parseo: {e}"}

    if not tokens:
        return {"success": False, "error": "Comando vacío tras parseo"}

    if not is_command_allowed(tokens):
        cmd = tokens[0]
        return {
            "success": False,
            "error": f"Comando no permitido: '{cmd}'. Whitelist: {sorted(ALLOWED_COMMANDS)}",
        }

    # cwd seguro
    if cwd:
        if not is_path_allowed(cwd):
            return {"success": False, "error": f"cwd fuera del sandbox: {cwd}"}
        work_dir = str(_normalize(cwd))
    else:
        work_dir = os.getcwd()

    # Timeout
    timeout = min(max(1, timeout), MAX_TIMEOUT)

    # Comandos que requieren confirmación adicional
    sensitive_commands = {"git", "pip", "curl", "mkdir", "touch"}
    needs_confirm = tokens[0].lower().rsplit("/", 1)[-1].rsplit("\\", 1)[-1] in sensitive_commands
    if needs_confirm and not confirm:
        return {
            "success": False,
            "needs_confirmation": True,
            "error": f"Comando sensible '{tokens[0]}'. Pasa confirm=true para ejecutar.",
        }

    try:
        result = subprocess.run(
            tokens,
            cwd=work_dir,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,  # CRÍTICO: no shell injection
            encoding="utf-8",
            errors="replace",
            # SIN VENTANA. En Windows abre una consola aunque se capture la
            # salida, y le roba el foco a Alfa mientras escribe en otra
            # pantalla. Ver tests/test_sin_ventanitas_negras.py.
            creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
        )
        return {
            "success": True,
            "command": " ".join(tokens),
            "cwd": work_dir,
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "stdout_truncated": len(result.stdout) > 50_000,
            "stderr_truncated": len(result.stderr) > 50_000,
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": f"Timeout ({timeout}s) ejecutando: {' '.join(tokens)}"}
    except FileNotFoundError:
        return {"success": False, "error": f"Comando no encontrado en PATH: {tokens[0]}"}
    except PermissionError as e:
        return {"success": False, "error": f"Permiso denegado: {e}"}
    except Exception as e:
        return {"success": False, "error": str(e)}
