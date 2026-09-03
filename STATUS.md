# STATUS — Violeta

_Última actualización: 2026-09-02 · Celestia_

**La única fuente de verdad sobre el estado.** Toda sesión la lee primero y la
actualiza al cerrar. El historial vive en `docs/archive/` y no es estado.
Índice de todos los documentos en [INDICE.md](INDICE.md).

---

## Estado actual

Violeta es una asistente de escritorio en español sobre modelos locales, con
memoria persistente, modo agente pausable, 22 herramientas propias más las
que presten servidores MCP, ejecución de Python en sandbox, y una interfaz web
con chat, terminal, tablero, biblioteca y avatar.

**El 2 de septiembre pasó de proyecto personal a producto**: se vende el
**2 de diciembre de 2026** como ejecutable con licencia. Plan en
[PLAN_PRODUCTO.md](PLAN_PRODUCTO.md).

**Números medidos hoy:** 419 tests verdes · 100/100 en el examen de
herramientas · 15.152 líneas (8.498 Python, 6.654 interfaz) · 5 dependencias
· 20 commits hoy · último tag `v2.4.0-nucleo` · versión estática 2.20.0.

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
