"""Un servidor MCP mínimo, para probar el cliente sin depender de nadie.

Probar MCP contra un servidor de internet mide dos cosas a la vez: si el
cliente funciona, y si hoy hay red y npm está de buenas. Cuando falla no sabes
cuál de las dos. Esto es un servidor de verdad —habla el protocolo entero— pero
vive aquí, arranca en milisegundos y hace siempre lo mismo.

Tres herramientas, elegidas para cubrir los tres finales posibles:

    eco       devuelve lo que le des          -> el camino feliz
    sumar     con argumentos de tipo numero   -> que los tipos lleguen bien
    romper    contesta isError                -> que un fallo suyo se note

No se ejecuta a mano: lo lanza `tests/test_mcp.py`.
"""
import json
import sys

HERRAMIENTAS = [
    {
        "name": "eco",
        "description": "Devuelve el mismo texto que le das.",
        "inputSchema": {
            "type": "object",
            "properties": {"texto": {"type": "string",
                                     "description": "lo que hay que repetir"}},
            "required": ["texto"],
        },
    },
    {
        "name": "sumar",
        "description": "Suma dos numeros.",
        "inputSchema": {
            "type": "object",
            "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
            "required": ["a", "b"],
        },
    },
    {
        "name": "romper",
        "description": "Falla siempre, a proposito.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def responder(ident, resultado):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": ident,
                                 "result": resultado}) + "\n")
    sys.stdout.flush()


def error(ident, mensaje, codigo=-32603):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": ident,
                                 "error": {"code": codigo,
                                           "message": mensaje}}) + "\n")
    sys.stdout.flush()


def texto(t, es_error=False):
    return {"content": [{"type": "text", "text": t}], "isError": es_error}


def main():
    for linea in sys.stdin:
        linea = linea.strip()
        if not linea:
            continue
        try:
            msg = json.loads(linea)
        except Exception:
            continue

        metodo, ident, params = (msg.get("method"), msg.get("id"),
                                 msg.get("params") or {})
        if ident is None:
            continue                      # una notificacion; no se contesta

        if metodo == "initialize":
            responder(ident, {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "servidor-de-prueba", "version": "1.0"},
            })
        elif metodo == "tools/list":
            responder(ident, {"tools": HERRAMIENTAS})
        elif metodo == "tools/call":
            nombre = params.get("name")
            args = params.get("arguments") or {}
            if nombre == "eco":
                responder(ident, texto(str(args.get("texto", ""))))
            elif nombre == "sumar":
                try:
                    responder(ident, texto(str(float(args["a"]) + float(args["b"]))))
                except Exception as e:
                    responder(ident, texto(f"argumentos malos: {e}", True))
            elif nombre == "romper":
                responder(ident, texto("me han pedido que falle", True))
            else:
                error(ident, f"no existe la herramienta '{nombre}'", -32602)
        else:
            error(ident, f"metodo no soportado: {metodo}", -32601)


if __name__ == "__main__":
    main()
