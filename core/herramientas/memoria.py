"""La memoria como herramienta: buscar lo que no cabe en el prompt.

Verificado el 21-sep-2026: el bloque de memoria del prompt recorta (10 hechos,
8 preferencias, 5 proyectos) y `[MEMORY:search]` en el chat se ejecutaba
DESPUÉS de contestar. En modo agente no existía búsqueda ninguna: el modelo
sólo veía el recorte. Esta herramienta es la mitad del arreglo; la otra es la
segunda pasada del chat (core/agent.py), y las dos escriben las líneas con la
misma función para que el modelo lea lo mismo por los dos caminos.

LA DESCRIPCIÓN LLEVA LAS PALABRAS QUE USA ALFA —recuerdas, sabes de, te dije,
apunté— por la misma razón que `violeta_carpetas`: el 7 de septiembre el modelo
no encontró `tareas_ver` porque la descripción hablaba en nuestro idioma y no
en el suyo.
"""
from __future__ import annotations

from .base import Herramienta

ETIQUETA = {"fact": "hecho", "preference": "preferencia", "project": "proyecto",
            "skill": "habilidad", "learning": "observación", "episode": "sesión"}


def lineas_de_resultados(resultados: list) -> list[str]:
    """Una línea por resultado, igual para el agente y para la segunda pasada del chat."""
    out = []
    for r in resultados:
        d = r.get("data") or {}
        tipo = r.get("type", "?")
        t = ETIQUETA.get(tipo, tipo)
        if tipo in ("fact", "preference"):
            out.append(f"{t} · {d.get('key', '?')}: {d.get('value', '')}")
        elif tipo in ("project", "skill"):
            out.append(f"{t} · {d.get('name', '?')}: {d.get('description', '')}")
        elif tipo == "learning":
            out.append(f"{t} · {d.get('observation', '')}")
        elif tipo == "episode":
            out.append(f"{t} {str(d.get('timestamp', ''))[:10]} · {d.get('summary', '')}")
        else:
            out.append(f"{t} · {str(d)[:120]}")
    return out


class MemoriaBuscar(Herramienta):
    nombre = "memoria_buscar"
    descripcion = (
        "Busca en TU MEMORIA persistente sobre el usuario: hechos, preferencias, "
        "proyectos, habilidades, observaciones y sesiones pasadas. Úsala cuando te "
        "pregunten si recuerdas algo, qué sabes de algo, qué te dijeron o apuntaste "
        "otro día, o cuando el índice de tu memoria nombre una clave que no está en "
        "tu prompt. Es local e instantánea. Si no encuentra nada, dilo: no lo inventes.")
    args = {"consulta": "palabra o clave a buscar (por ejemplo: cumpleaños, proyecto, hecho_012)"}
    pide_permiso = False
    icono = "🧠"

    def ejecutar(self, args, cwd):
        consulta = str(args.get("consulta") or args.get("query") or args.get("clave") or "").strip()
        if not consulta:
            return {"success": False,
                    "error": "Falta la consulta: dime qué palabra o clave buscar en la memoria."}
        from ..memory import Memory
        resultados = Memory().search(consulta)
        return {"success": True, "consulta": consulta, "total": len(resultados),
                "resultados": resultados[:20]}

    def para_humano(self, args):
        # CON PUNTOS SI SE CORTA. Escrita esta misma manana con un `[:40]`
        # mudo, y a las tres horas se vio el efecto en la pantalla de Alfa: el
        # rotulo decia «lasagna hamburguesas pizza wafles comida» y el
        # resultado «...comidas menú dieta». Parecian dos busquedas distintas y
        # era UNA, cortada en el caracter cuarenta sin avisar. La regla del 15
        # de septiembre vale tambien para un rotulo de una linea.
        que = str(args.get("consulta") or args.get("query") or args.get("clave") or "")
        corto = que[:40] + ("…" if len(que) > 40 else "")
        return f"🧠 Buscar en la memoria: {corto}"

    def para_modelo(self, resultado, tope=1500):
        r = resultado.get("result", resultado)
        if not r.get("success"):
            return r.get("error", "falló")
        if not r.get("total"):
            return (f"No hay nada en la memoria sobre «{r.get('consulta')}». "
                    f"Si el usuario te lo cuenta ahora, guárdalo con [MEMORY:save].")
        lineas = lineas_de_resultados(r.get("resultados", []))
        return (f"En la memoria, sobre «{r.get('consulta')}» ({r.get('total')}):\n"
                + self.recorte(lineas, 12, "resultados", r.get("total", 0)))[:tope]

    def resumen(self, resultado):
        r = resultado.get("result", resultado)
        if not r.get("success"):
            return r.get("error", "falló")
        return f"{r.get('total', 0)} resultados para «{r.get('consulta', '?')}»"


TODAS = [MemoriaBuscar()]
