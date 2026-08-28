# CHECKLIST — Para Claude Code
**Estado:** HISTÓRICO — Muchas tareas ya completadas.
**Para el plan actual, ver:** `docs/ROADMAP.md` + `docs/CHECKLIST_OPERACIONAL.md` + `docs/HANDOFF.md`

---

## Estado real al cierre de la sesión nocturna (2026-08-25)

| # | Tarea original | Estado |
|---|----------------|--------|
| 1 | Cambiar modelo por defecto a omnicoder-9b | ✅ HECHO |
| 2 | Selector de modelos en UI funcional | ✅ HECHO |
| 3 | Cambio real de modelo persiste entre peticiones | ✅ HECHO |
| 4 | Tools de memoria accesibles al modelo | ✅ HECHO (vía bloques [MEMORY:*] + endpoint directo) |
| 5 | Terminal CLI integrada en la app | ✅ HECHO |
| 6 | Modo agente (natural language → plan → ejecución) | ✅ HECHO (iterativo, no one-shot) |
| 7 | Project selector al abrir terminal | ✅ HECHO |
| 8 | Copy-to-clipboard para comandos shell | ✅ HECHO |
| 9 | Plan visible antes de ejecución | ✅ HECHO |
| 10 | Confirmación solo para ops destructivas | ✅ HECHO |
| 11 | Tests automatizados | ⏳ PENDIENTE (FASE 7 del ROADMAP) |
| 12 | Commit del trabajo | ⏳ PENDIENTE (rate-limit del shell) |

---

## Tareas NUEVAS (definidas en ROADMAP.md y CHECKLIST_OPERACIONAL.md)

Estas son las tareas para la próxima Jennia (6 horas):

### FASE 1 — Sanear (30 min)
- [ ] Commit del trabajo v0.6
- [ ] Smoke tests de todos los endpoints
- [ ] Reset del cwd del agente
- [ ] Test end-to-end del modo agente

### FASE 2 — Memoria del agente (45 min)
- [ ] Extender `data/agent_state.json` con agent_memory (files_read, files_edited, decisions, open_tasks, discovered_bugs)
- [ ] Registrar acciones automáticamente después de cada step
- [ ] Inyectar agent_memory en prompt del modelo
- [ ] Endpoints GET/DELETE `/api/agent/memory`
- [ ] Tab "🤖 Agente" en panel derecho

### FASE 3 — Mejorar planificación (1 hora)
- [ ] Few-shot examples en `build_tools_block()`
- [ ] Reforzar regla "1 step por respuesta"
- [ ] Validación robusta de planes (`_validate_plan()`)
- [ ] Manejo de errores inteligente con reintentos limitados

### FASE 4 — UX en terminal (1.5 horas)
- [ ] Spinner animado mientras el modelo piensa
- [ ] Indicador de progreso `[3/12]`
- [ ] Toggle seguro/rápido persistente en localStorage
- [ ] Historial persistente entre sesiones
- [ ] Comandos `/help`, `/clear`, `/exit`, `/status`
- [ ] Streaming simple (NDJSON o delays artificiales)

### FASE 5 — Multi-workspace (1 hora)
- [ ] `data/workspaces.json` con CRUD
- [ ] Endpoints `/api/agent/workspaces/*`
- [ ] agent_memory scoped por workspace
- [ ] UI selector de workspace

### FASE 6 — Autoprogramación segura (1.5 horas)
- [ ] Sistema de backups antes de self-edit
- [ ] Endpoints `/api/agent/self-edit/preview` y `/apply`
- [ ] Diff viewer en UI (verde/rojo por línea)
- [ ] Self-test post-edit con rollback automático

### FASE 7 — Tests y cierre (30 min)
- [ ] `tests/test_agent_mode.py` con 14 tests básicos
- [ ] Correr `pytest tests/ -v` y verificar verde
- [ ] Actualizar este CHECKPOINT al estado final
- [ ] Commit final v0.7

---

## 🛑 LO QUE NO ESTÁ EN ESTE CHECKLIST (decisiones de diseño que ya están tomadas)

- Sandbox: 3 raíces fijas. NO añadir C:\Users\USUARIO completo.
- Default model: omnicoder-9b. NO cambiar sin preguntar a Oscar.
- Shell whitelist: 31 comandos. NO abrir a powershell/cmd/bash.
- Memoria en JSON. NO migrar a SQLite todavía.
- UI integrada. NO terminal externa.

---

**Próxima Jennia: empieza por FASE 1, paso 1.1 — COMMIT. Lee `HANDOFF.md` antes.**