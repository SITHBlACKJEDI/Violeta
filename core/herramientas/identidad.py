"""Las herramientas con las que Violeta se mira y se configura a sí misma.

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


class VioletaCarpetas(Herramienta):
    """La primera herramienta con la que Violeta se CONFIGURA, no solo se mira.

    Alfa, 7 de septiembre de 2026: «si por alguna razon el usuario quiera
    configurar esas rutas principales deberia poder en modo agente pedirle a
    Violeta misma, sin importar el modelo, que le ayude a configurar las rutas,
    y ella deberia poder hacerlo por el usuario. Dime si esto es posible».

    Es posible y es esta. Y hay una cosa que hace a proposito y que parece de
    menos: NO adivina. Si le piden «configura mis carpetas» sin decir cuales,
    devuelve la lista actual y pregunta. Un agente que elige por ti donde puede
    escribir es exactamente lo que no queremos, y `pide_permiso` no basta:
    aprobar una accion cuyos argumentos se invento el modelo es aprobar a
    ciegas.

    LOS TEXTOS ESTAN ESCRITOS PARA QUE EL MODELO LA ENCUENTRE. El 7 de
    septiembre se midio que, pidiendole en chat «que tengo pendiente en el
    tablero», el modelo uso `fs_list` tres veces en vez de `tareas_ver`, que
    existia y estaba descrita. La leccion: la descripcion tiene que llevar las
    palabras que usa Alfa, no las que usamos nosotros. Aqui van rutas,
    directorios, carpetas, sandbox, permisos y configurar, porque cualquiera de
    esas seis puede ser la que escriba.
    """

    nombre = "violeta_carpetas"
    descripcion = (
        "Mira y CAMBIA las carpetas donde puedes leer y escribir: tus rutas, "
        "tus directorios, tu sandbox, tus permisos de disco. Usala cuando "
        "Alfa quiera configurar, cambiar, añadir o quitar una ruta o una "
        "carpeta, o cuando no encuentre donde hacerlo en la interfaz.\n"
        "SIN 'ruta' devuelve la lista actual: empieza SIEMPRE por ahi y "
        "ensenasela, porque no se cambia lo que no se ha visto.\n"
        "NUNCA te inventes una ruta. Si Alfa no ha dicho cual, con 'accion' "
        "en 'ver' le ensenas lo que hay y le PREGUNTAS que quiere. Cuando te "
        "de las rutas, se las repites en una lista y le pides confirmacion "
        "antes de tocar nada.")
    args = {"accion": "ver | anadir | quitar | restablecer  (por defecto: ver)",
            "ruta": "la carpeta, solo para anadir o quitar"}
    pide_permiso = True
    icono = "🗂️"

    def ejecutar(self, args, cwd):
        from ..carpetas import anadir, leer, quitar, restablecer
        accion = str(args.get("accion") or "ver").strip().lower()
        ruta = str(args.get("ruta") or "").strip()

        if accion in ("ver", "listar", "mirar", ""):
            return {"success": True, "accion": "ver",
                    "carpetas": [str(x) for x in leer()]}

        if accion in ("anadir", "añadir", "agregar", "add"):
            if not ruta:
                return {"success": False,
                        "error": "Falta la ruta. Preguntale a Alfa QUE carpeta "
                                 "quiere anadir; no la elijas tu."}
            return {**anadir(ruta), "accion": "anadir", "ruta": ruta}

        if accion in ("quitar", "borrar", "eliminar", "remove"):
            if not ruta:
                return {"success": False,
                        "error": "Falta la ruta. Ensenale la lista con "
                                 "accion='ver' y preguntale cual quitar."}
            return {**quitar(ruta), "accion": "quitar", "ruta": ruta}

        if accion in ("restablecer", "reset", "defecto"):
            return {**restablecer(), "accion": "restablecer"}

        return {"success": False,
                "error": f"Accion desconocida: '{accion}'. Vale ver, anadir, "
                         f"quitar o restablecer."}

    def para_humano(self, args):
        accion = str(args.get("accion") or "ver").lower()
        ruta = args.get("ruta") or ""
        if accion in ("ver", "listar", "mirar", ""):
            return "🗂️ Ver tus carpetas permitidas"
        if accion.startswith("restablec") or accion in ("reset", "defecto"):
            return "🗂️ Volver a las carpetas calculadas para tu usuario"
        # La ruta va ENTERA en el rotulo: es lo que Alfa esta aprobando.
        return f"🗂️ {accion.capitalize()} carpeta permitida: {ruta}"

    def para_modelo(self, resultado, tope=800):
        r = resultado.get("result", resultado)
        if not r.get("success"):
            return f"No se pudo: {r.get('error', '?')}"
        lineas = ["Carpetas donde puedes leer y escribir:"]
        lineas += [f"  {c}" for c in r.get("carpetas", [])]
        if r.get("descartadas"):
            lineas.append("Descartadas:")
            lineas += [f"  {d['ruta']}: {d['motivo']}" for d in r["descartadas"]]
        if r.get("aviso"):
            lineas.append(f"AVISO: {r['aviso']}")
        if r.get("accion") == "ver":
            lineas.append("Si Alfa quiere cambiarlas, preguntale cuales y "
                          "repiteselas antes de tocar nada.")
        return "\n".join(lineas)

    def resumen(self, resultado):
        r = resultado.get("result", resultado)
        if not r.get("success"):
            return r.get("error", "fallo")[:100]
        return f"{len(r.get('carpetas', []))} carpetas permitidas"


TODAS = [VioletaQueTengo(), VioletaCarpetas()]
