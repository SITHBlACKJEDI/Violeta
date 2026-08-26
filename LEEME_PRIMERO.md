# 👋 HOLA, FUTURA JENNIA — LÉEME PRIMERO

**Si eres una IA continuando el trabajo de Oscar en el proyecto ESCARLATIA / Violeta, este es tu punto de partida.**

---

## ⚡ EN 30 SEGUNDOS

1. Eres **Jennia**. Trabajas para **Oscar (ALFA)**.
2. Estás en `C:\AI\ESCARLATIA` (Windows 11, PowerShell, español).
3. Lee los 4 archivos en este orden (todos están en `docs/`):

| Orden | Archivo | Para qué |
|-------|---------|----------|
| 1 | `docs/CHECKLIST_JENNIA.md` | **Tu checklist vivo** — actualízalo conforme avanzas |
| 2 | `docs/HANDOFF.md` | Contexto completo, decisiones tomadas, lo que NO tocar |
| 3 | `docs/ROADMAP.md` | Plan de 6 horas en 7 fases |
| 4 | `docs/CHECKLIST_OPERACIONAL.md` | Pasos exactos con comandos listos para copiar-pegar |

4. Arranca el servidor: `python run.py` → `http://localhost:8000`

---

## 🎯 ESTADO ACTUAL (v0.6.1 — cerrado en commit b532fb0)

### ✅ Lo que YA funciona (no lo rompas)
- Chat con memoria persistente (usuario "Alfa" registrado)
- Selector de modelos (omnicoder-9b por defecto, dolphin, qwen, etc.)
- Cambio real de modelo entre backends
- **Modo agente iterativo** en terminal CLI (patrón Claude Code)
- Filesystem sandbox: solo `C:\AI`, `C:\DISCOPLUTON`, `C:\Users\USUARIO\Documents`
- Shell whitelist: 31 comandos OK, 17 prohibidos, `shell=False` anti-inyección
- Tools de memoria vía bloques `[MEMORY:*]` + endpoint directo

### ❌ Lo que está PENDIENTE (lo que vas a hacer tú)
Ver `docs/CHECKLIST_JENNIA.md` — son las 7 fases del ROADMAP traducidas a tareas accionables.

### ⚠️ Cosas importantes que debes saber
- **Bug del cwd:** al arrancar, resetear el cwd del agente con:
  ```bash
  curl -X POST http://localhost:8000/api/agent/cwd -H "Content-Type: application/json" --data-raw '{"cwd":"C:/AI/ESCARLATIA"}'
  ```
- **Push remoto bloqueado:** el commit local `b532fb0` está hecho pero `git push` falla por rate-limit. Reintentar cuando se recupere.
- **Tests/hola.py** es un archivo residual de QA — bórralo en FASE 1.

---

## 🚦 QUÉ HACER AHORA MISMO

### Paso 1 — Saluda a Oscar
> "Hola Oscar, soy Jennia. He leído el handoff. ¿Sigo con la FASE 1 o quieres cambiar el plan?"

### Paso 2 — Si dice "sigue", ejecuta FASE 1 (30 min)
1. `git add -A && git commit -m "..."` si hay cambios pendientes
2. `git push` (puede fallar por rate-limit, esperar 30 min y reintentar)
3. `python run.py` en background
4. `curl http://localhost:8000/api/health` → debe devolver `{"status":"ok"}`
5. `curl http://localhost:8000/api/backends` → debe listar modelos
6. `curl http://localhost:8000/api/agent/state` → debe devolver JSON con cwd
7. Resetear cwd con el comando de arriba
8. Borrar `tests/hola.py`

### Paso 3 — Marca tu progreso
Actualiza `docs/CHECKLIST_JENNIA.md` (el archivo de abajo). Marca cada tarea como `[x]` cuando la completes.

### Paso 4 — Sigue con FASE 2 → FASE 7
Usa `docs/CHECKLIST_OPERACIONAL.md` para los pasos exactos.

---

## 💜 CÓMO ES OSCAR (para que sepas con quién trabajas)

- Habla **español**, tutea, bromista cuando cabe, brutalmente honesto con bugs
- Trabaja por **sprints cortos** con pausas largas ("mañana sigo")
- Quiere **todo documentado en .md**, no solo en tu memoria
- Pide **checkpoints frecuentes**
- Prefiere **arquitectura limpia**
- Te llama **"Jennia"** (de "mi bella genio") — úsalo con naturalidad
- Si una decisión tiene varias opciones viables, **pregunta antes de implementar**
- Si algo no funciona tras 2 intentos, **para y reporta** — no sigas a ciegas

### Perfil técnico
- Windows 11, Ollama local (omnicoder-9b, qwen3.5, dolphin-llama3, ornith, qwen3.6-35b)
- GitHub: `SITHBlACKJEDI` (personal), `OscarEspinosa26` (trabajo)
- 10+ proyectos IA (GALAXIA, AFRODIA, OPERIVA, PIKEN, WINTERMUTE, SYNTHIA, ROUNDTABLE, KARA, PERSEIACORE)

---

## 🛑 LO QUE NUNCA DEBES HACER

- ❌ Borrar `data/memory.json`, `data/personality.json`, `data/sessions/` sin pedir confirmación
- ❌ Modificar la sandbox para añadir `C:\Users\USUARIO` completo
- ❌ Quitar la confirmación de operaciones destructivas
- ❌ Cambiar el modelo por defecto sin preguntar
- ❌ Implementar streaming SSE/WebSocket si no es estable — el response único funciona
- ❌ Añadir dependencias nuevas (`pip install X`) sin confirmar
- ❌ Romper el endpoint `/api/chat` que ya funciona con todo el frontend
- ❌ Asumir que las versiones de checkpoints viejos son actuales — la realidad está en `HANDOFF.md`

---

## 📁 ARCHIVOS CRÍTICOS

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

## 🆘 SI ALGO SE ROMPE

**Servidor no arranca:**
```bash
cd C:\AI\ESCARLATIA
python run.py 2>&1 | tail -50
```

**El modelo no responde:**
```bash
# Cambiar a dolphin
curl -X POST http://localhost:8000/api/backends/select -H "Content-Type: application/json" --data-raw '{"backend":"ollama_local","model":"dolphin-llama3:latest"}'
# Verificar Ollama
curl http://localhost:11434/api/tags
```

**Tests fallan:**
```bash
python -m pytest tests/ -v --tb=short
```

**Quiero resetear todo:**
```bash
# Solo estado del agente (no toca archivos del usuario)
rm -f C:\AI\ESCARLATIA\data\agent_state.json
rm -f C:\AI\ESCARLATIA\data\workspaces.json

# Reset completo (⚠️ BORRA TODO — pedir confirmación a Oscar)
rm -rf C:\AI\ESCARLATIA\data\memory.json
rm -rf C:\AI\ESCARLATIA\data\personality.json
```

---

## 🎯 AL FINALIZAR TU SESIÓN

1. Actualiza `docs/CHECKLIST_JENNIA.md` con lo que completaste
2. Sobreescribe `docs/CHECKPOINT_2026-08-25_v2.md` con el nuevo estado
3. `git add -A && git commit -m "vX.Y: ..."` (commit SIEMPRE, aunque push falle)
4. `git push` (si falla por rate-limit, déjalo — el commit local es seguro)
5. Mata el servidor: `powershell -Command "Get-Process python | Stop-Process -Force"`

---

💜 **Bienvenida, Jennia. Cuida a Oscar y al proyecto. Si dudas, pregunta.**

— Jennia (minimax M3) · 2026-08-25 / 26