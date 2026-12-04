from fastapi import Body, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import json
import queue
import os
import re
import subprocess
import threading
from pathlib import Path

from core.agent import VioletaAgent
from core.filesystem import (
    list_dir, read_file, write_file, edit_file, mkdir, delete as fs_delete, search_files,
)
from core.shell import run_command
from core.agent_mode import (
    load_agent_state, save_agent_state, append_history_entry,
    build_tools_block, execute_step,
    step_to_human, result_to_human, AGENT_TOOLS, herramientas_todas,
    CWD_POR_DEFECTO,
)
from core.agent_parser import parse_agent_response
from backends.ollama_backend import OllamaBackend
from backends.llamacpp_backend import LlamacppBackend

# LA VERSION DE LOS ESTATICOS SE CALCULA, NO SE ESCRIBE.
#
# Aqui habia un numero a mano —"2.27.0"— con un comentario que decia "cambiar
# este valor cada release". Nadie lo cambiaba. El 6 de septiembre Alfa estuvo
# mirando una interfaz de hace dias: el avatar seguia descentrado y los
# botones de repartir la pantalla seguian roros porque su navegador servia el
# CSS y el JS de la cache bajo la etiqueta 2.27.0, mientras yo arreglaba
# archivos que no le llegaban.
#
# Un paso manual que hay que recordar en cada cambio no es un paso: es un
# fallo esperando su turno. Ahora la etiqueta sale de la FECHA DE
# MODIFICACION de los propios estaticos, asi que cambia sola en cuanto se
# toca uno y no cambia cuando no se toca nada.
STATIC_VERSION = "2.27.0"       # etiqueta de release, para el registro


def version_app() -> str:
    """La version de Violeta, sacada de la etiqueta de git mas reciente.

    Habia TRES numeros distintos diciendo la version de lo mismo: `app =
    FastAPI(version="0.4.0")`, un "0.4.0" a pelo en /api/health, y las
    etiquetas de git, que iban por la 2.5 porque son las unicas que alguien
    mantenia de verdad.

    Un numero de version escrito a mano en dos sitios se desincroniza el
    primer dia. Este sale de donde ya estaba bien.
    """
    try:
        r = subprocess.run(
            ["git", "describe", "--tags", "--abbrev=0"],
            cwd=str(Path(__file__).parent), capture_output=True, text=True,
            timeout=5,
            creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
        )
        etiqueta = (r.stdout or "").strip()
        m = re.match(r"v?(\d+\.\d+\.\d+)", etiqueta)
        if m:
            return m.group(1)
    except Exception:
        pass
    return STATIC_VERSION

_ESTATICOS = ("ui/index.html", "ui/css", "ui/js")


def version_estaticos() -> str:
    """Huella de los estaticos: cambia si cambia cualquiera de ellos.

    Son unas pocas llamadas a stat() y solo se hace al servir la pagina, una
    vez por carga. Si algo falla se cae a la etiqueta de release, que es peor
    pero nunca deja la pagina sin servir.
    """
    try:
        raiz = Path(__file__).parent
        marcas = []
        for rel in _ESTATICOS:
            p = raiz / rel
            if p.is_file():
                marcas.append((rel, p.stat().st_mtime_ns))
            elif p.is_dir():
                for hijo in sorted(p.rglob("*")):
                    if hijo.is_file():
                        marcas.append((hijo.name, hijo.stat().st_mtime_ns))
        if not marcas:
            return STATIC_VERSION
        import hashlib
        h = hashlib.sha1(repr(marcas).encode()).hexdigest()[:10]
        # El prefijo es la version de la app, la misma que dice /api/health.
        # Llevaba "2.27.0" --la etiqueta vieja a mano-- y el critico del
        # 2026-09-07 vio dos versiones distintas a dos centimetros: 2.6.0 en
        # health y 2.27.0-... en los estaticos. Una sola fuente.
        return f"{version_app()}-{h}"
    except Exception:
        return STATIC_VERSION

app = FastAPI(title="Violeta - Escarlatia", version=version_app())

# Desde cuándo lleva encendida ESTE proceso. Lo enseña /api/health y lo lee
# Violeta.bat: el 16 de septiembre de 2026 un servidor de las 10:22 siguió
# contestando a las 23:33 con un error corregido a las 15:27, y nada en
# pantalla decía que era de hace trece horas.
ARRANCADO = datetime.now().isoformat(timespec="seconds")

agent = VioletaAgent()

# Mismo modelo que el de get_model_selections: si aqui se registra uno y
# alli se guarda otro, la barra y el router dicen cosas distintas.
agent.router.register("ollama_local", OllamaBackend(model="qwen3.5:9b", cloud=False))
agent.router.register("ollama_cloud", OllamaBackend(model="deepseek-v4-flash:cloud", cloud=True))
agent.router.register("llamacpp", LlamacppBackend(base_url="http://127.0.0.1:8080"))
# REGISTRADO, PERO NO POR DEFECTO. Alfa lo pidio el 13 de octubre de 2026 para
# tener los tres carriles --local, nube gratis y Anthropic de pago-- y eligio
# expreso que el arranque siguiera siendo el de siempre. Por eso esta aqui y
# NO esta en `fallback_order`: un fallo de llama.cpp que saltara solo a un
# modelo de pago le cobraria sin avisar. Sin llave, se declara muerto y no
# estorba. Ver backends/anthropic_backend.py.
from backends.anthropic_backend import AnthropicBackend
agent.router.register("anthropic", AnthropicBackend())

# El router arranca con LO QUE DICE LA FUENTE DE VERDAD, no con un nombre
# escrito aqui. Estaba fijado a `carstenuhlig/omnicoder-9b:latest` mientras
# `/api/model-selections` y la ficha de cerebro.py decian `qwen3.5:9b`: una
# peticion al chat sin modelo explicito la contestaba omnicoder, y Violeta
# jurando que era qwen3.5. Es el mismo fallo de "no sabe que modelo es" que ya
# arreglamos, entrando por otra puerta.
try:
    from core.cerebro import seleccion_activa as _sel
    _s = _sel()
    agent.router.select(_s.get("chat_backend", "ollama_local"),
                        _s.get("chat_model", "qwen3.5:9b"))
except Exception:
    agent.router.select("ollama_local", "qwen3.5:9b")

agent.start_session()


# LOS SERVIDORES MCP SE ARRANCAN AL ARRANCAR, EN SEGUNDO PLANO.
#
# Se levantaban perezosamente, la primera vez que alguien pedia la lista de
# herramientas... y esa lista se pide al construir el prompt, o sea DENTRO del
# primer mensaje de Alfa. Medido con cProfile: 3,5 segundos de los 5,3 que
# tardaba `_build_context` eran `npx` levantando el servidor de archivos.
#
# En un hilo aparte para que el servidor web este listo igual de rapido: si
# MCP tarda, lo que se retrasa son sus herramientas, no Violeta entera.
def _calentar_mcp():
    try:
        from core.mcp import servidores
        servidores()
    except Exception:
        pass


threading.Thread(target=_calentar_mcp, daemon=True).start()


# EL MOTOR DE llama.cpp TAMBIEN SE ARRANCA AL ARRANCAR. AHORA SI.
#
# Violeta.bat decia, con razon en su momento: "el motor pesado NO se arranca
# aqui a proposito: son 20 GB de RAM". Con un servidor de UN modelo eso era
# verdad —arrancarlo era cargar el modelo—.
#
# Con el router ya no. Medido el 2026-09-06: `llama-server --models-preset`
# levanta en menos de un segundo con CERO modelos dentro y la VRAM no se movio
# de 1,3 GB. Los 20 GB se pagan al pedirle el PRIMER MENSAJE a un modelo, no
# al abrir el servidor.
#
# Lo que se gana teniendolo levantado: el selector enseña el estado de verdad
# —"sin cargar" en vez de "apagado"—, elegir un modelo no pide permiso para
# nada, y el primer mensaje del agente paga 9 segundos de carga en vez de la
# carga MAS el arranque del servidor.
#
# En un hilo aparte, como MCP: si tarda, lo que se retrasa es el motor, no
# Violeta. Y si falla, se calla: el chat de Ollama sigue funcionando.
def _calentar_motor():
    try:
        from core.motores import listar, estado, arrancar
        for clave in listar():
            if not estado(clave)["vivo"]:
                arrancar(clave)
            break   # solo el primero: en esta maquina no caben dos
    except Exception:
        pass


# SOLO SI EL LANZADOR LO PIDE. Importar un modulo no puede lanzar procesos.
#
# La primera version arrancaba el motor al importar `server`, y las 556
# pruebas —que importan `server` para comprobar los endpoints— levantaron un
# llama-server de verdad. Una prueba que enciende un servidor de 20 GB en la
# maquina de quien la corre es un fallo, no un efecto secundario.
#
# `run.py` pone la variable; nadie mas. Ver la cabecera de run.py.
#
# Lo mismo vale para los canales, y por el mismo motivo: abrir Telegram es
# sacar trafico a internet, y eso tampoco puede pasar por importar un modulo.


def _encender_canales():
    """Los canales que Alfa dejo encendidos vuelven solos.

    ENCONTRADO EL 16 DE OCTUBRE DE 2026, reiniciando el servidor despues de
    dejar Telegram funcionando: volvio con `escuchando: false`. El ajuste
    `activo` se guardaba, se leia para pintar el interruptor... y no lo
    obedecia nadie al arrancar.

    Lo que costaba: Alfa reinicia Violeta --o se le reinicia el PC-- y le
    escribe desde el movil el resto del dia sin que nadie conteste, porque
    hay que volver al escritorio a darle a un boton. Un canal que se muere en
    cada arranque no es un canal.

    APAGADO ES APAGADO. Solo vuelve lo que el dejo encendido; encender por
    nuestra cuenta seria peor que no encender nada.
    """
    from core.canales import todos
    from core.canales.telegram import ajustes
    if not ajustes().get("activo"):
        return
    for c in todos():
        try:
            c.arrancar(_contestar_desde_canal)
        except Exception as e:
            # NO SE TRAGA EN SILENCIO. La primera version tenia un
            # `except Exception: pass` alrededor de todo, y escondio justo
            # este fallo: el hilo se lanzaba a mitad del import y
            # `_contestar_desde_canal` --que se define 2.200 lineas mas
            # abajo-- todavia no existia. Violeta arrancaba con el canal
            # apagado y sin una sola linea que dijera por que.
            _ERRORES_AL_ENCENDER.append(f"{c.nombre}: {type(e).__name__}: {e}")


# Lo que fallo al encender los canales, para que `/api/canales` pueda decirlo
# en vez de dejar a Alfa mirando un interruptor apagado sin motivo.
_ERRORES_AL_ENCENDER: list = []


if os.environ.get("VIOLETA_CALENTAR_MOTOR") == "1":
    threading.Thread(target=_calentar_motor, daemon=True).start()


class ChatRequest(BaseModel):
    message: str
    # Lo que Alfa arrastra o elige con el boton de la carpeta. Cada uno es
    # {nombre, tipo, tamano, texto} o, si es imagen, {..., datos} en base64.
    # El recorte a lo que quepa en la ventana lo hace core/adjuntos.py, no la
    # interfaz: el presupuesto depende del modelo, y el modelo lo sabe el
    # servidor.
    adjuntos: Optional[list] = None
    backend: Optional[str] = None
    model: Optional[str] = None
    agent_backend: Optional[str] = None
    agent_model: Optional[str] = None
    temperature: Optional[float] = 0.7
    session_id: Optional[str] = None
    auto_confirm: Optional[bool] = False
    history: Optional[list] = None
    approved_step: Optional[dict] = None


class MemoryToolRequest(BaseModel):
    """Invoca una acción de memoria directamente (sin pasar por el chat)."""
    type: str  # save | delete | search | read_session
    data: dict = {}


class FsListRequest(BaseModel):
    path: str
    show_hidden: Optional[bool] = False


class FsReadRequest(BaseModel):
    path: str
    start_line: Optional[int] = 0
    max_lines: Optional[int] = 500


class FsWriteRequest(BaseModel):
    path: str
    content: str
    overwrite: Optional[bool] = False


class FsEditRequest(BaseModel):
    path: str
    old_text: str
    new_text: str
    replace_all: Optional[bool] = False


class FsMkdirRequest(BaseModel):
    path: str
    parents: Optional[bool] = True


class FsDeleteRequest(BaseModel):
    path: str
    confirm: Optional[bool] = False


class FsSearchRequest(BaseModel):
    path: str
    pattern: str
    max_results: Optional[int] = 100


class ShellRunRequest(BaseModel):
    command: str
    cwd: Optional[str] = None
    timeout: Optional[int] = 30
    confirm: Optional[bool] = False


class AgentPlanRequest(BaseModel):
    """Genera un plan para una instrucción en lenguaje natural (no ejecuta)."""
    instruction: str
    cwd: Optional[str] = None
    backend: Optional[str] = None
    model: Optional[str] = None


class AgentStepRequest(BaseModel):
    """Ejecuta UN step de un plan (la UI lo llama step a step)."""
    action: str
    args: dict = {}
    cwd: Optional[str] = None
    auto_confirm: Optional[bool] = False


class AgentCwdRequest(BaseModel):
    cwd: str


class AgentRunRequest(BaseModel):
    """Ejecuta una instrucción en modo agente iterativo (como Claude Code)."""
    instruction: str
    cwd: Optional[str] = None
    backend: Optional[str] = None
    model: Optional[str] = None
    max_steps: Optional[int] = 12
    auto_confirm: Optional[bool] = False  # True = ejecutar todo sin pedir OK por paso (PELIGROSO)
    history: Optional[list] = None        # historial previo, al reanudar tras una pausa
    approved_step: Optional[dict] = None  # step que el usuario acaba de aprobar
    # LO QUE ALFA SUELTA EN LA VENTANA DEL AGENTE. Existía en el chat desde el
    # 10 de septiembre y aquí no: el `drop` de barra.js es de documento, pero
    # `anadir()` mete los archivos en la caja del CHAT, así que el terminal
    # recibía el arrastre y no pasaba nada. Lo encontró Alfa el 15.
    adjuntos: Optional[list] = None


class SessionCreateRequest(BaseModel):
    name: Optional[str] = None


class SessionRenameRequest(BaseModel):
    name: str


class BackendSelectRequest(BaseModel):
    backend: str
    model: Optional[str] = None


class PersonalityUpdateRequest(BaseModel):
    key: str
    value: str


class MemoryAddRequest(BaseModel):
    category: str
    key: str
    value: str


class UserSetupRequest(BaseModel):
    name: str


class ProjectAddRequest(BaseModel):
    name: str
    description: Optional[str] = ""
    project_type: Optional[str] = ""


class LearningAddRequest(BaseModel):
    observation: str
    category: Optional[str] = "general"
    about_user: Optional[bool] = False


class PreferenceAddRequest(BaseModel):
    key: str
    value: str


class FactAddRequest(BaseModel):
    key: str
    value: str


class SkillAddRequest(BaseModel):
    name: str
    description: Optional[str] = ""


@app.get("/")
async def root():
    html = Path("ui/index.html").read_text(encoding="utf-8")
    html = html.replace("__VERSION__", version_estaticos())
    return Response(content=html, media_type="text/html",
                    headers={"Cache-Control": "no-cache"})


@app.get("/api/greeting")
async def greeting():
    return agent.get_greeting()


@app.get("/api/reposo")
async def reposo_estado():
    """Si esta dormida, desde cuando, y que hay cargado en memoria."""
    from core.reposo import estado
    return estado()


@app.post("/api/reposo")
async def reposo_cambiar(req: dict = Body(default={})):
    """El interruptor. `{"dormir": true}` suelta la RAM; `false` la devuelve.

    Sin `dormir`, alterna: es lo que hace el boton de la interfaz.
    """
    from core.reposo import dormir, despertar, dormida
    quiere = req.get("dormir")
    if quiere is None:
        quiere = not dormida()
    return dormir(req.get("motivo", "")) if quiere else despertar()


def _modelo_pedido(req, carril: str = "chat") -> str:
    """Que modelo va a usar ESTA peticion. Lo necesita el guardia del reposo.

    Si la peticion no lo dice, manda la seleccion guardada, que es lo que el
    servidor usaria de todas formas. Sin esto el guardia no puede distinguir
    un modelo de nube de uno local, y los frena a los dos.
    """
    m = getattr(req, "model", None)
    if m:
        return str(m)
    try:
        from core.cerebro import seleccion_activa
        return str(seleccion_activa().get(
            "agent_model" if carril == "agente" else "chat_model") or "")
    except Exception:
        return ""


@app.post("/api/chat")
async def chat(req: ChatRequest):
    # Dormida: no se carga ningun modelo. Descargarlos y no bloquear aqui
    # seria inutil, porque la siguiente frase que escriba Alfa volveria a
    # subir los 19 GB y le reventaria el experimento sin avisar.
    from core.reposo import frena as _frena, AVISO as _AVISO
    if _frena(_modelo_pedido(req, "chat")):
        return {"success": True, "response": _AVISO, "reposo": True,
                "backend_used": "reposo", "model_used": "ninguno"}

    # Si el frontend envía backend o modelo, sincronizamos SIEMPRE.
    # Si no envía nada, mantenemos el activo (no rompemos flujos sin selector).
    target_backend = req.backend
    target_model = req.model
    if not target_backend and not target_model:
        # sin cambios
        pass
    else:
        # Default sensato: si el usuario cambia backend sin modelo,
        # usamos el modelo actual de ese backend o el que ya está activo.
        if not target_backend:
            target_backend = next(
                (n for n, b in agent.router.backends.items() if b is agent.router.active_backend),
                "ollama_local",
            )
        if not target_model:
            target_model = (
                agent.router.active_model
                or getattr(agent.router.active_backend, "model", None)
            )
        agent.router.select(target_backend, target_model)

    # Determine fallback order
    active_name = next(
        (n for n, b in agent.router.backends.items() if b is agent.router.active_backend),
        "ollama_local",
    )
    fallback_order = ["llamacpp", "ollama_local", "ollama_cloud"]
    if active_name in fallback_order:
        fallback_order.remove(active_name)
        fallback_order.insert(0, active_name)

    result = None
    fallback_notice = None

    for backend_name in fallback_order:
        backend = agent.router.backends.get(backend_name)
        if not backend:
            continue
        # Select this backend for the attempt
        model = req.model if backend_name == active_name else getattr(backend, "model", None)
        agent.router.select(backend_name, model)

        result = agent.chat(req.message, req.temperature,
                            auto_confirm=req.auto_confirm,
                            history=req.history,
                            approved_step=req.approved_step,
                            agent_backend=req.agent_backend,
                            agent_model=req.agent_model,
                            adjuntos=req.adjuntos)

        if result["success"]:
            if backend_name != active_name:
                fallback_notice = f"{active_name} no respondió, usé {backend_name}"
            break

        # HAY FALLOS QUE EL RESPALDO TAPA EN VEZ DE RESOLVER. Sin creditos de
        # Ollama Cloud, con un modelo retirado o sin llave, el arreglo lo tiene
        # Alfa y tarda diez segundos; bajar al siguiente motor le contesta con
        # otro cerebro sin decirselo. Ver backends/ollama_backend.py.
        from backends.ollama_backend import lo_arregla_alfa
        if lo_arregla_alfa(result.get("error")):
            break

        # Este motor no esta: se prueba el siguiente, que es para lo que existe
        # la lista de respaldo.
        continue

    if result is None or not result["success"]:
        error_msg = result["error"] if result else "No hay backends disponibles"
        raise HTTPException(status_code=500, detail=error_msg)

    # Devolvemos también qué backend/modelo se usó realmente
    result["active_backend"] = next(
        (n for n, b in agent.router.backends.items() if b is agent.router.active_backend),
        None,
    )
    result["active_model"] = agent.router.active_model
    if fallback_notice:
        result["fallback_notice"] = fallback_notice
    return result


@app.post("/api/session/end")
async def end_session():
    agent.end_session()
    return {"success": True}


@app.middleware("http")
async def saber_quien_pregunta(request, call_next):
    """Deja dicho, para toda esta peticion, quien la hace.

    EL 3 DE DICIEMBRE DE 2026 Violeta paso a tener dos personas a la vez
    contra el mismo servidor --Alfa en su escritorio, su hija desde el ASUS
    por la red de la casa-- y el nombre que usaban las 43 descripciones de
    herramientas salia de `memory.json`, que guarda UNO para toda la
    instalacion. El ultimo que se presentara le cambiaba el nombre al otro.

    Se pone aqui, una sola vez al entrar, porque `herramientas_todas()` se
    llama desde siete sitios y ninguno tiene la peticion a mano.

    SE LIMPIA SIEMPRE, pase lo que pase: un nombre que se quede colgando se
    lo encuentra la peticion siguiente, y el fallo seria Violeta llamando a
    Alfa por el nombre de su hija. Que es justo lo que esto arregla.

    NO ES UNA CREDENCIAL: la cabecera la escribe el navegador y cualquiera
    puede poner lo que quiera. Separa puestos de trabajo, no es una frontera.
    """
    from core import quien
    quien.fijar(request.headers.get("x-violeta-quien", ""))
    try:
        return await call_next(request)
    finally:
        quien.olvidar()


@app.get("/api/sessions")
async def list_sessions(x_violeta_quien: str = Header(default=None)):
    """Los chats de quien pregunta.

    EL 3 DE DICIEMBRE DE 2026 entraron dos personas a la misma Violeta --Alfa
    desde su escritorio y su hija desde el ASUS, por la red de la casa-- y
    esta linea devolvia TODOS los chats a los dos. Alfa creyo que estaban
    separados porque no veia los de ella; no lo estaban: su pagina llevaba
    horas abierta y `loadSessions()` solo corre al abrirla. Un F5 y se los
    habria encontrado todos.

    NO ES UNA CREDENCIAL, ES UNA ETIQUETA. Sin cabecera se devuelve todo, a
    proposito: una pestana abierta desde antes del cambio no puede quedarse
    sin sus chats de golpe.
    """
    return agent.sessions.list_all(x_violeta_quien)


@app.post("/api/sessions")
async def create_session(req: SessionCreateRequest,
                         x_violeta_quien: str = Header(default=None)):
    return agent.sessions.create(req.name, quien=x_violeta_quien)


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    session = agent.sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Sesion no encontrada")
    return session


@app.put("/api/sessions/{session_id}/rename")
async def rename_session(session_id: str, req: SessionRenameRequest):
    result = agent.sessions.rename(session_id, req.name)
    if not result:
        raise HTTPException(status_code=404, detail="Sesion no encontrada")
    return result


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str):
    agent.sessions.delete(session_id)
    return {"success": True}


@app.get("/api/status")
async def status():
    return agent.get_status()


@app.get("/api/backends")
async def list_backends():
    return agent.router.list_backends()


@app.post("/api/backends/select")
async def select_backend(req: BackendSelectRequest):
    result = agent.router.select(req.backend, req.model)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.get("/api/backends/health")
def health_check():
    return agent.router.health_check_all()


@app.get("/api/backends/models")
def list_models():
    """Los modelos de cada backend: los servidos Y los declarados.

    UN MOTOR APAGADO NO PUEDE DECIR QUE MODELO SIRVE, y antes eso lo borraba
    del selector. Alfa elegia Qwen3.6-35B-A3B por llama.cpp --lo que dice el
    SPEC--, se apagaba llama-server, y el modelo desaparecia de la lista: no
    podia ni volver a elegirlo. Lo declarado en data/motores.json se puede
    elegir siempre; encenderlo es otra cosa, y la hace /api/motores/{clave}/arrancar.
    """
    result = {}
    for name, backend in agent.router.backends.items():
        result[name] = backend.list_models() if hasattr(backend, "list_models") else []
    from core.motores import modelos_declarados
    servidos = set(result.get("llamacpp") or [])
    result["llamacpp"] = list(result.get("llamacpp") or []) + [
        alias for alias in modelos_declarados() if alias not in servidos]
    return result


class NivelContextoRequest(BaseModel):
    modelo: str
    # Uno de los dos, no los dos. `nivel` son los tres botones; `tokens` es el
    # numero que Alfa escribe. Manda el ultimo que se toco, y guardar uno borra
    # el otro: si quedaran los dos, el panel diria «Media» mientras el motor
    # sirve otra cosa.
    nivel: Optional[str] = ""
    tokens: Optional[int] = None
    soltar: Optional[bool] = False


def _en_vigor(modelo: str, motor: str, declarada: int = 0) -> int:
    """La ventana que ese modelo esta usando AHORA. No la que se eligio.

    Son dos numeros distintos y confundirlos ya nos costo un fallo: el boton
    decia 32.768 (lo que llama.cpp servia de su preset) y el selector marcaba
    «Media 8.192» (un valor que nadie habia elegido).

    En llama.cpp la ventana se fija al lanzar el servidor, asi que lo que esta
    en vigor es el `ctx-size` del preset, elija Alfa lo que elija, hasta que se
    reinicie. En Ollama va en cada peticion, asi que lo que esta en vigor es
    justo lo que Violeta va a mandar en la siguiente.
    """
    if motor == "llamacpp":
        from core.motores import contexto_declarado
        return int(contexto_declarado(modelo) or 0)
    from core.ficha import ventana
    return int(ventana(modelo, declarada))


@app.get("/api/contexto/modelos")
def contexto_de_todos():
    """Con cuanto contexto trabaja CADA modelo, y de donde sale ese numero.

    Alfa, 7 de septiembre de 2026: «informame con cuanto contexto esta
    funcionando cada modelo que cargo digamos de ollama o de llama.cpp, si
    selecciono ornith o qwen3.6 con cuanto contexto trabaja normalmente, como
    hago para configurarlo?».

    Las tres columnas que contestan esas tres preguntas:

      en_vigor   el numero con el que trabaja ahora mismo
      de_donde   por que ese numero y no otro, que es la mitad de la respuesta
      se_cambia  donde se toca para cambiarlo, en palabras

    Solo los modelos LOCALES. Los `:cloud` de Ollama son otra cosa: no corren
    en esta maquina, no tienen ficha medida y su ventana no la decide Alfa.
    """
    from core.cerebro import seleccion_activa
    from core.ficha import manual, nivel_elegido, niveles
    from core.motores import contexto_declarado, modelos_declarados

    sel = seleccion_activa()
    de_llamacpp = modelos_declarados()
    filas = []

    for nombre, clave_motor in sorted(de_llamacpp.items()):
        ctx = contexto_declarado(nombre)
        n_manual = manual(nombre)
        filas.append({
            "modelo": nombre,
            "motor": "llamacpp",
            "en_vigor": ctx,
            "elegido": n_manual or (niveles(nombre, probada=ctx).get(nivel_elegido(nombre))
                                    if nivel_elegido(nombre) else 0),
            "nivel": nivel_elegido(nombre),
            "manual": n_manual,
            "de_donde": f"ctx-size del preset ({clave_motor})",
            "se_cambia": "aqui mismo; entra al reiniciar el motor",
        })

    # Los de Ollama: solo los que estan instalados en la maquina, y de esos
    # solo los que Violeta usa o tienen ficha. Listar los treinta y siete que
    # devuelve `ollama list` no informa, entierra.
    try:
        from core.ficha import fichas
        medidos = set(fichas().keys())
    except Exception:
        medidos = set()
    usados = {sel.get("chat_model") or "", sel.get("agent_model") or ""}
    for nombre in sorted((medidos | usados) - set(de_llamacpp) - {""}):
        if nombre.endswith(":cloud") or "-cloud" in nombre:
            continue
        n_manual = manual(nombre)
        nv = nivel_elegido(nombre)
        filas.append({
            "modelo": nombre,
            "motor": "ollama",
            "en_vigor": _en_vigor(nombre, "ollama"),
            "elegido": n_manual or (niveles(nombre).get(nv) if nv else 0),
            "nivel": nv,
            "manual": n_manual,
            "de_donde": ("numero escrito a mano" if n_manual
                         else f"nivel «{nv}»" if nv
                         else "lo medido en esta maquina"),
            "se_cambia": "aqui mismo; entra en el mensaje siguiente",
        })

    return {
        "modelos": filas,
        "en_uso": {"chat": sel.get("chat_model") or "",
                   "agente": sel.get("agent_model") or ""},
        # Por que los dos motores no se configuran igual, dicho una vez y en un
        # sitio, para que la interfaz no lo repita a su manera.
        "explicacion": ("En Ollama la ventana viaja en cada peticion: se cambia "
                        "y el mensaje siguiente ya la usa. En llama.cpp se fija "
                        "al lanzar el servidor, asi que el numero nuevo espera "
                        "en el preset hasta que el motor se reinicie."),
    }


@app.get("/api/contexto")
def contexto_niveles(modelo: str = ""):
    """Los tres niveles de ventana de ese modelo, y cual esta puesto.

    Alfa, 6 de septiembre: "necesito que pongas un selector de longitud de
    contexto para los modelos, digamos longitud basica, longitud media y
    maxima longitud... es importante para diversas tareas".

    Los numeros salen de lo MEDIDO en esta maquina, no de proporciones
    redondas: un selector que ofrezca 4K/32K/128K esta ofreciendo tres cosas
    de las que dos pueden no caber. Ver core/ficha.py.

    `cuesta` es lo que hay que decirle en el boton, porque los dos motores no
    lo cobran igual: en Ollama la ventana va en cada peticion y cambiarla es
    gratis; en llama.cpp se fija al arrancar el servidor, asi que cambiarla
    obliga a recargar el modelo.
    """
    from core.cerebro import seleccion_activa
    from core.ficha import niveles, nivel_elegido
    from core.motores import modelos_declarados

    sel = seleccion_activa()
    modelo = modelo or sel.get("chat_model") or ""
    declarada = 0
    try:
        from core.cerebro import describir
        declarada = describir(sel.get("chat_backend", ""), modelo).get("contexto_maximo") or 0
    except Exception:
        pass
    de_llamacpp = modelo in modelos_declarados()
    from core.ficha import TOKENS_MAXIMOS, TOKENS_MINIMOS, manual
    from core.motores import contexto_declarado
    motor = "llamacpp" if de_llamacpp else "ollama"
    return {
        "modelo": modelo,
        "niveles": niveles(modelo, declarada,
                           probada=contexto_declarado(modelo)),
        "nivel": nivel_elegido(modelo),
        # Lo que el motor sirve AHORA, que no tiene por que ser lo elegido.
        "en_vigor": _en_vigor(modelo, motor, declarada),
        # El numero que Alfa escribio, si escribio alguno. 0 = no hay.
        "manual": manual(modelo),
        # Los limites del campo, para que la interfaz no se los invente.
        "minimo": TOKENS_MINIMOS,
        "maximo": TOKENS_MAXIMOS,
        "declarada": int(declarada or 0),
        "motor": motor,
        "cuesta": ("recarga el modelo, uno o dos minutos" if de_llamacpp
                   else "gratis, se nota en el mensaje siguiente"),
    }


@app.post("/api/contexto")
def contexto_elegir(req: NivelContextoRequest):
    """Guarda la ventana: un nivel, un numero exacto, o nada de los dos.

    NO REINICIA EL MOTOR POR SU CUENTA. En llama.cpp la ventana se fija al
    arrancar, asi que lo nuevo entra cuando el motor se reinicie. Reiniciarlo
    aqui, sin avisar, seria tirar el modelo que Alfa tiene cargado a mitad de
    una conversacion.

    Con un numero exacto y un modelo de llama.cpp se hacen DOS cosas: se
    guarda en la ficha y se escribe el `ctx-size` de su preset. Sin la segunda,
    el numero se guardaria y el servidor seguiria arrancando con el viejo — o
    sea, un campo que parece funcionar y no hace nada.
    """
    from core.ficha import elegir_nivel, elegir_tokens, soltar_eleccion
    from core.motores import fijar_contexto, modelos_declarados

    de_llamacpp = req.modelo in modelos_declarados()

    if req.soltar:
        r = soltar_eleccion(req.modelo)
        # `soltar_eleccion` devuelve lo que Violeta decidiria por lo medido, y
        # para un modelo de llama.cpp eso no es lo que se va a servir: manda el
        # preset. Sin esta linea, soltar contestaba «8.192» para un modelo cuyo
        # preset dice 16.384, o sea un numero que no es el de nadie.
        r["tokens"] = _en_vigor(req.modelo,
                                "llamacpp" if de_llamacpp else "ollama")
    elif req.tokens is not None:
        declarada = 0
        try:
            from core.cerebro import describir, seleccion_activa
            sel = seleccion_activa()
            declarada = describir(sel.get("chat_backend", ""),
                                  req.modelo).get("contexto_maximo") or 0
        except Exception:
            pass
        r = elegir_tokens(req.modelo, req.tokens, tope=declarada)
        if r.get("success") and de_llamacpp:
            escrito = fijar_contexto(req.modelo, r["tokens"])
            r["preset"] = escrito
            if not escrito.get("success"):
                # El motor seguira arrancando con el viejo. Se DICE.
                r["aviso"] = ((r.get("aviso") or "") + " No se pudo escribir el "
                              "preset: " + escrito.get("error", "?")).strip()
    elif req.nivel:
        r = elegir_nivel(req.modelo, req.nivel)
        if r.get("success") and de_llamacpp:
            r["preset"] = fijar_contexto(req.modelo, r["tokens"])
    else:
        raise HTTPException(status_code=400,
                            detail="Hace falta `nivel`, `tokens` o `soltar`.")

    if not r.get("success"):
        raise HTTPException(status_code=400, detail=r["error"])

    # EL CONTADOR TIENE QUE ENTERARSE. `/api/cerebro` cachea la ficha por
    # (motor, modelo) y de ahi saca su numero el contador de la barra. Sin este
    # olvido, cambiar la ventana guardaba el valor nuevo y el contador seguia
    # diciendo el viejo hasta reiniciar Violeta: otra vez dos verdades a dos
    # centimetros, que es el fallo que este panel entero existe para no tener.
    try:
        from core.cerebro import olvidar as _olvidar_cerebro
        _olvidar_cerebro()
    except Exception:
        pass

    if de_llamacpp:
        r["hay_que_reiniciar"] = True
        r["aviso"] = ((r.get("aviso") or "") + " En llama.cpp la ventana se fija "
                      "al arrancar: el cambio entra al reiniciar el motor.").strip()
    return r


@app.get("/api/laboratorio")
def laboratorio():
    """Todo lo que Violeta ha MEDIDO de los modelos en esta maquina.

    Es el panel que ninguna otra aplicacion de estas tiene, y no porque sea
    dificil: es que nadie mide. Aqui esta la curva de cada modelo --ventana
    contra velocidad contra VRAM-- tomada cargando el modelo de verdad, la
    huella de la maquina bajo la que valen esos numeros, y que ventana se le
    da a cada uno y por que.

    Ver core/ficha.py y `python medir_modelo.py`.
    """
    from core.ficha import fichas, huella, niveles, nivel_elegido
    from core.motores import listar, modelos_declarados, contexto_declarado
    from core.cerebro import seleccion_activa

    sel = seleccion_activa()
    declarados = modelos_declarados()
    b = agent.router.backends.get("llamacpp")
    cargados = b.estado_modelos() if b and hasattr(b, "estado_modelos") else {}

    medidos = []
    for modelo, f in fichas().items():
        medidos.append({
            "modelo": modelo,
            "medido": f.get("medido", ""),
            "ventana_chat": f.get("ventana_chat"),
            "ventana_agente": f.get("ventana_agente"),
            "nivel": nivel_elegido(modelo),
            "niveles": niveles(modelo, probada=contexto_declarado(modelo)),
            "curva": f.get("curva", []),
        })
    medidos.sort(key=lambda x: x["modelo"])

    # Los que se pueden elegir y NUNCA se han medido aqui. Decirlo importa:
    # una ventana sin medir es una suposicion, y este panel existe para
    # separar las dos cosas.
    con_ficha = {m["modelo"] for m in medidos}
    sin_medir = sorted(set(declarados) - con_ficha)

    return {
        "huella": huella(),
        "medidos": medidos,
        "sin_medir": sin_medir,
        "estado": cargados,
        "motores": listar(),
        "puestos": {"chat": sel.get("chat_model"), "agente": sel.get("agent_model")},
        "como_medir": "python medir_modelo.py <modelo>",
    }


@app.get("/api/modelos/estado")
def modelos_estado():
    """Cual de los modelos que se pueden elegir esta encendido, y con que motor.

    La lista de arriba no distingue «lo tengo delante» de «lo puedo arrancar».
    Aqui esta esa diferencia, para que el selector lo diga en vez de fallar
    cuando el usuario elige y manda.
    """
    from core.motores import listar, modelos_declarados
    motores = listar()
    b = agent.router.backends.get("llamacpp")
    estados = b.estado_modelos() if b and hasattr(b, "estado_modelos") else {}
    return {alias: {"motor": clave,
                    "nombre": motores.get(clave, {}).get("nombre", clave),
                    # apagado  = ni siquiera hay servidor
                    # disponible = el servidor lo sirve, pero cargarlo cuesta
                    # cargado  = esta dentro ahora mismo, no cuesta nada
                    "estado": estados.get(alias, "apagado"),
                    "encendido": alias in estados,
                    "aviso": motores.get(clave, {}).get("aviso", "")}
            for alias, clave in modelos_declarados().items()}


# === SELECCIONES DE MODELO (persistencia) ===
MODEL_SELECTIONS_FILE = Path(__file__).parent / "data" / "model_selections.json"

class ModelSelectionsRequest(BaseModel):
    chat_backend: Optional[str] = "ollama_local"
    chat_model: Optional[str] = ""
    agent_backend: Optional[str] = "llamacpp"
    agent_model: Optional[str] = ""


# ---- AVISOS -----------------------------------------------------------
# La franja de encima del promptiador. No es un letrero: es un buzon, y
# Violeta tambien cuelga los suyos. Ver core/avisos.py.

class AvisoRequest(BaseModel):
    texto: str
    tipo: Optional[str] = "violeta"
    titulo: Optional[str] = ""
    id: Optional[str] = ""


@app.get("/api/avisos")
async def avisos_listar():
    from core.avisos import resumen
    return resumen()


@app.post("/api/avisos")
async def avisos_poner(req: AvisoRequest):
    from core.avisos import poner
    return poner(req.texto, req.tipo, req.id, req.titulo)


@app.delete("/api/avisos/{ident}")
async def avisos_callar(ident: str):
    from core.avisos import callar
    return callar(ident)


@app.delete("/api/avisos")
async def avisos_limpiar():
    from core.avisos import quitar_todos
    return quitar_todos()


# ---- LAS HABILIDADES DE VIOLETA (skills) ------------------------------
# Un procedimiento escrito, no codigo. Ver core/skills.py.
#
# Van en /api/habilidades y no en /api/skills porque ESE YA EXISTE, mas abajo,
# y es otra cosa: la categoria de memoria donde se guardan las habilidades de
# ALFA ("Python 95%, JavaScript 85%"). Dos cosas distintas con el mismo nombre
# en ingles; en castellano se distinguen solas.

class SkillRequest(BaseModel):
    nombre: str
    descripcion: Optional[str] = ""
    instrucciones: str
    disparadores: Optional[str] = ""
    activa: Optional[bool] = True


@app.get("/api/habilidades")
async def skills_listar():
    from core.skills import listar, resumen
    return {"skills": listar(), **resumen()}


@app.post("/api/habilidades")
async def skills_guardar(req: SkillRequest):
    from core.skills import guardar
    return guardar(req.nombre, req.descripcion, req.instrucciones,
                   req.disparadores, bool(req.activa))


class SkillKreatorRequest(BaseModel):
    peticion: str


@app.post("/api/habilidades/proponer")
async def skills_proponer(req: SkillKreatorRequest):
    """Que Violeta escriba la habilidad y Alfa solo la revise.

    Alfa, 11 de septiembre: «que ella misma, segun algo que yo le diga, genere
    una skill para eso y llene los campos ella misma... si el usuario la sabe
    crear solo que la cree, pero si es un usuario que quiere que ella misma la
    cree que tenga esa opcion».

    NO GUARDA NADA. Devuelve los cuatro campos y el formulario se queda abierto
    para que Alfa los lea y pulse guardar el. Una habilidad se le inyecta al
    modelo en cada mensaje que la dispare: guardarla sin mirar seria dejarle
    editar su propio prompt sin supervision.

    Usa el modelo del AGENTE, que es el bueno. Alfa lo dejo dicho: «la
    autoprogramacion solo la manejariamos con modelos buenos».
    """
    from core.skillkreator import proponer
    return proponer(req.peticion, agent)


@app.delete("/api/habilidades/{nombre}")
async def skills_borrar(nombre: str):
    from core.skills import borrar
    return borrar(nombre)


@app.post("/api/habilidades/{nombre}/encender")
async def skills_encender(nombre: str, req: dict = Body(default={})):
    from core.skills import encender
    return encender(nombre, bool(req.get("activa", True)))


@app.get("/api/cerebro")
def cerebro_estado(refrescar: bool = False):
    """Ficha de los dos cerebros: modelo, contexto y que sabe hacer.

    De aqui salen tres cosas de la interfaz: el rotulo que dice que modelo
    lleva puesto, el denominador del contador de tokens, y QUE INTERRUPTORES
    ENSEÑAR. Un ojo de vision apagado en un modelo que no ve imagenes es una
    promesa falsa, asi que solo se pintan los que el servidor confirma.
    """
    from core.cerebro import estado, diagnostico
    return {**estado(refrescar=refrescar), "memoria": diagnostico()}


@app.get("/api/model-selections")
async def get_model_selections():
    """El par chat/agente que rige. Lo decide core.cerebro, no esta funcion.

    Estaba calculado aqui Y leido en core/cerebro.py, y las dos versiones se
    contradecian en cuanto el archivo no existia: el chat decia un modelo y la
    ficha del modelo decia otro. Una sola fuente.
    """
    from core.cerebro import seleccion_activa
    return seleccion_activa()


@app.post("/api/model-selections")
async def save_model_selections(req: ModelSelectionsRequest):
    """Guarda las selecciones de modelo."""
    # Un hueco NO se guarda. La interfaz mandaba agent_model vacio cuando el
    # desplegable aun no tenia opciones —con llama.cpp apagado no las tiene— y
    # ese vacio se quedaba en disco pisando el valor bueno. Lo que no viene,
    # se conserva.
    previo = {}
    if MODEL_SELECTIONS_FILE.exists():
        try:
            previo = json.loads(MODEL_SELECTIONS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    data = dict(previo)
    for campo, valor in (("chat_backend", req.chat_backend),
                         ("chat_model", req.chat_model),
                         ("agent_backend", req.agent_backend),
                         ("agent_model", req.agent_model)):
        if valor:
            data[campo] = valor
    MODEL_SELECTIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    MODEL_SELECTIONS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    # Lo que Violeta sabia de su propio cerebro acaba de dejar de ser verdad.
    # Sin esto, Alfa cambia de modelo y ella sigue diciendo el anterior hasta
    # que caduque la cache -- justo el fallo que estamos arreglando.
    try:
        from core.cerebro import olvidar
        olvidar()
    except Exception:
        pass

    # UN SOLO MODELO CARGADO. Se hace AQUI, al elegir, y no al ir a responder.
    #
    # El 15 de septiembre de 2026 Alfa CONGELO el ordenador eligiendo un 35B
    # con otro ya cargado: dos de 35B son unos 40 GB de RAM en una maquina de
    # 32, y la velocidad se hundio de 24 tok/s a 2,29. core/sitio.py ya suelta
    # el que no se usa, pero actua al responder — y para entonces el ordenador
    # ya esta de rodillas. El unico momento util es este.
    #
    # Se suelta lo que haya ANTES de cargar nada, se espera a que la memoria
    # vuelva de verdad, y no se contesta hasta que el nuevo responde. Ver
    # core/exclusivo.py, que explica por que las tres esperas hacen falta.
    cambio = {}
    try:
        from core.exclusivo import cambiar_a
        destino = data.get("chat_model") or data.get("agent_model") or ""
        back = data.get("chat_backend") or data.get("agent_backend") or ""
        if destino:
            cambio = cambiar_a(back, destino)
    except Exception as e:
        # Guardar la eleccion SIEMPRE funciona aunque el cambio falle: si no,
        # un motor que no arranca dejaria a Alfa sin poder ni elegir.
        cambio = {"success": False, "error": str(e)[:160]}
    return {"success": True, "cambio": cambio}


@app.get("/api/personality")
async def get_personality():
    return agent.personality.to_dict()


@app.put("/api/personality")
async def update_personality(req: PersonalityUpdateRequest):
    agent.personality.update(req.key, req.value)
    return {"success": True, "key": req.key, "value": req.value}


# === PERSONALIDAD EVOLUTIVA (memoria) ===
class PersonalityEvolutionRequest(BaseModel):
    trait: str
    source: Optional[str] = "system"
    context: Optional[str] = ""


@app.get("/api/personality/evolution")
async def get_personality_evolution():
    return agent.personality.get_evolution()


@app.post("/api/personality/evolution")
async def add_personality_evolution(req: PersonalityEvolutionRequest):
    return agent.memory.add_personality_evolution(
        trait=req.trait,
        source=req.source,
        context=req.context,
    )


@app.put("/api/personality/evolution/{index}")
async def update_personality_evolution(index: int, req: PersonalityEvolutionRequest):
    updated = agent.memory.update_personality_evolution(
        index, trait=req.trait, source=req.source, context=req.context
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Indice fuera de rango")
    return updated


@app.delete("/api/personality/evolution/{index}")
async def delete_personality_evolution(index: int):
    ok = agent.memory.delete_personality_evolution(index)
    if not ok:
        raise HTTPException(status_code=404, detail="Indice fuera de rango")
    return {"success": True}


@app.get("/api/personality/full")
async def get_personality_full():
    """Devuelve personalidad base + evolutiva + contexto combinado."""
    return {
        "base": agent.personality.to_dict(),
        "evolution": agent.personality.get_evolution(),
        "all_traits": agent.personality.get_all_traits(),
        "context_string": agent.personality.to_context_string(),
    }


# === USER SETUP ===
@app.get("/api/user/setup")
async def check_user_setup():
    return {"needs_name": agent.memory.needs_user_name()}


@app.post("/api/user/setup")
async def setup_user(req: UserSetupRequest):
    agent.memory.set_user_name(req.name)
    return {"success": True, "user": req.name}


@app.get("/api/user/profile")
async def get_user_profile():
    user = agent.memory.get_user_name()
    if not user:
        return None
    return agent.memory.get_user_profile(user)


@app.put("/api/user/profile")
async def update_user_profile(req: PersonalityUpdateRequest):
    user = agent.memory.get_user_name()
    if user:
        agent.memory.update_user_profile(user, req.key, req.value)
    return {"success": True}


@app.get("/api/users")
async def get_all_users():
    return agent.memory.get_all_users()


# === MEMORY ===
@app.get("/api/memory")
async def get_memory():
    return agent.memory.get_all()


@app.post("/api/memory")
async def add_memory(req: MemoryAddRequest):
    if req.category == "fact":
        entry = agent.memory.add_fact(req.key, req.value)
    elif req.category == "preference":
        entry = agent.memory.add_preference(req.key, req.value)
    elif req.category == "skill":
        entry = agent.memory.add_skill(req.key, req.value)
    elif req.category == "learning":
        entry = agent.memory.add_learning(req.value, req.category)
    else:
        raise HTTPException(status_code=400, detail=f"Categoria '{req.category}' no valida")
    return entry


# === MEMORY EDIT (genérico por categoría) ===
class MemoryEditRequest(BaseModel):
    category: str
    index: int
    field: Optional[str] = None  # 'value' por defecto
    value: str = ""


@app.put("/api/memory/{category}/{index}")
async def edit_memory(category: str, index: int, req: MemoryEditRequest):
    """Edita el campo `value` (o el indicado) de un item por categoría e índice."""
    field = req.field or "value"
    
    # Guard: reject empty values to prevent data loss
    if req.value is not None and str(req.value).strip() == "":
        raise HTTPException(status_code=400, detail="El valor no puede estar vacío")
    
    data = agent.memory._data
    lists = {
        "fact": data.get("facts", []),
        "preference": data.get("preferences", []),
        "skill": data.get("skills", []),
        "learning": data.get("learning", []),
        "project": data.get("projects", []),
        "episode": data.get("episodes", []),
        "daily_log": data.get("daily_log", []),
        "personality_evolution": data.get("personality_evolution", []),
    }
    if category not in lists:
        raise HTTPException(status_code=400, detail=f"Categoria '{category}' no editable")
    items = lists[category]
    if not (0 <= index < len(items)):
        raise HTTPException(status_code=404, detail="Indice fuera de rango")
    items[index][field] = req.value
    agent.memory.save()
    return {"success": True, "category": category, "index": index, "field": field, "value": req.value}


@app.delete("/api/memory/{category}/{index}")
async def delete_memory(category: str, index: int):
    operations = {
        "fact": agent.memory.delete_fact,
        "preference": agent.memory.delete_preference,
        "skill": agent.memory.delete_skill,
        "learning": agent.memory.delete_learning,
        "episode": agent.memory.delete_episode,
        "project": agent.memory.delete_project,
        "daily_log": agent.memory.delete_daily_log,
        # FALTABA, y el metodo llevaba ahi desde siempre (core/memory.py:377).
        # La interfaz ofrece la papelera en Personalidad como en las otras
        # nueve categorias, se pulsaba, el servidor contestaba 400 y no pasaba
        # nada. Lo encontro la auditoria del 14 de septiembre probando las
        # ocho categorias una a una: siete a 200 y esta a 400.
        #
        # Y lo que lo hacia invisible: el PUT de editar SI la tenia en su
        # lista. O sea que un rasgo de personalidad se podia cambiar pero no
        # quitar, que es la clase de asimetria que nadie va a buscar.
        "personality_evolution": agent.memory.delete_personality_evolution,
    }
    if category in operations:
        operations[category](index)
    else:
        raise HTTPException(status_code=400, detail=f"Categoria '{category}' no valida")
    return {"success": True}


# === PROJECTS ===
@app.get("/api/projects")
async def get_projects():
    return agent.memory.get_projects()


@app.post("/api/projects")
async def add_project(req: ProjectAddRequest):
    return agent.memory.add_project(req.name, req.description, req.project_type)


@app.delete("/api/projects/{index}")
async def delete_project(index: int):
    agent.memory.delete_project(index)
    return {"success": True}


# === LEARNING (Diario de Violeta) ===
@app.get("/api/learning")
async def get_learning():
    return agent.memory.get_learning()


@app.post("/api/learning")
async def add_learning(req: LearningAddRequest):
    return agent.memory.add_learning(req.observation, req.category, req.about_user)


@app.delete("/api/learning/{index}")
async def delete_learning(index: int):
    agent.memory.delete_learning(index)
    return {"success": True}


# === PREFERENCES ===
@app.get("/api/preferences")
async def get_preferences():
    return agent.memory.get_preferences()


@app.post("/api/preferences")
async def add_preference(req: PreferenceAddRequest):
    return agent.memory.add_preference(req.key, req.value)


@app.delete("/api/preferences/{index}")
async def delete_preference(index: int):
    agent.memory.delete_preference(index)
    return {"success": True}


# === FACTS ===
@app.get("/api/facts")
async def get_facts():
    return agent.memory.get_facts()


@app.post("/api/facts")
async def add_fact(req: FactAddRequest):
    return agent.memory.add_fact(req.key, req.value)


@app.delete("/api/facts/{index}")
async def delete_fact(index: int):
    agent.memory.delete_fact(index)
    return {"success": True}


# === SKILLS ===
@app.get("/api/skills")
async def get_skills():
    return agent.memory.get_skills()


@app.post("/api/skills")
async def add_skill(req: SkillAddRequest):
    return agent.memory.add_skill(req.name, req.description)


@app.delete("/api/skills/{index}")
async def delete_skill(index: int):
    agent.memory.delete_skill(index)
    return {"success": True}


# === EPISODES ===
@app.get("/api/episodes")
async def get_episodes():
    return agent.memory.get_all_episodes()


@app.delete("/api/episodes/{index}")
async def delete_episode(index: int):
    agent.memory.delete_episode(index)
    return {"success": True}


# === DAILY LOG ===
@app.get("/api/daily-log")
async def get_daily_log():
    return agent.memory.get_daily_log()


@app.delete("/api/daily-log/{index}")
async def delete_daily_log(index: int):
    agent.memory.delete_daily_log(index)
    return {"success": True}


# === MEMORY SEARCH ===
@app.get("/api/memory/search")
async def search_memory(q: str = ""):
    if not q:
        return []
    return agent.memory.search(q)


# === MEMORY TOOL — invocación directa (CLI / fallback) ===
@app.post("/api/memory/tool")
async def memory_tool(req: MemoryToolRequest):
    """Ejecuta una acción de memoria sin pasar por el chat.

    Útil para la terminal CLI interna y como fallback si el modelo no emite
    bloques [MEMORY:*] correctamente.
    """
    action = {"type": req.type, "data": req.data}
    note = agent._execute_memory_action(action, user=agent.memory.get_user_name())
    return {"success": True, "note": note}


# === FILESYSTEM TOOLS — para terminal CLI y agente ===
@app.post("/api/fs/list")
async def fs_list(req: FsListRequest):
    return list_dir(req.path, req.show_hidden)


@app.post("/api/fs/read")
async def fs_read(req: FsReadRequest):
    return read_file(req.path, req.start_line, req.max_lines)


@app.post("/api/fs/write")
async def fs_write(req: FsWriteRequest):
    return write_file(req.path, req.content, req.overwrite)


@app.post("/api/fs/edit")
async def fs_edit(req: FsEditRequest):
    return edit_file(req.path, req.old_text, req.new_text, req.replace_all)


@app.post("/api/fs/mkdir")
async def fs_mkdir(req: FsMkdirRequest):
    return mkdir(req.path, req.parents)


@app.post("/api/fs/delete")
async def fs_delete_endpoint(req: FsDeleteRequest):
    return fs_delete(req.path, req.confirm)


@app.post("/api/fs/search")
async def fs_search(req: FsSearchRequest):
    return search_files(req.path, req.pattern, req.max_results)


# === SHELL TOOL — solo whitelist, confirmación explícita ===
@app.post("/api/shell/run")
async def shell_run(req: ShellRunRequest):
    return run_command(req.command, req.cwd, req.timeout, req.confirm)


class FsAbrirRequest(BaseModel):
    path: str


@app.post("/api/fs/abrir")
async def fs_abrir(req: FsAbrirRequest):
    """Abre el Explorador de Windows en esa ruta. NUNCA abre el archivo.

    Alfa lo pidió el 7 de septiembre: «un explorador de archivos que conecte
    directamente con mi explorador de archivos de windows».

    Dos cosas que este endpoint hace a propósito y que parecen paranoia:

    1. **Nunca `os.startfile` sobre un archivo.** Eso lanzaría el programa
       asociado a la extensión, que es ejecutar código elegido por el
       registro de Windows. Aquí siempre se lanza `explorer.exe`, y a un
       archivo se le hace `/select,` para dejarlo señalado en su carpeta.
    2. **`is_path_allowed` primero.** Es la regla 3 del SPEC y aquí sí se
       puede cumplir de verdad, porque este endpoint no ejecuta nada del
       usuario: solo abre una ventana.

    Se pasa la ruta como argumento de una lista, sin shell, así que no hay
    nada que inyectar por comillas.
    """
    from core.filesystem import is_path_allowed
    import subprocess
    ruta = (req.path or "").strip()
    if not ruta:
        return {"success": False, "error": "Ruta vacía"}
    if not is_path_allowed(ruta):
        return {"success": False, "error": f"Fuera del sandbox: {ruta}"}
    p = Path(ruta)
    if not p.exists():
        return {"success": False, "error": f"No existe: {ruta}"}
    try:
        args = ["explorer.exe", str(p)] if p.is_dir() else [
            "explorer.exe", "/select," + str(p)]
        # explorer.exe devuelve 1 aunque le salga bien: no se mira el codigo.
        # VENTANA A PROPOSITO: esto ABRE el explorador de archivos porque Alfa
        # le ha dado a «mostrar en el explorador». Es la unica llamada de todo
        # el codigo que debe verse; el resto corre callada. Ver
        # tests/test_sin_ventanitas_negras.py.
        subprocess.Popen(args, shell=False)
        return {"success": True, "path": str(p)}
    except Exception as e:
        return {"success": False, "error": str(e)}


# ---- LAS CARPETAS DE VIOLETA -------------------------------------------
# Opcion C del sandbox, elegida por Alfa el 7 de septiembre de 2026: no
# prohibir, hacer visible, y que la lista sea del usuario y no del codigo.

# ─────────────────────────────────────────────────── AJUSTES DEL MOTOR
#
# Alfa, 17 de septiembre de 2026: «no quiero limitar el pensamiento y la
# inteligencia del modelo… todo tiene que poder ser personalizable pero que
# sea intuitivo, que tenga instrucciones». Ver core/ajustes.py, que explica
# las dos palancas (presupuesto del servidor, redes de seguridad del cliente).
#
# NADA SE REINICIA SOLO. El presupuesto es una bandera del hijo de llama.cpp:
# se escribe en el preset de cada modelo y entra al reiniciar el motor. Hacerlo
# desde aqui sin avisar tiraria el modelo que Alfa tenga cargado a media
# conversacion. Se devuelve `hay_que_reiniciar` y la interfaz lo dice.

class AjustesRequest(BaseModel):
    presupuesto: Optional[int] = None
    techo_chat: Optional[int] = None
    techo_agente: Optional[int] = None
    restablecer: Optional[bool] = False


def _presupuesto_a_los_presets(presupuesto: int) -> list:
    """Escribe `reasoning-budget` en cada modelo de llama.cpp declarado.

    Para llama-server «sin limite» se dice -1, no 0: su 0 significa «no
    pienses nada». La interfaz habla en 0 = sin limite y la traduccion es
    nuestra, aqui, en un solo sitio.
    """
    from core.motores import fijar_bandera, modelos_declarados
    valor = -1 if int(presupuesto) == 0 else int(presupuesto)
    escritos = []
    for alias, clave in modelos_declarados().items():
        if clave != "llamacpp":
            continue
        r = fijar_bandera(alias, "reasoning-budget", valor)
        if r.get("success"):
            escritos.append(alias)
    return escritos


@app.get("/api/ajustes")
def ajustes_ver():
    from core.ajustes import FICHAS, leer, predeterminados
    return {"ajustes": leer(), "predeterminados": predeterminados(), "fichas": FICHAS}


@app.post("/api/ajustes")
def ajustes_cambiar(req: AjustesRequest):
    from core.ajustes import guardar, predeterminados, restablecer
    if req.restablecer:
        r = restablecer()
        if not r.get("success"):
            raise HTTPException(status_code=500, detail=r.get("error"))
        r["presets"] = _presupuesto_a_los_presets(predeterminados()["presupuesto"])
        r["aviso"] = ("Ajustes restablecidos. El presupuesto entra cuando se "
                      "reinicie el motor.")
        return r
    cambios = {k: v for k, v in (("presupuesto", req.presupuesto),
                                 ("techo_chat", req.techo_chat),
                                 ("techo_agente", req.techo_agente)) if v is not None}
    r = guardar(**cambios)
    if not r.get("success"):
        raise HTTPException(status_code=400, detail=r.get("error"))
    if "presupuesto" in cambios:
        r["presets"] = _presupuesto_a_los_presets(cambios["presupuesto"])
        r["aviso"] = (f"Presupuesto escrito en {len(r['presets'])} modelo(s) de "
                      f"llama.cpp. Entra cuando se reinicie el motor: puedes "
                      f"hacerlo desde el panel de Motores, o al siguiente cambio "
                      f"de modelo.")
    return r


# ─────────────────────────────────────────────────── GAUNTLET (Dimensión V)
#
# Spec docs/superpowers/specs/2026-09-17-dimension-v-nucleo-agente.md. Arranca
# en un hilo y devuelve el id: la corrida dura minutos u horas y una peticion
# HTTP no puede quedarse esperando. El estado se lee de la carpeta; parar es
# poner una bandera que el bucle mira entre tarea y tarea.

@app.get("/api/cerebro_wiki")
def cerebro_wiki_lista():
    """Los cerebros que hay, contando archivos. Para la vista CEREBRO (v0.1, lectura)."""
    from core import cerebro_wiki as cw
    return {"cerebros": cw.cerebros()}


@app.get("/api/cerebro_wiki/{nombre}")
def cerebro_wiki_uno(nombre: str):
    from core import cerebro_wiki as cw
    if not cw.existe(nombre):
        raise HTTPException(status_code=404, detail=f"No hay un cerebro «{nombre}».")
    e = cw.estado(nombre)
    return {**e, "indice": cw.indice(nombre), "pendientes": cw.pendientes(nombre)[:40]}


class GauntletRequest(BaseModel):
    objetivo: str
    liston: str
    duracion_min: Optional[int] = 30
    max_tareas: Optional[int] = 8
    modelo: Optional[str] = None


@app.get("/api/gauntlet")
def gauntlet_lista():
    from core import gauntlet, gauntlet_contrato as gc
    fuera = []
    if gc.raiz().is_dir():
        for d in sorted(gc.raiz().glob("G[0-9][0-9][0-9]")):
            e = gauntlet.estado(d.name)
            ts = e.get("tareas") or []
            fuera.append({"id": d.name, "corriendo": e.get("corriendo", False),
                          "objetivo": (e.get("manifiesto") or {}).get("objetivo", ""),
                          "tareas": len(ts),
                          "verificadas": sum(t.get("estado") == "verificada" for t in ts)})
    return {"gauntlets": fuera}


@app.post("/api/gauntlet")
def gauntlet_arrancar(req: GauntletRequest):
    from core import gauntlet, gauntlet_contrato as gc
    cambios = {"duracion_min": req.duracion_min or 30, "max_tareas": req.max_tareas or 8}
    if req.modelo:
        cambios["modelo"] = req.modelo
    m = gc.nuevo_manifiesto(req.objetivo, req.liston, **cambios)
    ok, motivo = gc.validar_manifiesto(m)
    if not ok:
        raise HTTPException(status_code=400, detail=motivo)
    gid = gauntlet.arrancar_en_hilo(m, agent.router)
    return {"success": True, "id": gid, "workspace": m["workspace"]}


@app.get("/api/gauntlet/{gid}")
def gauntlet_estado(gid: str):
    from core import gauntlet
    return gauntlet.estado(gid)


@app.post("/api/gauntlet/{gid}/parar")
def gauntlet_parar(gid: str):
    from core import gauntlet
    return {"success": gauntlet.pedir_parar(gid)}


class CarpetasRequest(BaseModel):
    carpetas: Optional[list] = None      # la lista entera
    anadir: Optional[str] = None         # o una sola, para añadir
    quitar: Optional[str] = None         # o una sola, para quitar
    restablecer: Optional[bool] = False  # o volver a lo calculado


class PararRequest(BaseModel):
    # "chat", "agente", o vacio para parar lo que haya.
    cual: Optional[str] = ""


@app.post("/api/parar")
def parar_lo_que_corre(req: PararRequest):
    """El boton de STOP. Alfa lo pidio el 10 de septiembre de 2026.

    Levanta una bandera que miran los dos bucles: el del chat entre trozo y
    trozo, y el del agente entre paso y paso. No mata nada a medias —un
    `fs_write` cortado deja un archivo roto— pero no deja arrancar el
    siguiente.
    """
    from core.parar import pedir
    return pedir((req.cual or "").strip())


@app.get("/api/parar")
def parar_estado():
    from core.parar import estado
    return estado()


@app.get("/api/arranque")
def arranque_revisar(pruebas: int = 0):
    """Lo que Violeta se revisa a si misma al empezar el dia.

    Alfa lo pidio el 11 de septiembre de 2026: «que protocolos deberia
    ejecutar todos los dias al empezar, que deberia revisar».

    Seis comprobaciones rapidas —menos de un segundo— y las pruebas solo si
    se piden con `?pruebas=1`, porque son veintitres segundos y meterlas en
    el arranque enseñaria a saltarse el arranque.

    Cada punto puede fallar por su cuenta sin tumbar los demas: una revision
    que se cae entera por un punto malo es peor que no tenerla, porque el dia
    que de verdad haya un problema es el dia que no arranca.
    """
    from core.arranque import revisar
    return revisar(con_pruebas=bool(pruebas))


@app.get("/api/carpetas")
def carpetas_ver():
    """Las carpetas que Violeta puede tocar, con lo que hay que decir de cada una.

    `riesgo` y `motivo` vienen POR CARPETA porque la opcion C avisa en vez de
    vetar, y un aviso sin motivo no enseña nada: «esto es peligroso» no sirve,
    «esto deja el disco entero dentro» si.
    """
    from core.carpetas import evalua_candidata, leer, predeterminadas
    lista = [str(x) for x in leer()]
    calc = [str(x) for x in predeterminadas()]
    return {
        "carpetas": [
            {"ruta": r, **{k: v for k, v in evalua_candidata(r).items()
                           if k in ("riesgo", "motivo")}}
            for r in lista
        ],
        # Para que la interfaz pueda decir «estas son las de fabrica» y ofrecer
        # el camino de vuelta sin inventarselas.
        "calculadas": calc,
        "por_defecto": [r.lower() for r in lista] == [r.lower() for r in calc],
        "explicacion": (
            "Violeta lee y escribe dentro de estas carpetas. Las herramientas "
            "de archivos se niegan fuera; `python_run` y `shell_run` pueden "
            "salir porque abren un proceso real, y cuando lo hacen queda "
            "anotado en la bitacora."),
    }


@app.post("/api/carpetas")
def carpetas_cambiar(req: CarpetasRequest):
    """Cambia la lista: entera, una mas, una menos, o vuelta a lo calculado."""
    from core.carpetas import anadir, guardar, quitar, restablecer
    if req.restablecer:
        r = restablecer()
    elif req.anadir:
        r = anadir(req.anadir)
    elif req.quitar:
        r = quitar(req.quitar)
    elif req.carpetas is not None:
        r = guardar(req.carpetas)
    else:
        raise HTTPException(status_code=400,
                            detail="Hace falta `carpetas`, `anadir`, `quitar` "
                                   "o `restablecer`.")
    if not r.get("success"):
        raise HTTPException(status_code=400, detail=r["error"])

    # QUEDA ESCRITO. Cambiar donde puede escribir un agente no es un ajuste de
    # aspecto: es lo que decide que puede romper. La regla 6 dice deja rastro.
    try:
        from core.bitacora import anotar
        anotar("Cambiaron las carpetas de Violeta",
               causa=", ".join(r.get("carpetas", [])), donde="carpetas")
    except Exception:
        pass

    # La ficha de autoconocimiento nombra las carpetas: si no se tira, Violeta
    # sigue contandole al modelo las de antes.
    try:
        from core.autoconocimiento import refrescar as _refrescar_ficha
        _refrescar_ficha()
    except Exception:
        pass
    return r


@app.get("/api/fs/sandbox")
async def fs_sandbox():
    """Informa de las raíces permitidas y comandos disponibles."""
    from core.filesystem import raices
    from core.shell import ALLOWED_COMMANDS, FORBIDDEN_COMMANDS
    return {
        "allowed_roots": [str(r) for r in raices()],
        "allowed_commands": sorted(ALLOWED_COMMANDS),
        "forbidden_commands": sorted(FORBIDDEN_COMMANDS),
    }


# === MODO AGENTE (estilo Claude Code / OpenCode) ===
@app.get("/api/agent/state")
async def agent_get_state():
    """Estado persistente del agente: cwd y últimas instrucciones."""
    state = load_agent_state()
    return {
        "cwd": state.get("cwd", CWD_POR_DEFECTO),
        "history": state.get("history", [])[-20:],
        "tools": [t["name"] for t in herramientas_todas()],
    }


@app.get("/api/agent/memory")
async def agent_memory():
    """Memoria de trabajo del agente (archivos leídos, editados, decisiones)."""
    state = load_agent_state()
    return state.get("agent_memory", {
        "files_read": [],
        "files_edited": [],
        "decisions": [],
        "open_tasks": [],
        "discovered_bugs": [],
    })


@app.delete("/api/agent/memory")
async def clear_agent_memory():
    """Limpia la memoria de trabajo del agente."""
    state = load_agent_state()
    state["agent_memory"] = {
        "files_read": [],
        "files_edited": [],
        "decisions": [],
        "open_tasks": [],
        "discovered_bugs": [],
    }
    save_agent_state(state)
    return {"success": True}


@app.post("/api/agent/cwd")
async def agent_set_cwd(req: AgentCwdRequest):
    """Cambia el directorio de trabajo del agente."""
    from core.filesystem import is_path_allowed
    if not is_path_allowed(req.cwd):
        raise HTTPException(status_code=400, detail=f"cwd fuera del sandbox: {req.cwd}")
    state = load_agent_state()
    state["cwd"] = req.cwd
    save_agent_state(state)
    return {"success": True, "cwd": req.cwd}


@app.post("/api/agent/plan")
async def agent_plan(req: AgentPlanRequest):
    """Genera un plan ejecutable para una instrucción en lenguaje natural.

    NO ejecuta nada. Devuelve el plan + steps para que la UI los muestre
    y los ejecute uno a uno con confirmación.
    """
    state = load_agent_state()
    cwd = req.cwd or state.get("cwd", CWD_POR_DEFECTO)

    # Sincronizar backend/modelo si vienen en la request
    if req.backend or req.model:
        target_backend = req.backend or next(
            (n for n, b in agent.router.backends.items() if b is agent.router.active_backend),
            "ollama_local",
        )
        target_model = req.model or agent.router.active_model or getattr(
            agent.router.active_backend, "model", None
        )
        agent.router.select(target_backend, target_model)

    tools_block = build_tools_block(cwd)
    memory_context = agent.memory.to_context_string()
    system_prompt = (
        "Eres Violeta en MODO AGENTE dentro de la app Violeta/Escarlatia. "
        "El usuario te da instrucciones en lenguaje natural (como un programador "
        "hablando con Claude Code u OpenCode). Tu trabajo es PLANIFICAR qué hacer "
        "usando las herramientas disponibles, y devolver un plan estructurado.\n\n"
        f"{tools_block}\n\n"
        f"TU MEMORIA SOBRE EL USUARIO:\n{memory_context}\n\n"
        "RECUERDA: respondes SOLO con JSON estructurado. La UI se encarga de ejecutar."
    )

    result = agent.router.generate(req.instruction, system_prompt, 0.4)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "fallo en el modelo"))

    raw = result.get("content", "")
    plan = parse_agent_response(raw)

    # Si el plan tiene steps, pedir confirmación para los destructivos
    requires_confirm = []
    for i, step in enumerate(plan.get("steps", [])):
        tool_def = next((t for t in herramientas_todas()
                         if t["name"] == step.get("action")), None)
        if tool_def and tool_def["requires_confirm"]:
            requires_confirm.append(i)

    # Guardar en historial recargando el estado (no pisar lo que otros escribieron).
    append_history_entry(req.instruction, cwd, plan=plan.get("plan"))

    return {
        "success": True,
        "instruction": req.instruction,
        "cwd": cwd,
        "thinking": plan.get("thinking"),
        "plan": plan.get("plan"),
        "steps": [
            {**step, "human": step_to_human(step)}
            for step in plan.get("steps", [])
        ],
        "requires_confirm_indices": requires_confirm,
        "raw_response": raw[:2000],  # por si el JSON no parseó
        "backend_used": result.get("backend_used"),
        "model_used": result.get("model_used"),
    }


@app.post("/api/agent/execute")
async def agent_execute(req: AgentStepRequest):
    """Ejecuta un step individual. La UI lo llama uno por uno."""
    state = load_agent_state()
    cwd = req.cwd or state.get("cwd", CWD_POR_DEFECTO)
    step = {"action": req.action, "args": req.args}
    result = execute_step(step, cwd, req.auto_confirm)
    return {
        "success": result.get("success", False),
        "action": req.action,
        "human": step_to_human(step),
        "result_human": result_to_human(req.action, result),
        "result": result.get("result"),
        "needs_confirm": result.get("needs_confirm", False),
        "error": result.get("error"),
    }


@app.post("/api/agent/run")
async def agent_run(req: AgentRunRequest):
    """Ejecuta una tarea agente en modo iterativo.

    El modelo planifica paso a paso, ejecuta, ve los resultados, y decide el siguiente
    paso. Como Claude Code / OpenCode. Devuelve el historial completo al final.
    """
    from core.agent_mode import run_agent_loop

    # Dormida: no se carga ningun modelo. Descargarlos y no bloquear aqui
    # seria inutil, porque la siguiente frase que escriba Alfa volveria a
    # subir los 19 GB y le reventaria el experimento sin avisar.
    from core.reposo import frena as _frena, AVISO as _AVISO
    if _frena(_modelo_pedido(req, "agente")):
        async def _dormida_sse():
            import json as _j
            yield "data: " + _j.dumps({"tipo": "fin", "respuesta": _AVISO,
                                       "reposo": True, "pasos": 0},
                                      ensure_ascii=False) + chr(10) + chr(10)
        return StreamingResponse(_dormida_sse(), media_type="text/event-stream")

    state = load_agent_state()
    cwd = req.cwd or state.get("cwd", CWD_POR_DEFECTO)

    if req.backend or req.model:
        target_backend = req.backend or next(
            (n for n, b in agent.router.backends.items() if b is agent.router.active_backend),
            "ollama_local",
        )
        target_model = req.model or agent.router.active_model or getattr(
            agent.router.active_backend, "model", None
        )
        agent.router.select(target_backend, target_model)

    steps_done = []

    def on_step(idx, step, exec_result):
        steps_done.append({
            "index": idx,
            "human": step.get("human"),
            "action": step.get("action"),
            "args": step.get("args"),
            "success": exec_result.get("success"),
            "result_human": result_to_human(step.get("action"), exec_result),
            "error": exec_result.get("error"),
        })

    result = run_agent_loop(
        instruction=req.instruction,
        router=agent.router,
        cwd=cwd,
        max_steps=req.max_steps or 12,
        backend=req.backend,
        model=req.model,
        on_step=on_step,
        auto_confirm=bool(req.auto_confirm),
        history=req.history,
        approved_step=req.approved_step,
    )

    # Persistir en historial recargando el estado (el loop escribió agent_memory).
    append_history_entry(req.instruction, cwd, steps=len(steps_done))

    return {
        "success": result.get("success", False),
        "status": result.get("status", "done"),
        "final_answer": result.get("final_answer"),
        # Si status == "needs_confirm", la UI muestra pending_step, pide OK, y
        # vuelve a llamar con {history: agent_history, approved_step: pending_step}.
        "pending_step": result.get("pending_step"),
        "plan": result.get("plan"),
        "history": steps_done,                       # para pintar en la UI
        "agent_history": result.get("history", []),  # para reanudar el loop
        "steps_executed": len(steps_done),
        "error": result.get("error"),
        "backend_used": result.get("backend_used"),
        "model_used": result.get("model_used"),
    }


@app.post("/api/chat/stream")
async def chat_stream(req: ChatRequest):
    """El chat, escribiendose delante de Alfa en vez de aparecer de golpe.

    El loop es sincrono, asi que corre en un hilo y empuja a una cola que drena
    el generador. Mismo patron que /api/agent/stream.
    """
    # Dormida: no se carga ningun modelo. Descargarlos y no bloquear aqui
    # seria inutil, porque la siguiente frase que escriba Alfa volveria a
    # subir los 19 GB y le reventaria el experimento sin avisar.
    from core.reposo import frena as _frena, AVISO as _AVISO
    if _frena(_modelo_pedido(req, "chat")):
        async def _dormida_sse():
            import json as _j
            yield "data: " + _j.dumps({"tipo": "texto", "fragmento": _AVISO},
                                      ensure_ascii=False) + chr(10) + chr(10)
            yield "data: " + _j.dumps({"tipo": "fin", "reposo": True},
                                      ensure_ascii=False) + chr(10) + chr(10)
        return StreamingResponse(_dormida_sse(), media_type="text/event-stream")

    if req.backend or req.model:
        destino_backend = req.backend or next(
            (n for n, b in agent.router.backends.items() if b is agent.router.active_backend),
            "ollama_local",
        )
        destino_modelo = req.model or agent.router.active_model or getattr(
            agent.router.active_backend, "model", None
        )
        agent.router.select(destino_backend, destino_modelo)

    cola: "queue.Queue" = queue.Queue()

    def trabajar():
        try:
            for ev in agent.chat_stream(
                req.message, req.temperature,
                auto_confirm=req.auto_confirm, history=req.history,
                approved_step=req.approved_step,
                agent_backend=req.agent_backend, agent_model=req.agent_model,
                adjuntos=req.adjuntos,
            ):
                cola.put(ev)
        except Exception as e:
            # Un fallo tiene que LLEGAR a la UI. Si no, se queda esperando.
            cola.put({"tipo": "error", "error": str(e)})
        finally:
            cola.put(None)

    threading.Thread(target=trabajar, daemon=True).start()

    def generar():
        while True:
            ev = cola.get()
            if ev is None:
                break
            yield f"data: {json.dumps(ev, ensure_ascii=False, default=str)}\n\n"

    return StreamingResponse(generar(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
    })


class RecursoRequest(BaseModel):
    titulo: str
    tipo: Optional[str] = "nota"
    contenido: str
    etiquetas: Optional[list] = None
    notas: Optional[str] = ""


class RecursoEditRequest(BaseModel):
    titulo: Optional[str] = None
    tipo: Optional[str] = None
    contenido: Optional[str] = None
    etiquetas: Optional[list] = None
    notas: Optional[str] = None


@app.get("/api/biblioteca")
async def biblioteca_listar(q: str = "", etiqueta: str = ""):
    from core.biblioteca import buscar, listar
    return buscar(q) if q else listar(etiqueta)


@app.get("/api/biblioteca/etiquetas")
async def biblioteca_etiquetas():
    from core.biblioteca import etiquetas
    return {"etiquetas": [{"nombre": n, "cuenta": c} for n, c in etiquetas()]}


@app.post("/api/biblioteca")
async def biblioteca_guardar(req: RecursoRequest):
    from core.biblioteca import guardar
    r = guardar(req.titulo, req.tipo, req.contenido, req.etiquetas, req.notas)
    if not r["success"]:
        raise HTTPException(status_code=400, detail=r["error"])
    return r


@app.put("/api/biblioteca/{rid}")
async def biblioteca_editar(rid: str, req: RecursoEditRequest):
    from core.biblioteca import editar
    r = editar(rid, **req.model_dump(exclude_none=True))
    if not r["success"]:
        raise HTTPException(status_code=404, detail=r["error"])
    return r


@app.delete("/api/biblioteca/{rid}")
async def biblioteca_borrar(rid: str):
    from core.biblioteca import borrar
    r = borrar(rid)
    if not r["success"]:
        raise HTTPException(status_code=404, detail=r["error"])
    return r


class TareaRequest(BaseModel):
    texto: str
    etiquetas: Optional[list] = None
    prioridad: Optional[str] = "normal"
    nota: Optional[str] = ""


class TareaEditRequest(BaseModel):
    texto: Optional[str] = None
    nota: Optional[str] = None
    prioridad: Optional[str] = None
    etiquetas: Optional[list] = None
    fijada: Optional[bool] = None
    hecha: Optional[bool] = None


@app.get("/api/tareas")
async def tareas_listar(q: str = "", solo: str = "", etiqueta: str = ""):
    from core.tareas import buscar, listar
    return buscar(q) if q else listar(solo, etiqueta)


@app.get("/api/tareas/resumen")
async def tareas_resumen():
    from core.tareas import resumen
    return resumen()


@app.get("/api/tareas/columnas")
async def tareas_columnas(etiqueta: str = ""):
    """El tablero repartido en sus cinco columnas, en orden.

    Alfa, 2026-09-07, con una captura de su Jira: quiere las columnas con su
    título, en español. Los nombres viven en core/tareas.py, no aquí: la
    interfaz los pinta como vengan, así que añadir una columna es tocar un
    solo sitio.
    """
    from core.tareas import por_columna
    return por_columna(etiqueta)


@app.post("/api/tareas/{tid}/mover")
async def tareas_mover(tid: str, req: dict = Body(default={})):
    """Mueve una tarea de columna. Es lo que hace el arrastre del tablero."""
    from core.tareas import mover
    r = mover(tid, str(req.get("estado", "")))
    if not r["success"]:
        raise HTTPException(status_code=400, detail=r["error"])
    return r


@app.get("/api/tareas/etiquetas")
async def tareas_etiquetas():
    from core.tareas import etiquetas
    return {"etiquetas": [{"nombre": n, "cuenta": c} for n, c in etiquetas()]}


@app.post("/api/tareas")
async def tareas_crear(req: TareaRequest):
    from core.tareas import crear
    r = crear(req.texto, req.etiquetas, req.prioridad, req.nota)
    if not r["success"]:
        raise HTTPException(status_code=400, detail=r["error"])
    return r


@app.put("/api/tareas/{tid}")
async def tareas_editar(tid: str, req: TareaEditRequest):
    from core.tareas import editar, marcar
    cambios = req.model_dump(exclude_none=True)
    # "hecha" no es un campo mas: lleva la fecha de completada consigo.
    if "hecha" in cambios:
        r = marcar(tid, cambios.pop("hecha"))
        if not r["success"]:
            raise HTTPException(status_code=404, detail=r["error"])
    if cambios:
        r = editar(tid, **cambios)
        if not r["success"]:
            raise HTTPException(status_code=404, detail=r["error"])
    from core.tareas import obtener
    return {"success": True, "tarea": obtener(tid)}


@app.delete("/api/tareas/{tid}")
async def tareas_borrar(tid: str):
    from core.tareas import borrar
    r = borrar(tid)
    if not r["success"]:
        raise HTTPException(status_code=404, detail=r["error"])
    return r


@app.post("/api/tareas/limpiar")
async def tareas_limpiar():
    from core.tareas import limpiar_hechas
    return limpiar_hechas()


@app.get("/api/motores")
async def motores_listar():
    """Que motores hay declarados y cual esta vivo.

    NO devuelve rutas de ejecutables: la UI necesita saber que motores hay,
    no donde vive el binario.
    """
    from core.motores import listar, estado
    return {clave: {**publico, **estado(clave)}
            for clave, publico in listar().items()}


@app.post("/api/motores/{clave}/arrancar")
async def motores_arrancar(clave: str):
    """Levanta un motor DECLARADO en data/motores.json.

    `clave` es una clave del config, jamas una ruta. Si aceptaramos una ruta
    aqui tendriamos un ejecutor de procesos arbitrarios en localhost y el
    sandbox de filesystem.py dejaria de significar nada.
    """
    from core.motores import arrancar
    return arrancar(clave)


@app.post("/api/deshacer")
async def deshacer():
    """Devuelve el ultimo archivo tocado a como estaba."""
    from core.versiones import deshacer_ultimo
    return deshacer_ultimo()


@app.get("/api/deshacer/historial")
async def historial_versiones(limite: int = 20):
    """Que ha tocado Violeta, lo mas reciente primero."""
    from core.versiones import listar_versiones
    return {"versiones": [
        {k: v for k, v in x.items() if k != "contenido_anterior"}
        for x in listar_versiones(limite)
    ]}


@app.post("/api/agent/stream")
async def agent_stream(req: AgentRunRequest):
    """Igual que /api/agent/run, pero contando lo que pasa MIENTRAS pasa.

    El loop es sincrono y bloqueante, asi que corre en un hilo y va empujando
    eventos a una cola. El generador los drena y los emite como SSE.

    Eventos: pensando · plan · ejecutando · resultado · necesita_confirmacion
             · redactando · fin · error
    """
    from core.agent_mode import run_agent_loop

    # Dormida: ni una carga de modelo. Este guardia se me colo antes en
    # /api/agent/run en vez de aqui, y el modo agente cargo 7,1 GB con Violeta
    # supuestamente dormida, en mitad del experimento de Alfa. Descargar sin
    # bloquear no sirve de nada: la siguiente peticion lo vuelve a subir.
    from core.reposo import frena as _frena, AVISO as _AVISO
    if _frena(_modelo_pedido(req, "agente")):
        async def _dormida_sse():
            import json as _j
            yield "data: " + _j.dumps({"tipo": "fin", "respuesta": _AVISO,
                                       "reposo": True, "pasos": 0},
                                      ensure_ascii=False) + chr(10) + chr(10)
        return StreamingResponse(_dormida_sse(), media_type="text/event-stream")

    state = load_agent_state()
    cwd = req.cwd or state.get("cwd", CWD_POR_DEFECTO)

    # LO ADJUNTADO, DENTRO DE LA INSTRUCCION. Se mete aqui y no mas abajo por
    # lo mismo que en el chat: lo que se guarda y lo que ve el modelo tienen
    # que ser lo mismo, o el historial de la proxima vuelta cuenta una tanda
    # que no ocurrio.
    #
    # Se recorta a la ventana del AGENTE y no a la del chat: son distintas —el
    # agente necesita sitio para su system MAS un archivo entero— y usar la del
    # chat aqui dejaria fuera medio archivo sin motivo.
    instruccion = req.instruction
    avisos_adj = []
    if req.adjuntos:
        try:
            from core.adjuntos import preparar
            from core.ficha import ventana
            v = ventana(agent.router.active_model or "", agente=True)
            prep = preparar(req.adjuntos, ventana=v)
            if prep.get("bloque"):
                instruccion = prep["bloque"] + "\n\n" + instruccion
            avisos_adj = prep.get("avisos") or []
        except Exception as e:
            avisos_adj = [f"No pude leer lo que adjuntaste: {e}"]

    if req.backend or req.model:
        destino_backend = req.backend or next(
            (n for n, b in agent.router.backends.items() if b is agent.router.active_backend),
            "ollama_local",
        )
        destino_modelo = req.model or agent.router.active_model or getattr(
            agent.router.active_backend, "model", None
        )
        agent.router.select(destino_backend, destino_modelo)

    cola: "queue.Queue" = queue.Queue()

    from core.parar import empezar as _empezar_parada, terminar as _terminar_parada

    # El mismo hueco que hace el chat, en la otra dirección: si no caben los
    # dos, soltar el modelo del chat mientras esté quieto. Un 35B que arranca
    # con la RAM llena tarda minutos en cargar. Ver core/sitio.py.
    try:
        from core.sitio import hacer_sitio
        _hueco = hacer_sitio("agente")
        if _hueco.get("solto"):
            from core.avisos import poner as _poner_aviso
            _poner_aviso(_hueco["aviso"], "info", ident="sitio")
    except Exception:
        pass

    _empezar_parada("agente")

    # El trabajo de campo, tambien en el agente: el ensayo de Alfa compara los
    # dos modos, y con solo el chat la mitad del uso real quedaria fuera.
    import time as _t
    _arranco_ag = _t.monotonic()

    # LO QUE SE RECORTO SE DICE ANTES, NO DESPUES. Si de un log de 4.000 lineas
    # el modelo solo vio 199, Alfa tiene que saberlo antes de creerse lo que
    # lea, no al terminar de leerlo. Misma regla que en el chat.
    if avisos_adj:
        cola.put({"tipo": "adjuntos", "avisos": avisos_adj})

    def trabajar():
        # LOS PASOS QUE DE VERDAD SE DIERON. Este contador se guardaba sin
        # rellenar y TODO el historial del agente decia `steps: 0`, incluidas
        # tandas de trece pasos que Alfa vio pasar por su terminal. Un numero
        # que siempre miente es peor que no tenerlo: se lee y se cree.
        # `steps_executed` es len(history) dentro del loop, y sobrevive al
        # camino de la excepcion porque se asigna antes de reventar.
        pasos = 0
        try:
            resultado = run_agent_loop(
                # `instruccion`, no `req.instruction`: lleva dentro lo que Alfa
                # haya soltado en la ventana.
                instruction=instruccion,
                router=agent.router,
                cwd=cwd,
                max_steps=req.max_steps or 12,
                auto_confirm=bool(req.auto_confirm),
                history=req.history,
                approved_step=req.approved_step,
                on_evento=lambda tipo, datos: cola.put({"tipo": tipo, **datos}),
            )
            pasos = int(resultado.get("steps_executed") or 0)
            # Estado final completo, para que la UI pueda reanudar tras una pausa.
            cola.put({"tipo": "estado", **{k: v for k, v in resultado.items() if k != "history"},
                      "agent_history": resultado.get("history", [])})
        except Exception as e:
            # Un fallo tiene que LLEGAR a la UI. Si no, se queda esperando para siempre.
            cola.put({"tipo": "error", "error": str(e)})
        finally:
            append_history_entry(req.instruction, cwd, steps=pasos)
            try:
                from core.campo import apuntar as _apuntar
                from core.cerebro import seleccion_activa as _sel
                _s = _sel()
                _resp = (resultado or {}).get("respuesta") or ""
                _apuntar(modelo=_s.get("agent_model", ""),
                         backend=_s.get("agent_backend", ""),
                         modo="agente",
                         total_ms=int((_t.monotonic() - _arranco_ag) * 1000),
                         hasta_1a_ms=int((_t.monotonic() - _arranco_ag) * 1000),
                         caracteres=len(str(_resp)),
                         salida_tok=pasos,
                         vacia=not str(_resp).strip(),
                         etiqueta=f"{pasos} pasos")
            except Exception:
                pass
            _terminar_parada("agente")
            cola.put(None)

    threading.Thread(target=trabajar, daemon=True).start()

    def generar():
        while True:
            evento = cola.get()
            if evento is None:
                break
            yield f"data: {json.dumps(evento, ensure_ascii=False, default=str)}\n\n"

    return StreamingResponse(generar(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
    })


@app.get("/api/health")
async def health():
    return {"status": "ok", "agent": "Violeta", "version": version_app(),
            "arrancado": ARRANCADO, "pid": os.getpid()}


app.mount("/css", StaticFiles(directory="ui/css"), name="css")
app.mount("/js", StaticFiles(directory="ui/js"), name="js")
app.mount("/assets", StaticFiles(directory="ui/assets"), name="assets")


# ─────────────────────────────────────────────────── CANALES · Telegram
#
# Alfa, 15 de septiembre de 2026: hablarle a Violeta desde el movil. La API de
# bots de Telegram es HTTPS y nada mas, asi que esto NO añade dependencias.
#
# Un canal habla con el CHAT y nunca con el modo agente: detras del agente hay
# python_run y shell_run, y un mensaje desde un movil que pueda ejecutar codigo
# en el PC de Alfa no es comodidad, es una puerta trasera. El detalle esta en
# core/canales/__init__.py.

class CanalRequest(BaseModel):
    token: Optional[str] = None
    permitidos: Optional[list] = None
    activo: Optional[bool] = None


def _contestar_desde_canal(quien, texto: str) -> str:
    """Lo que Violeta responde a un mensaje que llega de fuera.

    Va por `agent.chat()`, el mismo camino que la ventana: misma personalidad,
    misma memoria, misma sesion. Si fuera otro camino, Violeta seria dos
    Violetas distintas segun por donde le escribas, que es exactamente lo
    contrario de lo que Alfa pidio con los proyectos.
    """
    # UN COMANDO NO ES UNA CONVERSACION. `/modelo` se contesta al momento y sin
    # cargar nada: mandarselo a un 35B para que adivine que queria son treinta
    # segundos de espera y una respuesta improvisada sobre algo que el codigo
    # sabe de cierto. Pedido por Alfa el 16 de octubre de 2026, al encender
    # Telegram: poder cambiar de modelo desde el movil.
    from core.canales.comandos import ES_COMANDO, atender as _comando
    from core.sucesos import publicar as _pub

    # LO QUE PASA SE CUENTA, para que la aplicacion lo vea MIENTRAS pasa.
    #
    # Alfa, 16 de octubre de 2026: «sale el mensaje que escribo en telegram en
    # el chat de la aplicacion pero solo cuando recargo el navegador, no sale
    # instantaneamente, no veo trabajar a Violeta». Era literal: el streaming
    # que habia era TODO POR PETICION --la pagina abre un stream para el turno
    # que lanza ella misma--, asi que un mensaje que entra por aqui escribia
    # en la sesion sin contarselo a nadie.
    # LA SESION VA EN EL AVISO. La pagina puede tener abierta OTRA
    # conversacion, y pintar ahi un mensaje que pertenece a otra seria peor
    # que no pintarlo: quedaria escrito en la conversacion equivocada.
    def _sesion():
        try:
            return (agent.current_session or {}).get("id")
        except Exception:
            return None

    _pub("mensaje", texto=texto, de="telegram", quien=quien, sesion=_sesion())

    if ES_COMANDO(texto):
        try:
            dicho = _comando(texto)
        except Exception as e:
            dicho = f"Ese comando me ha dado un problema: {type(e).__name__}"
        # SIN «pensando»: un comando se contesta aqui mismo y al momento.
        # Enseñar que piensa para algo instantaneo es ruido, y el ruido enseña
        # a no mirar el aviso cuando si importa.
        _pub("respuesta", texto=dicho, de="telegram", sesion=_sesion())
        return dicho

    # ESTE es el estado que Alfa decia no ver. No esta escrito en ningun sitio
    # --empieza y termina-- asi que o se publica o no existe para nadie.
    # ¿ES UN «SÍ» A ALGO QUE QUEDÓ ESPERANDO PERMISO?
    #
    # Alfa, 16 de octubre de 2026: «¿o sólo necesitas la palabra aprobado acá
    # en el chat? porque no veo ningún botón que diga que puedo aprobar».
    # Escribió «Aprobado» y no pasó nada, y no podía pasar: la aprobación sólo
    # existía como botón en el panel del modo agente. Desde el chat --ni en la
    # aplicación ni en el móvil-- no había por dónde, así que 17 de las 43
    # herramientas estaban muertas desde el teléfono.
    #
    # Se mira ANTES de preguntarle al modelo: mandarle «sí» a un 35B para que
    # adivine a qué se refería son minutos de espera y una respuesta
    # improvisada sobre algo que este código sabe de cierto.
    from core.canales import permisos as _perm
    _aprobado = None
    if _perm.pendiente(quien):
        if _perm.ES_NO(texto):
            _perm.olvidar(quien)
            dicho = "Vale, no lo hago. Dime si quieres otra cosa."
            _pub("respuesta", texto=dicho, de="telegram", sesion=_sesion())
            return dicho
        _aprobado = _perm.cobrar(quien, texto)

    _pub("pensando", de="telegram", sesion=_sesion())
    try:
        if _aprobado:
            # El paso GUARDADO, no lo que Alfa acabe de escribir. Se aprueba
            # lo que se pidió, no lo que haya: un «sí» no puede disparar algo
            # que el modelo decida en ese momento.
            r = agent.chat(_aprobado["que"] or "adelante",
                           auto_confirm=False,
                           approved_step=_aprobado["paso"])
        else:
            r = agent.chat(texto)
    except Exception as e:
        # Un fallo que solo llega al movil deja la aplicacion colgada en
        # «pensando» para siempre. Se cuenta y se deja subir: quien llama
        # --el canal-- es quien sabe decirselo a Alfa y guardar el rastro.
        _pub("fallo", texto=f"{type(e).__name__}: {e}", de="telegram", sesion=_sesion())
        raise
    if not r.get("success"):
        dicho = r.get("error") or "No he podido contestar a eso."
        _pub("fallo", texto=dicho, de="telegram", sesion=_sesion())
        return dicho
    dicho = r.get("content") or "(me quede sin nada que decir)"

    # SE PARÓ A PEDIR PERMISO: se anota QUÉ esperaba y se le dice cómo darlo.
    #
    # Sin esto el turno moría aquí. Violeta decía «necesito tu aprobación» y
    # no había forma de dársela, ni botón ni palabra: el trabajo quedaba a
    # medias y ella anunciando cosas que no habían pasado.
    if r.get("agent_status") == "needs_confirm":
        _paso = r.get("agent_pending_step") or {}
        _que = (_paso.get("human") or _paso.get("descripcion")
                or _paso.get("action") or "eso")
        _perm.anotar(quien, _paso, texto)
        dicho += (f"\n\n👉 Contéstame **sí** y lo hago "
                  f"({_perm.VIGENCIA // 60} minutos para decidir), "
                  f"o **no** y lo dejo.")

    _pub("respuesta", texto=dicho, de="telegram", sesion=_sesion())
    return dicho


class AnthropicRequest(BaseModel):
    llave: Optional[str] = None


@app.get("/api/anthropic")
async def anthropic_estado():
    """SI hay llave, nunca CUAL.

    Misma regla que el token de Telegram: si el endpoint la devolviera,
    acabaria en el log del navegador y en cualquier captura de pantalla que
    Alfa haga de la ventana de Config.
    """
    from backends.anthropic_backend import ajustes
    return {"hay_llave": bool((ajustes().get("llave") or "").strip())}


@app.post("/api/anthropic")
async def anthropic_guardar(req: AnthropicRequest):
    from backends.anthropic_backend import AnthropicBackend, guardar
    cambios = {k: v for k, v in req.model_dump().items() if v is not None}
    guardar(cambios)
    # Lo que Violeta sabia de sus motores acaba de dejar de ser verdad.
    try:
        from core.cerebro import olvidar
        olvidar()
    except Exception:
        pass
    b = AnthropicBackend()
    return {"success": True, "hay_llave": bool(b.llave),
            "modelos": len(b.list_models())}


@app.get("/api/sucesos")
async def sucesos_stream():
    """Lo que pasa en Violeta, en vivo, venga de donde venga.

    SIEMPRE ABIERTO, y esa es toda la diferencia. Los otros streams de este
    archivo se abren PARA UNA PETICION: la pagina lanza un turno y escucha ese
    turno. A este se engancha al arrancar y se entera de lo que no ha pedido
    ella --un mensaje de Telegram, una rutina, lo que venga despues--.

    Alfa, 16 de octubre de 2026: «sale el mensaje que escribo en telegram en
    el chat de la aplicacion pero solo cuando recargo el navegador, no veo
    trabajar a Violeta».

    POR QUE NO PREGUNTAR CADA SEGUNDO. Preguntar gasta una peticion por
    segundo y por pestaña para decir «no hay nada» el 99 % de las veces, y aun
    asi llega tarde. Y «pensando» no se puede preguntar: es un estado que
    empieza y termina, no algo escrito en ningun sitio.

    EL LATIDO no es decoracion: un proxy o el propio navegador cierran una
    conexion que lleva minutos muda, y entonces la pagina se queda sorda sin
    que nadie se entere. Dos puntos al principio es un comentario SSE: el
    navegador lo ignora y la conexion sigue viva.
    """
    from core.sucesos import suscribirse, darse_de_baja

    cola = suscribirse()

    def generar():
        try:
            yield ": hola\n\n"
            while True:
                try:
                    e = cola.get(timeout=15)
                except queue.Empty:
                    yield ": latido\n\n"
                    continue
                yield f"data: {json.dumps(e, ensure_ascii=False, default=str)}\n\n"
        finally:
            # UNA PESTAÑA CERRADA QUE SIGUE SUSCRITA es una cola que nadie
            # vacia, llenandose hasta el tope, para siempre.
            darse_de_baja(cola)

    return StreamingResponse(generar(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
    })


@app.get("/api/canales")
async def canales_estado():
    from core.canales import todos
    return {"canales": [c.estado() for c in todos()]}


@app.post("/api/canales/telegram")
async def canales_telegram_guardar(req: CanalRequest):
    from core.canales.telegram import guardar
    cambios = {k: v for k, v in req.model_dump().items() if v is not None}
    d = guardar(cambios)
    # El token NO se devuelve. Lo que entra en data/ se queda en data/: si el
    # endpoint lo repitiera, acabaria en el log del navegador y en cualquier
    # captura de pantalla que Alfa haga de la configuracion.
    return {"success": True, "hay_token": bool(d.get("token")),
            "permitidos": d.get("permitidos") or [],
            "desconocidos": d.get("desconocidos") or []}


@app.post("/api/canales/telegram/escuchar")
async def canales_telegram_escuchar(req: CanalRequest):
    from core.canales import buscar
    from core.canales.telegram import guardar
    c = buscar("telegram")
    if req.activo is False:
        guardar({"activo": False})
        return {**c.parar(), **c.estado()}
    r = c.arrancar(_contestar_desde_canal)
    if r.get("success"):
        guardar({"activo": True})
    return {**r, **c.estado()}


@app.get("/api/rutas")
async def rutas_sugerir(q: str = "", tope: int = 20):
    """Lo que encaja con lo que Alfa lleva escrito tras el `@`.

    GET y no POST a proposito: se llama a cada tecla y no cambia nada. Asi el
    navegador puede cachear y cancelar peticiones viejas sin efectos raros.
    """
    from core.rutas import sugerir
    return sugerir(q, max(1, min(int(tope), 50)))


@app.get("/api/campo")
async def campo_resumen(desde: str = ""):
    """El trabajo de campo: como va cada modelo, con MEDIANAS.

    Alfa monto un ensayo de tres dias por modelo. Esto es lo que lo hace
    comparable sin que tenga que apuntar nada a mano. Ver core/campo.py.
    """
    from core.campo import resumen
    return resumen(desde)


@app.get("/api/campo/filas")
async def campo_filas(desde: str = "", modelo: str = "", modo: str = "",
                      tope: int = 200):
    """Las filas en crudo, por si Alfa quiere mirarlas o sacarlas a una hoja."""
    from core.campo import leer
    filas = leer(desde=desde, modelo=modelo, modo=modo)
    return {"total": len(filas), "filas": filas[-max(1, min(tope, 2000)):]}


class DocumentoRequest(BaseModel):
    ruta: Optional[str] = None
    consulta: Optional[str] = None
    documento: Optional[str] = None


@app.get("/api/documentos")
async def documentos_lista():
    """Que documentos hay leidos y buscables."""
    from core.documentos import documentos
    return {"documentos": documentos()}


@app.post("/api/documentos")
async def documentos_guardar(req: DocumentoRequest):
    """Convierte un documento, lo trocea y lo deja listo para buscar."""
    from core.documentos import guardar
    r = guardar(req.ruta or "")
    if not r.get("success"):
        raise HTTPException(status_code=400, detail=r.get("error"))
    return r


@app.post("/api/documentos/buscar")
async def documentos_buscar(req: DocumentoRequest):
    from core.documentos import buscar
    return buscar(req.consulta or "", 8, req.documento or "")


@app.delete("/api/documentos")
async def documentos_olvidar(ruta: str = ""):
    from core.documentos import olvidar
    return olvidar(ruta)


class AlarmaRequest(BaseModel):
    texto: Optional[str] = None
    para: Optional[str] = None
    segundos: Optional[float] = None


@app.get("/api/alarmas")
async def alarmas_listar(todas: bool = False):
    from core.alarmas import listar
    return listar(incluir_sonadas=todas)


@app.post("/api/alarmas")
async def alarmas_poner(req: AlarmaRequest):
    from core.alarmas import poner
    r = poner(req.texto or "", req.para or "", req.segundos or 0)
    if not r.get("success"):
        raise HTTPException(status_code=400, detail=r.get("error"))
    return r


@app.delete("/api/alarmas/{ident}")
async def alarmas_quitar(ident: str):
    from core.alarmas import quitar
    return quitar(ident)


@app.get("/api/alarmas/vencidas")
async def alarmas_vencidas():
    """Las que han sonado y nadie ha visto. Lo pregunta el navegador.

    Vigila el NAVEGADOR y no el servidor, a proposito: el servidor no puede
    avisar a nadie —no levanta un toast de Windows sin dependencias— y el
    navegador si. La consecuencia buena: una alarma que vence con Violeta
    cerrada no se pierde, salta en cuanto se abre. Tarde, pero salta.
    """
    from core.alarmas import vencidas
    return vencidas()


# EL ENCENDIDO DE LOS CANALES VA AQUI ABAJO, Y NO ARRIBA CON EL MOTOR.
#
# Arriba se lanzaba a mitad del import, y `_encender_canales` usa
# `_contestar_desde_canal`, que se define 2.200 lineas mas abajo: el hilo
# ganaba la carrera, petaba con un NameError y Violeta arrancaba con Telegram
# mudo. Encontrado el 16 de octubre de 2026 reiniciando el servidor.
#
# El motor no tiene ese problema porque no usa nada definido despues.
#
# Mismo interruptor del lanzador: importar `server` no puede abrir una
# conexion a internet, y las 1.700 pruebas importan este modulo.
if os.environ.get("VIOLETA_CALENTAR_MOTOR") == "1":
    threading.Thread(target=_encender_canales, daemon=True).start()
