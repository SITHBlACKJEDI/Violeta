"""Arranque de los motores pesados que Violeta necesita.

Ollama sobrevive porque es un proceso del sistema. llama.cpp no: muere con el
reinicio y alguien tiene que resucitarlo a mano. Eso obliga a Alfa a abrir otra
aplicación de IA para poder usar la suya, que es lo contrario de lo que quiere.

REGLA DE SEGURIDAD QUE DA FORMA A TODO ESTE MÓDULO
--------------------------------------------------
Las funciones públicas reciben una CLAVE, nunca una ruta ni unos argumentos.
La ruta y los argumentos viven en data/motores.json, en disco, bajo el control
de Alfa. Si aceptáramos una ruta por HTTP tendríamos un ejecutor de procesos
arbitrarios escuchando en localhost, y el sandbox de filesystem.py dejaría de
significar nada: cualquiera podría lanzar cmd.exe y saltárselo entero.

Por eso `listar()` tampoco devuelve el ejecutable. La UI necesita saber qué
motores hay y cómo se llaman, no dónde vive el binario.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import requests

ARCHIVO_MOTORES = Path(__file__).parent.parent / "data" / "motores.json"

# Lo que la UI puede ver de un motor. El ejecutable y los args NO están aquí.
CAMPOS_PUBLICOS = ("nombre", "puerto", "aviso", "salud")


def _config() -> dict:
    try:
        return json.loads(Path(ARCHIVO_MOTORES).read_text(encoding="utf-8"))
    except Exception:
        return {}


def _alias(datos: dict) -> str:
    """El nombre con el que ese motor publica su modelo (`--alias`).

    Es una ETIQUETA, no una ruta: se puede enseñar. Hace falta porque un motor
    apagado no puede decir que modelo sirve, y sin este nombre el modelo de
    llama.cpp desaparecia del selector cada vez que el servidor no estaba
    levantado. Alfa elegia Qwen3.6-35B-A3B, se apagaba llama-server, y la
    aplicacion se pasaba sola a otro modelo sin decirselo.
    """
    args = list(datos.get("args") or [])
    if "--alias" in args:
        i = args.index("--alias")
        if i + 1 < len(args):
            return str(args[i + 1])
    return ""


def listar() -> dict:
    """Motores declarados, sin exponer rutas."""
    salida = {}
    for clave, datos in _config().items():
        publico = {k: v for k, v in datos.items() if k in CAMPOS_PUBLICOS}
        modelos = sorted({*_presets(datos), *_de_la_carpeta(datos),
                          *([a] if (a := _alias(datos)) else [])})
        salida[clave] = {**publico, "alias": _alias(datos), "modelos": modelos}
    return salida


def _bandera(datos: dict, *nombres: str) -> str:
    """El valor de una bandera de la linea de arranque, si esta."""
    args = list(datos.get("args") or [])
    for n in nombres:
        if n in args:
            i = args.index(n)
            if i + 1 < len(args):
                return str(args[i + 1])
    return ""


def _presets(datos: dict) -> dict:
    """Los modelos declarados en el INI de `--models-preset`, con sus banderas.

    MODO ROUTER. Un `llama-server` clasico sirve UN modelo: el de `-m`. Este
    build (0.3.0-dev, build 10621) trae ademas un router —`--models-preset`,
    `--models-max`— que lista varios y carga el que se le pida. Comprobado el
    2026-09-06: arranca en menos de un segundo con CERO modelos dentro (la
    VRAM no se movio de 1.3 GB) y solo carga cuando llega una peticion.

    Eso es lo que permite que Violeta ofrezca los tres GGUF de Alfa sin un
    servidor por modelo y sin que compitan por el puerto 8080.

    Devuelve {nombre: {clave: valor}}. NUNCA la ruta hacia fuera: el nombre de
    la seccion es lo unico que sale de este modulo, igual que con el alias.
    """
    ruta = _bandera(datos, "--models-preset")
    if not ruta or not Path(ruta).is_file():
        return {}
    import configparser
    cfg = configparser.ConfigParser(inline_comment_prefixes=(";", "#"))
    try:
        cfg.read(ruta, encoding="utf-8")
    except Exception:
        return {}
    return {sec: dict(cfg[sec]) for sec in cfg.sections()}


def _de_la_carpeta(datos: dict) -> list:
    """Los .gguf de `--models-dir`, si se declara esa forma.

    Violeta no la usa —ver la cabecera de data/llamacpp_presets.ini: un
    35B-A3B sin `n-cpu-moe` no arranca en una tarjeta de 8 GB, asi que la
    lista tiene que ser curada— pero el codigo la entiende porque llama-server
    la entiende, y alguien puede configurarla asi.
    """
    carpeta = _bandera(datos, "--models-dir")
    if not carpeta or not Path(carpeta).is_dir():
        return []
    try:
        return sorted(p.stem for p in Path(carpeta).glob("*.gguf"))
    except Exception:
        return []


def contexto_declarado(alias: str) -> int:
    """La ventana con la que se va a arrancar ese motor (`-c`).

    En llama.cpp el contexto NO se pide por peticion como en Ollama: se fija
    al lanzar el servidor. O sea que aqui no hay nada que medir ni negociar,
    solo que leer — y leerlo es la unica forma de que el contador de Violeta
    diga la verdad mientras el motor esta apagado.
    """
    for datos in _config().values():
        # Modo router: cada modelo lleva su propia ventana en el INI.
        seccion = _presets(datos).get(alias)
        if seccion and seccion.get("ctx-size"):
            try:
                return int(seccion["ctx-size"])
            except ValueError:
                return 0
        # Modo clasico: una sola ventana, en la linea de arranque.
        if _alias(datos) == alias:
            v = _bandera(datos, "-c", "--ctx-size")
            try:
                return int(v) if v else 0
            except ValueError:
                return 0
    return 0


def _ruta_preset(alias: str) -> tuple[str, str]:
    """(ruta del INI, clave del motor) del preset donde vive ese modelo."""
    for clave, datos in _config().items():
        if alias in _presets(datos):
            return _bandera(datos, "--models-preset"), clave
    return "", ""


def fijar_contexto(alias: str, tokens: int) -> dict:
    """Escribe el `ctx-size` de ese modelo en su preset de llama.cpp.

    Alfa, 7 de septiembre de 2026: «con cuanto contexto trabaja normalmente,
    como hago para configurarlo?». Para llama.cpp la respuesta es: cambiando
    esta linea. Hasta hoy habia que editar el INI a mano.

    SE EDITA LA LINEA, NO SE REESCRIBE EL ARCHIVO. Lo natural seria usar
    `configparser` y volcarlo, y seria un error: `data/llamacpp_presets.ini`
    lleva cuarenta lineas de comentarios que explican por que la cache va a
    q8_0, por que no hay `no-mmap` y que paso el dia que lo hubo.
    `configparser` los borra todos al escribir. Se busca la seccion, se busca
    su `ctx-size` y se cambia ese numero: el resto del archivo no se toca.

    El cambio NO entra hasta que el motor se reinicie. En llama.cpp la ventana
    se fija al lanzar el servidor, y reiniciarlo desde aqui seria tirar el
    modelo que Alfa tenga cargado a media conversacion.
    """
    r = fijar_bandera(alias, "ctx-size", int(tokens))
    if not r.get("success"):
        return r
    try:
        antes = int(str(r.get("antes", "0")).strip() or 0)
    except ValueError:
        antes = 0
    return {**r, "antes": antes, "ahora": int(tokens),
            "aviso": ("En llama.cpp la ventana se fija al arrancar: el cambio "
                      "entra cuando se reinicie el motor.")}


def fijar_bandera(alias: str, bandera: str, valor) -> dict:
    """Escribe UNA bandera de ese modelo en su preset, sin tocar nada mas.

    17 de septiembre de 2026: `fijar_contexto` sabia escribir `ctx-size` y
    hacia falta lo mismo para `reasoning-budget` y su mensaje. Es la misma
    operacion con otra clave, asi que la clave pasa a ser un parametro y
    `fijar_contexto` se queda como el nombre que ya usa la interfaz.

    Vale todo lo de arriba: se edita la linea y no se reescribe el archivo,
    porque `configparser` borra los cuarenta comentarios que explican por que
    cada bandera esta como esta. El valor se escribe tal cual —un mensaje con
    espacios incluido— y el cambio entra al reiniciar el motor.
    """
    bandera = (bandera or "").strip().lower()
    if not bandera or "=" in bandera or bandera.startswith(("[", ";", "#")):
        return {"success": False, "error": f"«{bandera}» no es una bandera valida."}
    ruta, clave = _ruta_preset(alias)
    if not ruta:
        return {"success": False,
                "error": f"«{alias}» no esta en ningun preset de llama.cpp."}
    p = Path(ruta)
    try:
        lineas = p.read_text(encoding="utf-8").splitlines(keepends=True)
    except Exception as e:
        return {"success": False, "error": f"No se pudo leer {ruta}: {e}"}

    texto = str(valor).strip().replace("\n", " ")
    dentro = False
    antes = ""
    puesto = False
    fin_seccion = len(lineas)
    for i, linea in enumerate(lineas):
        pelada = linea.strip()
        if pelada.startswith("[") and pelada.endswith("]"):
            if dentro:                      # empieza la siguiente seccion
                fin_seccion = i
                break
            dentro = pelada[1:-1].strip() == alias
            continue
        if not dentro:
            continue
        izq = pelada.split("=", 1)[0].strip().lower()
        if izq == bandera:
            try:
                antes = pelada.split("=", 1)[1].split(";")[0].split("#")[0].strip()
            except IndexError:
                antes = ""
            # Se conserva la sangria por si el INI la usa algun dia.
            hueco = linea[:len(linea) - len(linea.lstrip())]
            lineas[i] = f"{hueco}{bandera} = {texto}\n"
            puesto = True
            break

    if not puesto:
        # La seccion existe pero no tenia la clave: se añade al final de sus
        # claves, no al final del archivo, que caeria en otra seccion. Y antes
        # de una linea en blanco que separe secciones, para que no quede
        # pegada a la cabecera de la siguiente.
        nueva = f"{bandera} = {texto}\n"
        if fin_seccion == len(lineas):
            if lineas and not lineas[-1].endswith("\n"):
                lineas[-1] += "\n"
            lineas.append(nueva)
        else:
            sitio = fin_seccion
            while sitio > 0 and not lineas[sitio - 1].strip():
                sitio -= 1
            lineas.insert(sitio, nueva)

    try:
        p.write_text("".join(lineas), encoding="utf-8")
    except Exception as e:
        return {"success": False, "error": f"No se pudo escribir {ruta}: {e}"}

    return {"success": True, "modelo": alias, "motor": clave, "bandera": bandera,
            "antes": antes, "ahora": texto, "archivo": p.name,
            "hay_que_reiniciar": True}


def modelos_declarados() -> dict:
    """{alias del modelo: clave del motor} de todo lo declarado.

    Lo que se puede ELEGIR aunque ahora mismo no este encendido. Elegirlo y
    arrancarlo son dos cosas distintas: la primera es del usuario, la segunda
    la hace `arrancar(clave)`.
    """
    declarados = {}
    for clave, datos in _config().items():
        for nombre in (*_presets(datos), *_de_la_carpeta(datos)):
            declarados.setdefault(nombre, clave)
        if (a := _alias(datos)):
            declarados.setdefault(a, clave)
    return declarados


def modelo_de_arranque() -> str:
    """Con que modelo abre Violeta cuando nadie ha elegido todavia.

    PEDIDO POR ALFA — 16 de octubre de 2026: «el predeterminado inicial con el
    que inicie siempre la aplicacion de momento sera el ornith con llama.cpp
    hasta que demostremos otra cosa».

    Y SE DECLARA EN `data/motores.json`, NO AQUI. El codigo no opina que modelo
    es el bueno: esa regla se escribio el 6 de septiembre, despues de que un
    `qwen3-coder:30b` metido a pelo en `cerebro.py` volviera solo una y otra
    vez y costara una tarde averiguar de donde salia. Un nombre dentro del
    codigo ademas no sobrevive a otra maquina, donde ese GGUF no esta.

    Sin `arranque` declarado vale el primero que haya, que es lo que hacia
    antes. Y un `arranque` que no sirve NADIE se ignora: una errata al
    escribirlo no puede dejar a Violeta muda el dia que se instala.
    """
    declarados = modelos_declarados()
    for datos in _config().values():
        if not isinstance(datos, dict):
            continue
        elegido = str(datos.get("arranque") or "").strip()
        if elegido and elegido in declarados:
            return elegido
    return next(iter(declarados), "")


def _responde(url: str, timeout: float = 2.5) -> bool:
    try:
        return requests.get(url, timeout=timeout).status_code < 500
    except Exception:
        return False


def es_nuestro(url: str, timeout: float = 2.5) -> bool:
    """Lo que contesta en ese `/v1/models`, ¿sirve alguno de NUESTROS modelos?

    Un llama-server ajeno en el mismo puerto contesta igual de bien al GET.
    La diferencia esta en la lista: el nuestro trae los alias del preset; el
    de Alfa probando otra cosa trae solo esa otra cosa.
    """
    try:
        d = requests.get(url, timeout=timeout).json()
        sirve = {str(m.get("id", "")) for m in (d.get("data") or []) if isinstance(m, dict)}
    except Exception:
        return False
    nuestros = set(modelos_declarados())
    return bool(sirve & nuestros)


def estado(clave: str) -> dict:
    motor = _config().get(clave)
    if not motor:
        return {"clave": clave, "vivo": False, "error": f"Motor desconocido: {clave}"}
    return {
        "clave": clave,
        "nombre": motor.get("nombre", clave),
        "vivo": _responde(motor.get("salud", "")),
        "puerto": motor.get("puerto"),
        "aviso": motor.get("aviso", ""),
    }


def _lanzar(ejecutable: str, args: list) -> None:
    """Lanza el proceso desligado, para que sobreviva al reinicio del servidor."""
    banderas = 0
    if os.name == "nt":
        # Sin ventana, y en su propio grupo: si Violeta se reinicia, el modelo
        # de 20 GB no se cae con ella.
        banderas = subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS
    subprocess.Popen(
        [ejecutable, *args],
        cwd=str(Path(ejecutable).parent),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=banderas,
    )


def _salida(args: list, timeout: int = 10) -> str:
    """Lo que escriba ese comando, en texto, pase lo que pase.

    NO se usa `text=True`: decodifica con la configuracion regional y en un
    Windows en espanol `netstat` y `tasklist` escriben cp850. Python lo lee
    como UTF-8, el hilo lector de subprocess lanza UnicodeDecodeError —que no
    se propaga, solo se imprime— y `.stdout` vuelve como None. El fallo
    aparecia despues, lejos, como un AttributeError al llamar `.splitlines()`
    sobre None, y tumbaba `parar()` antes de que pudiera intentar su plan B.

    Aqui se capturan BYTES y se decodifica con `errors="replace"`. De esa
    salida solo se leen PIDs y nombres de proceso, que son ASCII: un acento
    roto en una cabecera no puede impedir apagar un motor.
    """
    try:
        r = subprocess.run(
            args, capture_output=True, timeout=timeout,
            creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
        )
        return (r.stdout or b"").decode("utf-8", "replace")
    except Exception:
        return ""


def _pid_en_puerto(puerto: int) -> int | None:
    """Quién escucha en ese puerto. `netstat` está en todo Windows; psutil no."""
    salida = _salida(["netstat", "-ano", "-p", "TCP"])
    for linea in salida.splitlines():
        partes = linea.split()
        if len(partes) >= 5 and partes[3].upper() == "LISTENING":
            direccion = partes[1]
            if direccion.rsplit(":", 1)[-1] == str(puerto):
                try:
                    return int(partes[4])
                except ValueError:
                    return None
    return None


def _pid_por_imagen(imagen: str) -> int | None:
    """Un proceso suyo que ya no escucha en ningun puerto: el zombi."""
    if not imagen:
        return None
    salida = _salida(
        ["tasklist", "/FI", f"IMAGENAME eq {imagen}", "/FO", "CSV", "/NH"]).strip()
    for linea in salida.splitlines():
        partes = [p.strip('"') for p in linea.split('","')]
        if len(partes) >= 2 and partes[0].lower() == imagen.lower():
            try:
                return int(partes[1])
            except ValueError:
                continue
    return None


def _arbol(imagen: str) -> list[tuple[int, int]]:
    """[(pid, pid_del_padre)] de todos los procesos de esa imagen."""
    if not imagen:
        return []
    try:
        salida = _salida(
            ["powershell", "-NoProfile", "-Command",
             f"Get-CimInstance Win32_Process -Filter \"Name='{imagen}'\" | "
             "ForEach-Object { \"$($_.ProcessId),$($_.ParentProcessId)\" }"],
            timeout=20)
    except Exception:
        return []
    arbol = []
    for linea in salida.splitlines():
        partes = linea.strip().split(",")
        if len(partes) == 2:
            try:
                arbol.append((int(partes[0]), int(partes[1])))
            except ValueError:
                continue
    return arbol


def _huerfanos(imagen: str) -> list[int]:
    """Procesos de esa imagen cuyo padre ya no existe.

    EL MODO ROUTER LANZA UN HIJO POR MODELO. `llama-server --models-preset` no
    carga el modelo en si mismo: levanta OTRO llama-server con las banderas de
    ese modelo. Si el padre se muere —y el 2026-09-06 se murio, por presion de
    memoria con `no-mmap` puesto— el hijo se queda con el modelo dentro.
    Medido ese dia: `parar()` decia "llama.cpp parado" y quedaba un huerfano
    con 9,6 GB de RAM y 6,8 GB de la tarjeta.

    Matar todo lo que se llame `llama-server.exe` seria mas facil y esta
    descartado: Alfa puede tener uno abierto para otra cosa (ver la cabecera
    de este modulo). Un huerfano es preciso: su padre ya no existe, o sea que
    nadie lo esta usando a proposito.

    Aviso conocido: Windows recicla PIDs, asi que en teoria el PID del padre
    muerto podria pertenecer ya a otro proceso y el huerfano no se veria. Se
    quedaria vivo, que es el comportamiento de hoy: no empeora nada.
    """
    return [pid for pid, padre in _arbol(imagen) if not _existe(padre)]


def _existe(pid: int) -> bool:
    return bool(pid) and _imagen_de(pid) != ""


def _matar(pid: int, nombre: str, clave: str, motor: dict,
           zombi: bool = False) -> dict:
    """Mata el proceso y COMPRUEBA que se ha muerto."""
    esperado = Path(motor.get("ejecutable", "")).name.lower()
    imagen = _imagen_de(pid).lower()
    if esperado and imagen and imagen != esperado:
        return {"success": False,
                "error": f"El PID {pid} es '{imagen}', no '{esperado}'. No lo toco."}
    try:
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/F", "/T"] if os.name == "nt"
            else ["kill", "-9", str(pid)],
            capture_output=True, timeout=15,
            creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
        )
    except Exception as e:
        return {"success": False, "error": f"No pude pararlo: {e}"}

    # Su puerto acaba de cerrarse: lo que la sonda recuerde ya no vale.
    from core.red import olvidar
    olvidar()

    # Soltar 16 GB no es instantáneo. Se comprueba, no se supone.
    #
    # ERAN 4 SEGUNDOS (10 × 0,4) y no bastan, medido el 15 de septiembre: un
    # 35B tarda más en irse, y quien llama a esto arranca el siguiente en
    # cuanto le decimos que sí. Así se llega a dos modelos en memoria y a un
    # ordenador congelado.
    #
    # Y hasta ese mismo día la comprobación ni siquiera miraba: `_imagen_de`
    # estaba rota en un Windows en español —`tasklist` escribe cp850, Python lo
    # leía como UTF-8— y devolvía SIEMPRE cadena vacía, que aquí significa «ese
    # PID ya no existe». O sea que este bucle salía en la primera vuelta,
    # siempre, dijera lo que dijera el sistema.
    import time
    for _ in range(75):
        time.sleep(0.4)
        if _imagen_de(pid) == "":
            sueltos = _barrer_huerfanos(motor)
            extra = (f" Y {len(sueltos)} proceso{'s' if len(sueltos) > 1 else ''} "
                     f"suelto{'s' if len(sueltos) > 1 else ''} con modelo dentro."
                     if sueltos else "")
            return {"success": True, "ya_estaba": False, "clave": clave,
                    "pid": pid, "zombi": zombi, "huerfanos": sueltos,
                    "mensaje": f"{nombre} parado"
                               f"{' (estaba colgado)' if zombi else ''}.{extra}"}
    return {"success": False,
            "error": f"Mandé parar {nombre} (PID {pid}) y sigue vivo."}


def _imagen_de(pid: int) -> str:
    """El nombre del ejecutable de un PID, para no matar a quien no es."""
    salida = _salida(
        ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"]).strip()
    return salida.split(",")[0].strip('"') if "," in salida else ""


def _barrer_huerfanos(motor: dict) -> list:
    """Mata los hijos que el motor dejo sueltos al morirse. Devuelve sus PIDs."""
    imagen = Path(motor.get("ejecutable", "")).name
    matados = []
    for pid in _huerfanos(imagen):
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/F", "/T"] if os.name == "nt"
                else ["kill", "-9", str(pid)],
                capture_output=True, timeout=15,
                creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
            )
            matados.append(pid)
        except Exception:
            pass
    return matados


def parar(clave: str) -> dict:
    """Para un motor declarado y libera su memoria.

    Alfa pulsó "Liberar RAM" el 2026-09-02 y el modelo seguía ocupando 16,6 GB:
    `reposo` descargaba los modelos de Ollama pero llama-server es un PROCESO
    APARTE que nadie tocaba. Violeta hasta informaba de que quedaban 3,8 GB
    libres — detectaba el problema y no actuaba sobre él.

    Este build de llama.cpp no tiene endpoint para dormirse (`/sleep` da 404,
    la acción de slots da 501), así que la única forma de devolver la memoria
    es parar el proceso. Se vuelve a levantar con `arrancar(clave)`.

    SE IDENTIFICA POR PUERTO, NO POR NOMBRE. Matar todo lo que se llame
    `llama-server.exe` mataría también el que Alfa tenga abierto para otra
    cosa. El puerto lo declara el config, es de este motor, y además se
    comprueba que el ejecutable del PID sea el declarado antes de tocarlo.
    """
    motor = _config().get(clave)
    if not motor:
        return {"success": False, "error": f"Motor desconocido: {clave}"}

    nombre = motor.get("nombre", clave)
    puerto = motor.get("puerto")
    pid = _pid_en_puerto(puerto) if puerto else None

    # NO se pregunta "¿responde?" para decidir si hay que pararlo. Se pregunta
    # si hay un PROCESO. El 2026-09-03 habia un llama-server zombi: colgado,
    # sin contestar a /v1/models, y ocupando 7.430 de los 8.188 MiB de la GPU.
    # `parar()` miraba solo si respondia, decia "no estaba en marcha" y lo
    # dejaba ahi comiendose la tarjeta mientras Ollama peleaba por lo que
    # quedaba. Un proceso colgado es justo el que MAS hay que matar.
    if not pid:
        if _responde(motor.get("salud", "")):
            return {"success": False,
                    "error": f"{nombre} responde pero no encuentro quién escucha "
                             f"en el puerto {puerto}. No paro nada a ciegas."}
        # Ni proceso en el puerto ni respuesta: puede seguir habiendo un
        # proceso suyo sin puerto (murio a medias). Se busca por ejecutable.
        pid = _pid_por_imagen(Path(motor.get("ejecutable", "")).name)
        if not pid:
            return {"success": True, "ya_estaba": True, "clave": clave,
                    "mensaje": f"{nombre} no estaba en marcha."}
        return _matar(pid, nombre, clave, motor, zombi=True)

    # Doble comprobación: el puerto dice quién es, el ejecutable lo confirma.
    esperado = Path(motor.get("ejecutable", "")).name.lower()
    imagen = _imagen_de(pid).lower()
    if esperado and imagen and imagen != esperado:
        return {"success": False,
                "error": f"En el puerto {puerto} hay '{imagen}', no "
                         f"'{esperado}'. No lo toco."}

    return _matar(pid, nombre, clave, motor)


def arrancar(clave: str) -> dict:
    """Levanta un motor declarado, si no está ya vivo.

    `clave` es siempre una clave del config. Jamás una ruta: ver la cabecera.
    """
    motor = _config().get(clave)
    if not motor:
        return {"success": False, "error": f"Motor desconocido: {clave}"}

    salud = motor.get("salud", "")
    if _responde(salud):
        # QUE ALGO CONTESTE EN EL PUERTO NO ES QUE SEA NUESTRO. 17 de septiembre
        # de 2026, 21:37: en el 8080 habia un llama-server que Alfa lanzo a mano
        # para probar qwen3.8-distill (PID 42772, 18 GB). Esto dijo «ya estaba»
        # y Violeta le habria pedido ornith a un servidor de un solo modelo, que
        # ignora el campo `model` y contesta con el suyo. El ensayo de campo
        # habria atribuido a Ornith lo que dijo otro. Se mira antes que sirva
        # alguno de nuestros alias (Operiva, regla 4: verificar antes de afirmar).
        if es_nuestro(salud):
            return {"success": True, "ya_estaba": True, "clave": clave,
                    "mensaje": f"{motor.get('nombre', clave)} ya estaba en marcha."}
        pid = _pid_en_puerto(int(motor.get("puerto") or 0)) if motor.get("puerto") else None
        return {"success": False, "ajeno": True, "pid": pid,
                "error": (f"En el puerto {motor.get('puerto')} hay OTRO llama-server que no es el de "
                          f"Violeta (PID {pid}): no sirve ninguno de nuestros modelos. Cierralo, o "
                          f"cambia el puerto en data/motores.json, y vuelve a intentarlo.")}

    ejecutable = motor.get("ejecutable", "")
    if not Path(ejecutable).is_file():
        return {"success": False,
                "error": f"No encuentro el ejecutable de {motor.get('nombre', clave)}. "
                         f"Revisa data/motores.json."}

    try:
        _lanzar(ejecutable, list(motor.get("args", [])))
    except Exception as e:
        return {"success": False, "error": f"No pude lanzarlo: {e}"}

    from core.red import olvidar
    olvidar()

    return {
        "success": True, "ya_estaba": False, "clave": clave,
        "mensaje": f"Arrancando {motor.get('nombre', clave)}…",
        "aviso": motor.get("aviso", ""),
        "salud": motor.get("salud", ""),
    }
