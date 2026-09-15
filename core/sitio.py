"""Hacer sitio en la memoria: que sólo esté cargado el cerebro que se usa.

EL DÍA QUE SE MIDIÓ — 15 de septiembre de 2026

Alfa preguntó algo en el chat y estuvo **nueve minutos** esperando cuatro
líneas. No estaba colgada. Estaba peleando por memoria, y así estaba la
máquina mientras esperaba:

    llama-server (el modelo del AGENTE)   12,88 GB de RAM ... usando el CHAT
    VRAM                                  7.480 de 8.188 MiB
    GPU                                   98 % de uso, 56 W de 160
    velocidad                             9,4 tok/s   (ese 9B da 40-60)

Un 98 % de uso con un tercio de la potencia y el reloj a tope no es calcular:
es **esperar memoria**. Los dos cerebros estaban cargados a la vez, no caben
en esta máquina, y cada token viajaba por PCIe.

POR QUÉ NO LO EVITÓ LA REGLA QUE YA EXISTÍA

Existe desde el 2026-09-02, está medida (62 s contra 16 s) y se llama «un
runtime a la vez»: si no caben, el chat se muda al servidor que ya tiene su
modelo cargado. Está escrita en `cerebro.seleccion_activa()`… cuarenta líneas
**por debajo** de este `return`:

    if par_valido(guardado.get("agent_backend"), guardado.get("agent_model")):
        return guardado          # ← sale por aquí

O sea: la regla sólo se aplicaba cuando **no** había una selección guardada.
En cuanto Alfa elige sus modelos en la interfaz —que es lo primero que hace
cualquiera— el aviso se sigue calculando, se sigue enseñando, y no actúa
nadie. La pieza estaba hecha y no estaba enchufada, que es el mismo fallo que
llevamos toda la semana encontrando.

LO QUE HACE ESTE MÓDULO, Y POR QUÉ NO ES LA REGLA DE SEPTIEMBRE

La regla vieja resolvía el problema **cambiándole el modelo a Alfa**. Hoy hay
una respuesta mejor y casi opuesta: **soltar el que no se está usando**, y
dejarle el suyo. Si está conversando, el 9B se queda con la tarjeta entera; si
se pone a trabajar con el agente, se suelta el del chat.

Respetar lo que eligió y hacerle sitio es mejor que respetar la memoria y
cambiarle la elección.

LAS TRES COSAS QUE NO HACE, Y SON LAS QUE LO HACEN USABLE

1. **No le quita la memoria a algo que está contestando.** Si el otro carril
   está en marcha, no se toca. Parecería obvio; es exactamente el fallo que
   convierte una optimización en un cuelgue.

2. **No suelta lo que se acaba de usar.** Soltar un 35B cuesta una recarga
   entera —minutos, leyéndolo del disco—. Si Alfa alterna chat y agente cada
   dos mensajes, soltar en cada cambio sería *peor* que no hacer nada. De ahí
   la GRACIA: se suelta lo que lleva un rato quieto, no lo que está en uso
   alterno.

3. **No lo hace a escondidas.** Cada vez que suelta algo lo dice, con el
   motivo y con lo que se liberó. Cambiar el estado de la máquina por debajo
   sin decirlo es lo que hace que un programa parezca embrujado.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "sitio.json"

# Cuánto tiene que llevar quieto el otro carril para que merezca la pena
# soltarlo. Tres minutos: por debajo, el trabajo alterno pagaría recargas
# continuas; por encima, se tarda demasiado en recuperar la tarjeta.
GRACIA = 180.0


def _ruta() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "sitio.json" if base else _POR_DEFECTO


def ajustes() -> dict:
    """`activo` y `gracia_s`. Se puede apagar: hay días de probar dos modelos
    a la vez a propósito, y entonces esto estorbaría en vez de ayudar."""
    d = {"activo": True, "gracia_s": GRACIA}
    try:
        d.update(json.loads(_ruta().read_text(encoding="utf-8")))
    except Exception:
        pass
    return d


def guardar_ajustes(nuevos: dict) -> dict:
    d = ajustes()
    d.update({k: v for k, v in nuevos.items() if k in ("activo", "gracia_s")})
    p = _ruta()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2), encoding="utf-8")
    return d


EL_OTRO = {"chat": "agente", "agente": "chat"}


def _nada(por_que: str, **extra) -> dict:
    return {"solto": False, "por_que": por_que, **extra}


def hacer_sitio(para: str) -> dict:
    """Suelta el cerebro del carril que NO se va a usar, si hace falta.

    `para` es el carril que va a trabajar ahora: "chat" o "agente". Devuelve
    siempre un diccionario que explica qué hizo y por qué, incluso cuando no
    hizo nada: quien lo llama tiene que poder contárselo a Alfa.
    """
    otro = EL_OTRO.get(para)
    if not otro:
        return _nada(f"carril desconocido: {para!r}")

    if not ajustes()["activo"]:
        return _nada("apagado en los ajustes")

    from .reposo import dormida
    if dormida():
        # Dormida ya está todo suelto y además bloqueado. Soltar otra vez no
        # libera nada y despertaría dudas en el registro.
        return _nada("está dormida: no hay nada cargado")

    from .cerebro import diagnostico
    d = diagnostico()
    if d.get("caben"):
        return _nada("caben los dos", libre_gb=d.get("libre_gb"))

    from .parar import ocupado, quieto_desde
    if ocupado(otro):
        # Lo más importante del módulo. La memoria no vale lo que vale cortarle
        # la respuesta a Alfa por la mitad.
        return _nada(f"el {otro} está contestando ahora mismo")

    quieto = quieto_desde(otro)
    gracia = ajustes()["gracia_s"]
    if quieto is not None and quieto < gracia:
        return _nada(f"el {otro} se usó hace {int(quieto)} s; soltarlo costaría "
                     f"una recarga entera", quieto_s=int(quieto))

    return _soltar_carril(otro, d)


def _recolocar(s: dict, soltado: str) -> None:
    """Soltar el que ENTRA, para que vuelva a cargarse con la memoria libre.

    ESTO ES LA MITAD QUE FALTABA, y sin ella el módulo entero no sirve de nada.
    Medido el 15 de septiembre, mismo modelo y mismo contexto de 32.768:

        cargado con la RAM a 1,5 GB libres     15,4 tok/s
        cargado con la RAM a 14,4 GB libres    35,1 tok/s     x2,3

    Ollama decide qué capas van a la tarjeta **en el momento de cargar**. Si
    cargó cuando no había sitio dejó parte en la CPU, y ahí se queda: liberar
    memoria después no lo recoloca solo. La primera medida que hice daba
    15,4 → 15,3 y parecía que soltar el otro motor no servía para nada; lo que
    pasaba es que el modelo seguía mal colocado de antes.

    Descargarlo cuesta unos segundos de recarga en el mensaje siguiente, y se
    pagan una vez. La alternativa es quedarse a menos de la mitad de velocidad
    hasta que algo lo descargue por su cuenta.
    """
    entra = "chat" if soltado == "agente" else "agente"
    if s.get(f"{'chat' if entra == 'chat' else 'agent'}_backend") != "ollama_local":
        # llama.cpp carga bajo demanda y se coloca al arrancar: no hay nada
        # que recolocar aquí.
        return
    modelo = s.get("chat_model" if entra == "chat" else "agent_model")
    if not modelo:
        return
    try:
        from .reposo import _soltar
        _soltar(modelo)
    except Exception:
        pass


def _soltar_carril(carril: str, d: dict) -> dict:
    """Suelta lo que ocupa memoria por ese carril, sea del runtime que sea."""
    from .cerebro import seleccion_guardada
    from .reposo import memoria

    # LA ELEGIDA, no la activa. `seleccion_activa()` ya puede traer el chat
    # mudado a llama.cpp por la regla de emergencia, y entonces aquí se verían
    # los dos carriles en el mismo servidor y esto contestaría «no hay sitio
    # que hacer» — justo cuando más lo hay. La mudanza es el último recurso;
    # soltar es el primero, y para decidirlo hay que mirar lo que Alfa eligió.
    s = seleccion_guardada()
    backend = s.get("agent_backend" if carril == "agente" else "chat_backend")
    modelo = s.get("agent_model" if carril == "agente" else "chat_model")
    otro_backend = s.get("chat_backend" if carril == "agente" else "agent_backend")

    if backend == otro_backend:
        # Los dos en el mismo servidor: soltar el de uno suelta el del otro.
        # No hay sitio que hacer, hay un modelo que ya se comparte.
        return _nada(f"los dos van por el mismo servidor ({backend})")

    antes = memoria().get("libre_gb")

    if backend == "llamacpp":
        from .motores import parar
        r = parar("llamacpp")
        ok = bool(r.get("success", True))
    elif backend == "ollama_local":
        from .reposo import _soltar
        ok = _soltar(modelo)
    else:
        return _nada(f"no sé cómo soltar un {backend!r}")

    if not ok:
        return _nada(f"no pude soltar el {carril} ({backend})")

    # La memoria no vuelve al instante: se mira después de pedirlo, o el
    # número que se enseña es mentira. Misma lección que en reposo.py.
    time.sleep(1.0)
    _recolocar(s, carril)
    despues = memoria().get("libre_gb")
    liberado = None
    if antes is not None and despues is not None:
        liberado = round(despues - antes, 1)

    return {
        "solto": True, "carril": carril, "backend": backend, "modelo": modelo,
        "libre_gb": despues, "gb_liberados": liberado,
        "por_que": (f"hacía falta sitio: quedaban {d.get('libre_gb')} GB y el "
                    f"modelo necesita {d.get('hace_falta_gb')}"),
        "aviso": (f"Solté el modelo del {carril} ({modelo}) para hacerle sitio "
                  f"a este. Volverá a cargarse solo cuando lo uses."),
    }
