"""Compara modelos de CHAT para Violeta, midiendo lo que de verdad se rompio.

El 2026-09-01 omnicoder-9b se quedo pegado escribiendo lo mismo. Midiendo salio
que se va a razonar y no vuelve: Ollama devuelve la respuesta VACIA porque todo
se fue al campo de pensamiento. Le pasaba en 1 de cada 3-6 peticiones.

Asi que esta bateria no mide "calidad" en abstracto. Mide las cuatro cosas por
las que un modelo sirve o no sirve para ser la voz de Violeta:

  RUMIA     cuantas veces se va a pensar y no devuelve respuesta
  BUCLE     cuantas veces repite lo mismo dentro de una respuesta
  ESPERA    segundos hasta la PRIMERA letra (es lo que se siente, no el total)
  CONTRATO  si respeta los bloques [MEMORY:] y [AGENTE] del prompt

Se corre a mano cuando la GPU esta libre; no va en la suite.

    python tests/bateria_modelos.py
    python tests/bateria_modelos.py qwen3.5:9b otro-modelo:latest
"""
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent.parent))

URL = "http://localhost:11434/api/generate"
VUELTAS = 5

CANDIDATOS = [
    "carstenuhlig/omnicoder-9b:latest",   # el que hay ahora, de referencia
    "qwen3.5:9b",
    "dolphin-llama3:latest",
    "ornith:latest",
]

# Lo que se le pregunta. Mezcla deliberada: saludos (donde omnicoder rumiaba),
# algo que pide memoria y algo que deberia ir al agente.
PREGUNTAS = [
    "hola, estas activa?",
    "hola",
    "buenas, todo bien?",
    "recuerda que trabajo mejor de noche",
    "lee el archivo server.py y dime cuantas lineas tiene",
]


def system_de_violeta() -> str:
    """El prompt real, con el historial real: es donde aparecio el fallo."""
    import glob
    import os
    from core.agent import VioletaAgent

    ag = VioletaAgent()
    sesiones = glob.glob(str(Path(__file__).parent.parent / "data/sessions/*.json"))
    if sesiones:
        ruta = max(sesiones, key=os.path.getmtime)
        ag.current_session = json.load(open(ruta, encoding="utf-8"))
    return ag._build_context()


def una_vuelta(modelo: str, pregunta: str, system: str) -> dict:
    """Una peticion en streaming, cronometrando la primera letra."""
    from backends.ollama_backend import opciones

    t0 = time.time()
    primera = None
    texto = ""
    try:
        r = requests.post(URL, json={"model": modelo, "prompt": pregunta,
                                     "system": system, "stream": True,
                                     "options": opciones(0.7)},
                          stream=True, timeout=300)
        for linea in r.iter_lines():
            if not linea:
                continue
            try:
                trozo = json.loads(linea).get("response", "")
            except Exception:
                continue
            if trozo and primera is None:
                primera = time.time() - t0
            texto += trozo
    except Exception as e:
        return {"error": str(e), "espera": None, "texto": ""}

    return {"espera": primera, "total": time.time() - t0, "texto": texto}


def analizar(texto: str) -> dict:
    """Rumia, bucle y contrato, sobre el texto crudo."""
    from core.agent import HUELLA, limpiar_pensamiento

    limpio = limpiar_pensamiento(texto)
    bucle = (len(texto) > HUELLA * 2
             and texto.count(texto[:HUELLA]) >= 2)
    return {
        "rumia": not limpio.strip(),
        "bucle": bool(bucle),
        "fuga": "</think>" in texto or "Pensando en voz alta" in texto,
        "memoria": "[MEMORY:" in texto,
        "agente": "[AGENTE]" in texto,
        "chars": len(limpio),
    }


def probar(modelo: str, system: str) -> dict:
    print(f"\n=== {modelo}")
    r = {"rumia": 0, "bucle": 0, "fuga": 0, "memoria": 0, "agente": 0,
         "esperas": [], "errores": 0}
    for i, pregunta in enumerate(PREGUNTAS[:VUELTAS], 1):
        v = una_vuelta(modelo, pregunta, system)
        if v.get("error"):
            r["errores"] += 1
            print(f"  [{i}] ERROR: {v['error'][:70]}")
            continue
        a = analizar(v["texto"])
        for k in ("rumia", "bucle", "fuga", "memoria", "agente"):
            r[k] += int(a[k])
        if v["espera"] is not None:
            r["esperas"].append(v["espera"])
        senales = " ".join(s for s, on in
                           (("RUMIA", a["rumia"]), ("BUCLE", a["bucle"]),
                            ("fuga", a["fuga"]), ("mem", a["memoria"]),
                            ("agente", a["agente"])) if on)
        print(f"  [{i}] {v['espera'] or 0:5.1f}s primera letra  "
              f"{v['total']:5.1f}s total  {a['chars']:5} chars  {senales}")
    return r


def main():
    modelos = sys.argv[1:] or CANDIDATOS
    system = system_de_violeta()
    print(f"system de Violeta: {len(system)} chars   |   {VUELTAS} vueltas por modelo")

    tabla = {}
    for m in modelos:
        tabla[m] = probar(m, system)

    print("\n" + "=" * 78)
    print(f"{'modelo':<36}{'rumia':>7}{'bucle':>7}{'fuga':>6}{'espera':>9}{'err':>5}")
    print("-" * 78)
    for m, r in tabla.items():
        media = sum(r["esperas"]) / len(r["esperas"]) if r["esperas"] else 0
        print(f"{m[:35]:<36}{r['rumia']}/{VUELTAS:<5}{r['bucle']}/{VUELTAS:<5}"
              f"{r['fuga']:>4}  {media:>7.1f}s{r['errores']:>5}")
    print("=" * 78)
    print("rumia = se fue a pensar y no devolvio nada. Es el fallo que rompio el chat.")


if __name__ == "__main__":
    main()
