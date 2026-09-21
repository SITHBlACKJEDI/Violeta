# STATUS — Violeta

_Última actualización: 2026-09-21 · Celestia_

**La única fuente de verdad sobre el estado.** Toda sesión la lee primero y la
actualiza al cerrar. El historial vive en `docs/archive/` y no es estado.
Índice de todos los documentos en [INDICE.md](INDICE.md).

---

## Estado actual

Violeta es una asistente de escritorio en español sobre modelos locales, con
memoria persistente, modo agente pausable, 40 herramientas (archivos, web,
shell, Python, biblioteca, tablero, documentos, reloj y alarmas, habilidades,
MCP), ejecución de Python en sandbox, y una interfaz web con chat, terminal,
tablero, biblioteca, laboratorio, memoria, **Dimensión V** y **Cerebro**.

**17 de septiembre de 2026.** Ornith-1.5-35B por llama.cpp es el modelo por
defecto (chat y agente), con ventana 131.072 y presupuesto de razonamiento en
el servidor (`reasoning-budget = 4096`, configurable en Config › Motor). Existe
**Dimensión V v0.1**: una corrida autónoma acotada en `C:\AI\GAUNTLETS\`
(objetivo → tareas de una frase → ejecutar → verificar con evidencia →
checkpoint en git → informe), probada con un router falso; la primera corrida
real (Gauntlet Zero) está pendiente de la máquina libre. Spec, plan y
Architecture Delta en `docs/superpowers/`.

**21 de septiembre.** El **Bloque 0** (la memoria que olvidaba en silencio)
está hecho con prueba primero: cada recorte del bloque de memoria dice cuántos
faltan y un índice de claves intercalado nombra lo que no cupo; `[MEMORY:search]`
provoca una segunda pasada que contesta con el dato; `memoria_buscar` es la
herramienta 41 del registro; un nombre de herramienta inexistente recibe el
parecido con `difflib`. **Banco de elección de herramienta** (`tests/banco_eleccion.py`,
30 peticiones → primer paso): línea de partida con Ornith **25/30**, las seis
del tablero acertadas. Medida en el vault.

**La sesión de pruebas de Alfa, esa misma tarde** (él delante, Violeta viva),
encontró siete cosas y las siete están arregladas con prueba:

- **`fs_grep`, la herramienta que no existía.** «Busca en core dónde aparece
  TECHO_RAZONAR» le costaba al agente **4 pasos y 3 min 45** (`fs_search`
  busca por nombre, `findstr` no lee UTF-8, lo salvó un `os.walk` a mano).
  Ahora: **1 paso y 35 ms**. Eran 41 herramientas y ninguna buscaba texto.
- **El dialecto `<tool_call>` del modelo llegaba crudo a la pantalla**, en
  chat y en agente. Y peor: uno de esos bloques *era* una petición de buscar
  en memoria, y se perdía. Ahora primero se entiende y luego se quita.
- **El terminal anunciaba una herramienta y ejecutaba otra** (el evento `plan`
  nombraba la última de la tanda, no la que se ejecuta) y **callaba los pasos
  que saltaba**, así que «Ejecutar memoria_buscar» salía tres veces con una
  sola ejecución debajo.
- **Skills, Piel y Paneles estaban recortados fuera de la pantalla**, así que
  no había forma de cambiar la piel. De ahí el ámbar que Alfa creía del
  código: era su piel «neuromante».
- **Piel VIOLETA**, la de la casa: azul eléctrico, blanco helado, el brillo en
  los cantos. Es la primera de las once y la de un usuario nuevo.
- **Las tres franjas del terminal**: petición / proceso / respuesta, con rail
  y sangría, medidas en el navegador.
- **El despliegue de Memoria**: `flex: 1 1 auto` la dejaba en 10 px con 18
  recuerdos dentro; ahora 430, con Config fijo, y se repliega sola a los 6 s
  con cuatro frenos.

**El 2 de septiembre pasó de proyecto personal a producto**: se vende el
**2 de diciembre de 2026** como ejecutable con licencia. Plan en
[PLAN_PRODUCTO.md](PLAN_PRODUCTO.md).

**Números medidos el 21 de septiembre:** 1.398 pruebas verdes en 68 s (una
omitida: no hay pytest; más `tests/humo.py` contra la aplicación viva, que
pasó entera) · 42 herramientas · 127 endpoints · 6 dependencias · 11 pieles ·
versión 2.27.0.

_(El 2 de septiembre eran 419 tests, 15.152 líneas y 5 dependencias. Este
párrafo se reescribe al cerrar cada sesión: un STATUS de hace quince días es
un STATUS que miente — Kara lo señaló el 17 y tenía razón.)_

**Repositorio privado desde hoy**, historial limpio de datos personales,
`LICENSE` propietaria.

### Funciona hoy

- **Chat** con memoria de tres capas, personalidad, y saludo con contexto real
- **Modo agente**: planifica → ejecuta → observa, pide permiso, emite eventos
  por SSE, remata en conversacional. No repite pasos al reanudar (arreglado hoy:
  112 s → 43 s)
- **40 herramientas en el registro** (`core/herramientas/`, siete familias
  migradas el 7 de septiembre: archivos, varias, documentos, reloj, internet,
  ejecución, identidad), más las que presten los servidores MCP. Una
  herramienta es un objeto en un archivo y `execute_step` despacha por el
  registro
- **Cliente MCP** sin dependencias: probado con `server-filesystem` de npm.
  Filtro `solo`/`excepto` para no ahogar al modelo
- **Sabe qué modelo lleva** (`core/cerebro.py`), en chat y en agente, con
  contexto y capacidades reales del servidor. Detecta cuando dos modelos no
  caben en RAM y muda el chat al runtime que ya tiene el modelo cargado
- **Modo reposo**: suelta todos los modelos sin cerrar la app. Candado en el
  backend, heredado por todos
- **Barra de escribir**: caracteres, palabras, tokens estimados con tope,
  contexto del modelo con barra, interruptores según capacidades reales,
  adjuntar con arrastrar y soltar
- **Markdown** en respuestas: tablas, código, cabeceras
- **Terminal** con tres tamaños y separador arrastrable
- Sandbox, permisos, bitácora, versiones para deshacer, tests aislados

### Modelos

- **Chat y agente:** `ornith-1.5-35b` por llama.cpp (20,2 GB, ventana 131.072,
  presupuesto de razonar 4.096 en el servidor; 22 tok/s medidos el 17). En el
  preset también: `qwen3.6-35b-a3b`, `qwen3.8-distill` (experimental, sin
  medir) y `qwen3-coder-next`. Cae a Ollama si llama-server no está
- **Regla de un runtime:** con llama-server vivo, el chat también va por él.
  Medido: 62 s → 16 s por mensaje

---

## Lo que encontró el juego de serpiente (2 sept, noche)

Alfa le pidió al agente un juego de Snake completo en una carpeta. **No lo
creó, y no dijo por qué.** El rastro está analizado paso a paso; salieron
tres fallos estructurales, no de modelo:

1. **El agente no tiene memoria entre instrucciones.** Cada `$>` empieza de
   cero. «Dentro de esa carpeta que creaste» → fue a su cwd y creó
   `PrimeraCreacionDvioleta` dentro de sí misma. «¿No has creado el juego?»
   → no sabía de qué juego hablaba, leyó `SPEC.md` e `IDEAS.md` y describió
   el proyecto ESCARLATIA. `history` en `run_agent_loop` es solo para
   reanudar tras un permiso **dentro** de una instrucción.
2. **`TECHO_TOKENS = 1536` aplica también al agente.** Es un freno pensado
   para el chat (razonamiento desbocado). Un Snake son 300+ líneas = 5.000+
   tokens dentro de `args.content` de un `fs_write`. El JSON se corta, el
   parser falla, el bucle muere. **Con este techo el agente no puede escribir
   ningún archivo real.**
3. **El bucle tiene cuatro salidas sin `emitir("fin")`** (líneas ~1096,
   1148, 1198, 1267 de `agent_mode.py`). Por eso la interfaz mostró
   `🏁 Terminado · undefined pasos · undefined`. Rompe la regla 6 del SPEC:
   dejar rastro.

Y uno ya resuelto hoy: el `❌ Error: network error` del primer turno era el
par descuadrado `llamacpp + qwen3-coder:30b` que había en disco — llama-server
recibía un nombre de modelo que no tenía. `cerebro.par_valido()` lo impide.

## Para la siguiente sesión — de Celestia a Celestia

_(Escrito el 2 de septiembre; las casillas se revisaron el 21. Lo vigente está
en ROADMAP_20 «LA COLA» y en la lista integrada del 21-sep, en el vault.)_

Orden de ataque, y por qué en ese orden:

- [x] **`fin` siempre.** Las cuatro salidas del bucle pasan por una sola
      función `terminar(motivo)` que emite `fin` con el motivo. _(Hecho:
      `terminar()` en `agent_mode.py`.)_
- [x] **Techo por modo** _(hecho el 17-sep: `techo_agente` en Config › Motor)_. `num_predict` alto en agente (8192 mínimo, o el que
      permita el contexto), 1536 en chat. Y **detectar truncado**: si la
      respuesta llega al techo, decírselo al modelo — «te cortaste en N
      tokens; escribe el archivo en partes» — en vez de fallar el parse.
- [ ] **Memoria de la sesión del terminal.** El bucle recibe un resumen de
      las últimas N instrucciones: qué pidió Alfa y qué quedó hecho (rutas
      creadas, archivos escritos, con ruta absoluta). Es lo que resuelve «esa
      carpeta», «el juego», «lo de antes».
- [ ] **Alcance en el prompt.** Cuando se le pregunta por una ruta concreta,
      mira ESA ruta. No lee `SPEC.md` para averiguar si hay un juego en una
      carpeta. La curiosidad sin alcance gasta ocho pasos y contesta otra cosa.
- [ ] **Contestar la pregunta hecha.** «¿La carpeta está vacía?» sobre
      `PrimeraCreacionDvioleta` se contestó sobre `ESCARLATIA`. Misma familia
      que el USD→COP de esta mañana: respuesta segura a otra pregunta.
- [ ] Después de eso, **repetir el prompt del Snake tal cual** y meterlo en
      `bateria_agente.py` como prueba fija: crea la carpeta, escribe el
      archivo, el archivo existe, pesa más de 5 KB, se abre.
- [x] ~~Seguir con la migración al registro (14 herramientas)~~ _(hecho el 7-sep)_ y [ ] el bus de
      eventos — pero **después** de lo de arriba, porque la reingeniería
      ordena la casa y esto arregla que la casa funcione.

Lo que salió bien y no hay que tocar: `fs_list` contó 15 y acertó; el
`mkdir` en ruta absoluta funcionó a la primera; el permiso se pidió y se
respetó.

## A medias ahora mismo

- **Aprobar varios pasos de una vez** (ROADMAP_20 D6): no empezado.
- **Memoria entre instrucciones del terminal** (D1) y **compactación de
  contexto** (D4): no empezadas. Son los puntos 12 y 7 de LA COLA.
- **La memoria del prompt recorta a 10 hechos sin avisar, y hay 10**
  (verificado el 21-sep; el bloque mide 3.125 caracteres). Plan con código en
  `docs/superpowers/plans/2026-09-21-bloque-0-memoria-y-eleccion.md`.
- **Reingeniería**: el primer movimiento —el registro de herramientas— está
  **hecho desde el 7 de septiembre** (`core/herramientas/`, siete familias;
  `agent_mode.execute_step` despacha por el registro). Quedan el bus de
  eventos y la compactación. _(Hasta el 21 de septiembre este párrafo decía
  «ningún movimiento ejecutado»: lo cazó el chat REPOS. Un STATUS que no se
  relee miente aunque se le cambie la fecha.)_
- Resueltos y fuera de esta lista: el contador de tokens cuenta con el motor
  desde el 11 de septiembre; lo adjuntado llega al modelo desde el 10; el
  `network error` del terminal era el par descuadrado y lo impide
  `cerebro.par_valido()`.

---

## Decisiones pendientes de Alfa

Ninguna bloquea septiembre. Se necesitan en octubre:

1. **Precio y comprador.** ¿Desarrolladores? ¿Oficina que quiere privacidad?
   Cambia interfaz, modelo por defecto y textos. Sugerencia: 30-50 € pago único.
2. **Nombre en el producto.** ¿A tu nombre o marca nueva?
3. **Piel primaria.** Cinco demostradas; recomendación: Nocturno para la
   primera impresión, Neón como piel incluida.
4. **Cuánto soporte** estás dispuesto a dar.

---

## Deuda técnica

Medida y con plan en [REINGENIERIA.md](REINGENIERIA.md):

- ~~Una herramienta vive en 5 sitios de `agent_mode.py`~~ → resuelto con el
  registro (7 de septiembre)
- `app.js` 2.467 líneas · `agent_mode.py` 1.416 · `server.py` 1.342
- **19 endpoints** que son el mismo CRUD siete veces
- Configuración en **6 archivos**
- Sin compactación de contexto; verificación que lee en vez de ejecutar
- `data/memory.backup-2026082*.json` (cuatro) y `data/memory.json.bak`: copias
  de agosto con datos personales, ignoradas por git pero en disco. Y dos logs
  sueltos del 28 de agosto en la raíz (`server_error.log`,
  `server_output.log`). Borrables si Alfa confirma; tres semanas señalados.
- El deshacer sólo cubre escribir, editar y borrar (`filesystem.py`); fuera
  quedan `fs_mkdir` y la configuración, y el tope de 2 MB de `versiones.py`
  calla cuando aplica. Fase C de la lista integrada.

---

## Changelog

- **2026-09-21 · Celestia (Fable 5.1)** · Sesión de papel, sin modelo. El
  chat REPOS analizó Mark-LIV (CC BY-NC: ideas sí, código no) y señaló tres
  agujeros; verificados contra el código: la memoria recorta a 10 hechos sin
  avisar y hay 10, `[MEMORY:search]` se ejecuta después de contestar, el
  deshacer sólo cubre escribir/editar/borrar. Dos correcciones al mensaje (la
  lista de herramientas SÍ se da al fallar un nombre; mover/copiar no existen
  como herramientas; «habilidades» ya son los `.md`, lo nuevo son
  «extensiones»). Plan del Bloque 0 con código y pruebas; lista integrada de
  48 tareas en el vault; este STATUS corregido (el registro SÍ está migrado);
  licencia en PLAN_PRODUCTO; ideas 4.5–4.7 y 5.9–5.15; tareas al tablero con
  etiqueta `repos`. Suite: 1.297 en verde.
- **2026-09-02 · Celestia (Opus 5 → Fable 5.1)** · Día largo. Examen de 5
  pruebas por herramienta (100/100). Oro/plata/cripto en `web_cambio`; se
  quitó un defecto silencioso que contestaba USD→COP a cualquier pregunta.
  Limpieza de memoria (`limpiar.py`). Pruebas aisladas de los datos reales.
  **MCP** (cliente sin dependencias, filtro de herramientas). **`python_run`**.
  Bucle no repite pasos al reanudar. **Modo reposo**. Violeta pasa a
  **producto**: repo privado, historial limpio, LICENSE, PLAN_PRODUCTO.
  Qwen3.6 por defecto en agente. `core/cerebro.py`: sabe qué modelo es,
  detecta contención de RAM. Barra de escribir con contadores e interruptores.
  Cinco pieles demostradas. Documentación consolidada: SPEC 2.0, REINGENIERIA,
  MANUAL, INDICE, IDEAS; CHECKLIST y ROADMAP viejo archivados.
- 2026-08-28 · ZEL (Sonnet 5): enrutamiento GitHub personal/empresa resuelto;
  documentación reorganizada, 18 documentos archivados; `STATUS.md` creado.
- 2026-08-28 · Celestia (Opus 5): tests aislados de datos reales; backups con
  datos personales fuera del índice.
- 2026-08-28 · Jennia (Opus 5): FORJA ÉLFICA abierta como proyecto aparte.
