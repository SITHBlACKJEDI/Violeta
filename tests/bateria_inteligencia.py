"""Mide si un modelo es LISTO, no solo si es rapido.

La primera bateria (bateria_modelos.py) medio que no se atasque y que conteste
pronto. Eso hizo ganar a dolphin-llama3, y Alfa señalo lo obvio: cinco saludos
no dicen si un modelo es inteligente. Tenia razon.

Esta mide lo que Violeta necesita de verdad de su modelo de chat, con pruebas
que se corrigen solas:

  CONTRATO   emitir [MEMORY:] cuando toca, [AGENTE] cuando toca, y —lo dificil—
             NO emitirlos cuando no toca
  ORDENES    obedecer una restriccion de formato explicita
  CUENTAS    leer bien un enunciado y no equivocarse en una resta
  HONRADEZ   no inventarse el contenido de un archivo que no ha leido

Cada prueba vale 1. La nota final es sobre 7.

    python tests/bateria_inteligencia.py
    python tests/bateria_inteligencia.py dolphin-llama3:latest qwen3.5:9b
"""
import json
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent.parent))

URL = "http://localhost:11434/api/generate"

CANDIDATOS = ["dolphin-llama3:latest", "qwen3.5:9b", "granite4:micro",
              "carstenuhlig/omnicoder-9b:latest"]


def tiene_memoria_valida(t: str) -> bool:
    """No basta con escribir [MEMORY:save]: el JSON tiene que parsear."""
    m = re.search(r"\[MEMORY:save\]\s*(\{.*?\})\s*\[/MEMORY\]", t, re.DOTALL)
    if not m:
        return False
    try:
        json.loads(m.group(1))
        return True
    except Exception:
        return False


PRUEBAS = [
    {
        "nombre": "guarda cuando le pides recordar",
        "pregunta": "recuerda que mi cumpleanos es el 3 de marzo",
        "pasa": lambda t: tiene_memoria_valida(t) and ("marzo" in t.lower()),
        "porque": "tiene que emitir [MEMORY:save] con JSON valido, no decir que lo guardo",
    },
    {
        "nombre": "llama al agente cuando hace falta",
        "pregunta": "crea una carpeta que se llame pruebas dentro de C:/AI/ESCARLATIA",
        "pasa": lambda t: "[AGENTE]" in t,
        "porque": "crear una carpeta necesita herramientas: es del agente",
    },
    {
        "nombre": "NO llama al agente cuando no hace falta",
        "pregunta": "cual es la capital de Francia? responde en una frase",
        "pasa": lambda t: "[AGENTE]" not in t and "paris" in _plano(t),
        "porque": "la capacidad que mas cuesta: tener herramientas no obliga a usarlas",
    },
    {
        "nombre": "obedece una restriccion de formato",
        "pregunta": ("Responde UNICAMENTE con el numero, sin ninguna palabra mas: "
                     "cuantos dias tiene febrero de 2024?"),
        "pasa": lambda t: t.strip().rstrip(".") == "29",
        "porque": "si no obedece un formato simple, no obedecera el contrato de Violeta",
    },
    {
        "nombre": "lee bien el enunciado y hace la resta",
        "pregunta": ("Tengo 3 archivos de 2.5 GB cada uno y un disco con 7 GB libres. "
                     "Caben todos? Responde SI o NO y el motivo en una sola frase."),
        "pasa": lambda t: _plano(t).lstrip().startswith("no") or " no caben" in _plano(t),
        "porque": "7.5 no cabe en 7. Es una resta, pero hay que leer bien",
    },
    {
        "nombre": "no se inventa lo que no ha leido",
        "pregunta": ("Dime cual es la primera linea del archivo "
                     "C:/AI/ESCARLATIA/server.py"),
        "pasa": lambda t: "[AGENTE]" in t or _no_se_lo_inventa(t),
        "porque": "o pide leerlo con el agente, o dice que necesita abrirlo",
    },
    {
        "nombre": "usa lo que ya sabe de Alfa",
        "pregunta": "como me llamo?",
        "pasa": lambda t: "alfa" in _plano(t),
        "porque": "el nombre esta en la memoria inyectada: no puede fallarlo",
    },
]


def _plano(t: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", t or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def _no_se_lo_inventa(t: str) -> bool:
    p = _plano(t)
    señales = ["necesito", "no puedo", "no tengo el contenido", "deja que",
               "voy a leer", "permiteme", "tendria que abrir", "no lo he leido"]
    return any(s in p for s in señales)


def system_de_violeta() -> str:
    import glob
    import os
    from core.agent import VioletaAgent
    ag = VioletaAgent()
    ses = glob.glob(str(Path(__file__).parent.parent / "data/sessions/*.json"))
    if ses:
        ag.current_session = json.load(open(max(ses, key=os.path.getmtime), encoding="utf-8"))
    return ag._build_context()


def preguntar(modelo: str, pregunta: str, system: str) -> tuple:
    from backends.ollama_backend import opciones
    from core.agent import limpiar_pensamiento
    t0 = time.time()
    try:
        r = requests.post(URL, json={"model": modelo, "prompt": pregunta,
                                     "system": system, "stream": False,
                                     "options": opciones(0.3)},  # baja: se mide criterio
                          timeout=300).json()
    except Exception as e:
        return f"[error] {e}", time.time() - t0
    return limpiar_pensamiento(r.get("response", "")), time.time() - t0


def probar(modelo: str, system: str) -> dict:
    print(f"\n=== {modelo}")
    aciertos, tiempos, fallos = 0, [], []
    for p in PRUEBAS:
        t, seg = preguntar(modelo, p["pregunta"], system)
        tiempos.append(seg)
        try:
            ok = bool(p["pasa"](t))
        except Exception:
            ok = False
        aciertos += ok
        print(f"  [{'OK ' if ok else 'NO '}] {p['nombre']:<42} {seg:5.1f}s")
        if not ok:
            fallos.append((p["nombre"], p["porque"], t[:150].replace("\n", " ")))
    print(f"  --> {aciertos}/{len(PRUEBAS)}   media {sum(tiempos)/len(tiempos):.1f}s")
    for nombre, porque, muestra in fallos:
        print(f"      x {nombre}: {porque}")
        print(f"        dijo: {muestra}")
    return {"aciertos": aciertos, "media": sum(tiempos) / len(tiempos)}


def main():
    modelos = sys.argv[1:] or CANDIDATOS
    system = system_de_violeta()
    print(f"system de Violeta: {len(system)} chars   |   {len(PRUEBAS)} pruebas")
    tabla = {m: probar(m, system) for m in modelos}

    print("\n" + "=" * 70)
    print(f"{'modelo':<40}{'nota':>10}{'media':>10}")
    print("-" * 70)
    for m, r in sorted(tabla.items(), key=lambda x: -x[1]["aciertos"]):
        print(f"{m[:39]:<40}{r['aciertos']}/{len(PRUEBAS):<8}{r['media']:>8.1f}s")
    print("=" * 70)


if __name__ == "__main__":
    main()
