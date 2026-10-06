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
            "skill": "habilidad", "learning": "observación", "episode": "sesión",
            "daily_log": "diario"}


def _de(periodo: str) -> str:
    """«Del 21 de septiembre». La contraccion, que el castellano exige.

    `fechas.legible()` devuelve «el 21 de septiembre» o «del 14 al 20», que se
    leen bien sueltos. Pegarles «De » delante daba «De el 21 de septiembre» y
    «De del 14 al 20», que salieron tal cual en la primera prueba contra la
    memoria real. Una frase mal construida en cada respuesta es de las cosas
    que hacen que una asistente suene a maquina.
    """
    p = (periodo or "").strip()
    for prefijo in ("del ", "el "):
        if p.lower().startswith(prefijo):
            return "Del " + p[len(prefijo):]
    return "De " + p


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
        elif tipo == "daily_log":
            # SIN EL DICCIONARIO CRUDO. Al consultar por fecha el 24-sep
            # salia «daily_log · {'entry': ..., 'category': ...}»: el modelo
            # lee eso y puede enseñarselo a Alfa con llaves y comillas, que es
            # una fuga de implementacion en mitad de una conversacion.
            out.append(f"{t} · {d.get('entry', '')}")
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
        "tu prompt.\n"
        "PUEDES PREGUNTAR POR DÍAS con `cuando`: «ayer», «el martes», «esta "
        "semana», «la semana pasada», «los ultimos 3 dias» o una fecha. Úsalo "
        "SIEMPRE que te pregunten qué pasó, qué hicisteis o qué aprendiste un "
        "día concreto. Los dos argumentos se combinan: `consulta` para el tema "
        "y `cuando` para el periodo.\n"
        "Es local e instantánea. Si no encuentra nada, dilo: no lo inventes.")
    args = {"consulta": "palabra o clave a buscar (por ejemplo: cumpleaños, proyecto, hecho_012)",
            "cuando": "periodo del pasado: ayer, el martes, esta semana, 2026-09-21"}
    pide_permiso = False
    icono = "🧠"

    # EL RELOJ, PARA PODER CLAVARLO. `por_fecha` ya aceptaba `ahora` y la
    # herramienta no, asi que las pruebas que entran POR AQUI tenian que usar
    # el reloj de verdad: sembraban el martes 22 de septiembre y preguntaban
    # «el martes». Funcionaron esa semana y empezaron a fallar la siguiente,
    # cuando «el martes» paso a ser el 29 y alli no habia nada. Cinco rojos el
    # 5 de octubre por esto. El codigo nunca estuvo mal; la prueba dependia
    # del dia en que se corriera, que es la forma mas cara de mentir.
    ahora = None

    def ejecutar(self, args, cwd):
        consulta = str(args.get("consulta") or args.get("query") or args.get("clave") or "").strip()
        cuando = str(args.get("cuando") or args.get("fecha") or args.get("periodo") or "").strip()
        from ..memory import Memory
        # CON PERIODO manda `por_fecha`, que mira la marca de tiempo de todas
        # las categorias; `search()` solo mira los textos y por eso
        # «2026-09-21» le devolvia cero con entradas de ese dia.
        if cuando:
            r = Memory().por_fecha(cuando, consulta=consulta, ahora=self.ahora)
            if not r.get("success"):
                return r
            return {**r, "resultados": r["resultados"][:20]}
        if not consulta:
            return {"success": False,
                    "error": ("Falta la consulta: dime qué palabra buscar, o "
                              "`cuando` si quieres lo de un día concreto.")}
        resultados = Memory().search(consulta)
        return {"success": True, "consulta": consulta, "total": len(resultados),
                "resultados": resultados[:20]}

    def para_humano(self, args):
        cuando = str(args.get("cuando") or args.get("fecha") or "").strip()
        if cuando:
            tema = str(args.get("consulta") or "").strip()
            return (f"🧠 Recordar {cuando}" + (f" · {tema[:30]}" if tema else ""))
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
        periodo = r.get("periodo")
        if not r.get("total"):
            # SE NOMBRA EL PERIODO al decir que no hay nada. Sin eso, «no hay
            # nada» no distingue «ese dia no paso nada» de «entendi otro dia».
            if periodo:
                return (f"No hay nada guardado {_de(periodo).lower()}. No te lo "
                        f"inventes: si el usuario esperaba algo de ese día, "
                        f"díselo así.")
            return (f"No hay nada en la memoria sobre «{r.get('consulta')}». "
                    f"Si el usuario te lo cuenta ahora, guárdalo con [MEMORY:save].")
        lineas = lineas_de_resultados(r.get("resultados", []))
        if periodo:
            tema = r.get("consulta")
            cab = (_de(periodo) + (f", sobre «{tema}»" if tema else "")
                   + f" ({r.get('total')}):")
        else:
            cab = f"En la memoria, sobre «{r.get('consulta')}» ({r.get('total')}):"
        return (cab + "\n" + self.recorte(lineas, 12, "resultados",
                                           r.get("total", 0)))[:tope]

    def resumen(self, resultado):
        r = resultado.get("result", resultado)
        if not r.get("success"):
            return r.get("error", "falló")
        if r.get("periodo"):
            return f"{r.get('total', 0)} {_de(r['periodo']).lower()}"
        return f"{r.get('total', 0)} resultados para «{r.get('consulta', '?')}»"


TODAS = [MemoriaBuscar()]
