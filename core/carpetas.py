"""Las carpetas que Violeta puede tocar. De cada usuario, no del código.

Alfa, 7 de septiembre de 2026, eligiendo la opción C del sandbox: «siempre y
cuando los directorios mencionados no pasen a ser únicamente dominio de
Violeta, y haz que eso lo pueda redefinir o modificar».

Y el motivo de verdad, que es de producto y no de gusto: Marc entró al
repositorio ese mismo día. Clonó Violeta, la arrancó, y le pidió su nombre de
usuario. Bien. Pero `C:\\AI` y `C:\\DISCOPLUTON` son carpetas de Oscar, no de
Marc, y estaban escritas dentro de `core/filesystem.py`. El siguiente que
clone se encuentra un sandbox que apunta a un disco que no tiene.

TRES DECISIONES, Y LAS TRES SE PUEDEN DISCUTIR

**No prohíbe: hace visible.** Es lo que separa la opción C de la B. Un
intérprete de Python de propósito general no se encierra con una lista de
rutas —`os.environ['SystemRoot']` no contiene ninguna ruta que filtrar— así
que fingir que sí es mentirle al usuario. Lo que sí se puede es que nada pase
sin dejar huella: `evalua()` dice si una ruta está dentro o fuera, y quien
ejecuta algo fuera lo anota. Un agente que sale y lo apunta es auditable.

**Lo predeterminado se CALCULA, no se escribe.** Al arrancar sin
`data/carpetas.json`, la lista sale de dónde está instalada Violeta y de las
carpetas reales de este usuario de Windows. En la máquina de Oscar eso da
`C:\\AI` porque ahí vive; en la de Marc dará la suya. Nadie hereda las rutas
de nadie.

**Se avisa, no se veta.** Añadir `C:\\` deja el disco entero dentro del
sandbox, y eso es asunto del dueño de la máquina. Lo que no es opcional es
DECIRLO: `evalua_candidata()` devuelve el riesgo con su motivo, y la interfaz
lo pinta en rojo. Vetarlo sería tratar a Alfa como a un invitado en su propio
ordenador; callarlo sería peor.
"""
from __future__ import annotations

import os
from pathlib import Path

_RAIZ_APP = Path(__file__).parent.parent
_DEFAULT_DATA_DIR = _RAIZ_APP / "data"

ARCHIVO_NOMBRE = "carpetas.json"


def _archivo() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    return (Path(base) if base else _DEFAULT_DATA_DIR) / ARCHIVO_NOMBRE


# Las que nunca deberían estar sin que alguien lo diga en voz alta. No es una
# lista de prohibiciones: es una lista de cosas que se avisan.
_DEL_SISTEMA = ("windows", "program files", "program files (x86)",
                "programdata", "system32", "$recycle.bin")


def predeterminadas() -> list[Path]:
    """Las carpetas de partida, calculadas para ESTE usuario y ESTA máquina.

    Tres, por este orden y por este motivo:

    1. Donde está instalada Violeta. Es la única que se sabe con certeza que
       existe, y es la que hace falta para que pueda leerse a sí misma.
    2. La carpeta que contiene a Violeta, si no es una raíz de disco. En la
       máquina de Oscar eso es `C:\\AI`, donde tiene los demás proyectos. En
       otra será otra cosa, y eso es lo correcto.
    3. Documentos del usuario, resuelta por el sistema y no escrita a mano.

    Nunca devuelve una raíz de disco pelada ni una carpeta que no exista: una
    lista de partida con entradas muertas hace que el explorador enseñe
    carpetas que fallan al abrirlas.
    """
    candidatas = [_RAIZ_APP]

    padre = _RAIZ_APP.parent
    # `padre.parent == padre` es como se reconoce una raíz («C:\» o «/»).
    if padre != padre.parent:
        candidatas.append(padre)

    docs = Path.home() / "Documents"
    if not docs.is_dir():
        docs = Path.home() / "Documentos"      # Windows en español
    candidatas.append(docs)

    # LAS TRES DE ANTES, SI EXISTEN EN ESTA MÁQUINA.
    #
    # Estaban escritas en `filesystem.py` y al sacarlas de ahí se me cayó
    # `C:\DISCOPLUTON`, que es donde Oscar tiene los .gguf que arrancan los
    # presets de llama.cpp: el explorador dejó de verla y `fs_read` sobre la
    # ruta de un modelo empezó a negarse. Una regresión mía, encontrada al
    # medir en vez de al suponer.
    #
    # La prueba es que EXISTA, no de quién es la máquina. En la de Oscar
    # entran las tres; en la de Marc no entra ninguna y no sobra nada.
    for antigua in (Path("C:/AI"), Path("C:/DISCOPLUTON"),
                    Path.home() / "Documents"):
        candidatas.append(antigua)

    fuera: list[Path] = []
    vistas: set[str] = set()
    for c in candidatas:
        try:
            r = c.resolve()
        except Exception:
            continue
        if not r.is_dir():
            continue
        clave = str(r).lower()
        if clave in vistas:
            continue
        vistas.add(clave)
        fuera.append(r)
    return fuera


def leer() -> list[Path]:
    """La lista del usuario, o la calculada si no ha tocado nada todavía."""
    p = _archivo()
    try:
        import json
        datos = json.loads(p.read_text(encoding="utf-8"))
        rutas = datos.get("carpetas") if isinstance(datos, dict) else datos
    except Exception:
        return predeterminadas()
    if not isinstance(rutas, list):
        return predeterminadas()

    fuera: list[Path] = []
    vistas: set[str] = set()
    for r in rutas:
        try:
            q = Path(str(r)).expanduser().resolve()
        except Exception:
            continue
        clave = str(q).lower()
        if clave in vistas:
            continue
        vistas.add(clave)
        fuera.append(q)
    # UNA LISTA VACÍA NO ES UNA LISTA. Guardar `[]` dejaría a Violeta sin
    # poder leer ni su propio código, y sin forma de arreglarlo desde dentro.
    # Si alguien la vacía, se vuelve a lo calculado y se puede seguir.
    return fuera or predeterminadas()


def guardar(rutas: list) -> dict:
    """Escribe la lista. Devuelve lo que quedó guardado y qué se descartó."""
    buenas: list[str] = []
    malas: list[dict] = []
    vistas: set[str] = set()
    for r in rutas or []:
        v = evalua_candidata(r)
        if not v["vale"]:
            malas.append({"ruta": str(r), "motivo": v["motivo"]})
            continue
        clave = v["ruta"].lower()
        if clave in vistas:
            continue
        vistas.add(clave)
        buenas.append(v["ruta"])

    if not buenas:
        return {"success": False,
                "error": "No queda ninguna carpeta válida. Violeta se quedaría "
                         "sin poder leer ni su propio código.",
                "descartadas": malas}

    p = _archivo()
    try:
        import json
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"carpetas": buenas}, ensure_ascii=False, indent=2),
                     encoding="utf-8")
    except Exception as e:
        return {"success": False, "error": f"No se pudo escribir {p.name}: {e}"}

    # El filtro de rutas cachea; hay que decirle que la lista cambió.
    try:
        from . import filesystem
        filesystem.olvidar_raices()
    except Exception:
        pass

    return {"success": True, "carpetas": buenas, "descartadas": malas,
            "aviso": _aviso_de_conjunto(buenas)}


def _aviso_de_conjunto(rutas: list[str]) -> str:
    """Lo que hay que decir de la lista ENTERA, no de una ruta suelta."""
    for r in rutas:
        v = evalua_candidata(r)
        if v.get("riesgo") == "alto":
            return v["motivo"]
    return ""


def evalua_candidata(ruta) -> dict:
    """¿Vale esta carpeta, y qué hay que decirle al usuario sobre ella?

    `vale` es si se puede guardar. `riesgo` y `motivo` son lo que la interfaz
    tiene que enseñar: la opción C no prohíbe, avisa. Y el aviso va con el
    motivo, no con un signo de exclamación: «esto es peligroso» no enseña
    nada, «esto deja el disco entero dentro» sí.
    """
    texto = str(ruta or "").strip()
    if not texto:
        return {"vale": False, "ruta": "", "riesgo": "alto",
                "motivo": "Está vacía."}
    try:
        p = Path(texto).expanduser().resolve()
    except Exception as e:
        return {"vale": False, "ruta": texto, "riesgo": "alto",
                "motivo": f"No se entiende como ruta: {e}"}

    if not p.exists():
        return {"vale": False, "ruta": str(p), "riesgo": "alto",
                "motivo": "No existe. Créala primero, o corrige la ruta."}
    if not p.is_dir():
        return {"vale": False, "ruta": str(p), "riesgo": "alto",
                "motivo": "Es un archivo, no una carpeta."}

    # Una raíz de disco entera. Se puede, y se dice lo que significa.
    if p.parent == p:
        return {"vale": True, "ruta": str(p), "riesgo": "alto",
                "motivo": f"«{p}» es el disco entero. Violeta podría escribir "
                          f"en Windows y en Archivos de programa. Se puede, "
                          f"pero conviene que sea a propósito."}

    partes = [x.lower() for x in p.parts]
    if any(x in _DEL_SISTEMA for x in partes):
        return {"vale": True, "ruta": str(p), "riesgo": "alto",
                "motivo": f"«{p}» está dentro de una carpeta del sistema. Un "
                          f"error de escritura ahí no se arregla con Deshacer."}

    # El perfil del usuario pelado: correo, navegador, claves guardadas.
    try:
        if p.resolve() == Path.home().resolve():
            return {"vale": True, "ruta": str(p), "riesgo": "medio",
                    "motivo": "Es tu carpeta de usuario entera, con el correo, "
                              "el navegador y las credenciales guardadas. "
                              "Suele bastar con Documentos."}
    except Exception:
        pass

    return {"vale": True, "ruta": str(p), "riesgo": "bajo", "motivo": ""}


def anadir(ruta) -> dict:
    """Añade una carpeta a la lista, sin duplicar."""
    v = evalua_candidata(ruta)
    if not v["vale"]:
        return {"success": False, "error": v["motivo"]}
    actuales = [str(x) for x in leer()]
    if v["ruta"].lower() in {a.lower() for a in actuales}:
        return {"success": True, "carpetas": actuales, "descartadas": [],
                "aviso": "Ya estaba en la lista."}
    r = guardar(actuales + [v["ruta"]])
    if r.get("success") and v.get("motivo"):
        r["aviso"] = v["motivo"]
    return r


def quitar(ruta) -> dict:
    """Saca una carpeta de la lista. La última no se puede quitar."""
    objetivo = str(ruta or "").strip().lower()
    try:
        objetivo = str(Path(objetivo).expanduser().resolve()).lower()
    except Exception:
        pass
    quedan = [str(x) for x in leer() if str(x).lower() != objetivo]
    if not quedan:
        return {"success": False,
                "error": "Es la última carpeta. Sin ninguna, Violeta no puede "
                         "leer ni su propio código. Añade otra antes de quitar "
                         "esta."}
    return guardar(quedan)


def restablecer() -> dict:
    """Vuelve a lo calculado para este usuario. Hace falta un camino de vuelta."""
    return guardar([str(x) for x in predeterminadas()])


# ------------------------------------------------------------------ el rastro

def evalua(ruta) -> dict:
    """¿Está esta ruta dentro de la lista? Sin efectos, para poder auditar."""
    from .filesystem import is_path_allowed
    return {"ruta": str(ruta), "dentro": bool(is_path_allowed(str(ruta)))}


# Rutas absolutas de Windows y de POSIX dentro de un texto. Es una HEURÍSTICA y
# hay que decirlo: sirve para el caso normal —el modelo escribe la ruta— y no
# para el caso listo. `os.environ['SystemRoot']` no contiene ninguna ruta, así
# que no hay nada que encontrar. Por eso esto acompaña al registro de TODO lo
# que se ejecuta, en vez de sustituirlo.
import re as _re

_RUTAS = _re.compile(r"(?:[A-Za-z]:[\\/][^\s'\"<>|]*|/(?:home|mnt|usr|etc)/[^\s'\"<>|]*)")


def rutas_fuera(texto: str) -> list[str]:
    """Las rutas absolutas del texto que caen fuera de la lista.

    Para que `python_run` y `shell_run` puedan decir «esto sale de tus
    carpetas» ANTES de que Alfa se entere por otro sitio.
    """
    from .filesystem import is_path_allowed
    fuera: list[str] = []
    for m in _RUTAS.findall(texto or ""):
        limpia = m.rstrip(".,;:)]}\"'")
        if not is_path_allowed(limpia) and limpia.lower() not in {f.lower() for f in fuera}:
            fuera.append(limpia)
    return fuera
