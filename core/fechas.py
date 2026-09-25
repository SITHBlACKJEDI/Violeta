# -*- coding: utf-8 -*-
"""Qué periodo es «el martes», «la semana pasada» o «ayer». Mira hacia ATRÁS.

Alfa, 24 de septiembre de 2026, auditando la memoria: «ella debería poder
responder cualquier cosa de los días pasados». Medido ese día, no podía. Los
datos tenían su fecha —doce episodios, veintiséis entradas de diario, diez
hechos, todos con marca de tiempo— pero `Memory.search("2026-09-21")` devolvía
**cero resultados** aunque había entradas de ese día: la búsqueda miraba los
textos y nunca la fecha. La información estaba y la puerta no existía. Esto es
la puerta.

POR QUÉ UN MÓDULO APARTE Y NO DENTRO DE `alarmas.py`
----------------------------------------------------
`alarmas.cuando()` interpreta el FUTURO: «el martes» para una alarma es el
martes que viene, y «a las 9» a las once de la mañana significa mañana. Aquí
«el martes» es el martes que pasó, porque a la memoria se le pregunta por lo
que ya ocurrió.

Son dos vocabularios distintos con las mismas palabras. Juntarlos en una
función daría la respuesta correcta la mitad de las veces, que es la peor
proporción que existe: suficientes aciertos para que parezca que funciona, y
suficientes fallos para que no se pueda confiar.

LA REGLA QUE MANDA
------------------
Lo que no se entiende devuelve `None` y quien llama lo dice. Contestar sobre
un periodo inventado es la forma más cara de equivocarse aquí: la respuesta
suena igual de segura tanto si el periodo era el que pedías como si no. Es la
misma regla de `alarmas.cuando()` y de `SPEC §2.4`.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timedelta

DIAS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")


def _plano(texto: str) -> str:
    """Sin acentos y en minúsculas: «miércoles» y «miercoles» son lo mismo."""
    t = unicodedata.normalize("NFD", str(texto or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn").strip()


def _dia(d: datetime) -> tuple[datetime, datetime]:
    """Un día entero, de su primer segundo al último."""
    ini = d.replace(hour=0, minute=0, second=0, microsecond=0)
    return ini, ini.replace(hour=23, minute=59, second=59)


def _ultimo_dia_del_mes(d: datetime) -> datetime:
    siguiente = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return siguiente - timedelta(days=1)


def periodo(texto: str, ahora: datetime | None = None):
    """(desde, hasta) del periodo que nombra el texto, o `None` si no se entiende.

    `ahora` se puede fijar, y no es un adorno de pruebas: una función cuyo
    resultado depende del reloj del sistema sólo se puede probar esperando a
    esa hora. El 24 de septiembre una prueba que no lo fijaba pasó toda la
    tarde en verde y falló a las 22:33 al cruzar la medianoche.
    """
    ahora = ahora or datetime.now()
    t = _plano(texto)
    if not t:
        return None

    # ── Los días sueltos ───────────────────────────────────────────────
    if t in ("hoy", "el dia de hoy"):
        return _dia(ahora)
    if "anteayer" in t or "antes de ayer" in t:
        return _dia(ahora - timedelta(days=2))
    if "ayer" in t:
        return _dia(ahora - timedelta(days=1))

    # ── Semanas y meses ────────────────────────────────────────────────
    # Se miran ANTES que los días por su nombre: «la semana pasada» contiene
    # la palabra «semana», no un día, pero «el lunes pasado» sí es un día.
    if "semana" in t:
        lunes = (ahora - timedelta(days=ahora.weekday())).replace(
            hour=0, minute=0, second=0, microsecond=0)
        if "pasada" in t or "anterior" in t:
            ini = lunes - timedelta(days=7)
            return ini, (ini + timedelta(days=6)).replace(hour=23, minute=59, second=59)
        return lunes, (lunes + timedelta(days=6)).replace(hour=23, minute=59, second=59)

    if "mes" in t:
        primero = ahora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if "pasado" in t or "anterior" in t:
            fin = primero - timedelta(days=1)
            ini = fin.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            return ini, fin.replace(hour=23, minute=59, second=59)
        return primero, _ultimo_dia_del_mes(primero).replace(hour=23, minute=59, second=59)

    # ── «los últimos N días» ───────────────────────────────────────────
    m = re.search(r"ultim[oa]s?\s+(\d+)\s*dias?", t)
    if m:
        n = max(1, int(m.group(1)))
        ini, _ = _dia(ahora - timedelta(days=n - 1))
        return ini, _dia(ahora)[1]

    # ── Una fecha exacta ───────────────────────────────────────────────
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", t)
    if m:
        try:
            return _dia(datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))))
        except ValueError:
            return None

    # «21 de septiembre», «3 de agosto de 2026»
    m = re.search(r"\b(\d{1,2})\s+de\s+([a-z]+)(?:\s+de\s+(\d{4}))?", t)
    if m and m.group(2) in MESES:
        try:
            return _dia(datetime(int(m.group(3) or ahora.year),
                                 MESES.index(m.group(2)) + 1, int(m.group(1))))
        except ValueError:
            return None

    # ── Un día por su nombre ───────────────────────────────────────────
    for i, nombre in enumerate(DIAS):
        if re.search(rf"\b{nombre}\b", t):
            # HACIA ATRÁS: si ese día aún no ha llegado esta semana, es el de
            # la semana pasada. En memoria no se puede preguntar por mañana.
            atras = (ahora.weekday() - i) % 7
            return _dia(ahora - timedelta(days=atras))

    # ── «el 30», un día del mes ────────────────────────────────────────
    # Va la ÚLTIMA: un número suelto es lo más ambiguo que hay, y sólo cuenta
    # cuando va precedido de «el», que es como se dice una fecha.
    m = re.search(r"\bel\s+(\d{1,2})\b", t)
    if m:
        dia = int(m.group(1))
        if 1 <= dia <= 31:
            try:
                d = ahora.replace(day=dia, hour=0, minute=0, second=0, microsecond=0)
            except ValueError:
                return None
            if d.date() > ahora.date():
                # Ese día de este mes todavía no ha ocurrido.
                fin_anterior = ahora.replace(day=1) - timedelta(days=1)
                try:
                    d = fin_anterior.replace(day=dia, hour=0, minute=0,
                                             second=0, microsecond=0)
                except ValueError:
                    return None
            return _dia(d)

    return None


def legible(desde: datetime, hasta: datetime) -> str:
    """«el 23 de septiembre» o «del 14 al 20 de septiembre».

    Sirve para que la respuesta diga SOBRE QUÉ contestó. Sin esto, «no hay
    nada» deja al lector sin saber si el periodo buscado era el que pedía; con
    esto, un malentendido se ve a la primera.
    """
    if desde.date() == hasta.date():
        return f"el {desde.day} de {MESES[desde.month - 1]}"
    if desde.month == hasta.month:
        return f"del {desde.day} al {hasta.day} de {MESES[desde.month - 1]}"
    return (f"del {desde.day} de {MESES[desde.month - 1]} "
            f"al {hasta.day} de {MESES[hasta.month - 1]}")
