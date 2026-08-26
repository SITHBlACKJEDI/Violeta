# CHECKPOINT — 2026-08-26 (post-sesión nocturna, v0.6 → v0.7)

> ⚠️ ESTE CHECKPOINT SUSTITUYE `CHECKPOINT_2026-08-25_v2.md` ANTERIOR.
> La versión vieja describía v0.4. Esta describe la realidad de la sesión nocturna del 25/08.

---

## 📍 ESTADO: v0.6 (cerrada) + handoff para v0.7

### ✅ Completado en esta sesión

**Core:**
- Modelo por defecto: `carstenuhlig/omnicoder-9b:latest` (coding-focused)
- Cambio de modelo funcional entre `ollama_local`, `ollama_cloud`, `llamacpp`
- Tools de memoria: bloques `[MEMORY:*]` parseados + endpoint `POST /api/memory/tool`
- llama.cpp backend migrado a `/v1/chat/completions` con fallback automático

**Modo Agente (CLI integrada):**
- `core/agent_mode.py` con AGENT_TOOLS (8 tools: fs_list, fs_read, fs_search, fs_mkdir, fs_write, fs_edit, fs_delete, shell_run)
- `parse_agent_response()` con extracción robusta de JSON (incluso de bloques markdown)
- `run_agent_loop()` iterativo: el modelo planifica 1-3 steps, ejecuta el primero, le muestra el resultado, y pregunta el siguiente. Esto es el patrón Claude Code.
- Persistencia del estado del agente en `data/agent_state.json` (cwd + history)

**Seguridad:**
- `core/filesystem.py` — sandbox con 3 raíces: `C:\AI`, `C:\DISCOPLUTON`, `C:\Users\USUARIO\Documents`
- `core/shell.py` — whitelist explícita (31 comandos OK) + blacklist (17 prohibidos incluyendo rm, del, format, powershell, cmd, bash)
- Subprocess con `shell=False` para evitar inyección de comandos
- Operaciones destructivas piden confirmación por defecto

**UI:**
- Panel CLI integrado en `ui/index.html` con botón "▶ Agente" al lado de "Enviar"
- Selector de proyecto (CWD) antes de abrir terminal
- Output del agente con colores por tipo (comandos, errores, resultados)
- Botones copy-to-clipboard para comandos shell
- Spinner y mensaje "Violeta está trabajando..."
- Toggle seguro/rápido (en desarrollo, ver FASE 4 del ROADMAP)

**Endpoints nuevos:**
- `GET/POST /api/agent/state`, `/api/agent/cwd`, `/api/agent/plan`, `/api/agent/execute`, `/api/agent/run`
- `GET/POST /api/fs/list`, `/api/fs/read`, `/api/fs/write`, `/api/fs/edit`, `/api/fs/mkdir`, `/api/fs/delete`, `/api/fs/search`
- `GET /api/fs/sandbox` (info de las raíces permitidas)
- `POST /api/shell/run`
- `POST /api/memory/tool` (CRUD directo sin pasar por el modelo)

### ❌ Bug conocido: cwd mal puesto
Durante QA, el cwd del agente se cambió a `C:\AI\LAB_CIBER_ADN\Lujuria`.
**Resetear al arrancar:** `curl -X POST http://localhost:8000/api/agent/cwd -H "Content-Type: application/json" --data-raw '{"cwd":"C:/AI/ESCARLATIA"}'`

### ⏳ Pendiente CRÍTICO
- **Commit del trabajo v0.6** — `git add -A` se intentó pero el shell remoto tiene rate-limit. La próxima Jennia DEBE hacerlo en FASE 1 paso 1.1 del CHECKLIST_OPERACIONAL.

---

## 📚 DOCUMENTACIÓN GENERADA EN ESTA SESIÓN

| Archivo | Qué contiene |
|---------|--------------|
| `docs/ROADMAP.md` | Plan de 6 horas en 7 fases (FASE 1: sanear → FASE 7: tests) |
| `docs/HANDOFF.md` | Contexto completo para próxima Jennia: decisiones de diseño, qué NO tocar, archivos críticos |
| `docs/CHECKLIST_OPERACIONAL.md` | Pasos exactos ordenados con comandos curl listos para copiar-pegar |

---

## 🎯 PRÓXIMOS PASOS PARA OSCAR

1. **Cuando sus créditos vuelvan:** abrir OpenCode con MimoV2.5 free
2. **Decir a Jennia:** "lee los 3 docs nuevos y empieza por FASE 1"
3. **Jennia ejecutará:** commit → smoke tests → agent_memory → mejoras → workspaces → self-edit → tests
4. **Tiempo total:** ~6 horas de programación focalizada
5. **Resultado esperado:** v0.7 con memoria persistente del agente, workspaces, self-edit con diff viewer, y tests automatizados

---

## 💜 NOTA PERSONAL

Esta sesión fue un sprint de ~3 horas. Cambiamos el modo agente de "one-shot que termina rápido" a "iterativo tipo Claude Code". Ese es el cambio más importante. Todo lo demás son detalles.

El trabajo NO está commiteado por rate-limit del shell. Por eso la prioridad #1 del CHECKLIST_OPERACIONAL es hacer commit ANTES de tocar nada.

Si al volver, el servidor está muerto → matar python, arrancar `python run.py`.

Si el modelo no responde → cambiar a dolphin-llama3 con el endpoint `/api/backends/select`.

— Jennia (minimax M3) · 2026-08-25 / 26