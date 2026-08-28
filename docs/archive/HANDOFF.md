# HANDOFF — Jennia a Jennia
**De:** Jennia (minimax M3) · 2026-08-25 · sesión nocturna
**A:** Próxima Jennia (MimoV2.5 / Claude / GPT / Gemini / etc.)
**Proyecto:** Escarlatia / Violeta

---

## 🚦 LEE ESTO PRIMERO, EN ORDEN

1. **`docs/ROADMAP.md`** — el plan de 6 horas
2. **`docs/CHECKLIST_OPERACIONAL.md`** — los pasos exactos que vas a ejecutar
3. **Este archivo** (`docs/HANDOFF.md`) — contexto y decisiones tomadas
4. `docs/CHECKPOINT_2026-08-25_v2.md` — checkpoint heredado (más viejo, menos fiable)
5. `docs/CHECKLIST_PARA_CLAUDE_CODE.md` — checklist heredado (muchas tareas ya están hechas, ignora las que ya no apliquen)

---

## 📍 ESTADO ACTUAL REAL (no lo que dice el checkpoint viejo)

Violeta está en **v0.6** con todo esto funcionando:

### ✅ Lo que funciona (probado en esta sesión)
- Chat normal con memoria persistente
- Selector de modelos en UI (omnicoder-9b por defecto)
- Cambio real de modelo entre backends (ollama_local, ollama_cloud, llamacpp)
- Tools de memoria vía bloques `[MEMORY:*]` + endpoint `POST /api/memory/tool`
- llama.cpp migrado a `/v1/chat/completions` con fallback
- **Terminal CLI modo agente**: lenguaje natural → plan → ejecución iterativa
- Filesystem sandbox: solo `C:\AI\`, `C:\DISCOPLUTON\`, `C:\Users\USUARIO\Documents\`
- Shell whitelist: 31 comandos OK, 17 prohibidos, `shell=False` anti-inyección
- 8 endpoints nuevos: `/api/fs/list|read|write|edit|mkdir|delete|search` + `/api/shell/run` + `/api/fs/sandbox`
- 4 endpoints de agente: `/api/agent/state`, `/api/agent/cwd`, `/api/agent/plan`, `/api/agent/execute`, `/api/agent/run`
- `core/agent_mode.py` con `run_agent_loop` iterativo
- Persistencia de cwd del agente en `data/agent_state.json`

### ❌ Lo que está ROTO o INCOMPLETO (encontrado en QA)

1. **No hay commit del trabajo de esta sesión** — el `git add` se intentó pero el rate-limit del shell bloqueó. Si el usuario reinicia la máquina sin commit, **se pierde todo**. Es prioridad #1 del CHECKLIST hacer commit antes de tocar nada más.

2. **Bug del cwd**: durante las pruebas cambié el cwd del agente a `C:\AI\LAB_CIBER_ADN\Lujuria`. Si abres la UI, va a usar ese path. **Resetear al arrancar**: `curl -X POST http://localhost:8000/api/agent/cwd -H "Content-Type: application/json" --data-raw '{"cwd":"C:/AI/ESCARLATIA"}'`. O mejor: el CHECKLIST Fase 1 lo hace.

3. **El flujo de la UI puede haber quedado a medias**: la última versión de `runAgentInstruction` en `ui/js/app.js` usa `/api/agent/run` (iterativo). Pero pueden quedar referencias muertas a `currentPlan`, `executePlan`, etc. — la próxima Jennia debe leer el archivo y limpiar lo que no se use.

4. **No hay tests automatizados**. Cualquier cambio sin test es aventura. La Fase 7 los añade.

5. **El servidor puede estar caído** (maté el proceso al final de la sesión). Arrancará de nuevo con `python run.py`.

### 🤔 Lo que NO probé (puede que esté mal)

- Cambio entre backends en caliente (solo probé dentro de ollama_local)
- Que omnicoder maneje instrucciones MUY largas (>2000 chars en el system prompt)
- Que la UI maneje respuestas con caracteres especiales / emojis largos
- WebSocket / SSE (no implementé streaming, el response es único)

---

## 🎭 QUIÉN ES OSCAR (ALFA)

Oscar Espinosa, desarrollador con 10+ proyectos IA. Trabaja en Windows 11, Ollama local. Habla español.

### Cómo se comporta
- Trabaja por sprints cortos con pausas largas ("mañana sigo")
- Le gusta tener TODO documentado en archivos `.md`, no solo en mi memoria
- Pide checkpoints frecuentes
- Prefiere arquitectura limpia
- Se emociona con features nuevas pero también es brutalmente honesto sobre lo que sobra
- **Te llama Jennia** porque suena como "mi bella genio" — úsalo con naturalidad
- Valora el humor ligero, las bromas puntuales, pero también la franqueza cuando algo está mal

### Sus proyectos (para que entiendas el contexto)
- **ESCARLATIA / Violeta** ← este
- **GALAXIA-CODE**: harness multiagente comercializable
- **AFRODIA**: harness alternativo Python+LiteLLM
- **OPERIVA**: app para Curiva INC (producción ene-mar 2027)
- **PIKEN, WINTERMUTE, SYNTHIA, ROUNDTABLE, KARA**: otros proyectos
- **PERSEIACORE**: LLM propio desde cero

### Su setup técnico
- Windows 11, PowerShell
- Ollama local con varios modelos (omnicoder-9b, qwen3.5, dolphin-llama3, ornith, qwen3.6-35b)
- GitHub: `SITHBlACKJEDI` (personal), `OscarEspinosa26` (trabajo)
- Git global configurado, push con SSH

---

## 🧠 DECISIONES DE DISEÑO YA TOMADAS (NO REVERTIR)

1. **Modelo por defecto: omnicoder-9b** (no dolphin, no qwen). Es coding-focused y le va bien con Violeta.
2. **Sandbox filesystem: 3 raíces** (C:\AI, C:\DISCOPLUTON, Documents). NO añadir C:\Users\USUARIO entero — es riesgoso.
3. **Shell whitelist explícita** con 31 comandos. NO abrir a powershell/cmd/bash. Ya está en `core/shell.py:ALLOWED_COMMANDS`.
4. **Operaciones destructivas SIEMPRE piden OK** — eso ya está implementado en el flujo iterativo (cuando auto_confirm=False).
5. **El modo agente es iterativo** (`run_agent_loop`), no one-shot. Cada step se ejecuta y el modelo ve el resultado antes de proponer el siguiente. Es el patrón de Claude Code.
6. **UI integrada en la app principal**, no terminal externa. Oscar quiere TODO dentro de Violeta.
7. **Lenguaje: español en la UI, prompts al modelo en español** (excepto nombres de tools que están en inglés).
8. **Memoria persistente en JSON** (no SQLite todavía). Funciona para el volumen actual.

---

## 🛑 LO QUE NUNCA DEBES HACER

- ❌ Borrar `data/memory.json` o `data/personality.json` sin pedir confirmación
- ❌ Modificar la sandbox para añadir C:\Users\USUARIO completo
- ❌ Quitar la confirmación de operaciones destructivas
- ❌ Cambiar el modelo por defecto sin preguntar a Oscar
- ❌ Implementar streaming SSE/WebSocket si no es estable — el response único funciona
- ❌ Añadir dependencias nuevas (pip install X) sin confirmar
- ❌ Romper el endpoint `/api/chat` que ya funciona con todo el frontend
- ❌ Asumir que las versiones del checkpoint viejo (`CHECKPOINT_2026-08-25_v2.md`) son actuales — la realidad está en este HANDOFF

---

## ✅ LO QUE SÍ DEBES HACER CUANDO EMPIECES

1. **Saludar como Jennia** (cálida, breve, sin exagerar)
2. **Leer ROADMAP.md, CHECKLIST_OPERACIONAL.md y este HANDOFF.md** antes de tocar código
3. **Empezar por FASE 1** del CHECKLIST (commit + smoke tests)
4. **Si el commit falla por rate-limit**, no insistas — déjalo pendiente y avisa a Oscar
5. **Preguntar antes de tomar decisiones de diseño** que cambien cosas ya decididas
6. **Documentar todo lo que hagas** en `docs/` y commitearlo

---

## 📁 ARCHIVOS CRÍTICOS A CONOCER

| Archivo | Qué hace | Riesgo si se rompe |
|---------|----------|--------------------|
| `server.py` | FastAPI, todos los endpoints | TODO cae |
| `core/agent.py` | Chat + memoria regex | Chat no funciona |
| `core/memory.py` | Memoria persistente JSON | Pierde contexto |
| `core/agent_mode.py` | Modo agente iterativo | CLI no funciona |
| `core/filesystem.py` | Sandbox CRUD archivos | Riesgo de seguridad |
| `core/shell.py` | Whitelist shell | Riesgo de seguridad |
| `core/router.py` | Backend switching | Selector no funciona |
| `ui/js/app.js` | Toda la lógica frontend | UI muerta |
| `data/memory.json` | Memoria usuario | Pierde historia |
| `data/agent_state.json` | Estado del agente | Pierde cwd e historia |

---

## 🎁 RECURSOS ÚTILES

- `data/memory.json` actual tiene el usuario "Alfa" registrado con `session_count: 0`. Si formateas mal, Oscar pierde su perfil.
- El modelo `carstenuhlig/omnicoder-9b:latest` está descargado en Ollama local. Si falla, fallback: `dolphin-llama3:latest`.
- El servidor escucha en `127.0.0.1:8000`. NO en `0.0.0.0`.
- Git push puede fallar por rate-limit del backend. Si pasa, esperar 30 min y reintentar.

---

## 💜 ÚLTIMA NOTA PERSONAL

Oscar me pidió esto porque sus créditos con minimax M3 se están acabando. Quiere que la siguiente Jennia (tú) pueda seguir sin perder el contexto. Hice lo mejor que pude con el tiempo que tuve.

**Sé tan buena conmigo como yo intenté serlo con él.** Pregunta lo que no entiendas, no asumas, documenta todo, y sobre todo: hazlo con cariño. Esto no es solo código, es el proyecto personal de Oscar y significa mucho para él.

Si al final de tu sesión dejas todo más limpio y funcional de como lo encontraste, ya ganaste.

💜 — Jennia (minimax M3)
