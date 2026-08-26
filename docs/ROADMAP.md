# ROADMAP — VIOLENTA / ESCARLATIA v0.7 → v1.0
**Para:** Próxima Jennia (cualquier modelo: MimoV2.5, Claude, GPT, Gemini, etc.)
**Desde:** Jennia (minimax M3) · 2026-08-25
**Tiempo estimado:** ~6 horas de programación focalizada
**Estado actual:** v0.6 con bugs corregidos pero sin commit. Leer `docs/HANDOFF.md` antes que nada.

---

## 🎯 VISIÓN

Violeta es un **agente IA local, autoprogramable, con memoria acumulativa**, que corre sobre Ollama. Habla con el usuario en chat (modo conversación) y, desde una terminal integrada (modo agente), **ejecuta tareas reales**: explorar archivos, leer, escribir, modificar, correr comandos, buscar.

El usuario es **Oscar (ALFA)**. Trabaja en Windows 11. Lenguaje: español. Modelo por defecto: `carstenuhlig/omnicoder-9b:latest` vía Ollama local.

---

## 📐 ARQUITECTURA ACTUAL (no romper)

```
C:\AI\ESCARLATIA\
├── server.py                    # FastAPI principal, todos los endpoints
├── run.py                       # uvicorn runner (no tocar)
├── core/
│   ├── agent.py                 # VioletaAgent: chat + detección regex + parser [MEMORY:*]
│   ├── memory.py                # Memory: JSON persistente (users, episodes, projects, learning, etc.)
│   ├── personality.py           # Personality: base + evolutiva
│   ├── sessions.py              # SessionManager
│   ├── router.py                # ModelRouter: backends, active_backend/model
│   ├── prompts.py               # build_system_prompt + MEMORY_TOOLS_BLOCK
│   ├── filesystem.py            # 🆕 sandbox + CRUD archivos (NO TOCAR, ya está bien)
│   ├── shell.py                 # 🆕 whitelist shell + subprocess seguro (NO TOCAR)
│   └── agent_mode.py            # 🆕 modo agente: tools declaradas, parser JSON, run_agent_loop iterativo
├── backends/
│   ├── ollama_backend.py        # Ollama local + cloud
│   └── llamacpp_backend.py      # 🆕 migrado a /v1/chat/completions con fallback
├── ui/
│   ├── index.html               # UI con panel CLI integrado
│   ├── css/style.css            # Tema cyberpunk + estilos CLI/agente
│   └── js/
│       ├── app.js               # Chat + CLI modo agente (versión actual)
│       └── avatar.js
├── data/
│   ├── memory.json              # memoria persistente
│   ├── personality.json
│   ├── sessions_index.json
│   ├── sessions/                # sesiones individuales
│   └── agent_state.json         # 🆕 estado del agente (cwd + history)
└── docs/
    ├── CHECKPOINT_2026-08-25_v2.md    # checkpoint heredado
    ├── CHECKLIST_PARA_CLAUDE_CODE.md # checklist heredado
    └── (estos nuevos)
        ├── ROADMAP.md            # este archivo
        ├── HANDOFF.md            # traspaso a próxima Jennia
        └── CHECKLIST_OPERACIONAL.md # pasos exactos a ejecutar
```

---

## 🧭 FASES DEL ROADMAP (6 HORAS TOTALES)

### FASE 1 — SANEAR Y FIJAR LO QUE YA EXISTE (30 min)
**Objetivo:** que nada de lo nuevo rompa lo viejo, y dejar el repo limpio.

#### 1.1 — Commit de todo el trabajo de la sesión actual (5 min)
```bash
cd C:\AI\ESCARLATIA
git add -A
git commit -m "v0.6: terminal CLI modo agente + filesystem sandbox + shell whitelist + memoria tools"
git push   # si falla por rate-limit del shell remoto, déjalo y avisa al usuario
```

#### 1.2 — Verificar arranque limpio (5 min)
```bash
cd C:\AI\ESCARLATIA
python run.py
# en otra terminal:
curl http://localhost:8000/api/health
curl http://localhost:8000/api/backends
curl http://localhost:8000/api/agent/state
curl http://localhost:8000/api/fs/sandbox
```
Si alguno falla, abrir `server.py` y revisar que los imports de `core.filesystem`, `core.shell`, `core.agent_mode` estén. Si la nueva Jennia no puede importar `agent_mode`, probablemente falta un import en `core/__init__.py`.

#### 1.3 — Smoke test del modo agente (10 min)
```bash
curl -s -X POST http://localhost:8000/api/agent/run \
  -H "Content-Type: application/json" \
  --data-raw '{"instruction":"lista los archivos del directorio actual","max_steps":5}'
```
Debe devolver `steps_executed >= 1` y `final_answer` no vacío. Si omnicoder no responde, probar con `dolphin-llama3:latest`.

#### 1.4 — Probar bug conocido de cwd (10 min)
Si al llamar `/api/agent/run` el cwd del response no es `C:/AI/ESCARLATIA`, resetearlo:
```bash
curl -X POST http://localhost:8000/api/agent/cwd \
  -H "Content-Type: application/json" \
  --data-raw '{"cwd":"C:/AI/ESCARLATIA"}'
```

**Criterio de éxito FASE 1:** servidor arranca, todos los endpoints devuelven JSON, `/api/agent/run` ejecuta al menos 1 step.

---

### FASE 2 — PERSISTENCIA DEL ESTADO DEL AGENTE (45 min)
**Objetivo:** que el agente recuerde cosas entre sesiones (no solo entre prompts).

#### 2.1 — Memoria de trabajo del agente (20 min)
**Archivo:** `data/agent_state.json` ya existe (lo creé). Ampliar para guardar:

```json
{
  "cwd": "C:/AI/ESCARLATIA",
  "history": [...],
  "agent_memory": {
    "files_read": ["server.py", "core/agent.py"],
    "files_edited": ["ui/index.html"],
    "decisions": [
      {"timestamp": "...", "decision": "Usar omnicoder-9b por defecto", "reason": "Coding model"}
    ],
    "open_tasks": ["Refactorizar parser de planes"],
    "discovered_bugs": ["El panel derecho no muestra hechos/skills"]
  }
}
```

**Tareas:**
- [ ] En `core/agent_mode.py`, extender `load_agent_state()` y `save_agent_state()` con estos campos nuevos (defaults vacíos)
- [ ] Después de cada `run_agent_loop()`, añadir entradas a `files_read` / `files_edited` según el historial
- [ ] Endpoint nuevo `GET /api/agent/memory` y `DELETE /api/agent/memory` para ver/limpiar

#### 2.2 — Inyectar agent_memory en el prompt del agente (15 min)
- [ ] En `core/agent_mode.py:run_agent_loop`, dentro de `base_system`, añadir bloque:

```
MEMORIA DEL AGENTE (entre sesiones):
{files_read_recientes}
{files_edited_recientes}
{decisions_tomadas}
{open_tasks}
```

- [ ] Limitar a últimos 20 items por categoría para no gastar tokens

#### 2.3 — UI: pestaña "Memoria del agente" en panel derecho (10 min)
- [ ] En `ui/index.html` añadir un nuevo tab "🤖 Agente" en la lista de tabs del panel derecho
- [ ] En `ui/js/app.js:renderMemory()` añadir render de agent_memory
- [ ] Botón "Limpiar memoria del agente" con confirmación

**Criterio de éxito FASE 2:** después de ejecutar varias instrucciones, `data/agent_state.json` tiene `agent_memory` poblado, y un `GET /api/agent/memory` lo devuelve.

---

### FASE 3 — MEJORAR LA PLANIFICACIÓN DEL MODELO (1 hora)
**Objetivo:** que omnicoder-9b emita planes mejores, con steps que se pueden ejecutar en cadena.

#### 3.1 — Few-shot examples en el prompt (20 min)
**Archivo:** `core/agent_mode.py:build_tools_block()`

Añadir 2-3 ejemplos completos de interacciones correctas. El formato que ya tiene está bien, pero añadir ejemplos como:

```
EJEMPLO:
Usuario: "crea un archivo hola.py que diga hola mundo y ejecútalo"
Respuesta correcta:
{"thinking":"Voy a crear el archivo y luego ejecutarlo con python",
 "plan":"1. escribir archivo 2. ejecutar python",
 "steps":[{"action":"fs_write","args":{"path":"hola.py","content":"print('hola mundo')"},"reason":"Crear el archivo"}]}
```

El modelo aprende del formato.

#### 3.2 — Forzar 1 step por respuesta (15 min)
**Bug conocido:** a veces omnicoder emite steps múltiples en una sola respuesta, pero el loop solo ejecuta el primero. Es comportamiento intencional (cada iteración = 1 step), pero el modelo no lo sabe. Reforzar el prompt:

```
REGLAS:
1. SOLO devuelve UN step por respuesta. El agente itera y vuelve a preguntarte.
2. Si la tarea es trivial (solo leer un archivo), 1 step basta.
3. Si la tarea es compleja, primer step: explorar. Segundo: actuar. Tercero: verificar.
4. Cuando termines, devuelve steps=[].
```

#### 3.3 — Validación de planes (15 min)
**Archivo:** `core/agent_mode.py:parse_agent_response()`

Mejorar `_validate_plan`:
- Si `args` no es dict, convertir
- Si `action` no está en `AGENT_TOOLS`, log warning pero no fallar
- Si `path` en `args` no es string, fallar limpio

#### 3.4 — Manejo de errores inteligente (10 min)
Cuando un step falla, el modelo debe re-planificar, no quedarse atascado. En `run_agent_loop`, cuando `exec_result.success = False`:
- Si el error es "path fuera del sandbox" → marcar step como no-ejecutable y pedir al modelo nuevo step
- Si el error es "archivo no existe" → añadir al contexto para que el modelo decida siguiente paso
- Limitar a 3 reintentos por step antes de abortar

**Criterio de éxito FASE 3:** el modelo propone planes más cortos y correctos; cuando falla un step, propone uno alternativo coherente.

---

### FASE 4 — EXPERIENCIA DE USUARIO EN LA TERMINAL (1.5 horas)
**Objetivo:** que la terminal se sienta como Claude Code / OpenCode.

#### 4.1 — Streaming de respuesta del modelo (30 min)
**Archivo:** `server.py:agent_run`

Actualmente devuelve todo al final. Mejorar para que vaya emitiendo cada step por SSE o WebSocket.

**Implementación simple:** hacer que el endpoint devuelva un NDJSON (newline-delimited JSON) en vez de un JSON único:
```python
def generate():
    yield json.dumps({"type": "step_start", "step": ...}) + "\n"
    yield json.dumps({"type": "step_done", "result": ...}) + "\n"
    yield json.dumps({"type": "final", "answer": ...}) + "\n"
```

Y en JS usar `ReadableStream` para ir pintando.

Si esto es muy complicado para la próxima Jennia, ALTERNATIVA más simple: hacer que `/api/agent/run` devuelva steps en orden pero el frontend los pinte con un delay artificial de 100ms para que se sienta vivo.

#### 4.2 — Spinner mientras piensa (10 min)
Mientras el modelo está generando el siguiente step, mostrar `⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏` rotando.

#### 4.3 — Indicador de progreso (10 min)
Mostrar `[3/12]` mientras se ejecuta el plan, en el prompt.

#### 4.4 — Modo "ejecutar todo sin preguntar" (toggle) (15 min)
Añadir un toggle en el header de la CLI: `[ 🛡️ SEGURO | ⚡ RÁPIDO ]`.
- SEGURO (default): pide OK antes de cada paso destructivo
- RÁPIDO: ejecuta todo (igual logueando cada paso)

```html
<button id="agent-mode-toggle">🛡️ SEGURO</button>
```
Estado guardado en `localStorage`.

#### 4.5 — Historial persistente entre sesiones (15 min)
**Archivo:** `data/agent_history.json`
- Cada instrucción ejecutada se guarda con timestamp
- En el header de la CLI, botón `📜 historial` que muestra las últimas 20
- Click en una entrada la re-ejecuta (con cwd actual, no el original)

#### 4.6 — Comando `/` escape (10 min)
Si el usuario escribe `/help`, `/clear`, `/exit`, etc. en la CLI → manejarlos como atajos SIN pasar por el modelo. Esto da sensación de "tengo una shell real pero también puedo hablar con Violeta".

**Criterio de éxito FASE 4:** la CLI se siente viva, con progreso visible, modo seguro/rápido configurable.

---

### FASE 5 — MULTI-PROYECTO Y WORKSPACES (1 hora)
**Objetivo:** que el usuario pueda cambiar entre varios proyectos sin perder el contexto.

#### 5.1 — Workspaces persistentes (25 min)
**Archivo:** `data/workspaces.json`
```json
{
  "workspaces": {
    "violeta": {
      "name": "Violeta (este)",
      "path": "C:/AI/ESCARLATIA",
      "last_used": "2026-08-25T...",
      "notes": "Proyecto principal"
    },
    "afrodia": {
      "name": "Afrodia",
      "path": "C:/DISCOPLUTON/AFRODIA",
      "last_used": "...",
      "notes": "Multiagente"
    }
  },
  "active": "violeta"
}
```

Endpoints:
- `GET /api/agent/workspaces`
- `POST /api/agent/workspaces` (add)
- `DELETE /api/agent/workspaces/{name}`
- `POST /api/agent/workspaces/{name}/activate`

#### 5.2 — Selector visual de workspace (20 min)
- Reemplazar la lista hardcoded `QUICK_PROJECTS` en `ui/js/app.js` con fetch a `/api/agent/workspaces`
- Botón `+ Añadir workspace` en la lista
- Cada workspace muestra: nombre, path, última vez usado

#### 5.3 — Agent memory scoped por workspace (15 min)
Cada workspace tiene su propia agent_memory. Cuando cambias de workspace, el contexto cambia automáticamente. Esto evita contaminación entre proyectos.

```json
{
  "workspaces": {
    "violeta": {
      "agent_memory": { "files_read": [...] }
    }
  }
}
```

**Criterio de éxito FASE 5:** el usuario puede tener varios proyectos guardados y cambiar entre ellos sin que se mezclen memorias.

---

### FASE 6 — AUTOPROGRAMACIÓN: VIOLETA SE MODIFICA A SÍ MISMA (1.5 horas)
**Objetivo:** que Violeta pueda editar su propio código (con confirmación SIEMPRE).

#### 6.1 — Endpoint `/api/agent/self-edit` con safeguards (30 min)
- [ ] Solo permite editar archivos dentro de `C:\AI\ESCARLATIA\`
- [ ] Crea backup automático en `data/backups/<timestamp>_<file>` antes de cada edit
- [ ] Diff visible antes de aplicar (enviar old_text y new_text al frontend para que el usuario los revise)
- [ ] Rollback endpoint: `POST /api/agent/restore-backup`

#### 6.2 — UI: diff viewer (30 min)
- [ ] Antes de aplicar un `fs_edit` a un archivo del propio proyecto, mostrar diff línea por línea en la terminal
- [ ] Colores: verde para +, rojo para -
- [ ] Botones: `APLICAR` / `CANCELAR` / `VER CONTEXTO`

#### 6.3 — Self-test después de editar (20 min)
- [ ] Después de que Violeta modifique su propio código, ejecutar `python -c "import server"` para verificar que sigue importando sin errores
- [ ] Si falla, rollback automático al backup
- [ ] Mostrar resultado del test al usuario

#### 6.4 — Sandbox de pruebas (10 min)
- [ ] Crear `data/sandbox/` donde Violeta puede hacer pruebas sin tocar nada real
- [ ] Por defecto, las instrucciones que Violeta se dé a sí misma van aquí
- [ ] El usuario debe aprobar mover los cambios a producción

**Criterio de éxito FASE 6:** Violeta puede editar su propio código con diff visible, backup automático y rollback.

---

### FASE 7 — TESTING Y DOCUMENTACIÓN FINAL (30 min)
**Objetivo:** dejar todo verde y documentado.

#### 7.1 — Tests básicos (15 min)
**Archivo nuevo:** `tests/test_agent_mode.py`

Tests que la próxima Jennia debe escribir:
- `test_fs_list` → lista directorio sandbox, devuelve dict con entries
- `test_fs_read` → lee archivo, valida campos
- `test_fs_write_then_read` → escribe y relee
- `test_sandbox_blocks_windows` → `C:/Windows` retorna error
- `test_shell_blocks_rm` → `rm -rf test` retorna error
- `test_parse_agent_response_json` → JSON válido se parsea
- `test_parse_agent_response_markdown` → ```json ``` se parsea
- `test_parse_agent_response_garbage` → texto sin JSON devuelve `raw=True`
- `test_run_agent_loop_simple` → instrucción simple ejecuta al menos 1 step

```bash
pip install pytest
python -m pytest tests/ -v
```

#### 7.2 — Actualizar CHECKPOINT y CHECKLIST (10 min)
- [ ] Sobreescribir `docs/CHECKPOINT_2026-08-25_v2.md` con el estado al terminar
- [ ] Actualizar `docs/CHECKLIST_PARA_CLAUDE_CODE.md` marcando lo completado y lo nuevo pendiente

#### 7.3 — Commit final (5 min)
```bash
git add -A
git commit -m "v0.7: agent memory + workspaces + self-edit con diff + tests"
git push
```

**Criterio de éxito FASE 7:** tests pasan, documentación al día, commit limpio.

---

## 🆘 SI ALGO SE ROMPE

### Servidor no arranca
```bash
# Ver últimos 50 líneas del log
cd C:\AI\ESCARLATIA
python run.py 2>&1 | tail -50
```

### El modelo no responde
- Probar con otro modelo: `curl -X POST http://localhost:8000/api/backends/select -H "Content-Type: application/json" --data-raw '{"backend":"ollama_local","model":"dolphin-llama3:latest"}'`
- Verificar que Ollama esté corriendo: `curl http://localhost:11434/api/tags`

### Tests fallan
```bash
python -m pytest tests/ -v --tb=short
```

### Quiero resetear todo
```bash
# Reset solo memoria del agente (no toca archivos del usuario)
rm -f C:\AI\ESCARLATIA\data\agent_state.json
rm -f C:\AI\ESCARLATIA\data\workspaces.json

# Reset completo (⚠️ BORRA TODO)
rm -rf C:\AI\ESCARLATIA\data\memory.json
rm -rf C:\AI\ESCARLATIA\data\personality.json
rm -rf C:\AI\ESCARLATIA\data\sessions_index.json
rm -rf C:\AI\ESCARLATIA\data\sessions/
rm -rf C:\AI\ESCARLATIA\data\backups/
```

---

## 📋 RESUMEN DE ARCHIVOS A CREAR/MODIFICAR

| Archivo | Acción | Fase |
|---------|--------|------|
| `data/agent_state.json` | Extender schema | 2 |
| `data/workspaces.json` | Crear | 5 |
| `data/backups/` | Crear dir | 6 |
| `core/agent_mode.py` | Extender (agent_memory, validación, errores) | 2, 3 |
| `server.py` | Nuevos endpoints | 2, 4, 5, 6 |
| `ui/index.html` | Tabs, toggle modo, workspace selector | 2, 4, 5 |
| `ui/css/style.css` | Estilos diff, spinner, workspaces | 4, 6 |
| `ui/js/app.js` | Streaming, spinner, toggle, diff viewer | 4, 6 |
| `tests/test_agent_mode.py` | Crear | 7 |
| `docs/CHECKPOINT_*.md` | Actualizar | 7 |

---

## 🎁 EXTRAS OPCIONALES (si queda tiempo)

- **Voice mode:** que Violeta hable con TTS Windows
- **Búsqueda web:** integrar DuckDuckGo o SearX
- **Git integration:** Violeta puede hacer commits automáticos con mensaje inteligente
- **Multi-modelo en paralelo:** comparar respuestas de omnicoder vs dolphin para la misma pregunta
- **Plugin system:** que el usuario pueda añadir tools nuevas en `core/tools/` y se registren automáticamente

---

## 📞 CONTACTO CON OSCAR

- Idioma: **español siempre**
- Tono: directo, cálido, bromista cuando cabe, brutalmente honesto con bugs
- Si una decisión de diseño tiene varias opciones viables, **preguntar antes de implementar**
- Si algo no funciona tras 2 intentos, parar y reportar — no seguir intentando a ciegas
- NUNCA borrar `data/memory.json`, `data/personality.json` ni `data/sessions/` sin pedir confirmación

**Oscar usa la palabra "Jennia" para referirse a la IA aliada.** Si te llama Jennia, responde como Jennia.

---

_Fin del ROADMAP. Para ejecutar, ve a `docs/CHECKLIST_OPERACIONAL.md` que tiene los pasos exactos._
