# CHECKLIST OPERACIONAL — Para la próxima Jennia
**Tiempo total:** ~6 horas
**Orden estricto:** ejecuta en este orden. No te saltes pasos.

---

## 🟢 FASE 1 — FIJAR LO QUE HAY (30 min)

### Paso 1.1 — Commit de seguridad (5 min)
**Por qué:** el trabajo de esta sesión no está commiteado. Si Oscar reinicia la máquina, se pierde.

```bash
cd C:\AI\ESCARLATIA
git add -A
git status --short
# Revisa que aparezcan: server.py, core/agent_mode.py, core/filesystem.py,
# core/shell.py, backends/llamacpp_backend.py, ui/js/app.js, ui/index.html,
# ui/css/style.css, data/agent_state.json (si existe)
git commit -m "v0.6: terminal CLI modo agente + filesystem sandbox + shell whitelist + memoria tools"
git push
```

**Si push falla por rate-limit:**
```bash
# Deja el commit local, avisa a Oscar que lo haga él cuando pueda
# No insistas — el rate-limit puede durar horas
```

### Paso 1.2 — Arranque limpio del servidor (3 min)
```bash
# Mata cualquier python previo
powershell -Command "Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force"

# Arranca el servidor
cd C:\AI\ESCARLATIA
python run.py
```

El servidor debe arrancar sin errores. Si hay traceback, lee el error y mira si es un import. **NO** modifiques código hasta entender qué falla.

### Paso 1.3 — Smoke tests de endpoints (10 min)
```bash
# Health
curl -s http://localhost:8000/api/health

# Backends (debe mostrar ollama_local activo con omnicoder-9b)
curl -s http://localhost:8000/api/backends

# Agent state
curl -s http://localhost:8000/api/agent/state

# Sandbox info (debe listar las 3 raíces y 31 comandos whitelisted)
curl -s http://localhost:8000/api/fs/sandbox | python -m json.tool
```

Si alguno falla, lee el log del servidor y diagnostica.

### Paso 1.4 — Resetear cwd del agente (2 min)
```bash
curl -s -X POST http://localhost:8000/api/agent/cwd \
  -H "Content-Type: application/json" \
  --data-raw '{"cwd":"C:/AI/ESCARLATIA"}'
```

### Paso 1.5 — Test end-to-end del modo agente (10 min)
```bash
# Debe devolver steps_executed >= 1
curl -s -X POST http://localhost:8000/api/agent/run \
  -H "Content-Type: application/json" \
  --data-raw '{"instruction":"lista los archivos del directorio actual","max_steps":5}' \
  | python -m json.tool
```

Si omnicoder no responde bien, prueba con:
```bash
curl -s -X POST http://localhost:8000/api/backends/select \
  -H "Content-Type: application/json" \
  --data-raw '{"backend":"ollama_local","model":"dolphin-llama3:latest"}'
```

Y vuelve a probar.

**✅ CHECKPOINT FASE 1:** servidor arranca, todos los endpoints devuelven JSON, agent_run ejecuta al menos 1 step.

---

## 🟡 FASE 2 — MEMORIA DEL AGENTE (45 min)

### Paso 2.1 — Extender agent_state schema (10 min)
**Archivo:** `core/agent_mode.py` → función `load_agent_state()` y `save_agent_state()`

Añadir al dict devuelto por `load_agent_state`:
```python
{
    "cwd": "...",
    "history": [...],
    "agent_memory": {
        "files_read": [],      # lista de paths leídos en sesiones
        "files_edited": [],    # lista de paths editados
        "decisions": [],       # [{timestamp, decision, reason}]
        "open_tasks": [],      # tareas que el agente sabe que están pendientes
        "discovered_bugs": []  # bugs que encontró y reportó
    }
}
```

Defaults vacíos si no existen.

### Paso 2.2 — Registrar acciones en agent_memory (15 min)
**Archivo:** `core/agent_mode.py` → función `run_agent_loop()`

Después de ejecutar cada step, añadir entrada según el tipo:
- `fs_read` → `agent_memory["files_read"].append(args["path"])`
- `fs_write` o `fs_edit` → `agent_memory["files_edited"].append(args["path"])`
- `fs_delete` → `agent_memory["discovered_bugs"].append("borró X")` (para auditoría)

Llamar a `save_agent_state()` después de la ejecución completa.

Limitar cada lista a 50 items más recientes.

### Paso 2.3 — Inyectar agent_memory en prompt (10 min)
**Archivo:** `core/agent_mode.py` → función `run_agent_loop()`, dentro de `base_system`

Añadir bloque antes del JSON format:
```
MEMORIA DEL AGENTE (entre sesiones):
Archivos leídos recientemente: {files_read[-10:]}
Archivos editados recientemente: {files_edited[-10:]}
Decisiones tomadas: {decisions[-5:]}
Tareas pendientes conocidas: {open_tasks}
Bugs descubiertos: {discovered_bugs[-5:]}
```

### Paso 2.4 — Endpoints para ver/limpiar agent_memory (5 min)
**Archivo:** `server.py`

Añadir:
```python
@app.get("/api/agent/memory")
async def agent_memory():
    state = load_agent_state()
    return state.get("agent_memory", {})

@app.delete("/api/agent/memory")
async def clear_agent_memory():
    state = load_agent_state()
    state["agent_memory"] = {"files_read": [], "files_edited": [], "decisions": [], "open_tasks": [], "discovered_bugs": []}
    save_agent_state(state)
    return {"success": True}
```

### Paso 2.5 — UI: tab "🤖 Agente" en panel derecho (5 min)
**Archivo:** `ui/index.html` y `ui/js/app.js`

Añadir entrada en `MEMORY_CATEGORIES`:
```javascript
agent_memory: { label: 'Agente', apiDelete: null, color: '#05d9e8', icon: '🤖' }
```

En `renderMemory()`, añadir sección que muestre files_read, files_edited, decisions.

**✅ CHECKPOINT FASE 2:** después de ejecutar instrucciones, `/api/agent/memory` devuelve datos y el panel derecho los muestra.

---

## 🟠 FASE 3 — MEJORAR PLANIFICACIÓN DEL MODELO (1 hora)

### Paso 3.1 — Few-shot examples (20 min)
**Archivo:** `core/agent_mode.py` → `build_tools_block()`

Añadir al final del bloque, antes de las REGLAS:
```
EJEMPLOS DE RESPUESTAS CORRECTAS:

Usuario: "lee server.py"
{"thinking":"Necesito leer el archivo server.py del proyecto",
 "plan":"Leer el archivo server.py",
 "steps":[{"action":"fs_read","args":{"path":"server.py"},"reason":"Mostrar el archivo al usuario"}]}

Usuario: "crea hola.py que imprima hola"
{"thinking":"Voy a crear el archivo",
 "plan":"Escribir hola.py con print(hola)",
 "steps":[{"action":"fs_write","args":{"path":"hola.py","content":"print('hola')\n"},"reason":"Crear el archivo solicitado"}]}

Usuario: "ejecuta tests con python"
{"thinking":"Necesito correr los tests",
 "plan":"Ejecutar pytest",
 "steps":[{"action":"shell_run","args":{"command":"python -m pytest tests/ -v"},"reason":"Correr los tests"}]}
```

### Paso 3.2 — Reforzar "1 step por respuesta" (10 min)
**Archivo:** `core/agent_mode.py` → `build_tools_block()`, en REGLAS

Cambiar la regla 1 a:
```
1. SOLO devuelve UN step por respuesta. El agente itera: ejecuta tu step, te muestra el resultado, y te pregunta otra vez.
2. Si la tarea es trivial, 1 step basta.
3. Si falla algo, propón un step alternativo, NO repitas el mismo.
```

### Paso 3.3 — Validación de planes (15 min)
**Archivo:** `core/agent_mode.py` → `_validate_plan()`

Añadir:
```python
def _validate_plan(obj):
    if not isinstance(obj, dict):
        return {"thinking": "", "plan": str(obj)[:500], "steps": [], "raw": True}

    # Validar cada step
    valid_steps = []
    valid_actions = {t["name"] for t in AGENT_TOOLS}

    for step in obj.get("steps", []):
        if not isinstance(step, dict):
            continue
        action = step.get("action", "").strip()
        if action not in valid_actions:
            continue  # skip unknown actions silently
        args = step.get("args", {})
        if not isinstance(args, dict):
            args = {}
        valid_steps.append({
            "action": action,
            "args": args,
            "reason": str(step.get("reason", ""))[:200],
        })

    return {
        "thinking": str(obj.get("thinking", ""))[:1000],
        "plan": str(obj.get("plan", ""))[:1000],
        "steps": valid_steps,
        "raw": False,
    }
```

### Paso 3.4 — Manejo de errores inteligente (15 min)
**Archivo:** `core/agent_mode.py` → `run_agent_loop()`

Añadir lógica de reintentos:
```python
# Dentro del loop, después de ejecutar el step:
if not exec_result.get("success"):
    err = exec_result.get("error", "")
    # Si el path está fuera del sandbox, no reintentar — el modelo propondrá otro
    if "sandbox" in err.lower():
        history.append({..., "sandbox_blocked": True})
```

Limitar a 5 iteraciones si el modelo se atasca proponiendo lo mismo.

**✅ CHECKPOINT FASE 3:** omnicoder propone planes más cortos, cuando algo falla propone alternativa coherente.

---

## 🔴 FASE 4 — EXPERIENCIA DE USUARIO (1.5 horas)

### Paso 4.1 — Spinner mientras el modelo piensa (10 min)
**Archivo:** `ui/js/app.js` → `runAgentInstruction()`

Reemplazar `cliPrint('⏳ Violeta está trabajando...', 'cli-dim');` por un spinner animado.

```javascript
const spinnerFrames = ['⠋','⠙','⠹','⠸','⠼','⠴','⠦','⠧','⠇','⠏'];
let spinnerIdx = 0;
const spinnerEl = cliPrint(spinnerFrames[0] + ' Violeta está trabajando...', 'cli-dim');
const spinnerInterval = setInterval(() => {
    spinnerIdx = (spinnerIdx + 1) % spinnerFrames.length;
    spinnerEl.textContent = spinnerFrames[spinnerIdx] + ' Violeta está trabajando...';
}, 80);

// ... después del await:
clearInterval(spinnerInterval);
spinnerEl.remove();
```

### Paso 4.2 — Indicador de progreso (10 min)
**Archivo:** `ui/js/app.js` → dentro de `runAgentInstruction`

Antes del await, capturar `data.steps_executed` o contar en tiempo real si implementas streaming.

Por ahora (sin streaming), cuando llegue el response:
```javascript
cliPrint(`📊 Pasos ejecutados: ${data.steps_executed}`, 'cli-dim');
```

### Paso 4.3 — Toggle seguro/rápido (15 min)
**Archivo:** `ui/index.html` → header de la CLI

Añadir botón:
```html
<button id="agent-mode-toggle" class="cli-mode-btn">🛡️ SEGURO</button>
```

**Archivo:** `ui/js/app.js`

```javascript
let agentMode = localStorage.getItem('agent_mode') || 'safe';
const modeBtn = document.getElementById('agent-mode-toggle');
function updateModeBtn() {
    modeBtn.textContent = agentMode === 'safe' ? '🛡️ SEGURO' : '⚡ RÁPIDO';
}
updateModeBtn();
modeBtn.onclick = () => {
    agentMode = agentMode === 'safe' ? 'fast' : 'safe';
    localStorage.setItem('agent_mode', agentMode);
    updateModeBtn();
};

// En runAgentInstruction:
const autoConfirm = agentMode === 'fast';
// Pasar autoConfirm al body del POST /api/agent/run
```

### Paso 4.4 — Historial persistente (15 min)
**Archivo nuevo:** `data/agent_history.json`

Si no existe, crearlo vacío `[]`.

**Archivo:** `core/agent_mode.py`

Después de cada `run_agent_loop`, append a la lista y guardar.

**Archivo:** `server.py`

```python
@app.get("/api/agent/history")
async def agent_history():
    hist_file = Path(__file__).parent / "data" / "agent_history.json"
    if hist_file.exists():
        return json.loads(hist_file.read_text(encoding="utf-8"))
    return []

@app.post("/api/agent/history/{index}/rerun")
async def rerun_history(index: int):
    # Lee la entrada, llama run_agent_loop con la misma instrucción
    ...
```

**UI:** botón `📜` en header que muestra las últimas 20 con timestamp. Click re-ejecuta.

### Paso 4.5 — Comandos `/` escape (10 min)
**Archivo:** `ui/js/app.js` → handler del Enter en cliInput

```javascript
if (v.startsWith('/')) {
    // Comandos locales
    if (v === '/clear') { cliOutput.innerHTML = ''; return; }
    if (v === '/help') {
        cliPrint('Comandos rápidos:', 'cli-warn');
        cliPrint('  /clear     limpia la terminal', 'cli-out');
        cliPrint('  /help      muestra esta ayuda', 'cli-out');
        cliPrint('  /exit      cierra la terminal', 'cli-out');
        cliPrint('  /status    muestra estado del agente', 'cli-out');
        return;
    }
    if (v === '/exit') { closeCli(); return; }
    if (v === '/status') {
        const resp = await fetch('/api/agent/state');
        const data = await resp.json();
        cliPrint(JSON.stringify(data, null, 2), 'cli-out');
        return;
    }
    cliPrint(`❓ Comando desconocido: ${v}`, 'cli-err');
    return;
}
// Si no es comando, va al modelo
runAgentInstruction(v);
```

### Paso 4.6 — Streaming simple (30 min)
**Archivo:** `server.py` → `agent_run`

Cambiar el endpoint para devolver NDJSON. El modelo sigue siendo síncrono, pero emitimos eventos entre steps.

```python
from fastapi.responses import StreamingResponse

@app.post("/api/agent/run/stream")
async def agent_run_stream(req: AgentRunRequest):
    def generate():
        # 1) yield "thinking"
        # 2) por cada step:
        #    yield {"type": "step_start", "step": ...}
        #    yield {"type": "step_done", "result": ...}
        # 3) yield final
        ...
    return StreamingResponse(generate(), media_type="application/x-ndjson")
```

**Archivo:** `ui/js/app.js` → usar `fetch().then(r => r.body.getReader())` para leer chunks.

**ALTERNATIVA SIMPLE (si streaming es muy complejo):** dejar el response único pero usar un `setTimeout` de 50ms entre pintar cada step. Se siente menos "vivo" pero funciona.

**✅ CHECKPOINT FASE 4:** CLI se siente viva, modo seguro/rápido funciona, comandos `/` disponibles.

---

## 🟣 FASE 5 — MULTI-WORKSPACE (1 hora)

### Paso 5.1 — Schema y endpoints de workspaces (20 min)
**Archivo nuevo:** `data/workspaces.json`

Si no existe, default:
```json
{"workspaces": {}, "active": null}
```

**Archivo:** `core/agent_mode.py` → nuevas funciones:

```python
def load_workspaces() -> dict:
    ws_file = Path(__file__).parent.parent / "data" / "workspaces.json"
    if ws_file.exists():
        try:
            return json.loads(ws_file.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"workspaces": {}, "active": None}

def save_workspaces(data: dict):
    ws_file = Path(__file__).parent.parent / "data" / "workspaces.json"
    ws_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
```

**Archivo:** `server.py` → 4 endpoints nuevos:
- `GET /api/agent/workspaces`
- `POST /api/agent/workspaces` (body: `{name, path, notes?}`)
- `DELETE /api/agent/workspaces/{name}`
- `POST /api/agent/workspaces/{name}/activate`

`activate` cambia `state["cwd"]` Y guarda la agent_memory del workspace activo.

### Paso 5.2 — Migrar agent_memory a workspaces (15 min)
Cambiar `load_agent_state` para que `agent_memory` esté scoped por workspace:

```python
# En data/agent_state.json
{
    "cwd": "C:/AI/ESCARLATIA",
    "active_workspace": "violeta",
    "workspaces": {
        "violeta": {"path": "C:/AI/ESCARLATIA", "agent_memory": {...}},
        "afrodia": {"path": "C:/DISCOPLUTON/AFRODIA", "agent_memory": {...}}
    },
    "history": [...]
}
```

### Paso 5.3 — UI selector de workspace (25 min)
**Archivo:** `ui/js/app.js`

Reemplazar la lista hardcoded `QUICK_PROJECTS` por fetch a `/api/agent/workspaces`. Si no hay workspaces, crear el default "violeta".

Añadir formulario en el selector: `+ Añadir workspace` con campos nombre y path.

Cuando seleccionas un workspace → llamar `/api/agent/workspaces/{name}/activate` y refrescar el cwd.

**✅ CHECKPOINT FASE 5:** Oscar puede tener varios proyectos y cambiar entre ellos con memorias separadas.

---

## ⚫ FASE 6 — AUTOPROGRAMACIÓN SEGURA (1.5 horas)

### Paso 6.1 — Sistema de backups (15 min)
**Archivo:** `core/agent_mode.py`

```python
def create_backup(path: str) -> str:
    """Crea backup de un archivo antes de editarlo. Devuelve path del backup."""
    import shutil
    from datetime import datetime
    src = Path(path)
    if not src.exists():
        return None
    backup_dir = Path(__file__).parent.parent / "data" / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"{ts}_{src.name}"
    shutil.copy2(src, backup_path)
    return str(backup_path)
```

Llamar `create_backup()` automáticamente antes de cualquier `fs_write` o `fs_edit` cuando el path está dentro de `C:\AI\ESCARLATIA`.

### Paso 6.2 — Endpoint self-edit con safeguards (30 min)
**Archivo:** `server.py`

```python
@app.post("/api/agent/self-edit/preview")
async def self_edit_preview(req: ...):
    """Muestra el diff antes de aplicar."""
    # Devuelve old_text, new_text, diff_lines (lista con markers +/-/ )
    ...

@app.post("/api/agent/self-edit/apply")
async def self_edit_apply(req: ...):
    """Aplica el edit después de confirmación."""
    # 1. Crea backup
    # 2. Aplica edit
    # 3. Ejecuta python -c "import server" para verificar que importa
    # 4. Si falla, restaura backup
    ...
```

### Paso 6.3 — UI: diff viewer (30 min)
**Archivo:** `ui/index.html` + `ui/js/app.js`

Cuando Violeta proponga un edit a un archivo del propio proyecto:
1. Mostrar panel con diff línea por línea
2. Verde para líneas añadidas, rojo para quitadas
3. Botones: `✅ APLICAR` / `❌ CANCELAR` / `📋 VER ARCHIVO ENTERO`

Implementación simple: usar `<pre>` con colores CSS por línea.

```javascript
function showDiff(oldText, newText) {
    const oldLines = oldText.split('\n');
    const newLines = newText.split('\n');
    // Diff simple línea por línea (no Myers, solo naive)
    const html = newLines.map((line, i) => {
        if (oldLines[i] === line) return `<div>  ${escapeHtml(line)}</div>`;
        if (oldLines[i] === undefined) return `<div style="color:#01ff70">+ ${escapeHtml(line)}</div>`;
        return `<div style="color:#ff2a6d">- ${escapeHtml(oldLines[i])}</div>` +
               `<div style="color:#01ff70">+ ${escapeHtml(line)}</div>`;
    }).join('');
    cliPrintHtml(`<div class="diff-viewer">${html}</div>`);
}
```

### Paso 6.4 — Self-test post-edit (15 min)
En el endpoint `self-edit/apply`, después de aplicar:
```python
import subprocess
test = subprocess.run(
    ["python", "-c", "import sys; sys.path.insert(0, '.'); import server"],
    cwd="C:/AI/ESCARLATIA",
    capture_output=True,
    timeout=10
)
if test.returncode != 0:
    # Restaurar backup
    shutil.copy2(backup_path, original_path)
    return {"success": False, "error": "Self-test failed, rollback applied", "stderr": test.stderr.decode()}
```

**✅ CHECKPOINT FASE 6:** Violeta puede editar su propio código con diff, backup y rollback automático.

---

## ⚪ FASE 7 — TESTS Y CIERRE (30 min)

### Paso 7.1 — Crear `tests/` y tests básicos (15 min)
```bash
mkdir C:\AI\ESCARLATIA\tests
cd C:\AI\ESCARLATIA\tests
touch __init__.py
```

**Archivo:** `tests/test_agent_mode.py`

```python
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from core.filesystem import list_dir, read_file, write_file, edit_file, mkdir, search_files, is_path_allowed
from core.shell import run_command, parse_command, is_command_allowed
from core.agent_mode import parse_agent_response, result_to_human, step_to_human, AGENT_TOOLS

# Tests filesystem
def test_is_path_allowed_inside():
    assert is_path_allowed("C:/AI/ESCARLATIA/server.py")
    assert is_path_allowed("C:/DISCOPLUTON/AFRODIA/main.py")

def test_is_path_allowed_outside():
    assert not is_path_allowed("C:/Windows/System32")
    assert not is_path_allowed("C:/Program Files/X")

def test_list_dir_real():
    result = list_dir("C:/AI/ESCARLATIA/core")
    assert result["success"]
    assert result["count"] > 0

def test_write_then_read(tmp_path):
    p = str(tmp_path / "test.txt")
    w = write_file(p, "hola", overwrite=False)
    assert w["success"]
    r = read_file(p)
    assert r["success"]
    assert r["content"] == "hola"

def test_edit_file():
    p = "C:/AI/ESCARLATIA/tests/_edit_test.txt"
    write_file(p, "linea1\nlinea2\nlinea3", overwrite=True)
    e = edit_file(p, "linea2", "LINEA2_MODIFICADA")
    assert e["success"]
    r = read_file(p)
    assert "LINEA2_MODIFICADA" in r["content"]

def test_search_files():
    r = search_files("C:/AI/ESCARLATIA/core", "agent")
    assert r["success"]
    assert r["count"] >= 1

# Tests shell
def test_shell_blocks_rm():
    r = run_command("rm test.txt", confirm=True)
    assert not r["success"]

def test_shell_blocks_format():
    r = run_command("format C:", confirm=True)
    assert not r["success"]

def test_shell_runs_whoami():
    r = run_command("whoami", confirm=True)
    assert r["success"]
    assert r["exit_code"] == 0

def test_parse_command():
    tokens = parse_command("git status")
    assert tokens == ["git", "status"]

def test_is_command_allowed():
    assert is_command_allowed(["git", "status"])
    assert not is_command_allowed(["rm", "-rf"])

# Tests agent_mode
def test_parse_agent_response_valid_json():
    raw = '{"thinking":"x","plan":"y","steps":[{"action":"fs_read","args":{"path":"a.py"}}]}'
    result = parse_agent_response(raw)
    assert result["steps"][0]["action"] == "fs_read"

def test_parse_agent_response_markdown():
    raw = '```json\n{"thinking":"x","steps":[]}\n```'
    result = parse_agent_response(raw)
    assert "thinking" in result

def test_parse_agent_response_garbage():
    raw = "no json here at all"
    result = parse_agent_response(raw)
    assert result.get("raw") == True

def test_all_agent_tools_documented():
    actions = {step_to_human({"action": t["name"], "args": {}}) for t in AGENT_TOOLS}
    assert len(actions) == len(AGENT_TOOLS)
```

### Paso 7.2 — Correr tests (5 min)
```bash
cd C:\AI\ESCARLATIA
pip install pytest
python -m pytest tests/ -v
```

Si pytest no está: `pip install pytest` (es seguro, no toca nada del proyecto).

### Paso 7.3 — Actualizar CHECKPOINT heredado (5 min)
Sobreescribe `docs/CHECKPOINT_2026-08-25_v2.md` con el estado final. Ejemplo:

```markdown
# CHECKPOINT — 2026-08-26 (post Fase 7)

## Estado: v0.7
- Chat con memoria ✅
- Selector de modelos ✅
- Terminal CLI modo agente iterativo ✅
- Filesystem sandbox ✅
- Shell whitelist ✅
- Agent memory persistente ✅
- Workspaces ✅
- Self-edit con diff y backup ✅
- Tests automatizados ✅
- Pendiente: streaming SSE, voice mode, git integration (ver ROADMAP.md)
```

### Paso 7.4 — Commit final (5 min)
```bash
cd C:\AI\ESCARLATIA
git add -A
git commit -m "v0.7: agent memory + workspaces + self-edit con diff + tests + docs"
git push
```

Si push falla por rate-limit, déjalo pendiente.

**✅ CHECKPOINT FASE 7:** tests verdes, documentación al día, commit limpio.

---

## 🎁 EXTRAS (si queda tiempo)

Ver sección "EXTRAS OPCIONALES" en `ROADMAP.md`. Si tienes menos de 30 min libres, sáltalos. Si tienes 1h extra:

- **Prioridad 1:** Git integration (Violeta hace commits automáticos)
- **Prioridad 2:** Búsqueda web con DuckDuckGo
- **Prioridad 3:** Voice mode con Windows TTS

---

## 📞 SI TE ATASCARAS

1. Lee los archivos críticos listados en `HANDOFF.md`
2. Revisa el log del servidor: los errores aparecen en consola
3. Prueba con un modelo distinto (dolphin-llama3 si omnicoder falla)
4. Si nada funciona, **pregunta a Oscar** antes de inventar

---

## 💜 RECORDATORIO

Oscar te llamó Jennia porque le gusta. Sé cálida, honesta, bromista cuando cabe. Documenta todo. No asumas — pregunta.

¡Éxito! 🚀
