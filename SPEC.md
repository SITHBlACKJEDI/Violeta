# VIOLETA — Especificación

**Versión 2.0 · 2026-09-02.** Reemplaza al SPEC v0.1 del 11 de agosto, que
describía una arquitectura que nunca se construyó (SQLite, `models/`, router
por palabras clave). Este documento describe **lo que existe, medido**, y **lo
que se va a construir, decidido**. Cuando la realidad cambie, cambia esto.

Lo que no está aquí no es requisito. Lo que está aquí no se discute cada
sesión: se cambia aquí primero, con motivo, y luego en el código.

---

## 1 · Qué es

**Violeta es una asistente de escritorio en español que trabaja en tu
ordenador, se acuerda de ti, y no manda nada a internet.** Corre modelos de
lenguaje locales. Puede leer y escribir tus archivos, ejecutar código y
comandos, buscar en internet, apuntar tareas, guardar lo que le enseñas, y
enchufarse a herramientas de otros por MCP. Pide permiso antes de tocar nada.

Es **un agente único**, no una mesa de agentes. Esa decisión es de agosto y
no se reabre: Roundtable es multiagente; Violeta es una persona.

### Para quién

Quien quiere una IA que haga cosas en su PC sin pagar suscripción ni mandar
sus archivos a un servidor. En español de nacimiento, no traducido. Desde un
portátil de 16 GB hasta una torre con GPU.

### Qué no es

- No es un chat con documentos. Las hay gratis y mejores para eso.
- No es un agente de programación para desarrolladores. Pi y Claude Code lo
  son; Violeta sabe programar como sabe hacer diez cosas más.
- No es multiagente. No es un framework. No es una plataforma.

---

## 2 · Lo que no se negocia

Estas nueve reglas están por encima de cualquier funcionalidad. Una función
que rompa una de ellas no entra, por buena que sea.

1. **Local primero.** Funciona con solo instalarla, sin cuenta, sin clave, sin
   internet salvo para lo que el usuario pida buscar. Lo de pago es opción.
2. **Pide permiso antes de romper.** Escribir, borrar, ejecutar, gastar cuota.
   El permiso no se relaja por velocidad.
3. **Sandbox.** Solo toca `C:\AI`, `C:\DISCOPLUTON` y `Documentos` del
   usuario, o lo que él añada explícitamente. Nunca el sistema.
4. **No inventa.** Cuando no puede, lo dice. Cuando no sabe, lo dice. Un
   resultado seguro a una pregunta que nadie hizo es el peor fallo posible.
5. **Verifica contra el disco, nunca contra lo que el modelo dice.** Esto
   aplica al código de Violeta y a sus propias pruebas.
6. **Deja rastro.** Todo fallo va a la bitácora. El usuario no es el único
   detector de averías.
7. **Cinco dependencias, y la última con su motivo escrito.** fastapi,
   uvicorn, requests, pydantic — y `firecrawl-anydoc`, añadida el 2026-09-15.

   > Eran seis hasta el 2026-10-17. `aiohttp` salió al preparar la copia para
   > Marc: estaba en `requirements.txt` y **no lo importaba ni un solo `.py`**
   > —nadie la pedía tampoco como dependencia transitiva—. Una descarga que le
   > pedíamos al usuario a cambio de nada. Ahora hay una prueba que lo vigila,
   > en `tests/test_se_puede_clonar.py`.

   El número no es lo que se defiende: lo que se defiende es que **cada una
   pase un listón, y que el listón esté medido en esta máquina**. El de la
   sexta, entero:

   | | |
   |---|---|
   | rueda `cp310-abi3` | vale en Python 3.14 **sin instalar Rust** |
   | dependencias que arrastra | **cero** |
   | convertidos | 8 de 8 de los archivos reales de Alfa |
   | `.docx` de 300 KB · `.xlsx` de 1,4 MB | 107 ms · 261 ms |
   | **con la red cortada** | convirtió igual, incluido un PDF de 9,2 MB |

   Esa última fila es la que la ganó: se cortaron los sockets, **se comprobó
   que el corte funcionaba**, y siguió trabajando. No sale a internet.

   Y va con una regla dura: `anydoc` puede mandar un PDF escaneado a un OCR de
   pago. **No se activa nunca.** Un PDF sin texto se avisa. Está escrito en
   `core/documentos.py` y no sólo aquí, porque las reglas que viven en un
   documento se rompen solas.

   Una séptima necesita el mismo listón: medida aquí, sin árbol de
   dependencias, y sin salir a la red.
8. **Los datos del usuario no salen del repositorio de datos.** `data/` no se
   versiona. Las pruebas usan su propia carpeta. Siempre.
9. **Español.** Interfaz, mensajes, errores, código comentado. Un usuario
   nunca ve un volcado en inglés de una librería.

---

## 3 · Arquitectura, tal como está

Medida el 2026-09-02. 15.152 líneas: 8.498 Python, 6.654 interfaz. 419
tests. 22 herramientas propias + las que presten los servidores MCP.

```
                      ┌─────────────────────────────────────────────┐
  navegador           │  ui/  index.html · css/style.css            │
                      │       js/ app.js markdown.js barra.js       │
                      │           biblioteca.js tareas.js avatar.js │
                      └──────────────────┬──────────────────────────┘
                                         │ HTTP + SSE
                      ┌──────────────────┴──────────────────────────┐
  servidor            │  server.py  · FastAPI · ~75 rutas           │
                      │  run.py     · arranque, log, sin consola    │
                      └──────────────────┬──────────────────────────┘
                                         │
        ┌────────────────────────────────┼────────────────────────────────┐
        │                     core/  · 22 módulos                          │
        │                                                                  │
        │  IDENTIDAD          BUCLE DEL AGENTE         HERRAMIENTAS        │
        │  agent.py  (chat)   agent_mode.py            filesystem.py       │
        │  memory.py          agent_parser.py          shell.py            │
        │  personality.py     agent_grammar.py         codigo.py           │
        │  sessions.py        agent_prompt.py          web.py              │
        │  prompts.py         router.py                biblioteca.py       │
        │                                              tareas.py           │
        │  ESTADO                                      bitacora.py         │
        │  cerebro.py  (qué modelo, qué sabe)          versiones.py        │
        │  reposo.py   (suelta la RAM)                 mcp.py              │
        │  motores.py  (arranca llama-server)                              │
        └────────────────────────────────┬────────────────────────────────┘
                                         │
                      ┌──────────────────┴──────────────────────────┐
  backends            │  backends/  ollama_backend.py               │
                      │             llamacpp_backend.py             │
                      │             (ambos heredan RespetaReposo)   │
                      └──────────────────┬──────────────────────────┘
                                         │
                      ┌──────────────────┴──────────────────────────┐
  modelos             │  Ollama  :11434     llama-server  :8080     │
                      │  chat  qwen3.5:9b   agente  Qwen3.6-35B-A3B │
                      └─────────────────────────────────────────────┘
```

### Los dos modos

**Chat** (`core/agent.py`): una vuelta al modelo por mensaje, con el prompt
de sistema construido por `prompts.py` (personalidad + memoria + quién es su
cerebro ahora). Puede detectar que hace falta el agente y delegarle.

**Agente** (`core/agent_mode.py`): bucle planifica → ejecuta → observa →
decide, con contrato JSON (`thinking / plan / respuesta / steps`). Pausa en
cada paso que requiere permiso y devuelve el control a la interfaz; al
reanudar, recibe el historial y el paso aprobado. Emite eventos por SSE
mientras trabaja. Termina siempre con un **remate** conversacional que
redacta lo encontrado.

### Datos (`data/`, nunca versionado)

| Archivo | Qué guarda | Módulo |
|---|---|---|
| `memory.json` | usuario, hechos, preferencias, proyectos, episodios, diario | memory.py |
| `personality.json` | quién es Violeta | personality.py |
| `sessions/` + `sessions_index.json` | conversaciones | sessions.py |
| `agent_state.json` | cwd del agente, historial de instrucciones | agent_mode.py |
| `biblioteca.json` · `tareas.json` | sus cajones | biblioteca.py · tareas.py |
| `bitacora.json` | fallos anotados | bitacora.py |
| `code_versions/` | copias para deshacer | versiones.py |
| `model_selections.json` | par chat/agente elegido | cerebro.py |
| `reposo.json` | si está dormida | reposo.py |
| `mcp.json` · `web.json` · `motores.json` | configuración | mcp.py · web.py · motores.py |

Toda ruta pasa por `VIOLETA_DATA_DIR` si está definida: así las pruebas
nunca tocan lo real.

---

## 4 · Lo que está mal, con números

No es una lista de quejas: cada punto tiene coste medido y arreglo decidido.
El detalle está en [REINGENIERIA.md](REINGENIERIA.md).

| | Problema | Medida | Coste hoy |
|---|---|---|---|
| A | Una herramienta se define en **5 sitios** de `agent_mode.py` | grep de `python_run`: 5 | Cada herramienta nueva, 4 oportunidades de olvidar una |
| B | `agent_mode.py` 1.416 líneas, `server.py` 1.342, `app.js` 2.467 | `wc -l` | Editar sin romper es difícil; que Violeta se autoedite, imposible |
| C | **19 endpoints** que son el mismo CRUD siete veces | grep en server.py | Siete sitios que arreglar por cada bug |
| D | Configuración en **6 archivos** distintos | `ls data/*.json` | Nadie sabe dónde va un ajuste nuevo |
| E | Sin compactación de contexto | 68% de 65K tras 6 tareas | Una sesión larga muere |
| F | Verificación que lee, no que ejecuta | el CustomTkinter que "funcionaba" | Reembolsos |
| G | Once documentos de planificación | `ls *.md` | La fuente de verdad está en once sitios |

---

## 5 · Arquitectura a la que se va

No es un rediseño. Son **cinco movimientos** que dejan lo que funciona donde
está y quitan lo que duele. Ninguno cambia lo que el usuario ve.

### 5.1 · Registro de herramientas

Cada herramienta es **un objeto con cinco métodos**, en su propio archivo, y
se registra una vez.

```python
class Herramienta:
    nombre: str
    descripcion: str            # lo que lee el modelo
    args: dict                  # nombre -> descripción del argumento
    pide_permiso: bool

    def ejecutar(self, args, cwd) -> dict          # {success, ...} o {success: False, error}
    def para_humano(self, args) -> str             # "📁 Listar C:/AI"
    def para_modelo(self, resultado) -> str        # compacto, para que razone
    def resumen(self, resultado) -> str            # una línea para el terminal
```

`AGENT_TOOLS`, `execute_step`, `step_to_human`, `result_for_model` y
`result_to_human` pasan a ser **una tabla y cuatro despachos genéricos**. Las
herramientas MCP y `python_run` son instancias de lo mismo. Las skills (§6)
también.

**Qué destraba:** herramientas nuevas en un archivo. El examen las recorre
solas. Los hooks (5.2) se enganchan al despacho, no a cada herramienta.

### 5.2 · Bus de eventos

El bucle ya emite ocho tipos por `emitir(tipo, datos)`: `pensando`, `plan`,
`ejecutando`, `resultado`, `necesita_confirmacion`, `redactando`, `texto`,
`fin`. Hoy tienen un solo oyente: el SSE hacia la interfaz.

Se formaliza: `emitir` publica a **N suscriptores**. La interfaz es uno. Los
**hooks** son otros. La bitácora, otro. Una skill que se dispara "cuando
termine una tarea de más de 5 pasos", otro.

**Qué destraba:** hooks y tareas programadas sin tocar el bucle.

### 5.3 · Configuración en un sitio

`data/config.json` con secciones (`web`, `mcp`, `motores`, `modelos`,
`reposo`) y `core/config.py` que la lee, la valida y la guarda. Los seis
archivos se funden. Compatibilidad: si existe el archivo viejo y no la
sección nueva, se migra al arrancar y se borra el viejo.

### 5.4 · Servidor por dominios

`server.py` se parte en `api/` por lo que gestiona: `chat.py`, `agente.py`,
`memoria.py` (un CRUD genérico por categoría en vez de siete),
`sesiones.py`, `modelos.py`, `sistema.py`. `server.py` queda en cuarenta
líneas: crear la app y montar los módulos.

### 5.5 · Interfaz por módulos

`app.js` se parte por responsabilidad, como ya empezó con `barra.js`:
`chat.js`, `terminal.js`, `sesiones.js`, `paneles.js`, `modelos.js`,
`reposo.js`. Sin bundler: `<script>` en orden. Y **tokens de piel** en
`css/piel.css`: las cinco pieles demostradas son ese archivo cambiando.

---

## 6 · Los mecanismos que faltan

Los tres que se toman de Pi Agent como **idea**, escritos en Python:

**Compactación.** Al 70% del contexto del modelo (`cerebro.contexto`), el
bucle resume el historial anterior en un bloque `[RESUMEN de N pasos]`,
conserva los últimos K pasos completos, y sigue. Lo resumido se puede
desplegar en la interfaz: nada desaparece a espaldas del usuario. Se emite
un evento `compactado`.

**Verificación que ejecuta.** Antes de que el agente diga «hecho» sobre algo
que construyó, un paso automático intenta **arrancarlo o importarlo**
(`python -c "import X"`, `python X.py --help`, abrir un `.html` en un
navegador sin cabeza). El resultado vuelve al modelo. Si el modelo asumió una
restricción del entorno ("no hay pantalla") para saltarse una comprobación,
la restricción se comprueba. Segunda pasada: el modelo revisa su plan contra
lo construido.

**Reintentos.** Un fallo transitorio (timeout, conexión, 5xx) reintenta hasta
3 veces con espera creciente. Un fallo del modelo (JSON roto) ya reintenta.
Un fallo de la herramienta (archivo no existe) **no** reintenta: se le dice.

**Skills.** Un archivo Markdown en `data/skills/<nombre>.md` con frontmatter
(`disparador`, `herramientas`) y un cuerpo de instrucciones. Se inyecta en el
prompt cuando el disparador coincide. Es la forma barata de enseñarle un
procedimiento sin programar.

**Hooks.** Un suscriptor del bus (5.2) declarado en `config.json`:
`{evento, condicion, accion}`. La acción es una herramienta o una skill.

---

## 7 · La máquina de referencia

**Decisión del 6 de septiembre de 2026, de Alfa:** *«diseñemos Violeta no para
cualquier portátil, diseñémoslo con base a mi máquina. Primero necesitamos que
funcione bien en mi máquina; con el tiempo lo adaptaremos y haremos que Violeta
misma se adapte según el hardware.»*

Es la decisión correcta y hay que defenderla: generalizar antes de que algo
funcione en un sitio concreto es cómo se pierden tres meses. Cada número de
este documento se mide **aquí**, y la abstracción vendrá cuando haya algo que
abstraer.

### El hardware, y por qué importa cada pieza

| Pieza | Lo que hay | Qué decide |
|---|---|---|
| **GPU** | RTX 4060 Ti · AD106 · **8.192 MiB** GDDR6 | El techo de todo. Un modelo de 20 GB no cabe: hay que repartir |
| **Bus de la GPU** | 128 bits · 288 GB/s · **PCIe x8** 4.0 | Por ahí viajan los expertos que están en CPU. Ocho carriles, no dieciséis |
| **RAM** | 32 GB DDR4 · doble canal · **3.200 MT/s** | Donde viven los expertos que no caben en la tarjeta. Era el cuello de botella hasta el 6 de septiembre — ver abajo |
| **CPU** | Ryzen 7 5700X · 8 núcleos / 16 hilos · 32 MB L3 · 65 W | Calcula esos expertos |
| **Disco** | 931 GB, ~168 libres | 111 GB ya son modelos |
| **Sistema** | Windows 11 Pro 26200 · Python 3.14 · driver 591.86 | |

### Lo que Violeta hace en esta máquina, medido

Todo con la RAM a 3.200 (ver abajo). `ornith-1.5-35b` y `qwen3.6-35b-a3b` son
el mismo modelo base —35.951.822.704 parámetros, dígito por dígito— así que la
misma configuración les vale a los dos.

| Modelo | Motor | Ventana | VRAM | Carga | Generación |
|---|---|---|---|---|---|
| **ornith-1.5-35b** | llama.cpp | 32.768 | 5.537 MiB | 9-23 s | **33,0 tok/s** |
| qwen3.6-35b-a3b | llama.cpp | 32.768 | ~5.500 MiB | ~10 s | ~33 tok/s |
| qwen3.5:9b | Ollama | 6.144 chat / 12.288 agente | 5,5 GB | 45 s | 38-44 tok/s |
| qwen3-coder:30b | Ollama | 12.288 | 19-20 GB | 47 s | 22 tok/s |

**Con el contexto lleno la generación baja a 21,4 tok/s** (medido con 15.190
tokens dentro). Es lo normal —la atención sobre 15K tokens cuesta más por
token— y es la velocidad que ve el agente de verdad, no los 33,0 de un prompt
corto.

#### El punto de reparto de los MoE: `n-cpu-moe = 36`

Es el número más importante de esta máquina y está medido en las dos
direcciones:

| `n-cpu-moe` | VRAM base | tok/s | libre de 8.188 | |
|---|---|---|---|---|
| 32 | 7.481 MiB | **36,3** | 707 MiB | el más rápido, y **no cabe bajo carga** |
| **36** | **5.537 MiB** | **33,0** | 2.651 MiB | **el que se usa** |
| 40 | 3.624 MiB | 29,6 | 4.564 MiB | la salida de emergencia |

La trampa está en la columna de la derecha. La caché KV se reserva ENTERA al
cargar —con 15.190 tokens dentro la VRAM solo subió 3 MiB—, pero bajo carga
sostenida los búferes de cómputo crecen: **la tarea real de la serpiente llevó
la VRAM de 5.537 a 7.827 MiB**, dejando 361 MiB de margen. Con `32` esos mismos
2.290 MiB de más se salen de la tarjeta, y salirse cuesta un 60%: es donde
aparece el 12,9 tok/s.

`36` se queda porque **tiene una tarea de verdad terminada detrás** —la
serpiente, 5 pasos, archivo jugable— no porque los números de un prompt corto
salgan bonitos. Si algún día se ve una caída a 12,9 en mitad de una tarea, `40`
está ahí: cuesta un 10% y regala 1,9 GB de margen.

### Lo que cambió el 6 de septiembre: la RAM iba al 75%

Los módulos son Kingston `KF3200C16D4/16GX` — DDR4-3200 CL16 — y el sistema los
tenía a **2.400 MT/s** con el perfil A-XMP apagado en la BIOS. Con 36 grupos de
expertos corriendo en CPU, la generación está limitada por el ancho de banda de
memoria, no por los núcleos:

    doble canal a 2.400  ->  38,4 GB/s
    doble canal a 3.200  ->  51,2 GB/s      (+33%)

**Medido antes y después, misma configuración, mismo modelo:**

    ornith-1.5-35b, n-cpu-moe 36    27,0 -> 33,0 tok/s     (+22%)
    carga del modelo                23,1 ->  9,4 s

Y cambió también el mapa: con la RAM a 2.400, `n-cpu-moe 28` se desplomaba a
12,9 tok/s; a 3.200, `32` es el punto más rápido de los tres. **El ancho de
banda de memoria no solo da velocidad: mueve dónde está el óptimo.**

Una casilla de la BIOS (MSI B550M PRO-VDH WIFI → EZ Mode → A-XMP Profile 1).

### Lo que se aparca a propósito

La **estrategia de tres niveles** (ligero / medio / potente según la máquina) y
la **detección de hardware** que sugiere modelos siguen siendo buenas ideas y
hoy no tocan. Lo que sí se conserva porque ya está y es barato:
`core/ficha.py` guarda cada medida bajo una **huella de la máquina** (GPU +
RAM), así que cuando llegue el momento de adaptarse, los datos ya vienen
etiquetados y las medidas de esta máquina no se le aplicarán a otra.

**Reparto de motores:** llama.cpp para lo local pesado —es donde están
`n-cpu-moe` y la cuantización de la caché KV, que son toda la diferencia—;
Ollama para lo local ligero y para lo que ya está instalado. La nube de Ollama
queda como opción futura, no como pata de la arquitectura: hace falta cuenta y
llave, y no las hay.

---

## 8 · Contratos

### Backend

```python
class Backend(RespetaReposo):
    model: str
    def generate(prompt, system, temperature, grammar=None) -> dict   # {success, content|error}
    def generate_stream(prompt, system, temperature) -> Iterator[str]
    def health_check() -> bool
    def list_models() -> list[str]
```

Todo backend hereda `RespetaReposo`: dormida, no llama a nadie.
`test_reposo.py` lo comprueba para todos los que existan.

### Evento

```python
emitir(tipo: str, datos: dict)
# tipos: pensando · plan · ejecutando · resultado · necesita_confirmacion
#        redactando · texto · fin · compactado · error
```

### Resultado de herramienta

```python
{"success": True, ...campos propios}
{"success": False, "error": "motivo en castellano, con qué hacer"}
{"success": False, "needs_confirm": True, "action", "args", "reason"}
```

### Respuesta del modelo (agente)

```json
{"thinking": "...", "plan": "...", "steps": [{"action": "...", "args": {...}, "reason": "..."}]}
{"thinking": "...", "respuesta": "..."}
```

---

## 9 · Cómo se sabe que algo está hecho

Ninguna de estas frases vale sin lo que la acompaña:

| Se dice | Solo si |
|---|---|
| «La herramienta funciona» | `examen_herramientas.py` la pasa: 5 pruebas, sin modelo |
| «El agente lo hace» | `bateria_agente.py` lo verifica **contra el disco** |
| «La interfaz está cableada» | `examen_interfaz.py` no encuentra botones muertos |
| «No rompí nada» | `python -m unittest discover -s tests` verde |
| «Es más rápido» | Antes y después, mismos prompts, números |
| «Está terminado» | Alfa lo usó y no encontró nada. Después de todo lo anterior, no en vez de |

---

## 10 · Fechas

| | |
|---|---|
| **30 sept** | Se congelan capacidades. Todo lo de octubre es instalador, licencia y pruebas |
| **31 oct** | Ejecutable que se instala, con licencia, en una máquina que no sea la de Alfa |
| **2 dic** | Venta |

---

*Documentos que dependen de este: [REINGENIERIA.md](REINGENIERIA.md) (cómo
se llega de §3 a §5), [PLAN_PRODUCTO.md](PLAN_PRODUCTO.md) (las trece
semanas), [ROADMAP_20.md](ROADMAP_20.md) (lo que se hace ahora, en orden),
[MANUAL.md](MANUAL.md) (cómo se opera).*
