"""Alarmas que sobreviven a un reinicio y avisan aunque nadie esté mirando.

Alfa, 16 de septiembre de 2026: «programarle un reloj, cronómetro, alarmas».

POR QUÉ SOLO LAS ALARMAS TIENEN CÓDIGO DE SERVIDOR

De las tres, dos no lo necesitan. El **reloj** es la hora del sistema, y el
navegador ya la sabe. El **cronómetro** cuenta hacia arriba mientras Alfa mira,
y si cierra la pestaña se acabó la medición de todas formas.

Una **alarma es otra cosa**: se pone ahora para que suene luego. Si vive sólo
en el navegador, cerrar la pestaña la borra, y una alarma que se pierde al
cerrar una ventana no es una alarma — es un recordatorio que hay que recordar.
Por eso vive en `data/` y por eso hay un módulo.

LA DECISIÓN QUE IMPORTA: QUIÉN VIGILA

Podría vigilarlas el servidor con un hilo. No lo hace, y a propósito: el
servidor no tiene forma de avisar a nadie —no puede levantar un toast de
Windows sin dependencias, y Alfa puede tener la aplicación cerrada—. El que
puede avisar es el navegador, así que el navegador pregunta cada poco «¿ha
vencido alguna?» y el servidor contesta.

La consecuencia buena de eso: una alarma que vence con Violeta cerrada **no se
pierde**, se queda vencida y salta en cuanto se abre. Tarde, pero salta. Eso es
mejor que desaparecer, que es lo que hace un `setTimeout`.

**Lo que NO se promete:** si Violeta está cerrada a la hora, el aviso llega
tarde. Se dice aquí y se le dice a Alfa al ponerla, porque una alarma en la que
no se puede confiar del todo es peor cuanto más se parezca a una en la que sí.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
import uuid
from datetime import datetime, timedelta
from pathlib import Path

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "alarmas.json"

# Cuánto tiempo sigue saltando una alarma vencida que nadie ha visto. Con
# Violeta cerrada tres días, una alarma de hace tres días ya no es un aviso: es
# ruido arqueológico. Un día es el límite donde todavía significa algo.
CADUCA_HORAS = 24


def _ruta() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "alarmas.json" if base else _POR_DEFECTO


def _leer() -> list[dict]:
    try:
        d = json.loads(_ruta().read_text(encoding="utf-8"))
        return d.get("alarmas", []) if isinstance(d, dict) else []
    except Exception:
        return []


def _escribir(alarmas: list[dict]) -> None:
    p = _ruta()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"alarmas": alarmas}, ensure_ascii=False, indent=2),
                 encoding="utf-8")


# ─────────────────────────────────────────── entender «en 20 minutos»

_UNIDADES = {
    "segundo": 1, "segundos": 1, "seg": 1, "s": 1,
    "minuto": 60, "minutos": 60, "min": 60, "m": 60,
    "hora": 3600, "horas": 3600, "h": 3600,
    "dia": 86400, "dias": 86400, "d": 86400,
}


def _plano(t: str) -> str:
    sin = unicodedata.normalize("NFD", str(t or ""))
    return "".join(c for c in sin if unicodedata.category(c) != "Mn").lower()


def cuando(texto: str, ahora: datetime | None = None) -> datetime | None:
    """Cuándo quiere decir eso. `None` si no se entiende.

    Se entienden las dos formas que usa la gente al hablar:

        «en 20 minutos», «dentro de 2 horas», «en hora y media»
        «a las 15:30», «a las 9», «mañana a las 8»

    **No se adivina.** Si no encaja con ninguna, devuelve `None` y quien llama
    se lo pregunta a Alfa. Una alarma puesta a una hora inventada es peor que
    no ponerla: se confía en ella.
    """
    t = _plano(texto)
    ahora = ahora or datetime.now()

    # «en 20 minutos», «dentro de 2 horas»
    m = re.search(r"(?:en|dentro de)\s+(\d+(?:[.,]\d+)?)\s*([a-z]+)", t)
    if m:
        unidad = _UNIDADES.get(m.group(2))
        if unidad:
            return ahora + timedelta(
                seconds=float(m.group(1).replace(",", ".")) * unidad)

    # «en hora y media», «en media hora»
    if re.search(r"\bmedia hora\b", t):
        return ahora + timedelta(minutes=30)
    if re.search(r"\bhora y media\b", t):
        return ahora + timedelta(minutes=90)

    # «a las 15:30», «a las 9»
    m = re.search(r"a las?\s+(\d{1,2})(?::(\d{2}))?", t)
    if m:
        hora, minuto = int(m.group(1)), int(m.group(2) or 0)
        if 0 <= hora <= 23 and 0 <= minuto <= 59:
            objetivo = ahora.replace(hour=hora, minute=minuto, second=0,
                                     microsecond=0)
            if "mañana" in t or "manana" in t:
                objetivo += timedelta(days=1)
            elif objetivo <= ahora:
                # «a las 9» a las once de la mañana significa mañana a las 9.
                # Poner una alarma en el pasado no significa nada.
                objetivo += timedelta(days=1)
            return objetivo
    return None


# ───────────────────────────────────────────────────────── la lista

def poner(texto: str, para: str = "", segundos: float = 0,
          tarea: str = "") -> dict:
    """Pone una alarma. `para` es una fecha ISO, o `segundos` desde ahora.

    `tarea` enlaza la alarma con una tarea del tablero, para que pueda
    seguirla: si la tarea se completa, se borra o cambia de fecha, su alarma
    hace lo mismo (ver `tareas._alarma_de`). Sin ese enlace habria que
    adivinar cual es de cual por el texto, y el texto cambia.
    """
    texto = (texto or "").strip()
    if not texto:
        return {"success": False, "error": "Una alarma sin texto no avisa de nada."}

    if segundos and segundos > 0:
        vence = datetime.now() + timedelta(seconds=float(segundos))
    elif para:
        try:
            vence = datetime.fromisoformat(para)
        except ValueError:
            return {"success": False, "error": f"No entiendo la fecha «{para}»."}
    else:
        vence = cuando(texto)
        if not vence:
            return {"success": False,
                    "error": "No he entendido cuándo. Dímelo como «en 20 "
                             "minutos» o «a las 15:30», o dame la hora exacta."}

    a = {"id": uuid.uuid4().hex[:8], "texto": texto,
         "vence": vence.isoformat(timespec="seconds"),
         "puesta": datetime.now().isoformat(timespec="seconds"),
         "sonada": False}
    if tarea:
        a["tarea"] = tarea
    alarmas = _leer()
    alarmas.append(a)
    _escribir(alarmas)
    return {"success": True, "alarma": a}


def listar(incluir_sonadas: bool = False) -> dict:
    alarmas = sorted(_leer(), key=lambda x: x.get("vence", ""))
    if not incluir_sonadas:
        alarmas = [a for a in alarmas if not a.get("sonada")]
    return {"alarmas": alarmas, "total": len(alarmas)}


def quitar(ident: str) -> dict:
    """Quita una alarma por su id, o por un trozo de su texto."""
    alarmas = _leer()
    aguja = _plano(ident)
    quedan = [a for a in alarmas
              if a.get("id") != ident and aguja not in _plano(a.get("texto", ""))]
    if len(quedan) == len(alarmas):
        return {"success": False, "error": f"No encuentro ninguna alarma «{ident}»."}
    _escribir(quedan)
    return {"success": True, "quitadas": len(alarmas) - len(quedan)}


def quitar_de_tarea(tid: str) -> dict:
    """Quita las alarmas de una tarea. Sin tarea, no quita nada.

    Por id y no por texto: `quitar()` busca por un trozo del texto, y con eso
    borrar la tarea «llamar a Marc» se llevaria por delante la alarma «llamar
    a Marc por lo del sabado» que puso Alfa a mano.
    """
    if not tid:
        return {"success": False, "quitadas": 0}
    alarmas = _leer()
    quedan = [a for a in alarmas if a.get("tarea") != tid]
    if len(quedan) == len(alarmas):
        return {"success": True, "quitadas": 0}
    _escribir(quedan)
    return {"success": True, "quitadas": len(alarmas) - len(quedan)}


def vencidas(marcar: bool = True) -> dict:
    """Las que han sonado y nadie ha visto todavía.

    Es lo que pregunta el navegador cada poco. `marcar` las da por sonadas para
    que no salten dos veces; se puede desactivar para mirar sin consumir.

    Una vencida hace más de un día no se devuelve: con Violeta cerrada tres
    días, una alarma de hace tres días ya no es un aviso, es ruido.
    """
    ahora = datetime.now()
    alarmas = _leer()
    fuera, cambio = [], False
    for a in alarmas:
        if a.get("sonada"):
            continue
        try:
            vence = datetime.fromisoformat(a["vence"])
        except Exception:
            continue
        if vence > ahora:
            continue
        tarde = (ahora - vence).total_seconds() / 3600
        if tarde > CADUCA_HORAS:
            a["sonada"] = True          # caducada: se calla sin avisar
            cambio = True
            continue
        fuera.append({**a, "tarde_horas": round(tarde, 1)})
        if marcar:
            a["sonada"] = True
            cambio = True
    if cambio:
        _escribir(alarmas)
    return {"vencidas": fuera, "hay": len(fuera)}


def limpiar() -> dict:
    """Quita las que ya sonaron. Las pendientes no se tocan."""
    alarmas = _leer()
    quedan = [a for a in alarmas if not a.get("sonada")]
    _escribir(quedan)
    return {"success": True, "quitadas": len(alarmas) - len(quedan)}
