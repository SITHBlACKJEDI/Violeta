"""La herramienta con la que Violeta se consulta a sí misma.

`violeta_que_tengo(tema)` devuelve el detalle de lo que es —botones,
endpoints, herramientas, dependencias, reglas, modelos, estructura— LEÍDO del
repo en ese momento, nunca escrito a mano. Ver core/autoconocimiento.py, donde
está el porqué (la noche en que recomendó nueve dependencias nuevas).

No va en el prompt: son cientos de líneas. Va detrás de una herramienta que el
agente llama cuando alguien le pregunta por ella, que es una vez al mes y no en
cada mensaje.
"""
from __future__ import annotations

from .base import Herramienta


class VioletaQueTengo(Herramienta):
    nombre = "violeta_que_tengo"
    descripcion = ("Consulta QUE TIENES tu misma, leido de tu propio codigo: "
                   "botones, vistas, endpoints, herramientas, dependencias, "
                   "modelos, reglas o estructura. Usala SIEMPRE que te pregunten "
                   "por ti, por tu interfaz o por que podrias tener: nunca lo "
                   "supongas ni lo copies de otras aplicaciones.")
    args = {"tema": "uno de: dependencias, botones, vistas, endpoints, "
                    "herramientas, modelos, reglas, estructura, todo"}
    icono = "🪞"

    def ejecutar(self, args, cwd):
        from ..autoconocimiento import consultar, TEMAS
        tema = str(args.get("tema") or "todo").strip().lower()
        if tema not in TEMAS:
            return {"success": False,
                    "error": f"Tema desconocido: '{tema}'. Vale: {', '.join(TEMAS)}."}
        return {"success": True, "tema": tema, "detalle": consultar(tema)}

    def para_humano(self, args):
        return f"🪞 Mirarse: {args.get('tema', 'todo')}"

    def para_modelo(self, resultado, tope=4000):
        r = resultado.get("result", resultado)
        return str(r.get("detalle") or r.get("error") or "")[:tope]

    def resumen(self, resultado):
        r = resultado.get("result", resultado)
        return f"tema: {r.get('tema', '?')}" if r.get("success") else r.get("error", "falló")


TODAS = [VioletaQueTengo()]
