# ✅ CHECKLIST JENNIA — Tareas para la próxima sesión
**Versión:** v0.6.1 · **Inicio sesión:** __________ · **Fin sesión:** __________

> ⚠️ **EMPIEZA AQUÍ.** Antes que cualquier otro doc, lee `LEEME_PRIMERO.md` en la raíz.
>
> Marca cada tarea con `[x]` cuando la completes. Si una tarea falla 2 veces, **para y pregunta a Oscar** — no sigas a ciegas.

---

## 🚦 FASE 0 — ARRANQUE (5 min) — EMPIEZA SIEMPRE POR AQUÍ

- [ ] Leer `LEEME_PRIMERO.md` (raíz)
- [ ] Leer `docs/HANDOFF.md`
- [ ] Leer `docs/ROADMAP.md` (para visión general)
- [ ] Verificar git status: `git status --short`
- [ ] Si hay cambios sin commitear, hacer commit:
  ```bash
  git add -A && git commit -m "wip: cambios en sesión anterior"
  ```
- [ ] Intentar push: `git push` (si falla por rate-limit, esperar 30 min)
- [ ] Matar python previo: `powershell -Command "Get-Process python | Stop-Process -Force"`
- [ ] Arrancar servidor: `python run.py`
- [ ] Verificar health: `curl http://localhost:8000/api/health` → debe devolver `{"status":"ok"}`
- [ ] Verificar backends: `curl http://localhost:8000/api/backends`
- [ ] Verificar agent state: `curl http://localhost:8000/api/agent/state`
- [ ] **Resetear cwd del agente** (siempre):
  ```bash
  curl -X POST http://localhost:8000/api/agent/cwd -H "Content-Type: application/json" --data-raw '{"cwd":"C:/AI/ESCARLATIA"}'
  ```
- [ ] Borrar `tests/hola.py` (archivo residual de QA)

**✅ CHECKPOINT FASE 0:** servidor arranca, todos los endpoints devuelven JSON, cwd en `C:/AI/ESCARLATIA`.

---

## 🟢 FASE 1 — MEMORIA DEL AGENTE (45 min)

### 1.1 — Extender schema de agent_state (10 min)
- [ ] En `core/agent_mode.py`, modificar `load_agent_state()` para incluir:
  ```python
  "agent_memory": {
      "files_read": [],
      "files_edited": [],
      "decisions": [],
      "open_tasks": [],
      "discovered_bugs": []
  }
  ```
- [ ] Misma estructura en `save_agent_state()`
- [ ] Defaults vacíos si no existen

### 1.2 — Registrar acciones automáticamente (15 min)
- [ ] En `core/agent_mode.py:run_agent_loop()`, después de cada step:
  - `fs_read` → `agent_memory["files_read"].append(args["path"])`
  - `fs_write` o `fs_edit` → `agent_memory["files_edited"].append(args["path"])`
  - `fs_delete` → `agent_memory["discovered_bugs"].append("borró X")`
- [ ] Llamar `save_agent_state()` después de cada iteración
- [ ] Limitar cada lista a 50 items más recientes

### 1.3 — Inyectar agent_memory en prompt (10 min)
- [ ] En `core/agent_mode.py:run_agent_loop()`, dentro del `base_system`:
  ```
  MEMORIA DEL AGENTE (entre sesiones):
  Archivos leídos recientemente: {files_read[-10:]}
  Archivos editados recientemente: {files_edited[-10:]}
  Decisiones tomadas: {decisions[-5:]}
  Tareas pendientes conocidas: {open_tasks}
  Bugs descubiertos: {discovered_bugs[-5:]}
  ```

### 1.4 — Endpoints para ver/limpiar agent_memory (5 min)
- [ ] `GET /api/agent/memory` → devuelve `state["agent_memory"]`
- [ ] `DELETE /api/agent/memory` → limpia todas las listas

### 1.5 — UI: tab "🤖 Agente" (5 min)
- [ ] En `ui/index.html`, añadir entrada en `MEMORY_CATEGORIES`:
  ```javascript
  agent_memory: { label: 'Agente', apiDelete: null, color: '#05d9e8', icon: '🤖' }
  ```
- [ ] En `ui/js/app.js:renderMemory()`, añadir sección para mostrar agent_memory

**✅ CHECKPOINT FASE 1:** después de ejecutar instrucciones, `GET /api/agent/memory` devuelve datos y aparecen en el panel derecho.

---

## 🟡 FASE 2 — MEJORAR PLANIFICACIÓN DEL MODELO (1 hora)

### 2.1 — Few-shot examples (20 min)
- [ ] En `core/agent_mode.py:build_tools_block()`, añadir antes de las REGLAS:
  ```
  EJEMPLO 1:
  Usuario: "lee server.py"
  {"thinking":"...", "plan":"...", "steps":[{"action":"fs_read","args":{"path":"server.py"}}]}

  EJEMPLO 2:
  Usuario: "crea hola.py que imprima hola"
  {"thinking":"...", "plan":"...", "steps":[{"action":"fs_write","args":{"path":"hola.py","content":"print('hola')\n"}}]}

  EJEMPLO 3:
  Usuario: "ejecuta tests"
  {"thinking":"...", "plan":"...", "steps":[{"action":"shell_run","args":{"command":"python -m pytest tests/ -v"}}]}
  ```

### 2.2 — Reforzar regla "1 step por respuesta" (10 min)
- [ ] En `core/agent_mode.py:build_tools_block()`, regla 1 cambiar a:
  ```
  1. SOLO devuelve UN step por respuesta. El agente itera: ejecuta tu step, te muestra el resultado, y te pregunta otra vez.
  ```

### 2.3 — Validación robusta de planes (15 min)
- [ ] Crear `core/agent_mode.py:_validate_plan(obj)`:
  - Si `obj` no es dict → devuelve plan vacío con `raw=True`
  - Validar que cada step tenga `action` ∈ `AGENT_TOOLS`
  - Si `args` no es dict → convertir a `{}`
  - Truncar `reason` a 200 chars

### 2.4 — Manejo de errores inteligente (15 min)
- [ ] En `core/agent_mode.py:run_agent_loop()`:
  - Si `exec_result.success = False`:
    - Si error contiene "sandbox" → no reintentar, pedir nuevo step al modelo
    - Si error contiene "no existe" → añadir contexto para siguiente step
  - Limitar a 5 iteraciones si el modelo se atasca

**✅ CHECKPOINT FASE 2:** el modelo propone planes más cortos, cuando algo falla propone alternativa coherente.

---

## 🟠 FASE 3 — EXPERIENCIA DE USUARIO EN TERMINAL (1.5 horas)

### 3.1 — Spinner mientras el modelo piensa (10 min)
- [ ] En `ui/js/app.js:runAgentInstruction()`:
  ```javascript
  const spinnerFrames = ['⠋','⠙','⠹','⠸','⠼','⠴','⠦','⠧','⠇','⠏'];
  let spinnerIdx = 0;
  const spinnerEl = cliPrint(spinnerFrames[0] + ' Violeta está trabajando...', 'cli-dim');
  const spinnerInterval = setInterval(() => {
      spinnerIdx = (spinnerIdx + 1) % spinnerFrames.length;
      spinnerEl.textContent = spinnerFrames[spinnerIdx] + ' Violeta está trabajando...';
  }, 80);
  // ...después del await:
  clearInterval(spinnerInterval);
  spinnerEl.remove();
  ```

### 3.2 — Indicador de progreso (10 min)
- [ ] Después del await en `runAgentInstruction`:
  ```javascript
  cliPrint(`📊 Pasos ejecutados: ${data.steps_executed}`, 'cli-dim');
  ```

### 3.3 — Toggle seguro/rápido (15 min)
- [ ] En `ui/index.html` header CLI:
  ```html
  <button id="agent-mode-toggle" class="cli-mode-btn">🛡️ SEGURO</button>
  ```
- [ ] En `ui/js/app.js`:
  ```javascript
  let agentMode = localStorage.getItem('agent_mode') || 'safe';
  function updateModeBtn() {
      modeBtn.textContent = agentMode === 'safe' ? '🛡️ SEGURO' : '⚡ RÁPIDO';
  }
  modeBtn.onclick = () => {
      agentMode = agentMode === 'safe' ? 'fast' : 'safe';
      localStorage.setItem('agent_mode', agentMode);
      updateModeBtn();
  };
  ```
- [ ] Pasar `autoConfirm = agentMode === 'fast'` al POST `/api/agent/run`

### 3.4 — Historial persistente (15 min)
- [ ] Crear `data/agent_history.json` con `[]` si no existe
- [ ] En `core/agent_mode.py`, después de `run_agent_loop()`: append `{timestamp, instruction, result}` y guardar
- [ ] Endpoints:
  - `GET /api/agent/history` → devuelve últimas 20
  - `POST /api/agent/history/{index}/rerun` → re-ejecuta
- [ ] UI: botón `📜` que muestra las últimas 20 con timestamp, click re-ejecuta

### 3.5 — Comandos `/` escape (10 min)
- [ ] En `ui/js/app.js`, antes de pasar al modelo:
  ```javascript
  if (v.startsWith('/')) {
      if (v === '/clear') { cliOutput.innerHTML = ''; return; }
      if (v === '/help') { /* mostrar ayuda */ return; }
      if (v === '/exit') { closeCli(); return; }
      if (v === '/status') { /* fetch /api/agent/state */ return; }
      cliPrint(`❓ Comando desconocido: ${v}`, 'cli-err');
      return;
  }
  ```

### 3.6 — Streaming simple (30 min)
- [ ] En `server.py`, crear `/api/agent/run/stream` con NDJSON
- [ ] Yield eventos:
  ```python
  yield json.dumps({"type": "thinking"}) + "\n"
  yield json.dumps({"type": "step_start", "step": ...}) + "\n"
  yield json.dumps({"type": "step_done", "result": ...}) + "\n"
  yield json.dumps({"type": "final", "answer": ...}) + "\n"
  ```
- [ ] En `ui/js/app.js`, leer con `r.body.getReader()` y parsear NDJSON
- [ ] **ALTERNATIVA SIMPLE** (si streaming es complejo): delays artificiales de 100ms entre pintar cada step

**✅ CHECKPOINT FASE 3:** CLI se siente viva, modo seguro/rápido funciona, comandos `/` disponibles, historial navegable.

---

## 🔴 FASE 4 — MULTI-WORKSPACE (1 hora)

### 4.1 — Schema y endpoints de workspaces (20 min)
- [ ] Crear `data/workspaces.json` con:
  ```json
  {"workspaces": {}, "active": null}
  ```
- [ ] En `core/agent_mode.py`:
  - `load_workspaces()` → lee el archivo o devuelve default
  - `save_workspaces(data)` → escribe con `ensure_ascii=False, indent=2`
- [ ] Endpoints en `server.py`:
  - `GET /api/agent/workspaces`
  - `POST /api/agent/workspaces` (body: `{name, path, notes?}`)
  - `DELETE /api/agent/workspaces/{name}`
  - `POST /api/agent/workspaces/{name}/activate`

### 4.2 — Migrar agent_memory a workspaces (15 min)
- [ ] Cambiar schema de `data/agent_state.json`:
  ```json
  {
    "cwd": "C:/AI/ESCARLATIA",
    "active_workspace": "violeta",
    "workspaces": {
      "violeta": {"path": "...", "agent_memory": {...}},
      "afrodia": {"path": "...", "agent_memory": {...}}
    },
    "history": [...]
  }
  ```

### 4.3 — UI selector de workspace (25 min)
- [ ] En `ui/js/app.js`, reemplazar `QUICK_PROJECTS` hardcoded por fetch a `/api/agent/workspaces`
- [ ] Si no hay workspaces, crear el default "violeta"
- [ ] Formulario `+ Añadir workspace` con campos nombre y path
- [ ] Al seleccionar workspace → llamar `/api/agent/workspaces/{name}/activate` y refrescar cwd

**✅ CHECKPOINT FASE 4:** Oscar puede tener varios proyectos y cambiar entre ellos con memorias separadas.

---

## 🟣 FASE 5 — AUTOPROGRAMACIÓN SEGURA (1.5 horas)

### 5.1 — Sistema de backups (15 min)
- [ ] En `core/agent_mode.py`:
  ```python
  def create_backup(path: str) -> str:
      import shutil
      from datetime import datetime
      src = Path(path)
      if not src.exists(): return None
      backup_dir = Path(__file__).parent.parent / "data" / "backups"
      backup_dir.mkdir(parents=True, exist_ok=True)
      ts = datetime.now().strftime("%Y%m%d_%H%M%S")
      backup_path = backup_dir / f"{ts}_{src.name}"
      shutil.copy2(src, backup_path)
      return str(backup_path)
  ```
- [ ] Llamar `create_backup()` automáticamente antes de `fs_write`/`fs_edit` cuando el path está dentro de `C:\AI\ESCARLATIA`

### 5.2 — Endpoint self-edit con safeguards (30 min)
- [ ] `POST /api/agent/self-edit/preview` → devuelve diff (old, new, lines marcadas +/-)
- [ ] `POST /api/agent/self-edit/apply`:
  1. Crea backup
  2. Aplica edit
  3. Ejecuta `python -c "import server"` para verificar import
  4. Si falla → restaura backup

### 5.3 — UI: diff viewer (30 min)
- [ ] Cuando Violeta proponga edit a archivo del propio proyecto:
  - Mostrar panel con diff línea por línea
  - Verde para líneas añadidas, rojo para quitadas
  - Botones: `✅ APLICAR` / `❌ CANCELAR` / `📋 VER ARCHIVO ENTERO`
- [ ] En `ui/js/app.js`:
  ```javascript
  function showDiff(oldText, newText) {
      const oldLines = oldText.split('\n');
      const newLines = newText.split('\n');
      const html = newLines.map((line, i) => {
          if (oldLines[i] === line) return `<div>  ${escapeHtml(line)}</div>`;
          if (oldLines[i] === undefined) return `<div style="color:#01ff70">+ ${escapeHtml(line)}</div>`;
          return `<div style="color:#ff2a6d">- ${escapeHtml(oldLines[i])}</div>` +
                 `<div style="color:#01ff70">+ ${escapeHtml(line)}</div>`;
      }).join('');
      cliPrintHtml(`<div class="diff-viewer">${html}</div>`);
  }
  ```

### 5.4 — Self-test post-edit (15 min)
- [ ] Después de aplicar edit:
  ```python
  test = subprocess.run(
      ["python", "-c", "import sys; sys.path.insert(0, '.'); import server"],
      cwd="C:/AI/ESCARLATIA",
      capture_output=True, timeout=10
  )
  if test.returncode != 0:
      shutil.copy2(backup_path, original_path)
      return {"success": False, "error": "Self-test failed, rollback applied"}
  ```

**✅ CHECKPOINT FASE 5:** Violeta puede editar su propio código con diff, backup y rollback automático.

---

## ⚫ FASE 6 — TESTS Y CIERRE (30 min)

### 6.1 — Crear tests (15 min)
- [ ] `mkdir tests` (si no existe)
- [ ] `touch tests/__init__.py`
- [ ] Crear `tests/test_agent_mode.py` con:
  - `test_is_path_allowed_inside`
  - `test_is_path_allowed_outside`
  - `test_list_dir_real`
  - `test_write_then_read(tmp_path)`
  - `test_edit_file`
  - `test_search_files`
  - `test_shell_blocks_rm`
  - `test_shell_blocks_format`
  - `test_shell_runs_whoami`
  - `test_parse_command`
  - `test_is_command_allowed`
  - `test_parse_agent_response_valid_json`
  - `test_parse_agent_response_markdown`
  - `test_parse_agent_response_garbage`
  - `test_all_agent_tools_documented`

### 6.2 — Correr tests (5 min)
- [ ] `pip install pytest` (si no está)
- [ ] `python -m pytest tests/ -v`
- [ ] Todos verdes

### 6.3 — Actualizar CHECKPOINT (5 min)
- [ ] Sobreescribir `docs/CHECKPOINT_2026-08-25_v2.md` con el estado final (v0.7)
- [ ] Actualizar este checklist marcando todo como completado
- [ ] Actualizar `LEEME_PRIMERO.md` con lo nuevo

### 6.4 — Commit final (5 min)
- [ ] `git add -A`
- [ ] `git commit -m "v0.7: agent memory + workspaces + self-edit con diff + tests"`
- [ ] `git push` (si falla por rate-limit, dejar pendiente — el commit local es seguro)

**✅ CHECKPOINT FASE 6:** tests verdes, documentación al día, commit limpio, push intentado.

---

## 🎁 EXTRAS OPCIONALES (si queda tiempo)

- [ ] Voice mode con Windows TTS
- [ ] Búsqueda web con DuckDuckGo
- [ ] Git integration (Violeta hace commits automáticos)
- [ ] Multi-modelo en paralelo
- [ ] Plugin system para tools nuevas

---

## 📝 NOTAS DE SESIÓN

**Sesión iniciada por:** __________
**Fecha:** __________
**Tiempo total:** __________
**Tareas completadas:** __________
**Problemas encontrados:** __________

**Cambios importantes respecto a planes anteriores:**
- 
- 

**Pendiente para siguiente sesión:**
- 
- 

---

**Última actualización:** 2026-08-26 por Jennia (minimax M3)