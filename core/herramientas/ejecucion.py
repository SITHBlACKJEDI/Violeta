"""Las tres herramientas que EJECUTAN algo o miran lo enchufado: shell, Python
y los servidores MCP.

Migradas el 2026-09-07 desde las cinco cadenas de `agent_mode.py` (SPEC §5.1),
último lote. MISMO COMPORTAMIENTO, MISMOS TEXTOS: lo que hacen vive en
`core/shell.py`, `core/codigo.py` y `core/mcp.py`; aquí solo cómo se declaran,
se muestran y se resumen.

Dos guardas se conservan tal cual porque son de seguridad, no de estilo:

- `shell_run` comprueba que el `cwd` esté DENTRO del sandbox antes de correr
  nada, y pasa `confirm=True` a `run_command`: la whitelist de comandos y el
  tope de tiempo son suyos. La descripción lleva la whitelist real, calculada
  del propio `ALLOWED_COMMANDS`, para que el modelo no adivine qué puede pedir.
- `python_run` acepta `codigo` o `code` porque el modelo escribe las dos, y
  el límite de tiempo entra como entero: un `"30"` de texto no es un límite.
"""
from __future__ import annotations

from ..shell import ALLOWED_COMMANDS
from .base import Herramienta


def _r(resultado: dict) -> dict:
    return resultado.get("result", resultado) if isinstance(resultado, dict) else {}


class ShellRun(Herramienta):
    nombre = "shell_run"
    descripcion = (f"Ejecuta un comando de shell. Whitelist: {sorted(ALLOWED_COMMANDS)}. "
                   f"NO usar rm/del/format.")
    args = {"command": "string (ej: 'git status', 'python script.py', 'pip list')",
            "cwd": "string opcional"}
    pide_permiso = True
    icono = "💻"

    def ejecutar(self, args, cwd):
        from ..filesystem import is_path_allowed
        from ..shell import run_command
        cmd = args.get("command", "")
        shell_cwd = args.get("cwd", cwd)
        if not is_path_allowed(shell_cwd):
            return {"success": False, "error": f"cwd fuera del sandbox: {shell_cwd}"}
        return run_command(cmd, shell_cwd, int(args.get("timeout", 30)), confirm=True)

    def para_humano(self, args):
        return f"💻 Shell: {args.get('command', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        out = (r.get("stdout") or "").strip()
        err = (r.get("stderr") or "").strip()
        msg = f"exit_code={r.get('exit_code', '?')}"
        if out:
            out_t = out if len(out) < tope else out[:tope] + "..."
            msg += f"\nSTDOUT:\n{out_t}"
        if err:
            err_t = err if len(err) < tope else err[:tope] + "..."
            msg += f"\nSTDERR:\n{err_t}"
        return msg or "(sin salida)"

    def resumen(self, resultado):
        # CUANDO FALLA, SE ENSEÑA EL ERROR. Esta linea decia solo `stdout`, y
        # el 2026-09-07 Alfa vio en su terminal `exit 129 · (sin salida)` para
        # un comando que habia devuelto 1.250 bytes de stderr explicando
        # exactamente que estaba mal. El error existia y se tiraba.
        r = _r(resultado)
        out = (r.get("stdout") or "").strip()
        err = (r.get("stderr") or "").strip()
        texto = out or err or "(sin salida)"
        if len(texto) > 200:
            texto = texto[:200] + "…"
        return f"exit {r.get('exit_code', '?')} · {texto.replace(chr(10), ' ')}"


class PythonRun(Herramienta):
    nombre = "python_run"
    descripcion = ("Escribe codigo Python y lo ejecuta. Para lo que "
                   "ninguna herramienta sabe hacer: calcular, contar, "
                   "ordenar, cruzar dos listas, convertir un formato, "
                   "leer un CSV. Antes de decir 'no puedo', mira si se "
                   "resuelve con cinco lineas de codigo.\n"
                   "La ULTIMA linea, si es una expresion, te devuelve su "
                   "valor sin necesidad de print: escribe "
                   "'sum(d)/len(d)' y ya. Si falla, te vuelve la traza "
                   "entera para que corrijas y lo intentes otra vez.")
    args = {"codigo": "el codigo Python, tal cual",
            "limite": "segundos opcional (30 por defecto)"}
    pide_permiso = True
    icono = "🐍"

    def ejecutar(self, args, cwd):
        from ..codigo import ejecutar
        return ejecutar(args.get("codigo") or args.get("code") or "",
                        cwd=cwd, limite=int(args.get("limite", 30)))

    def para_humano(self, args):
        primera = (args.get("codigo") or args.get("code") or "").strip().split("\n")[0]
        return f"🐍 Ejecutar Python: {primera[:70]}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        trozos = []
        if r.get("salida"):
            trozos.append(r["salida"])
        if r.get("valor") is not None:
            trozos.append(f"= {r['valor']}")
        if r.get("aviso"):
            trozos.append(f"(aviso) {r['aviso']}")
        return "\n".join(trozos) if trozos else "El codigo corrio sin dar salida."

    def resumen(self, resultado):
        r = _r(resultado)
        if r.get("valor") is not None:
            return f"= {str(r['valor'])[:100]}"
        salida = (r.get("salida") or "").replace("\n", " ")
        return salida[:100] if salida else "sin salida"


class McpServidores(Herramienta):
    nombre = "mcp_servidores"
    descripcion = ("Que servidores MCP tienes enchufados y que "
                   "herramientas te dan. Usala si te preguntan de que "
                   "eres capaz, o si buscas una herramienta y no la "
                   "encuentras entre las tuyas.")
    args = {}
    icono = "🔌"

    def ejecutar(self, args, cwd):
        from ..mcp import estado
        return {"success": True, **estado()}

    def para_humano(self, args):
        return "🔌 Ver que tiene enchufado por MCP"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        srv = r.get("servidores", [])
        if not srv:
            return ("No hay ningun servidor MCP enchufado. Se declaran en "
                    "data/mcp.json.")
        lineas = [f"{r.get('activos', 0)} de {r.get('declarados', 0)} servidores "
                  f"MCP activos, {r.get('herramientas_totales', 0)} herramientas "
                  f"prestadas:"]
        for x in srv:
            if x["vivo"]:
                lineas.append(f"  {x['servidor']}: {x['cuantas']} — "
                              + ", ".join(x["herramientas"][:12]))
            else:
                lineas.append(f"  {x['servidor']}: CAIDO ({x['error'][:80]})")
        return "\n".join(lineas)

    def resumen(self, resultado):
        r = _r(resultado)
        return (f"{r.get('activos', 0)} servidores MCP, "
                f"{r.get('herramientas_totales', 0)} herramientas")


TODAS = [ShellRun(), PythonRun(), McpServidores()]
