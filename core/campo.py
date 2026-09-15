"""El trabajo de campo: una línea por respuesta, para comparar modelos de verdad.

POR QUÉ EXISTE — Alfa, 15 de septiembre de 2026: «dejemos a qwen3.6 durante
tres días, y luego tres días con ornith haciendo un test estándar para los dos,
además de unos prompts que yo mismo listaré».

El método es el correcto. Lo que le falta es que **los datos se recojan solos**.
Un ensayo de seis días donde alguien tiene que acordarse de apuntar el tiempo
de cada respuesta produce, en la práctica, datos con agujeros — y los agujeros
no son al azar: faltan justo las veces que uno estaba concentrado trabajando,
que son las que mejor representan el uso real.

Violeta ya mide todo esto en cada vuelta. Sólo que lo enseñaba y lo tiraba.

QUÉ SE APUNTA, Y POR QUÉ ESAS COSAS

    hasta_1a_ms   el tiempo hasta la PRIMERA PALABRA VISIBLE
    razonando     cuántos tokens pensó antes de escribir nada
    total_ms      de punta a punta
    tok_s         lo que dice el motor, no una estimación
    vacia         si acabó sin decir nada

`hasta_1a_ms` es la columna que decide, y se aprendió midiendo: el 15 de
septiembre, el MISMO modelo tardó de 4,9 a 66,9 segundos en empezar a hablar
según la pregunta, y esa variación resultó ser **mayor que la diferencia entre
los dos modelos que se estaban comparando**. Sin esta columna, la comparación
se hace con la última respuesta que uno recuerde.

POR QUÉ JSONL Y NO UN JSON

Se añade al final y no se reescribe nada. Un JSON de lista hay que leerlo
entero, modificarlo y volver a escribirlo en cada respuesta — y si Violeta se
cierra a media escritura, el archivo se corrompe y se pierde el ensayo entero.
Una línea suelta rota se salta; las demás siguen ahí.

POR QUÉ LA MEDIANA Y NO LA MEDIA

Con tiempos de 4,9 a 66,9 segundos, la media la mueve una respuesta rara.
La mediana dice lo que pasa **normalmente**, que es lo que se percibe.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "campo.jsonl"

# Las columnas que se guardan. Fijas y en este orden para que el archivo se
# pueda leer con cualquier cosa, incluido un ojo humano.
COLUMNAS = ("cuando", "modelo", "backend", "modo", "hasta_1a_ms", "total_ms",
            "razonando", "prompt_tok", "salida_tok", "tok_s", "caracteres",
            "vacia", "parado", "etiqueta")


def _ruta() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "campo.jsonl" if base else _POR_DEFECTO


def apuntar(**datos) -> bool:
    """Una línea. NUNCA lanza: un registro roto no puede tumbar una respuesta.

    Esa regla no es cortesía. Si esto pudiera fallar hacia arriba, el día que
    el disco se llene Violeta dejaría de contestar por no poder apuntar cuánto
    tardó en contestar.
    """
    try:
        fila = {"cuando": datetime.now().isoformat(timespec="seconds")}
        for c in COLUMNAS[1:]:
            if c in datos and datos[c] is not None:
                fila[c] = datos[c]
        p = _ruta()
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
        return True
    except Exception:
        return False


def leer(desde: str = "", modelo: str = "", modo: str = "") -> list[dict]:
    """Las filas que encajen. Una línea ilegible se salta, no rompe el resto."""
    fuera = []
    try:
        with _ruta().open(encoding="utf-8") as fh:
            for linea in fh:
                linea = linea.strip()
                if not linea:
                    continue
                try:
                    f = json.loads(linea)
                except Exception:
                    continue
                if desde and str(f.get("cuando", "")) < desde:
                    continue
                if modelo and f.get("modelo") != modelo:
                    continue
                if modo and f.get("modo") != modo:
                    continue
                fuera.append(f)
    except FileNotFoundError:
        pass
    except Exception:
        pass
    return fuera


def _mediana(valores: list) -> float:
    v = sorted(x for x in valores if isinstance(x, (int, float)))
    if not v:
        return 0.0
    m = len(v) // 2
    return float(v[m]) if len(v) % 2 else (v[m - 1] + v[m]) / 2.0


def resumen(desde: str = "") -> dict:
    """Lo que hay por modelo, con MEDIANAS.

    Se devuelve también `n`, y eso importa más que los números: con cuatro
    respuestas no se decide nada, y sin verlo escrito es fácil olvidarlo. La
    tabla del 15 de septiembre tenía n=3 por modelo y ya parecía concluyente.
    """
    filas = leer(desde=desde)
    por_modelo: dict[str, list] = {}
    for f in filas:
        por_modelo.setdefault(f.get("modelo") or "?", []).append(f)

    fuera = []
    for modelo, fs in sorted(por_modelo.items()):
        vacias = sum(1 for f in fs if f.get("vacia"))
        fuera.append({
            "modelo": modelo,
            "n": len(fs),
            "chat": sum(1 for f in fs if f.get("modo") == "chat"),
            "agente": sum(1 for f in fs if f.get("modo") == "agente"),
            "hasta_1a_s": round(_mediana([f.get("hasta_1a_ms") for f in fs]) / 1000, 1),
            "total_s": round(_mediana([f.get("total_ms") for f in fs]) / 1000, 1),
            "razonando": int(_mediana([f.get("razonando") for f in fs])),
            "tok_s": round(_mediana([f.get("tok_s") for f in fs]), 1),
            "salida_tok": int(_mediana([f.get("salida_tok") for f in fs])),
            # El porcentaje de respuestas que acabaron sin decir nada. Es el
            # número que más duele y el que menos se mira.
            "vacias": vacias,
            "vacias_pct": round(100 * vacias / len(fs), 1) if fs else 0.0,
        })
    return {"desde": desde or "el principio", "total": len(filas),
            "modelos": fuera}
