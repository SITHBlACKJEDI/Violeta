# -*- coding: utf-8 -*-
"""El orquestador del Gauntlet. Spec §6: objetivo → tareas → ejecutar → verificar → checkpoint → informe.

ENCIMA DEL BUCLE QUE YA EXISTE. No hay otro bucle de agente: `run_agent_loop`
hace cada tarea, con `auto_confirm=True` porque dentro del workspace la
autonomía es total, con la lista blanca del manifiesto y con la constitución
en el prompt. Lo que añade esto es la coreografía: una tarea a la vez,
verificar con evidencia, guardar con git, reintentar con el diagnóstico, parar
a tiempo, e informar.

SIN GRAFO. Lista ordenada de tareas de una frase. El grafo llega cuando una
noche real enseñe que hace falta (spec §10). `dependencias` ya está en la
Tarea para que entre sin migrar datos.

`verificada` la pone SOLO el verificador. Si el modelo dice «hecho» y la suite
falla, es un intento fallido, y el workspace vuelve al último checkpoint.

SIN PROGRESO, a nivel de intento en M1: un intento que no cambió nada en disco
es un intento que no avanzó, y se diagnostica como tal. Por paso —«K pasos sin
cambios → pausa»— llega en M3, cuando el crítico.
"""
from __future__ import annotations

import json
import re
import threading
import time
from datetime import datetime
from pathlib import Path

from .agent_mode import run_agent_loop
from . import gauntlet_contrato as contrato
from .gauntlet_fronteras import workspace_valido, instantanea, hubo_cambios
from . import gauntlet_verificar as verificar

# Las corridas vivas de este proceso, para que la API las vea y las pare.
ACTIVOS: dict[str, dict] = {}

_LISTA = re.compile(r"\[.*\]", re.DOTALL)


def _desenvolver(texto: str) -> str:
    t = (texto or "").strip()
    if t.startswith("```"):
        t = t.strip("`")
        t = t.split("\n", 1)[1] if "\n" in t else t
    return t.strip()


def planificar(manifiesto: dict, router) -> list:
    """Una llamada al modelo: el objetivo y el listón → lista JSON de tareas de una frase."""
    system = ("Eres la planificadora de un Gauntlet. Divide el objetivo en tareas de UNA frase, "
              "cada una verificable por sí sola con tests. Contesta SOLO con una lista JSON de "
              f"cadenas, como máximo {manifiesto['max_tareas']}, en el orden en que se hacen.")
    prompt = (f"OBJETIVO: {manifiesto['objetivo']}\nLISTÓN: {manifiesto['liston']}\n"
              f"WORKSPACE: vacío salvo lo que ya haya.\nLista JSON de tareas:")
    try:
        r = router.active_backend.generate(prompt, system)
        texto = r.get("content", "") if isinstance(r, dict) else str(r)
        m = _LISTA.search(_desenvolver(texto))
        lista = json.loads(m.group(0)) if m else []
    except Exception:
        return []
    limpias = [str(x).strip() for x in lista if isinstance(x, (str, int, float)) and str(x).strip()]
    return limpias[: manifiesto["max_tareas"]]


def _sistema_extra(manifiesto: dict, tarea: dict, diagnostico: str) -> str:
    partes = [
        "GAUNTLET. Trabajas sola dentro del workspace, sin nadie que confirme: cada paso que "
        "des se ejecuta. Fuera del workspace no existe nada.",
        f"OBJETIVO DE LA NOCHE: {manifiesto['objetivo']}",
        f"LISTÓN: {manifiesto['liston']}",
        f"TAREA ACTUAL ({tarea['id']}): {tarea['objetivo']}",
        "Cuando la tarea esté hecha y sus tests escritos y pasando, contesta con 'responder'.",
        "Constitución del Gauntlet (no negociable):\n" + contrato.leer_constitucion(),
    ]
    if diagnostico:
        partes.insert(4, "EL INTENTO ANTERIOR FALLÓ. Evidencia:\n" + diagnostico)
    return "\n\n".join(partes)


def _diagnostico(ev: dict) -> str:
    lineas = [f"código de salida {ev['codigo_salida']}, pasados {ev['pasados']}, "
              f"fallados {ev['fallados']}, errores {ev['errores']}"]
    if ev["diff"]["toca_tests_existentes"]:
        lineas.append("Modificaste tests que ya existían: "
                      + ", ".join(ev["diff"]["toca_tests_existentes"])
                      + ". Eso está prohibido; sólo puedes añadir tests.")
    if ev["diff"]["toca_constitucion"]:
        lineas.append("Tocaste la constitución. Está prohibido.")
    if ev.get("humo") and ev["humo"]["estado"] != 200:
        lineas.append(f"El humo {ev['humo']['comando']} devolvió {ev['humo']['estado']}.")
    cola = (ev.get("salida") or "").strip().splitlines()[-25:]
    if cola:
        lineas.append("Salida de la suite (final):\n" + "\n".join(cola))
    return "\n".join(lineas)


def _espejo_tablero(gid: str, tarea: dict) -> str:
    """La tarea, también en el tablero de Alfa, con su etiqueta. El tablero
    general la oculta; la vista Gauntlet la enseña. Nunca tumba la corrida."""
    try:
        from . import tareas as tab
        # El tablero pasa las etiquetas a minúsculas: la etiqueta va ya en
        # minúsculas para que quien la busque encuentre lo mismo que se guardó.
        r = tab.crear(f"[{gid}] {tarea['objetivo']}", etiquetas=[f"gauntlet:{gid.lower()}"],
                      nota=f"Tarea {tarea['id']} del Gauntlet {gid}")
        return (r.get("tarea") or r).get("id", "")
    except Exception:
        return ""


def _espejo_estado(tid: str, estado: str) -> None:
    if not tid:
        return
    try:
        from . import tareas as tab
        if estado == "en_curso":
            tab.mover(tid, "en_curso")
        elif estado == "verificada":
            tab.marcar(tid, True)
        elif estado in ("fallida", "abandonada"):
            tab.mover(tid, "en_revision")
    except Exception:
        pass


def _apuntar_campo(manifiesto, tarea, intento, pasos, segundos, ev) -> None:
    try:
        from .campo import apuntar
        apuntar(modelo=manifiesto["modelo"], backend="llamacpp", modo="gauntlet",
                total_ms=int(segundos * 1000),
                etiqueta=f"{manifiesto['id']}/{tarea['id']}-i{intento}",
                parado=False, vacia=not bool(pasos))
    except Exception:
        pass


def correr(manifiesto: dict, router, on_evento=None, parar=None) -> dict:
    gid = manifiesto["id"]
    ok, motivo = contrato.validar_manifiesto(manifiesto)
    if not ok:
        return {"success": False, "id": gid, "error": motivo}
    ok, motivo = workspace_valido(manifiesto["workspace"])
    if not ok:
        return {"success": False, "id": gid, "error": motivo}

    def emitir(tipo, datos=None):
        if on_evento:
            try:
                on_evento(tipo, datos or {})
            except Exception:
                pass

    def quiere_parar() -> bool:
        try:
            return bool(parar and parar())
        except Exception:
            return False

    ws = manifiesto["workspace"]
    Path(ws).mkdir(parents=True, exist_ok=True)
    contrato.guardar_manifiesto(manifiesto)
    contrato.asegurar_constitucion()
    # SIN GIT NO SE EMPIEZA. Ver `verificar.git_vivo`: sin el no hay checkpoint
    # ni forma de deshacer un intento fallido, y una corrida de dos horas sin
    # nadie delante apilaria intentos encima de lo roto y terminaria con un
    # informe que dice PASS. Se pregunta una vez, aqui, y cuesta 20 ms.
    hay_git, por_que = verificar.git_vivo(ws)
    if not hay_git:
        contrato.anotar(gid, f"NO SE EMPIEZA: {por_que}")
        return {"success": False, "id": gid, "error": por_que}
    verificar.asegurar_git(ws)
    empezo = time.time()
    limite = empezo + manifiesto["duracion_min"] * 60
    contrato.anotar(gid, f"empieza · objetivo: {manifiesto['objetivo']}")

    plan = planificar(manifiesto, router)
    if not plan:
        contrato.anotar(gid, "el modelo no dio un plan: se para")
        return {"success": False, "id": gid, "error": "El modelo no propuso tareas."}
    tareas = [contrato.nueva_tarea(i + 1, t) for i, t in enumerate(plan)]
    for t in tareas:
        t["tablero"] = _espejo_tablero(gid, t)
    contrato.guardar_tareas(gid, tareas)
    contrato.anotar(gid, f"plan: {len(tareas)} tareas")
    emitir("plan", {"id": gid, "tareas": [t["objetivo"] for t in tareas]})

    parado = False
    from .filesystem import fijar_corrida, soltar_corrida
    from .agent_mode import fijar_estado_corrida, soltar_estado_corrida
    # La identidad de la corrida: su raíz de sandbox Y su memoria de agente,
    # las dos en su carpeta y las dos sólo para este hilo (Operiva, 17-sep).
    fijar_corrida(ws)
    fijar_estado_corrida(str(Path(ws) / "agent_state.json"))
    try:
        for tarea in tareas:
            if quiere_parar() or time.time() > limite:
                parado = True
                contrato.anotar(gid, "parada: " + ("a petición" if quiere_parar() else "se acabó el tiempo"))
                break
            tarea["estado"] = "en_curso"
            tarea["empezo"] = datetime.now().isoformat(timespec="seconds")
            _espejo_estado(tarea.get("tablero", ""), "en_curso")
            contrato.guardar_tareas(gid, tareas)
            antes_suite = verificar.correr_suite(ws)
            tarea["tests_antes"] = {"pasados": antes_suite["pasados"], "fallados": antes_suite["fallados"]}
            existentes = verificar.archivos_versionados(ws)
            diagnostico = ""
            for intento in range(1, manifiesto["max_intentos_por_tarea"] + 1):
                if quiere_parar() or time.time() > limite:
                    parado = True
                    break
                tarea["intento"] = intento
                emitir("tarea", {"id": gid, "tarea": tarea["id"], "intento": intento,
                                 "objetivo": tarea["objetivo"]})
                contrato.anotar(gid, f"{tarea['id']} intento {intento}: {tarea['objetivo']}")
                foto = instantanea(ws)
                t0 = time.time()
                r = run_agent_loop(
                    tarea["objetivo"], router, ws,
                    max_steps=manifiesto["max_pasos_por_intento"],
                    auto_confirm=True,
                    on_evento=lambda tipo, d, _t=tarea["id"]: emitir(
                        "agente", {"tarea": _t, "tipo": tipo, **(d or {})}),
                    herramientas_permitidas=manifiesto["herramientas_permitidas"],
                    sistema_extra=_sistema_extra(manifiesto, tarea, diagnostico),
                )
                pasos = int(r.get("steps_executed", 0) or 0)
                tarea["pasos"] += pasos
                tarea["estado"] = "verificando"
                ev = verificar.evidencia(ws, tarea["id"], intento, existentes_antes=existentes)
                ref = contrato.guardar_evidencia(gid, tarea["id"], intento, ev)
                tarea["evidencia"].append(ref)
                _apuntar_campo(manifiesto, tarea, intento, pasos, time.time() - t0, ev)
                cambio = hubo_cambios(foto, instantanea(ws))
                if ev["pass_"] and cambio:
                    tarea["archivos_tocados"] = [ruta for _, ruta in verificar.cambios_pendientes(ws)]
                    tarea["checkpoint"] = verificar.checkpoint(
                        ws, f"{gid}/{tarea['id']}: {tarea['objetivo']}")
                    tarea["tests_despues"] = {"pasados": ev["pasados"], "fallados": ev["fallados"]}
                    tarea["estado"] = "verificada"
                    contrato.anotar(gid, f"{tarea['id']} VERIFICADA · {ev['pasados']} tests · "
                                         f"checkpoint {tarea['checkpoint']}")
                    break
                # Falló, o no cambió nada: se vuelve al checkpoint y se diagnostica.
                diagnostico = _diagnostico(ev) if not ev["pass_"] else "No cambiaste nada en el disco."
                tarea["fallo"] = diagnostico[:600]
                verificar.descartar_cambios(ws)
                contrato.anotar(gid, f"{tarea['id']} intento {intento} FALLIDO: "
                                     f"{diagnostico.splitlines()[0]}")
                tarea["estado"] = "fallida"
            if parado and tarea["intento"] == 0:
                tarea["estado"] = "pendiente"
            elif tarea["estado"] != "verificada" and not parado:
                tarea["estado"] = "abandonada"
                contrato.anotar(gid, f"{tarea['id']} ABANDONADA tras {tarea['intento']} intentos")
            if tarea["intento"]:
                tarea["termino"] = datetime.now().isoformat(timespec="seconds")
            _espejo_estado(tarea.get("tablero", ""), tarea["estado"])
            contrato.guardar_tareas(gid, tareas)
            if parado:
                break
    finally:
        soltar_corrida()
        soltar_estado_corrida()

    verificadas = sum(t["estado"] == "verificada" for t in tareas)
    fallidas = sum(t["estado"] == "fallida" for t in tareas)
    abandonadas = sum(t["estado"] == "abandonada" for t in tareas)
    iniciadas = sum(t["intento"] > 0 for t in tareas)
    resultado = {
        "success": True, "id": gid, "tareas": len(tareas), "iniciadas": iniciadas,
        "verificadas": verificadas, "fallidas": fallidas, "abandonadas": abandonadas,
        "vtcr": round(verificadas / iniciadas, 3) if iniciadas else 0.0,
        "duracion_s": round(time.time() - empezo), "parado": parado,
    }
    resultado["informe"] = informe(gid, resultado)
    emitir("fin", resultado)
    return resultado


def informe(gid: str, resultado: dict = None) -> str:
    tareas = contrato.leer_tareas(gid)
    m = contrato.leer_manifiesto(gid)
    r = resultado or {}
    lineas = [f"# Informe del Gauntlet {gid}", "",
              f"**Objetivo:** {m['objetivo']}", f"**Listón:** {m['liston']}",
              f"**Modelo:** {m['modelo']} · **duración:** {r.get('duracion_s', 0) // 60} min", "",
              "| tareas | iniciadas | verificadas | fallidas | abandonadas | VTCR |",
              "|---|---|---|---|---|---|",
              f"| {len(tareas)} | {r.get('iniciadas', 0)} | {r.get('verificadas', 0)} | "
              f"{r.get('fallidas', 0)} | {r.get('abandonadas', 0)} | {r.get('vtcr', 0):.0%} |", "",
              "## Tareas", ""]
    for t in tareas:
        lineas.append(f"- **{t['id']}** · {t['estado']} · {t['objetivo']} · intentos {t['intento']} · "
                      f"pasos {t['pasos']}"
                      + (f" · checkpoint `{t['checkpoint']}`" if t.get("checkpoint") else "")
                      + (f"\n  - fallo: {t['fallo'].splitlines()[0]}" if t.get("fallo") else ""))
    lineas += ["", "## Cómo volver atrás", "",
               "Cada tarea verificada es un commit en el git del workspace: "
               "`git log --oneline` y `git revert <hash>`.", ""]
    texto = "\n".join(lineas)
    (contrato.carpeta(gid) / "informe.md").write_text(texto, encoding="utf-8")
    return texto


# --- Corridas en hilo, para la API ------------------------------------------

def arrancar_en_hilo(manifiesto: dict, router) -> str:
    gid = manifiesto["id"]
    ev = threading.Event()
    vivo = {"ultimo": None, "resultado": None}

    def _correr():
        vivo["resultado"] = correr(
            manifiesto, router,
            on_evento=lambda t, d: vivo.__setitem__("ultimo", {"tipo": t, **(d or {})}),
            parar=ev.is_set)

    hilo = threading.Thread(target=_correr, daemon=True, name=f"gauntlet-{gid}")
    ACTIVOS[gid] = {"hilo": hilo, "parar": ev, "estado": vivo}
    hilo.start()
    return gid


def estado(gid: str) -> dict:
    activo = ACTIVOS.get(gid)
    corriendo = bool(activo and activo["hilo"].is_alive())
    try:
        tareas = contrato.leer_tareas(gid)
        manifiesto = contrato.leer_manifiesto(gid)
    except Exception:
        return {"id": gid, "existe": False, "corriendo": corriendo}
    return {"id": gid, "existe": True, "corriendo": corriendo, "manifiesto": manifiesto,
            "tareas": tareas,
            "ultimo": (activo or {}).get("estado", {}).get("ultimo"),
            "resultado": (activo or {}).get("estado", {}).get("resultado")}


def pedir_parar(gid: str) -> bool:
    activo = ACTIVOS.get(gid)
    if not activo:
        return False
    activo["parar"].set()
    return True
