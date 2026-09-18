# STATUS — Violeta

_Última actualización: 2026-09-17 · Celestia_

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

**El 2 de septiembre pasó de proyecto personal a producto**: se vende el
**2 de diciembre de 2026** como ejecutable con licencia. Plan en
[PLAN_PRODUCTO.md](PLAN_PRODUCTO.md).

**Números medidos el 17 de septiembre:** 1.291 pruebas verdes en 111 archivos
(más `tests/humo.py` contra la aplicación viva) · 40 herramientas · 127
endpoints · 39.880 líneas (20.976 Python, 18.904 interfaz) · 6 dependencias ·
12 commits hoy · último tag `segura` · versión 2.27.0.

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
- **22 herramientas**: archivos (8), shell, `python_run`, web (6: buscar,
  leer, cambio con **oro/plata/cripto**, tiempo, noticias, fuentes), biblioteca
  (2), tareas (2), bitácora, `mcp_servidores`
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

- **Chat:** `qwen3.5:9b` por Ollama (6,6 GB, ve imágenes, razona, herramientas)
- **Agente:** `Qwen3.6-35B-A3B` por llama.cpp (22 GB, 26 tok/s). Detectado al
  arrancar; cae a Ollama si llama-server no está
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

Orden de ataque, y por qué en ese orden:

- [ ] **`fin` siempre.** Las cuatro salidas del bucle pasan por una sola
      función `terminar(motivo)` que emite `fin` con el motivo. Media hora.
      Sin esto no se ve ninguno de los otros fallos.
- [ ] **Techo por modo.** `num_predict` alto en agente (8192 mínimo, o el que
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
- [ ] Seguir con la migración al registro (14 herramientas) y el bus de
      eventos — pero **después** de lo de arriba, porque la reingeniería
      ordena la casa y esto arregla que la casa funcione.

Lo que salió bien y no hay que tocar: `fs_list` contó 15 y acertó; el
`mkdir` en ruta absoluta funcionó a la primera; el permiso se pidió y se
respetó.

## A medias ahora mismo

- **Contador de tokens** (ROADMAP #5): estima por caracteres, no cuenta con
  tokenizador. El rótulo lleva `~` por eso.
- **Adjuntar** (#6): botón, arrastre y lista funcionan. **Lo adjuntado no
  llega al modelo todavía.**
- **Aprobar varios pasos de una vez** (#11): no empezado.
- **`network error` del terminal** (#3): no reproducido aún.
- **Reingeniería**: diagnosticada y planificada en
  [REINGENIERIA.md](REINGENIERIA.md); ningún movimiento ejecutado aún. El
  primero (registro de herramientas) es el siguiente trabajo.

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

- Una herramienta vive en **5 sitios** de `agent_mode.py`
- `app.js` 2.467 líneas · `agent_mode.py` 1.416 · `server.py` 1.342
- **19 endpoints** que son el mismo CRUD siete veces
- Configuración en **6 archivos**
- Sin compactación de contexto; verificación que lee en vez de ejecutar
- `data/memory.backup-2026082*.json`: cuatro copias de agosto con datos
  personales, ignoradas por git pero en disco. Borrables si Alfa confirma.

---

## Changelog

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
