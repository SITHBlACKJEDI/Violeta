"""Las ocho herramientas «baratas», migradas a su sitio: biblioteca, tablero,
bitácora, avisos y habilidades.

Migradas el 2026-09-07 desde las cinco cadenas de `agent_mode.py` (SPEC §5.1),
con la misma regla que la familia de archivos: MISMO COMPORTAMIENTO, MISMOS
TEXTOS. Lo que Alfa lee en el terminal y lo que el modelo lee como resultado
no cambia ni una letra; lo que cambia es dónde vive. Las pruebas de antes
—test_tareas_tools, test_biblioteca_tools, test_bitacora— tienen que seguir
pasando sin tocarlas: son la prueba de que la migración es solo de sitio.

Por qué estas ocho primero: cada una envuelve UNA función de un módulo que ya
existe (`biblioteca.buscar`, `tareas.crear`, `avisos.poner`…) sin lógica
propia. Son el caso fácil, y con ellas el registro pasa de 8 a 16 de 25. Las
de web, shell y python van después: tienen más superficie.
"""
from __future__ import annotations

from .base import Herramienta


def _r(resultado: dict) -> dict:
    """El resultado propio, esté envuelto o no."""
    return resultado.get("result", resultado) if isinstance(resultado, dict) else {}


# ---------------------------------------------------------------- biblioteca

class BiblioBuscar(Herramienta):
    nombre = "biblio_buscar"
    descripcion = ("Busca en la biblioteca de Alfa: links, rutas, fragmentos de "
                   "código y notas que él ha guardado. Úsala cuando pregunte "
                   "dónde tenía algo.")
    args = {"consulta": "string (texto o etiqueta; vacío devuelve todo)"}
    icono = "📚"

    def ejecutar(self, args, cwd):
        from ..biblioteca import buscar
        return {"success": True, **buscar(args.get("consulta", ""))}

    def para_humano(self, args):
        c = args.get("consulta", "")
        return f"📚 Buscar en la biblioteca: {c}" if c else "📚 Ver la biblioteca"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        recursos = r.get("recursos", [])
        if not recursos:
            return "(la biblioteca no tiene nada que encaje)"
        lineas = [f"- [{x.get('tipo')}] {x.get('titulo')}: {x.get('contenido','')[:120]}"
                  for x in recursos[:10]]
        extra = f"\n... ({r.get('total', 0)} en total)" if r.get("total", 0) > 10 else ""
        return "\n".join(lineas) + extra

    def resumen(self, resultado):
        return f"{_r(resultado).get('total', 0)} recurso(s)"


class BiblioGuardar(Herramienta):
    nombre = "biblio_guardar"
    descripcion = ("Guarda algo en la biblioteca de Alfa para encontrarlo después. "
                   "Úsala cuando te pida recordar un link, una ruta o un fragmento.")
    args = {"titulo": "string", "tipo": "link|nota|codigo|ruta|api|guia",
            "contenido": "string", "etiquetas": "lista de strings opcional"}
    pide_permiso = True
    icono = "📚"

    def ejecutar(self, args, cwd):
        from ..biblioteca import guardar
        return guardar(
            args.get("titulo", ""), args.get("tipo", "nota"),
            args.get("contenido", ""), args.get("etiquetas"),
            args.get("notas", ""),
        )

    def para_humano(self, args):
        return f"📚 Guardar en la biblioteca: {args.get('titulo', '?')}"

    def para_modelo(self, resultado, tope=800):
        rec = _r(resultado).get("recurso", {})
        return f"Guardado en la biblioteca: {rec.get('titulo','?')} [{rec.get('tipo','?')}]"

    def resumen(self, resultado):
        return f"guardado: {_r(resultado).get('recurso', {}).get('titulo', '?')}"


# ------------------------------------------------------------------ bitácora

class BitacoraVer(Herramienta):
    nombre = "bitacora_ver"
    descripcion = ("Mira tu propia bitacora de fallos: que se te ha roto, "
                   "por que y cuando. Usala cuando Alfa pregunte que falla, "
                   "o antes de tocar tu propio codigo.")
    args = {"donde": "agente|chat|vacio para todo"}
    icono = "📓"

    def ejecutar(self, args, cwd):
        from ..bitacora import leer, resumen
        return {"success": True, "fallos": leer(15, args.get("donde", "")), **resumen()}

    def para_humano(self, args):
        return "Mirar su bitacora de fallos"

    def para_modelo(self, resultado, tope=800):
        fallos = _r(resultado).get("fallos", [])
        if not fallos:
            return "(la bitacora esta limpia: no hay fallos anotados)"
        return "\n".join(
            f"- [{f.get('donde') or '?'}] {f.get('que','')}"
            f"{' (x' + str(f['veces']) + ')' if f.get('veces', 1) > 1 else ''}"
            f"{': ' + f['causa'] if f.get('causa') else ''}"
            for f in fallos[:10])

    def resumen(self, resultado):
        return f"{_r(resultado).get('total', 0)} fallo(s) anotado(s)"


# ------------------------------------------------------------------- tablero

class TareasVer(Herramienta):
    nombre = "tareas_ver"
    descripcion = ("Mira el tablero de tareas de Alfa: que tiene pendiente y que "
                   "ya hizo. Usala cuando pregunte que le queda por hacer.")
    args = {"solo": "pendientes|hechas|vacio para todas", "etiqueta": "string opcional"}
    icono = "✅"

    def ejecutar(self, args, cwd):
        from ..tareas import listar
        return {"success": True, **listar(args.get("solo", ""), args.get("etiqueta", ""))}

    def para_humano(self, args):
        return "Ver el tablero de tareas"

    # Alfa, 15 de septiembre: pregunto al chat que tareas tenia y Violeta le
    # contesto «los 15 siguen sin empezar; no hay nada marcado como hecho o
    # verificado». Las dos mitades de esa frase eran falsas, y las dos por
    # culpa de las cuatro lineas que habia aqui:
    #
    #   1. `tareas[:15]` con 32 en el tablero. Cortaba 17 y NO lo decia, asi
    #      que el modelo creia de verdad que habia 15. No se invento nada: le
    #      dimos media pizarra y le dejamos contarla entera.
    #   2. `marca` solo sabia decir [hecha] o [pendiente]. El tablero tiene
    #      CINCO estados desde que dejo de ser una lista de la compra, y
    #      `en_curso` y `en_revision` salian ambos como [pendiente]. Habia 4
    #      en revision y 1 en curso: las cinco se presentaron como sin empezar.
    #
    # El patron es el de la auditoria otra vez: la pieza funciona, pero habla
    # de un mundo mas pequeno que el real. Ahora el tope avisa cuando corta, y
    # cada estado se dice con su nombre.
    TOPE_LINEAS = 40

    def para_modelo(self, resultado, tope=800):
        tareas = _r(resultado).get("tareas", [])
        if not tareas:
            return "(el tablero esta vacio)"

        from ..tareas import ESTADO_ETIQUETA

        def marca(x):
            e = x.get("estado") or ("hecha" if x.get("hecha") else "por_hacer")
            return "[" + ESTADO_ETIQUETA.get(e, e) + "]"

        lineas = [f"- {marca(x)} {x.get('texto','')}"
                  for x in tareas[:self.TOPE_LINEAS]]
        cortadas = len(tareas) - len(lineas)
        if cortadas > 0:
            # Decirlo SIEMPRE. Un recorte callado es peor que no mostrar nada:
            # el modelo afirma sobre el total creyendo que lo ha visto entero.
            lineas.append(f"(y {cortadas} mas que no caben aqui; el tablero "
                          f"tiene {len(tareas)} en total)")
        return "\n".join(lineas)

    def resumen(self, resultado):
        return f"{_r(resultado).get('total', 0)} tarea(s)"


class TareasCrear(Herramienta):
    nombre = "tareas_crear"
    descripcion = ("Anade una tarea al tablero de Alfa. Usala cuando te pida "
                   "apuntar algo que tiene que hacer.")
    args = {"texto": "string", "prioridad": "alta|normal|baja",
            "etiquetas": "lista de strings opcional"}
    pide_permiso = True
    icono = "✅"

    def ejecutar(self, args, cwd):
        from ..tareas import crear
        return crear(args.get("texto", ""), args.get("etiquetas"),
                     args.get("prioridad", "normal"), args.get("nota", ""))

    def para_humano(self, args):
        return f"Apuntar tarea: {args.get('texto', '?')}"

    def para_modelo(self, resultado, tope=800):
        return f"Apuntada: {_r(resultado).get('tarea', {}).get('texto', '?')}"

    def resumen(self, resultado):
        return f"apuntada: {_r(resultado).get('tarea', {}).get('texto', '?')}"


# -------------------------------------------------------------------- avisos

# ------------------------------------------------- encontrar una tarea

def _referida(referencia: str):
    """La tarea a la que se refiere el modelo. Por id, o por lo que dice.

    EL PROBLEMA QUE RESUELVE, y no es menor. Las tareas tienen un `id` interno
    que el modelo NUNCA VE: `tareas_ver` le da los textos, no los identificadores.
    Si estas herramientas pidieran el id, el modelo tendría que inventárselo —y
    se lo inventaría—, o habría que ensuciar cada listado con identificadores
    que a Alfa no le dicen nada.

    Así que se acepta lo que el modelo sí tiene: **un trozo del texto**. Se
    compara en plano —sin acentos y en minúsculas— porque el modelo escribe
    «boton de parar» donde la tarea dice «Botón de parar».

    Y LA REGLA QUE IMPORTA: si el trozo encaja con MÁS DE UNA, no se toca
    ninguna. Se devuelven las candidatas y que elija. Un borrado que acierta el
    90 % de las veces no es una herramienta, es una trampa: el 10 % restante
    borra trabajo de Alfa y nadie se entera hasta que lo busca.
    """
    from ..tareas import _plano, listar, obtener

    ref = str(referencia or "").strip()
    if not ref:
        return None, "No me has dicho qué tarea."

    # Por id exacto primero: si el modelo lo tiene, es lo más seguro que hay.
    exacta = obtener(ref)
    if exacta:
        return exacta, ""

    aguja = _plano(ref)
    tareas = listar("", "").get("tareas", [])
    candidatas = [x for x in tareas if aguja in _plano(x.get("texto", ""))]

    if not candidatas:
        return None, f"No encuentro ninguna tarea que diga «{ref}»."
    if len(candidatas) > 1:
        lista = "; ".join(f"«{x.get('texto', '')[:60]}»" for x in candidatas[:6])
        return None, (f"«{ref}» encaja con {len(candidatas)} tareas y no voy a "
                      f"adivinar cuál: {lista}. Dime más texto.")
    return candidatas[0], ""


class TareasMover(Herramienta):
    nombre = "tareas_mover"
    descripcion = ("Cambia una tarea de columna en el tablero de Alfa: empezarla, "
                   "mandarla a revision o darla por HECHA. Usala cuando te diga "
                   "que algo ya esta, que lo esta haciendo o que lo deja para "
                   "despues.")
    args = {"tarea": "un trozo del texto de la tarea, o su id",
            "estado": "pila | por_hacer | en_curso | en_revision | hecha"}
    icono = "\u2705"

    def ejecutar(self, args, cwd):
        from ..tareas import ESTADOS, mover
        t, fallo = _referida(args.get("tarea", ""))
        if fallo:
            return {"success": False, "error": fallo}
        estado = str(args.get("estado", "")).strip().lower().replace(" ", "_")
        # «terminada», «completada», «lista» — el modelo dice lo que le sale, y
        # rechazarlo por no acertar la palabra exacta obliga a una vuelta entera
        # del modelo para arreglar una sinonimia.
        estado = {"terminada": "hecha", "completada": "hecha", "lista": "hecha",
                  "terminado": "hecha", "hecho": "hecha", "haciendo": "en_curso",
                  "empezada": "en_curso", "revision": "en_revision",
                  "pendiente": "por_hacer"}.get(estado, estado)
        if estado not in ESTADOS:
            return {"success": False,
                    "error": f"«{args.get('estado')}» no es una columna. Son: "
                             + ", ".join(ESTADOS)}
        r = mover(t["id"], estado)
        return {**r, "texto": t.get("texto", ""), "estado": estado}

    def para_humano(self, args):
        return f"\u2705 Mover «{str(args.get('tarea', '?'))[:40]}» a {args.get('estado', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        if not r.get("success"):
            return r.get("error", "no se pudo mover")
        from ..tareas import ESTADO_ETIQUETA
        e = ESTADO_ETIQUETA.get(r.get("estado", ""), r.get("estado", ""))
        return f"Movida a [{e}]: {r.get('texto', '')}"

    def resumen(self, resultado):
        r = _r(resultado)
        return r.get("error") or f"a {r.get('estado', '?')}"


class TareasEditar(Herramienta):
    nombre = "tareas_editar"
    descripcion = ("Cambia el texto, la prioridad o la nota de una tarea que ya "
                   "existe. Usala cuando Alfa corrija o precise algo que ya "
                   "estaba apuntado, en vez de apuntarlo otra vez.")
    args = {"tarea": "un trozo del texto actual, o su id",
            "texto": "el texto nuevo (opcional)",
            "prioridad": "alta | normal | baja (opcional)",
            "nota": "una nota larga (opcional)"}
    pide_permiso = True
    icono = "\u270f\ufe0f"

    def ejecutar(self, args, cwd):
        from ..tareas import editar
        t, fallo = _referida(args.get("tarea", ""))
        if fallo:
            return {"success": False, "error": fallo}
        cambios = {k: args[k] for k in ("texto", "prioridad", "nota")
                   if args.get(k) not in (None, "")}
        if not cambios:
            return {"success": False,
                    "error": "No me has dicho qué cambiar de esa tarea."}
        r = editar(t["id"], **cambios)
        return {**r, "antes": t.get("texto", ""), "cambios": list(cambios)}

    def para_humano(self, args):
        return f"\u270f\ufe0f Editar «{str(args.get('tarea', '?'))[:36]}»"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        if not r.get("success"):
            return r.get("error", "no se pudo editar")
        return (f"Cambiado {', '.join(r.get('cambios', []))} en: "
                f"{r.get('antes', '')}")

    def resumen(self, resultado):
        r = _r(resultado)
        return r.get("error") or f"cambiado: {', '.join(r.get('cambios', []))}"


class TareasBorrar(Herramienta):
    nombre = "tareas_borrar"
    descripcion = ("Borra una tarea del tablero, para siempre. Usala solo si "
                   "Alfa pide quitarla; si esta terminada, lo suyo es moverla a "
                   "hecha con tareas_mover, no borrarla.")
    args = {"tarea": "un trozo del texto de la tarea, o su id"}
    pide_permiso = True
    icono = "\U0001f5d1\ufe0f"

    def ejecutar(self, args, cwd):
        from ..tareas import borrar
        t, fallo = _referida(args.get("tarea", ""))
        if fallo:
            return {"success": False, "error": fallo}
        # El texto se guarda ANTES de borrar: despues ya no hay de donde
        # sacarlo, y «borrada» a secas no le dice a Alfa cual se fue.
        texto = t.get("texto", "")
        r = borrar(t["id"])
        return {**r, "texto": texto}

    def para_humano(self, args):
        return f"\U0001f5d1\ufe0f BORRAR «{str(args.get('tarea', '?'))[:40]}»"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        if not r.get("success"):
            return r.get("error", "no se pudo borrar")
        return f"Borrada del tablero: {r.get('texto', '')}"

    def resumen(self, resultado):
        r = _r(resultado)
        return r.get("error") or f"borrada: {r.get('texto', '')[:40]}"


class Avisar(Herramienta):
    nombre = "avisar"
    descripcion = ("Cuelga un aviso en la franja de encima de donde Alfa "
                   "escribe, que es el sitio mas visible. Para lo que "
                   "tiene que ver AUNQUE NO ESTE MIRANDO el chat: que "
                   "terminaste algo largo, que encontraste un problema, "
                   "que un dato que vigilaba cambio. No la uses para "
                   "contestarle --eso es 'responder'--: un aviso es para "
                   "lo que sigue importando cuando la conversacion pasa.")
    args = {"texto": "corto, se lee de un vistazo",
            "tipo": "info | aviso | alerta | violeta",
            "titulo": "opcional, dos o tres palabras"}
    icono = "🔔"

    def ejecutar(self, args, cwd):
        from ..avisos import poner
        return poner(args.get("texto", ""), args.get("tipo", "violeta"),
                     args.get("id", ""), args.get("titulo", ""))

    def para_humano(self, args):
        return f"🔔 Avisar: {str(args.get('texto', '?'))[:60]}"

    def para_modelo(self, resultado, tope=800):
        return f"Aviso colgado: {_r(resultado).get('aviso', {}).get('texto', '')}"

    def resumen(self, resultado):
        return "aviso colgado"


# --------------------------------------------------------------- habilidades

class SkillVer(Herramienta):
    nombre = "skill_ver"
    descripcion = ("Que habilidades tienes aprendidas y para que sirve "
                   "cada una. Una habilidad es un procedimiento que Alfa "
                   "te enseño por escrito, no una herramienta.")
    args = {}
    icono = "⭐"

    def ejecutar(self, args, cwd):
        from ..skills import listar, resumen
        return {"success": True, "skills": listar(), **resumen()}

    def para_humano(self, args):
        return "⭐ Ver sus habilidades aprendidas"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        sk = r.get("skills", [])
        if not sk:
            return ("No tienes ninguna habilidad aprendida todavia. Si Alfa te "
                    "explica como quiere que hagas algo, guardalo con skill_crear.")
        lineas = [f"{r.get('activas', 0)} de {r.get('total', 0)} activas:"]
        lineas += [f"  {'ON ' if x['activa'] else 'off'} {x['nombre']}: {x['descripcion']}"
                   for x in sk]
        return "\n".join(lineas)

    def resumen(self, resultado):
        r = _r(resultado)
        return f"{r.get('activas', 0)} de {r.get('total', 0)} habilidades activas"


class SkillCrear(Herramienta):
    nombre = "skill_crear"
    descripcion = ("Aprender un procedimiento y guardarlo para siempre. "
                   "Usala cuando Alfa te explique COMO quiere que hagas "
                   "algo y tenga pinta de repetirse: 'cuando revises "
                   "codigo, hazlo asi', 'mis informes van siempre con "
                   "este formato'. No es para guardar datos —eso es "
                   "biblio_guardar—: es para guardar una FORMA DE HACER.")
    args = {"nombre": "corto y con guiones, ej: revisar-codigo",
            "descripcion": "una linea: para que sirve",
            "instrucciones": "los pasos, tal como los seguirias",
            "disparadores": "palabras que la activan, separadas por comas"}
    pide_permiso = True
    icono = "⭐"

    def ejecutar(self, args, cwd):
        from ..skills import guardar
        return guardar(args.get("nombre", ""), args.get("descripcion", ""),
                       args.get("instrucciones", ""),
                       args.get("disparadores", ""))

    def para_humano(self, args):
        return f"⭐ Aprender: {args.get('nombre', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        s_ = r.get("skill", {})
        return (f"{'Actualizada' if r.get('reemplazada') else 'Aprendida'}: "
                f"{s_.get('nombre')}. Se activara cuando Alfa diga "
                f"{', '.join(s_.get('disparadores') or ['su nombre'])}.")

    def resumen(self, resultado):
        return f"aprendida: {_r(resultado).get('skill', {}).get('nombre', '?')}"


TODAS = [BiblioBuscar(), BiblioGuardar(), BitacoraVer(),
         # Las cinco del tablero juntas y en el orden en que se usan: primero
         # mirar, luego apuntar, luego mover, y sólo al final las que cambian o
         # quitan. El orden es el que lee el modelo, y leerlo así le sugiere
         # que borrar es lo último, no lo primero.
         TareasVer(), TareasCrear(), TareasMover(), TareasEditar(), TareasBorrar(),
         Avisar(), SkillVer(), SkillCrear()]
