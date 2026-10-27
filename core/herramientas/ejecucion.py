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


def _dejar_rastro(que: str, texto: str, cwd: str) -> list:
    """Anota en la bitacora que se ejecuto un proceso real, y si sale del sandbox.

    ESTA ES LA OTRA MITAD DE LA OPCION C, la que Alfa eligio el 7 de septiembre
    de 2026. La primera mitad es que las carpetas sean suyas y editables; esta
    es que nada pase sin dejar huella.

    Se anota SIEMPRE, no solo cuando parece que sale. Y el motivo importa: un
    interprete de Python de proposito general no se puede vigilar leyendo el
    codigo —`os.environ['SystemRoot']` no contiene ninguna ruta que encontrar—
    asi que un registro que solo apunte lo que detecta seria un registro con
    agujeros del tamano exacto de lo que hay que vigilar. Registrar todo es
    aburrido y es completo.

    `rutas_fuera` es un extra HEURISTICO encima: pilla el caso normal, que es
    que el modelo escriba la ruta tal cual, y sirve para que Alfa lo vea en el
    Banco con su color en vez de enterarse leyendo la bitacora. No es una
    garantia y no se presenta como tal.

    Nunca lanza: una bitacora rota no puede tumbar aquello que registraba.
    """
    fuera = []
    try:
        from ..carpetas import rutas_fuera
        fuera = rutas_fuera(texto)
    except Exception:
        pass
    try:
        from ..bitacora import anotar
        corto = (texto or "").strip().replace("\n", " ")[:200]
        if fuera:
            anotar(f"{que} fuera de tus carpetas",
                   causa=f"{corto} | fuera: {', '.join(fuera[:4])}",
                   donde="sandbox")
        else:
            anotar(f"{que} (proceso real)", causa=corto, donde="ejecucion")
    except Exception:
        pass
    return fuera


class ShellRun(Herramienta):
    # AQUI NO HAY SHELL, Y HAY QUE DECIRLO.
    #
    # Pedido en la ficha de integracion de Flint (27 de octubre de 2026,
    # trampa 1): «si Violeta expone una herramienta de shell, dile en su
    # descripcion que shell es y que estilo de ruta usar». Alli Flint emitio
    # `mkdir -p "C:\\AI\\..."` contra un bash, las barras se comieron como
    # escapes, y creo una carpeta con el nombre pegado. Razono bien y eligio
    # bien: lo que le faltaba era saber contra que ejecutaba.
    #
    # En Violeta el caso es OTRO y por eso no vale copiar aquella frase:
    # `core/shell.py` NO usa `shell=True` --a proposito, contra inyeccion--,
    # parte el comando en tokens y lanza el programa directo. O sea que no
    # hay bash NI cmd interpretando nada: las barras invertidas llegan
    # intactas, y las tuberias, los `>` y los `&&` no existen.
    #
    # Comprobado ejecutandolo: `echo hola` no esta permitido, `bash -c ls`
    # esta bloqueado, y `mkdir` pide confirmacion.
    nombre = "shell_run"
    descripcion = (
        f"Ejecuta UN programa. Whitelist: {sorted(ALLOWED_COMMANDS)}. "
        f"NO es bash ni cmd: el comando se parte en tokens y se lanza el "
        f"programa directamente, asi que NO funcionan las tuberias (|), las "
        f"redirecciones (> >>), el encadenado (&& ;) ni las variables ($VAR, "
        f"%VAR%). Un comando por llamada. Las rutas de Windows van tal cual "
        f"--C:/AI/x o C:\\AI\\x, las dos valen-- porque aqui nadie interpreta "
        f"las barras invertidas. Para todo lo demas usa python_run. "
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
        fuera = _dejar_rastro("Comando de shell", f"{cmd} @ {shell_cwd}", cwd)
        r = run_command(cmd, shell_cwd, int(args.get("timeout", 30)), confirm=True)
        if fuera and isinstance(r, dict):
            r["fuera_del_sandbox"] = fuera
        return r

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
        fuera = r.get("fuera_del_sandbox")
        prefijo = f"⚠ fuera de tus carpetas: {fuera[0]} · " if fuera else ""
        return (prefijo + f"exit {r.get('exit_code', '?')} · "
                + texto.replace(chr(10), " "))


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
        codigo = args.get("codigo") or args.get("code") or ""
        fuera = _dejar_rastro("Codigo Python", codigo, cwd)
        r = ejecutar(codigo, cwd=cwd, limite=int(args.get("limite", 30)))
        if fuera and isinstance(r, dict):
            r["fuera_del_sandbox"] = fuera
        return r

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
        # Si salio de las carpetas de Alfa, eso va PRIMERO. Es lo unico del
        # resumen que puede hacerle cambiar de opinion sobre lo que aprobo.
        fuera = r.get("fuera_del_sandbox")
        prefijo = f"⚠ fuera de tus carpetas: {fuera[0]} · " if fuera else ""
        if r.get("valor") is not None:
            return prefijo + f"= {str(r['valor'])[:100]}"
        salida = (r.get("salida") or "").replace("\n", " ")
        return prefijo + (salida[:100] if salida else "sin salida")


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
