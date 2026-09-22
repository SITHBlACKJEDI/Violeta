# -*- coding: utf-8 -*-
"""M0: cuánto cuesta un paso de agente en esta máquina. Spec §9.

Corre las 12 tareas estándar del agente (PRUEBAS.md) una detrás de otra por la
API, con auto_confirm para que no se quede esperando un clic, y lee del ensayo
de campo lo que importa para el Gauntlet: pasos por tarea, minutos por paso,
tokens razonados, y cuántas contestaron. Ese dato fija `max_pasos_por_intento`
y cuántas tareas caben en 30 minutos.

    python tests/medir_agente.py            las 12
    python tests/medir_agente.py 1 2 3      solo esas

CUIDADO: usa el modelo de verdad. Ningún otro modelo cargado mientras corre.
Las tareas que escriben lo hacen en C:/AI/pruebas, nunca en el repo.
"""
import json
import sys
import time
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8000"
TAREAS = {
    1: "Lee C:/AI/ESCARLATIA/run.py y dime en una frase qué hace.",
    2: "Lista los .py de C:/AI/ESCARLATIA/core y cuenta cuántos hay.",
    3: "Busca en C:/AI/ESCARLATIA/core dónde se define TECHO_RAZONAR y dime archivo y línea.",
    4: "Crea C:/AI/pruebas/nota.txt con la fecha de hoy.",
    5: "Cambia en C:/AI/pruebas/nota.txt la fecha por la palabra mañana.",
    6: "Borra C:/AI/pruebas/nota.txt.",
    7: "Crea una tarea en el tablero que diga 'probar el agente' con prioridad alta y muévela a en curso.",
    8: "¿Qué tiempo hace en Bogotá?",
    9: "Ejecuta en Python print(2**32) y dime el resultado.",
    10: "Guarda C:/AI/ESCARLATIA/PRUEBAS.md en documentos y busca dónde habla de alarmas.",
    11: "Pon una alarma para dentro de 3 minutos que diga 'fin de la prueba'.",
    12: "Dime qué herramientas tienes, agrupadas por familia.",
}


def dormida() -> bool:
    """¿Está Violeta en reposo? Si lo está, no hay nada que medir.

    Se pregunta ANTES de gastar una hora de máquina. El 21 de septiembre a las
    21:38 no se preguntaba, y las nueve tareas volvieron en cero segundos con
    la respuesta «estoy en reposo» — que es verdad y es correcta por su parte,
    pero no es una medida.
    """
    try:
        return bool(requests.get(BASE + "/api/reposo", timeout=5).json().get("dormida"))
    except Exception:
        return False      # Si no se puede preguntar, que no bloquee la medida.


def estado_de(fin: dict | None, pasos: int) -> str:
    """Cómo terminó una tarea. Ver tests/test_medir_agente.py.

    LOS PASOS MANDAN SOBRE LO QUE DIGA EL EVENTO. Una tarea que termina con
    CERO pasos ejecutados no se resolvió, conteste lo que conteste y traiga el
    `status` que traiga: es `sin pasos`, y se cuenta aparte. Una medida que
    inventa nueve éxitos es peor que una que falla, porque un error se ve y un
    «9/9 terminaron» se archiva y se cita.
    """
    if fin is None:
        return "sin fin"
    if fin.get("tipo") == "error":
        return fin.get("status") or "error"
    if pasos <= 0:
        return "sin pasos"
    # El bucle emite `fin` SIN `status` cuando termina bien (agent_mode.py, la
    # salida normal) y CON `status` cuando sale por `terminar()`. Medido el
    # 21-sep: sin esto se etiquetaban «sin fin» doce tareas que sí terminaron.
    return fin.get("status") or "done"


def correr(n, texto):
    t0 = time.time()
    pasos = 0
    fin = None
    r = requests.post(BASE + "/api/agent/stream",
                      json={"instruction": texto, "max_steps": 12, "auto_confirm": True},
                      stream=True, timeout=1800)
    for l in r.iter_lines():
        if not l or not l.startswith(b"data: "):
            continue
        try:
            d = json.loads(l[6:])
        except Exception:
            continue
        if d.get("tipo") == "ejecutando":
            pasos += 1
        if d.get("tipo") in ("fin", "error"):
            fin = d
    return {"n": n, "segundos": round(time.time() - t0), "pasos": pasos,
            "estado": estado_de(fin, pasos),
            "respuesta": ((fin or {}).get("respuesta") or (fin or {}).get("error") or "")[:120]}


if __name__ == "__main__":
    if dormida():
        print("Violeta está en reposo: soltó los modelos y va a rechazar las doce\n"
              "tareas en cero segundos. Despiértala con el botón de reposo (o\n"
              "POST /api/reposo con {\"dormir\": false}) y vuelve a lanzarlo.")
        sys.exit(2)
    Path("C:/AI/pruebas").mkdir(parents=True, exist_ok=True)
    pedidas = [int(x) for x in sys.argv[1:]] or sorted(TAREAS)
    filas = []
    for n in pedidas:
        print(f"[{n:2}] {TAREAS[n][:70]}", flush=True)
        f = correr(n, TAREAS[n])
        filas.append(f)
        print(f"     {f['segundos']} s · {f['pasos']} pasos · {f['estado']} · {f['respuesta']}", flush=True)
    seg = sorted(f["segundos"] for f in filas)
    pas = sorted(f["pasos"] for f in filas)
    med = lambda xs: xs[len(xs) // 2] if xs else 0
    hechas = sum(f["estado"] == "done" for f in filas)
    vacias = sum(f["estado"] == "sin pasos" for f in filas)
    print(f"\n{len(filas)} tareas · mediana {med(seg)} s/tarea · mediana {med(pas)} pasos/tarea · "
          f"{round(med(seg) / max(1, med(pas)))} s/paso · "
          f"{hechas} terminaron")
    if vacias:
        # Se dice aparte y en voz alta: son las que NO cuentan para nada.
        print(f"*** {vacias} tarea(s) no ejecutaron un solo paso: NO son medida. "
              f"Mira si se durmió a mitad o si el motor se cayó.")
    print("Ahora mira data/campo.jsonl (modo=agente): razonando, hasta_1a_ms, tok_s por paso.")
    Path("C:/AI/pruebas/medir_agente.json").write_text(json.dumps(filas, ensure_ascii=False, indent=1),
                                                          encoding="utf-8")
