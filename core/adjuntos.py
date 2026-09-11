"""Que lo que Alfa adjunta LLEGUE al modelo.

Hasta el 10 de septiembre de 2026 no llegaba. El botón adjuntaba, se podía
arrastrar, se pintaba la lista con los tamaños y se podían quitar archivos; y
ahí moría: `window.violetaAdjuntos` se escribía en `ui/js/barra.js:195` y no lo
leía nadie en todo el proyecto. Comprobado con una búsqueda del repositorio
entero.

Eso no era una función a medias: era la regla 4 del SPEC —«no inventa»— rota
por un botón decorativo. Adjuntabas un CSV, preguntabas por él, y el modelo
contestaba con toda la confianza del mundo sobre un archivo que nunca vio.

EL PROBLEMA DE VERDAD NO ES MANDARLO. ES QUE QUEPA.

Mandar el texto es una línea. Lo que hace falta pensar es que un archivo de
5 MB son ~1.250.000 tokens y la ventana de Alfa son 16.384. O sea que **casi
siempre hay que recortar**, y entonces solo hay dos formas de hacerlo:

- Recortar y callarse. El modelo lee media tabla, contesta sobre media tabla,
  y nadie sabe que faltaba la otra mitad. Es exactamente el fallo que este
  módulo viene a arreglar, cometido de otra manera.
- Recortar y DECIRLO, en el propio texto que lee el modelo y en la respuesta
  que ve Alfa. Es lo que se hace aquí.

TRES DECISIONES QUE SE PUEDEN DISCUTIR

**El presupuesto sale de la ventana medida, no de un número redondo.** Se le
pregunta a `core/ficha.py` cuánta ventana tiene ese modelo en esta máquina y
se reparte. Un tope fijo de «8.000 tokens de adjunto» sería generoso con un
modelo pequeño y tacaño con uno de 32K.

**Los binarios no se mandan como texto.** Un `.exe` convertido a texto son
miles de tokens de basura que además desplazan a lo que sí importa. Se dice
qué es y cuánto pesa, y ya.

**Una imagen a un modelo que no ve se DICE, no se tira.** Si Alfa adjunta un
PNG y el modelo de chat no declara `vision`, el modelo recibe una línea que lo
explica. Callarlo sería que Violeta contestara sobre una imagen que no ha
visto, que es el mismo fallo otra vez.
"""
from __future__ import annotations

import base64
import re

# Un token viene a ser unos cuatro caracteres en español. Es la misma
# estimación que usa la barra de escribir, y por eso lleva su «~» allí: sin
# tokenizador, prometer una cuenta exacta sería mentir con decimales.
# Aquí se usa para REPARTIR, no para prometer, así que sirve.
CARACTERES_POR_TOKEN = 4

# Cuánto de la ventana puede ocupar lo adjunto. La otra mitad hace falta para
# el system —2.850 tokens solo el del agente—, para la conversación y para la
# respuesta. Con 0,5 un archivo grande deja al modelo sin sitio para contestar.
PARTE_DE_LA_VENTANA = 0.35

# Suelo. Por debajo de esto no merece la pena ni recortar: se dice que no cabe.
TOKENS_MINIMOS = 400

EXT_IMAGEN = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}

# Lo que NO se manda como texto aunque llegue como texto. Un binario leído como
# caracteres son miles de tokens de ruido que además echan fuera lo que importa.
EXT_BINARIA = {
    ".exe", ".dll", ".bin", ".so", ".dylib", ".obj", ".o", ".class",
    ".zip", ".rar", ".7z", ".tar", ".gz", ".xz", ".jar",
    ".mp3", ".wav", ".flac", ".ogg", ".mp4", ".avi", ".mov", ".mkv", ".webm",
    ".ico", ".ttf", ".otf", ".woff", ".woff2", ".psd", ".ai",
}


def _ext(nombre: str) -> str:
    i = str(nombre or "").rfind(".")
    return str(nombre or "")[i:].lower() if i > 0 else ""


def es_imagen(nombre: str, tipo: str = "") -> bool:
    return _ext(nombre) in EXT_IMAGEN or str(tipo or "").startswith("image/")


def tokens(texto: str) -> int:
    return max(0, len(texto or "") // CARACTERES_POR_TOKEN)


def _legible(n: int) -> str:
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.0f} KB"
    return f"{n / 1024 / 1024:.1f} MB".replace(".", ",")


def presupuesto(ventana: int) -> int:
    """Cuántos tokens de adjunto caben en esa ventana.

    No es `ventana` entera ni una constante: es una parte, porque el modelo
    también necesita sitio para su system, para la conversación y para
    responder. Un archivo que ocupe la ventana entera deja a Violeta sin poder
    contestar sobre él, que es peor que no adjuntarlo.
    """
    try:
        v = int(ventana or 0)
    except (TypeError, ValueError):
        v = 0
    return max(TOKENS_MINIMOS, int(v * PARTE_DE_LA_VENTANA)) if v else TOKENS_MINIMOS * 4


def _recortar(texto: str, tope_tokens: int) -> tuple[str, int, int, bool]:
    """Recorta por LÍNEAS enteras. Devuelve (texto, quedan, total, completo).

    Por líneas y no por caracteres: cortar un CSV o un archivo de código a
    mitad de línea produce una última línea inválida que el modelo intenta
    interpretar. Una línea de menos se entiende; media línea engaña.

    EL CUARTO VALOR NO ES ADORNO, Y ME PILLÓ MI PROPIA PRUEBA. Contar solo
    líneas mentía en el peor caso: un archivo de UNA línea de 40.000
    caracteres se recortaba a 3.800 y salía «entero, 1 de 1 líneas», porque la
    línea que quedaba y la que había eran la misma. Un JSON o un JS minificado
    son exactamente eso. O sea: recorte silencioso reportado como completo,
    que es el fallo que este módulo entero viene a arreglar, cometido dentro
    del módulo.
    """
    original = texto or ""
    lineas = original.splitlines()
    total = len(lineas)
    tope_car = tope_tokens * CARACTERES_POR_TOKEN
    if len(original) <= tope_car:
        return original, total, total, True

    fuera, gastado = [], 0
    for l in lineas:
        if gastado + len(l) + 1 > tope_car:
            break
        fuera.append(l)
        gastado += len(l) + 1
    # Si ni una línea cabe —un minificado de una sola línea de 2 MB— se corta
    # por caracteres, que es feo pero mejor que no mandar nada. Y se marca
    # incompleto aunque el recuento de líneas no lo delate.
    if not fuera:
        return original[:tope_car], 1, max(total, 1), False
    return "\n".join(fuera), len(fuera), total, len(fuera) == total


def preparar(adjuntos: list, ventana: int = 0, ve_imagenes: bool = False) -> dict:
    """Convierte lo que mandó la interfaz en algo que el modelo pueda leer.

    Cada adjunto llega como {nombre, tipo, tamano, texto} o, si es imagen,
    {nombre, tipo, tamano, datos} con los bytes en base64.

    Devuelve:
        bloque    el texto que se antepone al mensaje. Vacío si no hay nada
        imagenes  base64 sin cabecera, para el campo `images` de Ollama
        avisos    lo que hay que contarle a Alfa: qué se recortó y qué no cabe
        resumen   una línea por adjunto, para la interfaz

    NUNCA LANZA. Un adjunto raro no puede tumbar el mensaje: se marca como no
    legible y el resto sigue.
    """
    adjuntos = [a for a in (adjuntos or []) if isinstance(a, dict)]
    if not adjuntos:
        return {"bloque": "", "imagenes": [], "avisos": [], "resumen": []}

    tope = presupuesto(ventana)
    # El presupuesto se reparte entre los adjuntos de texto, no se le da entero
    # al primero: con tres archivos, el tercero se quedaba sin nada y el modelo
    # ni se enteraba de que existía.
    de_texto = [a for a in adjuntos
                if not es_imagen(a.get("nombre", ""), a.get("tipo", ""))
                and _ext(a.get("nombre", "")) not in EXT_BINARIA]
    por_cabeza = max(TOKENS_MINIMOS, tope // max(1, len(de_texto)))

    partes, imagenes, avisos, resumen = [], [], [], []

    for a in adjuntos:
        nombre = str(a.get("nombre") or "archivo")
        tipo = str(a.get("tipo") or "")
        tamano = int(a.get("tamano") or 0)
        ext = _ext(nombre)

        # ---------------------------------------------------------- imágenes
        if es_imagen(nombre, tipo):
            datos = str(a.get("datos") or "")
            # La interfaz manda «data:image/png;base64,iVBOR...»: Ollama quiere
            # solo la parte de después de la coma.
            if "," in datos[:64]:
                datos = datos.split(",", 1)[1]
            if not ve_imagenes:
                # NO SE TIRA EN SILENCIO. El modelo tiene que saber que hubo una
                # imagen que no puede ver, porque si no contesta sobre ella.
                partes.append(
                    f"[ADJUNTO: {nombre} · imagen de {_legible(tamano)}]\n"
                    f"No puedes verla: el modelo que está puesto ahora mismo no "
                    f"tiene visión. Díselo a Alfa en vez de suponer qué hay en "
                    f"la imagen.")
                avisos.append(f"«{nombre}» es una imagen y el modelo puesto no "
                              f"tiene visión. Cambia a uno que la tenga o "
                              f"descríbesela.")
                resumen.append({"nombre": nombre, "estado": "sin_vision"})
                continue
            if not datos:
                avisos.append(f"«{nombre}» llegó vacía.")
                resumen.append({"nombre": nombre, "estado": "vacia"})
                continue
            imagenes.append(datos)
            partes.append(f"[ADJUNTO: {nombre} · imagen de {_legible(tamano)}, "
                          f"va con este mensaje]")
            resumen.append({"nombre": nombre, "estado": "imagen"})
            continue

        # ---------------------------------------------------------- binarios
        if ext in EXT_BINARIA:
            partes.append(
                f"[ADJUNTO: {nombre} · {_legible(tamano)} · binario]\n"
                f"No se manda su contenido porque no es texto. Si hace falta "
                f"mirarlo, pídelo con las herramientas de archivos.")
            avisos.append(f"«{nombre}» es un binario: se menciona pero no se "
                          f"manda su contenido.")
            resumen.append({"nombre": nombre, "estado": "binario"})
            continue

        # ------------------------------------------------------------- texto
        texto = a.get("texto")
        if texto is None:
            avisos.append(f"«{nombre}» no se pudo leer como texto.")
            resumen.append({"nombre": nombre, "estado": "ilegible"})
            continue

        # Los caracteres de sustitución delatan un binario que se coló como
        # texto: un .docx leído con FileReader viene lleno de ellos.
        if texto.count("�") > max(20, len(texto) // 200):
            partes.append(f"[ADJUNTO: {nombre} · {_legible(tamano)}]\n"
                          f"Parece un archivo binario, no texto. No se manda "
                          f"su contenido.")
            avisos.append(f"«{nombre}» no parece texto de verdad.")
            resumen.append({"nombre": nombre, "estado": "binario"})
            continue

        recortado, quedan, total, completo = _recortar(texto, por_cabeza)
        cab = f"[ADJUNTO: {nombre} · {_legible(tamano)} · {total} líneas]"
        if not completo and quedan >= total:
            # Una línea larguísima cortada por la mitad. El recuento de líneas
            # no lo delata, así que aquí se dice con caracteres.
            cab += (f"\nSOLO VES LOS PRIMEROS {len(recortado)} CARACTERES de "
                    f"{len(texto)}: es una línea demasiado larga para tu "
                    f"ventana. Si necesitas el resto, dilo.")
            avisos.append(f"«{nombre}» es una sola línea muy larga: solo caben "
                          f"{len(recortado)} de {len(texto)} caracteres.")
            resumen.append({"nombre": nombre, "estado": "recortado",
                            "caracteres": len(recortado),
                            "de_caracteres": len(texto)})
        elif not completo:
            # EL RECORTE SE DICE DOS VECES: al modelo, para que no conteste
            # como si lo hubiera visto entero, y a Alfa, para que sepa por qué.
            cab += (f"\nSOLO VES LAS PRIMERAS {quedan} DE {total} LÍNEAS: el "
                    f"resto no cabe en tu ventana de contexto. Si necesitas más, "
                    f"dilo y pídelo con fs_read indicando desde qué línea.")
            avisos.append(f"De «{nombre}» solo caben {quedan} de {total} líneas. "
                          f"Sube la longitud de contexto si necesitas el resto.")
            resumen.append({"nombre": nombre, "estado": "recortado",
                            "lineas": quedan, "de": total})
        else:
            resumen.append({"nombre": nombre, "estado": "entero",
                            "lineas": total, "de": total})

        cerca = "```"
        # Si el propio archivo lleva vallas de código, se usa una más larga
        # para que el bloque no se cierre a mitad y el modelo lea el resto como
        # si fuera texto suyo.
        while cerca in recortado:
            cerca += "`"
        partes.append(f"{cab}\n{cerca}\n{recortado}\n{cerca}")

    if not partes:
        return {"bloque": "", "imagenes": imagenes, "avisos": avisos,
                "resumen": resumen}

    cuantos = len(adjuntos)
    cabecera = (f"Alfa te ha adjuntado {cuantos} "
                f"{'archivo' if cuantos == 1 else 'archivos'}. "
                f"Léelos antes de contestar y responde SOBRE ELLOS.")
    return {"bloque": cabecera + "\n\n" + "\n\n".join(partes),
            "imagenes": imagenes, "avisos": avisos, "resumen": resumen}


def con_adjuntos(mensaje: str, preparado: dict) -> str:
    """El mensaje final que ve el modelo: primero el material, luego la pregunta.

    Ese orden y no el contrario. La pregunta al final es lo último que lee el
    modelo antes de escribir, y con contexto largo eso importa: al revés, la
    pregunta queda enterrada bajo dos mil líneas de CSV.
    """
    bloque = (preparado or {}).get("bloque") or ""
    if not bloque:
        return mensaje or ""
    return f"{bloque}\n\n---\n\n{mensaje or ''}"


_RE_DATA = re.compile(r"^data:[^;]+;base64,", re.I)


def limpia_base64(dato: str) -> str:
    """Quita la cabecera `data:` y comprueba que lo demás es base64 de verdad."""
    d = _RE_DATA.sub("", str(dato or "").strip())
    try:
        base64.b64decode(d, validate=True)
    except Exception:
        return ""
    return d
