# -*- coding: utf-8 -*-
"""HUMO: probar la Violeta VIVA, de punta a punta, en un par de minutos.

Alfa, 17 de septiembre de 2026: «diseña un sistema de pruebas completo para
probar todas las funciones que tiene Violeta… tanto para que la pongas a
prueba tú como para que entre tú y yo hagamos varias pruebas».

Las 1.200 pruebas de `tests/` prueban el CÓDIGO con datos aislados. Esto es
otra cosa: le pega al servidor que está corriendo en 127.0.0.1:8000, con los
datos de verdad, y dice qué contesta y qué no. Es lo que habría cazado el 16
de septiembre que el servidor que contestaba era de hace trece horas.

    python tests/humo.py              lo rápido: endpoints, tablero, alarmas, documentos
    python tests/humo.py --chat       + un turno de chat real (el modelo tarda)
    python tests/humo.py --agente     + una tanda de agente inocua (leer un archivo)
    python tests/humo.py --todo       las tres cosas

Cada línea es OK o FALLA, con el motivo. Sale con código 1 si algo falló, para
que `Violeta.bat pruebas` lo pueda decir. Lo que crea (una tarea, una alarma,
un documento) lo borra al terminar: la prueba no deja huella en el tablero.
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

try:
    import requests
except ImportError:                                   # pragma: no cover
    print("Hace falta `requests` (ya es dependencia de Violeta).")
    sys.exit(2)

BASE = "http://127.0.0.1:8000"
GETS = [
    "/api/health", "/api/status", "/api/backends", "/api/backends/health",
    "/api/backends/models", "/api/model-selections", "/api/modelos/estado",
    "/api/motores", "/api/reposo", "/api/alarmas", "/api/alarmas/vencidas",
    "/api/documentos", "/api/tareas", "/api/tareas/columnas", "/api/tareas/resumen",
    "/api/tareas/etiquetas", "/api/biblioteca", "/api/biblioteca/etiquetas",
    "/api/memory", "/api/facts", "/api/preferences", "/api/projects", "/api/learning",
    "/api/episodes", "/api/daily-log", "/api/sessions", "/api/skills", "/api/habilidades",
    "/api/canales", "/api/campo", "/api/campo/filas", "/api/carpetas", "/api/cerebro",
    "/api/contexto", "/api/contexto/modelos", "/api/avisos", "/api/arranque",
    "/api/laboratorio", "/api/rutas", "/api/personality", "/api/personality/full",
    "/api/personality/evolution", "/api/user/profile", "/api/user/setup", "/api/users",
    "/api/greeting", "/api/agent/state", "/api/agent/memory", "/api/deshacer/historial",
    "/api/fs/sandbox", "/api/parar", "/api/ajustes", "/api/gauntlet", "/api/cerebro_wiki",
]

fallos = 0


def linea(ok: bool, que: str, detalle: str = "") -> None:
    global fallos
    if not ok:
        fallos += 1
    marca = "OK   " if ok else "FALLA"
    print(f"  {marca} {que}" + (f"  — {detalle}" if detalle else ""))


def get(ruta, **kw):
    return requests.get(BASE + ruta, timeout=kw.pop("timeout", 20), **kw)


def post(ruta, cuerpo, **kw):
    return requests.post(BASE + ruta, json=cuerpo, timeout=kw.pop("timeout", 30), **kw)


# --------------------------------------------------------------- bloques

def servidor():
    print("\nSERVIDOR")
    try:
        h = get("/api/health").json()
    except Exception as e:
        linea(False, "el servidor no contesta en :8000", str(e)[:80])
        print("\nSin servidor no hay nada más que probar. Arráncala con Violeta.bat.")
        sys.exit(1)
    linea(h.get("status") == "ok", "health", f"v{h.get('version')} · pid {h.get('pid')} · arrancado {h.get('arrancado')}")
    r = get("/api/reposo").json()
    linea(not r.get("dormida"), "no está en reposo", f"{r.get('libre_gb')} GB libres")
    sel = get("/api/model-selections").json()
    linea(bool(sel.get("chat_model")), "modelo elegido", f"chat {sel.get('chat_backend')}/{sel.get('chat_model')} · agente {sel.get('agent_model')}")
    bh = get("/api/backends/health", timeout=25).json()
    linea(bh.get(sel.get("chat_backend", ""), False), "el motor del chat responde", json.dumps(bh))


def endpoints():
    print(f"\nENDPOINTS ({len(GETS)} GET sin parámetros)")
    malos = []
    for u in GETS:
        try:
            r = get(u, timeout=25)
            if r.status_code >= 400:
                malos.append(f"{u} → {r.status_code}")
        except Exception as e:
            malos.append(f"{u} → {type(e).__name__}")
    linea(not malos, f"{len(GETS) - len(malos)} de {len(GETS)} contestan", "; ".join(malos[:6]))


def tablero():
    print("\nTABLERO")
    r = post("/api/tareas", {"texto": "[humo] tarea de prueba, se borra sola", "prioridad": "baja"}).json()
    tid = (r.get("tarea") or r).get("id")
    linea(bool(tid), "crear una tarea", r.get("error", ""))
    if not tid:
        return
    m = post(f"/api/tareas/{tid}/mover", {"estado": "en_curso"}).json()
    linea(m.get("success", False), "moverla a «En curso»", m.get("error", ""))
    e = requests.put(BASE + f"/api/tareas/{tid}", json={"nota": "editada por humo"}, timeout=20).json()
    linea(e.get("success", False), "editarle la nota", e.get("error", ""))
    b = requests.delete(BASE + f"/api/tareas/{tid}", timeout=20).json()
    linea(b.get("success", False), "borrarla", b.get("error", ""))


def alarmas():
    print("\nALARMAS")
    r = post("/api/alarmas", {"texto": "[humo] prueba en 45 minutos"})
    ok = r.status_code == 200
    linea(ok, "poner «en 45 minutos»", "" if ok else r.text[:100])
    lista = get("/api/alarmas").json().get("alarmas", [])
    mias = [a for a in lista if "[humo]" in a.get("texto", "")]
    linea(bool(mias), "aparece en la lista")
    for a in mias:
        requests.delete(BASE + f"/api/alarmas/{a['id']}", timeout=20)
    quedan = [a for a in get("/api/alarmas").json().get("alarmas", []) if "[humo]" in a.get("texto", "")]
    linea(not quedan, "se quita")
    r = post("/api/alarmas", {"texto": "[humo] cuando salga la luna"})
    linea(r.status_code >= 400, "lo que no entiende NO lo pone", "" if r.status_code >= 400 else "la puso con una hora inventada")


def documentos():
    print("\nDOCUMENTOS")
    tmp = Path(tempfile.gettempdir()) / "humo_violeta.md"
    tmp.write_text("# Prueba de humo\n\n## Margen de seguridad\n\nComprar por debajo de lo que vale, "
                   "con una palabra rara para buscarla: zarigüeya.\n", encoding="utf-8")
    r = post("/api/documentos", {"ruta": str(tmp)}).json()
    linea(r.get("success", False), "guardar un .md", r.get("error", ""))
    b = post("/api/documentos/buscar", {"consulta": "zarigüeya"}).json()
    hallado = any("zarig" in (t.get("texto") or "") for t in b.get("trozos", b.get("resultados", [])))
    linea(hallado, "encontrar el trozo por una palabra", "" if hallado else json.dumps(b)[:120])
    o = requests.delete(BASE + "/api/documentos", params={"ruta": str(tmp)}, timeout=20)
    linea(o.status_code == 200, "olvidarlo", "" if o.status_code == 200 else o.text[:100])
    tmp.unlink(missing_ok=True)


def ajustes():
    print("\nAJUSTES DEL MOTOR")
    a = get("/api/ajustes").json()
    aj = a.get("ajustes", {})
    linea(all(k in aj for k in ("presupuesto", "techo_chat", "techo_agente")), "los tres números",
          f"presupuesto {aj.get('presupuesto')} · chat {aj.get('techo_chat')} · agente {aj.get('techo_agente')}")
    linea(all(len(f.get("explica", "")) > 60 for f in a.get("fichas", {}).values()), "cada uno con su explicación")
    linea(aj.get("techo_chat", 0) == 0 or aj.get("techo_chat", 0) > aj.get("presupuesto", 0),
          "la red del chat va por encima del presupuesto",
          "" if aj.get("techo_chat", 0) == 0 or aj.get("techo_chat", 0) > aj.get("presupuesto", 0)
          else "el cliente cortaría antes que el servidor y tiraría el razonamiento")


def chat():
    print("\nCHAT (un turno real; el modelo tarda)")
    t = time.time()
    try:
        r = requests.post(BASE + "/api/chat/stream", json={
            "message": "Contesta en una frase: qué hora es y cuántas tareas tengo pendientes.",
            "history": []}, stream=True, timeout=600)
        fin = None
        for l in r.iter_lines():
            if l and l.startswith(b"data: "):
                try:
                    d = json.loads(l[6:])
                except Exception:
                    continue
                if d.get("tipo") == "fin":
                    fin = d
    except Exception as e:
        linea(False, "el turno terminó", str(e)[:100])
        return
    seg = time.time() - t
    linea(bool(fin and fin.get("success")), "el turno terminó", f"{seg:.0f} s")
    if not fin:
        return
    texto = fin.get("content") or ""
    linea(bool(texto.strip()), "contestó algo", texto[:100].replace("\n", " "))
    linea(":" in texto and any(ch.isdigit() for ch in texto), "dice una hora", "")
    c = fin.get("cuentas") or {}
    linea(bool(c.get("hay")), "el motor dio las cuentas", f"{c.get('salida')} tok · {c.get('tok_s')} tok/s")
    linea("[error" not in texto.lower(), "sin error de motor en el texto")


def agente():
    print("\nAGENTE (una tanda inocua: leer run.py)")
    t = time.time()
    try:
        r = requests.post(BASE + "/api/agent/stream", json={
            "instruction": "Lee el archivo C:/AI/ESCARLATIA/run.py y dime en una frase qué hace. No toques nada.",
            "max_steps": 4, "auto_confirm": False}, stream=True, timeout=900)
        eventos = []
        for l in r.iter_lines():
            if l and l.startswith(b"data: "):
                try:
                    eventos.append(json.loads(l[6:]))
                except Exception:
                    pass
    except Exception as e:
        linea(False, "la tanda terminó", str(e)[:100])
        return
    seg = time.time() - t
    tipos = [e.get("tipo") or e.get("type") for e in eventos]
    linea(bool(eventos), "la tanda terminó", f"{seg:.0f} s · {len(eventos)} eventos · {sorted(set(map(str, tipos)))[:8]}")
    uso = any("fs_read" in json.dumps(e, ensure_ascii=False) for e in eventos)
    linea(uso, "usó fs_read (no se lo inventó)")
    final = [e for e in eventos if (e.get("tipo") or e.get("type")) in ("fin", "final", "done", "final_answer")]
    linea(bool(final), "dio una respuesta final")


# --------------------------------------------------------------- main

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Humo: prueba la Violeta viva.")
    ap.add_argument("--chat", action="store_true")
    ap.add_argument("--agente", action="store_true")
    ap.add_argument("--todo", action="store_true")
    a = ap.parse_args()

    print(f"HUMO · {BASE} · {time.strftime('%Y-%m-%d %H:%M')}")
    servidor()
    endpoints()
    tablero()
    alarmas()
    documentos()
    ajustes()
    if a.chat or a.todo:
        chat()
    if a.agente or a.todo:
        agente()
    print()
    print("TODO EN ORDEN." if not fallos else f"{fallos} FALLA(S). Mira arriba.")
    sys.exit(1 if fallos else 0)
