"""Que Violeta escriba la habilidad, y Alfa sólo la revise.

Alfa, 11 de septiembre de 2026: «en skills, al desplegar la ventana, además de
poder crear una skill manualmente debería ofrecerme la opción de que Violeta
tuviera un SkillKreator, para que ella misma según algo que yo le diga genere
una skill para eso y llene los campos ella misma, como una asistencia para
crear skills; si el usuario la sabe crear solo que la cree, pero si es un
usuario que quiere que ella misma cree la skill que tenga esa opción».

POR QUÉ ESTO NO ES UN ATAJO, SINO LA PIEZA QUE FALTABA

Una habilidad es un procedimiento escrito: le enseña a Violeta *cómo* hacer
algo que ya sabe hacer. El formulario tiene cuatro campos y dos de ellos —los
disparadores y las instrucciones— son los que deciden si la habilidad sirve o
no sirve, y son justo los dos que un usuario que llega nuevo no sabe rellenar.

(Aquí había escrito que por eso «hay UNA habilidad creada en toda la
aplicación». Es falso y lo pilló mirar la pantalla: hay TRES —crear-archivo,
informe-corto y revisar-codigo—. Confundí las habilidades de Violeta con la
categoría de memoria que se llama igual y guarda las de Alfa. El argumento se
sostiene sin ese dato inventado: escribir unas instrucciones que funcionen
sigue siendo la parte difícil, y a eso ayuda esto.)

LO QUE NO HACE, Y ES DELIBERADO

**No la guarda.** Devuelve los cuatro campos rellenos y los pone en el
formulario, que se queda abierto para que Alfa los lea, los cambie y pulse
guardar él. Una habilidad se le inyecta al modelo en cada mensaje que la
dispare: guardar sin mirar lo que el modelo escribió sería dejar que se edite
su propio prompt sin supervisión, y eso es exactamente lo que el sandbox de
este proyecto existe para no permitir.

EL MODELO BUENO, NO EL RÁPIDO

Se usa el del AGENTE. Escribir un procedimiento es la clase de tarea para la
que Alfa reservó los modelos buenos —«la autoprogramación solo la manejaríamos
con modelos buenos como el ornith y el qwen3.6»— y una habilidad mal escrita
no falla ruidosamente: falla enseñándole a Violeta a trabajar mal.
"""
from __future__ import annotations

import json
import re

# El prompt es corto a propósito: cada línea de más aquí son segundos de
# espera, y esto se pide con el modelo del agente, que es el lento.
PROMPT = """Escribe una HABILIDAD para Violeta a partir de lo que pide el usuario.

Una habilidad es un procedimiento: le dice CÓMO hacer algo que ya sabe hacer.

Responde SOLO con este JSON, sin texto alrededor:
{"nombre": "...", "descripcion": "...", "disparadores": "...", "instrucciones": "..."}

nombre: en minúsculas, con guiones, sin espacios. Ej: revisar-codigo
descripcion: UNA línea. Es lo que se ve en la lista.
disparadores: palabras separadas por comas que harán que se active sola.
  Las que diría el usuario de verdad, no sinónimos rebuscados.
instrucciones: los pasos, numerados. Concretos y comprobables.
  Escríbelos en segunda persona, dirigidos a ti misma.

Lo que pide el usuario:
"""


def _limpiar_nombre(n: str) -> str:
    """Un nombre de habilidad es un identificador, no un título."""
    n = (n or "").strip().lower()
    n = re.sub(r"[^\w\s-]", "", n, flags=re.UNICODE)
    n = re.sub(r"[\s_]+", "-", n).strip("-")
    return n[:40] or "habilidad-nueva"


def _sacar_json(texto: str) -> dict | None:
    """El JSON de la respuesta, venga como venga.

    Un modelo pequeño lo envuelve en ```json, lo precede de «Aquí tienes» o
    las dos cosas. Rechazar eso sería rechazar una respuesta correcta por
    cómo viene empaquetada.
    """
    if not texto:
        return None
    t = texto.strip()
    # Bloque cercado, con o sin etiqueta de lenguaje.
    m = re.search(r"```(?:json)?\s*(.+?)```", t, re.S)
    if m:
        t = m.group(1).strip()
    # Y si aun así trae texto delante o detrás, el objeto más externo.
    if not t.startswith("{"):
        i, j = t.find("{"), t.rfind("}")
        if i == -1 or j <= i:
            return None
        t = t[i:j + 1]
    try:
        d = json.loads(t)
    except Exception:
        return None
    return d if isinstance(d, dict) else None


def proponer(peticion: str, agente) -> dict:
    """Le pide al modelo los cuatro campos. NO guarda nada.

    Devuelve {ok, campos, aviso} — `aviso` dice qué hubo que arreglar, porque
    un campo corregido en silencio es un campo que Alfa no revisa.
    """
    peticion = (peticion or "").strip()
    if not peticion:
        return {"ok": False, "error": "Dime para qué quieres la habilidad."}

    backend = getattr(agente.router, "active_backend", None)
    if backend is None:
        return {"ok": False, "error": "No hay ningún motor en marcha."}

    try:
        r = backend.generate(PROMPT + peticion, "", 0.3)
    except Exception as e:
        return {"ok": False, "error": f"El motor falló: {e}"[:180]}

    if not r or not r.get("success"):
        return {"ok": False,
                "error": (r or {}).get("error") or "El motor no respondió."}

    d = _sacar_json(r.get("content") or "")
    if not d:
        # Se devuelve lo que dijo, recortado: si no era JSON, verlo es lo que
        # permite saber si es que el modelo no entendió o es que divagó.
        return {"ok": False,
                "error": "No devolvió una habilidad que pueda leer.",
                "dijo": (r.get("content") or "")[:400]}

    avisos = []
    nombre = _limpiar_nombre(str(d.get("nombre") or ""))
    if nombre != str(d.get("nombre") or "").strip().lower():
        avisos.append("le ajusté el nombre para que sea un identificador válido")

    instrucciones = str(d.get("instrucciones") or "").strip()
    if not instrucciones:
        return {"ok": False,
                "error": "Escribió la habilidad sin instrucciones, que es la "
                         "única parte que no puede faltar."}

    disparadores = str(d.get("disparadores") or "").strip()
    if not disparadores:
        avisos.append("no puso disparadores: sólo se activará si la pides por "
                      "su nombre")

    return {
        "ok": True,
        "campos": {
            "nombre": nombre,
            "descripcion": str(d.get("descripcion") or "").strip()[:160],
            "disparadores": disparadores,
            "instrucciones": instrucciones,
        },
        "avisos": avisos,
        "modelo": r.get("model_used") or "",
    }
