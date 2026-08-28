# ESCARLATIA — SPEC v0.1

> ⚠️ **ESTO ES VISIÓN DE PRODUCTO, NO ESTADO.** Para el estado real del
> proyecto, lee `STATUS.md` en la raíz.

**Proyecto**: Aplicación de escritorio con agente IA autoprogramable
**Autor**: Oscar Espinosa (ALFA)
**Fecha**: 2026-08-11
**Estado**: BORRADOR INICIAL — pendiente revisión

---

## 1. VISIÓN

**ESBARLATIA** es una aplicación de escritorio que ejecuta un **único agente de IA autoprogramable** sobre modelos locales (Ollama). El agente:

- Se abre con doble click desde el escritorio
- Recuerda TODO entre sesiones (memoria persistente)
- Puede modificarse a sí mismo (UI + backend) cuando el usuario lo autorice
- Aprende de cada interacción y evoluciona
- No depende de la nube — funciona 100% offline si los modelos están locales

**Lore**: VIOLETA es femenina, científica, curiosa, con tono cálido pero preciso. Piensa en voz alta, documenta sus decisiones, y le encanta aprender cosas nuevas de su usuario. ESCARLATIA es el nombre del proyecto que la contiene.

---

## 2. OBJETIVOS

| Fase | Período | Meta |
|------|---------|------|
| **MVP** | Semanas 1-4 | Chat funcional con memoria y tools básicas |
| **v0.5** | Semanas 5-6 | Autoprogramación de UI y backend |
| **v1.0** | Semanas 7-8 | Empaquetado como .exe con icono y auto-inicio |

---

## 3. STACK TECNOLÓGICO

| Capa | Tecnología | Razón |
|------|------------|-------|
| Backend | Python 3.11+ + FastAPI | Async, rápido, fácil de empaquetar |
| Frontend | HTML5 + CSS3 + JS vanilla | Liviano, sin build step, fácil de autoprogramar |
| Modelos | Ollama (local) | Ya tienes los modelos instalados |
| Memoria | SQLite + JSONL | Persistente, sin servidor, fácil de versionar |
| Vector store | sqlite-vec | Búsqueda semántica ligera |
| Empaquetado | PyInstaller | .exe standalone |
| Auto-inicio | Windows Startup folder | Doble click → abre |

---

## 4. ARQUITECTURA DE MODELOS

**Router dinámico de 3 modelos** (decide según intent):

```
┌─────────────────────────────────────────────────────────────┐
│  ROUTER                                                     │
├─────────────────────────────────────────────────────────────┤
│  VOZ (80% del tiempo)                                       │
│  └── qwen3.5:latest (6.6 GB)                                │
│      - Chat, tools rápidas, "¿qué hora es?"                 │
│                                                              │
│  CIRUJANO (edits de código)                                │
│  └── carstenuhlig/omnicoder-9b:latest (5.7 GB)              │
│      - Lee antes de editar, diffs mínimos                   │
│                                                              │
│  ARQUITECTO (tareas pesadas)                               │
│  └── qwen3.6:35b-a3b (23 GB)                                │
│      - Planning, diseño, autoprogramación grande            │
└─────────────────────────────────────────────────────────────┘
```

**Detección de intent** (router.py):
- "programa", "crea función", "modifica archivo" → CIRUJANO
- "diseña", "arquitectura", "plan para", "cómo debería" → ARQUITECTO
- Default → VOZ

---

## 5. ARQUITECTURA DE SOFTWARE

```
ESCARLATIA/
├── SPEC.md
├── README.md
├── requirements.txt
├── pyproject.toml
├── app.py                    # Entry point (uvicorn)
├── server.py                 # FastAPI app + rutas
│
├── core/
│   ├── agent.py              # Motor principal
│   ├── router.py             # Selección de modelo
│   ├── personality.py        # Carga/guarda identidad
│   └── prompts.py            # System prompts base
│
├── models/
│   ├── base.py
│   ├── qwen35.py
│   ├── omnicoder.py
│   └── qwen36.py
│
├── memory/
│   ├── persistent.py         # SQLite: facts, decisions
│   ├── episodic.py           # JSONL: sesiones
│   ├── semantic.py           # sqlite-vec: búsqueda
│   └── self_model.py         # Estado del agente
│
├── skills/
│   ├── core/
│   │   ├── file_ops.py
│   │   ├── shell_runner.py
│   │   └── web_search.py
│   ├── office/
│   │   ├── excel.py
│   │   ├── word.py
│   │   └── email.py
│   └── self_evolution/
│       ├── ui_modifier.py
│       ├── backend_modifier.py
│       ├── code_reviewer.py
│       └── test_runner.py
│
├── tools/
│   ├── file_edit.py
│   ├── file_read.py
│   ├── shell_exec.py
│   ├── memory_write.py
│   └── memory_search.py
│
├── ui/
│   ├── index.html            # Chat
│   ├── dashboard.html        # Panel de widgets
│   ├── settings.html         # Configuración
│   ├── css/
│   └── js/
│
├── data/
│   ├── sessions/             # JSONL por sesión
│   ├── memories.db
│   ├── personality.json
│   ├── agent_state.json
│   └── code_versions/
│
├── tests/
│   ├── test_router.py
│   ├── test_memory.py
│   └── test_skills.py
│
└── docs/
    ├── CHECKPOINT.md
    ├── ARCHITECTURE.md
    ├── ROADMAP.md
    └── DECISIONS.md
```

---

## 6. SISTEMA DE MEMORIA (5 capas)

```
CAPA 1: WORKING MEMORY (RAM)
  - Contexto conversación actual
  - Vector store en memoria
  - Se pierde al cerrar

CAPA 2: EPISODIC MEMORY (data/sessions/*.jsonl)
  - {timestamp, user_msg, agent_msg, tools_used, model}
  - Append-only, infinito

CAPA 3: SEMANTIC MEMORY (data/memories.db)
  - facts: (id, key, value, source, confidence)
  - decisions: (id, decision, reason, timestamp)
  - preferences: (id, key, value)

CAPA 4: PROCEDURAL MEMORY (skills/ + git log)
  - "Sé programar Python"
  - "Puedo llamar API del clima"

CAPA 5: SELF-MODEL (data/personality.json)
  - Nombre, profesión, backstory, valores, tono
  - Editable por usuario (con confirmación)
```

---

## 7. FLUJO DE AUTOPROGRAMACIÓN

**Trigger**: "Agrégale un botón para el clima"

```
1. router.py detecta intent: "modify_ui"
2. model_router selecciona: omnicoder-9b
3. agent.py carga contexto (personality, facts, dashboard.html actual)
4. omnicoder genera diff + descripción + test sugerido
5. code_reviewer.py revisa (seguridad, CSS, coherencia)
6. Si pasa → pide confirmación al usuario
7. user_approved = True → aplica diff
8. test_runner.py ejecuta test
9. Si test pasa → git commit automático
10. memory.semantic guarda hecho
11. Respuesta: "Listo, ya puedes ver el clima 🌤️"
```

**Guardrails**:
- No modificar archivos fuera de `/ui/`, `/core/`, `/skills/`
- No borrar sin confirmación
- Siempre pedir confirmación antes de aplicar
- Git commit antes de cada cambio
- Máximo 3 reintentos si test falla

---

## 8. API INTERNA (FastAPI)

```
POST   /api/chat
GET    /api/sessions
GET    /api/sessions/{id}
DELETE /api/sessions/{id}

GET    /api/memory/facts
POST   /api/memory/facts
DELETE /api/memory/facts/{id}

GET    /api/personality
PUT    /api/personality

GET    /api/models
POST   /api/models/select

POST   /api/skills/execute
GET    /api/skills

GET    /api/health
```

---

## 9. FRONTEND (UI)

**index.html — Chat Principal**
- Burbuja estilo Messenger
- Input con autocomplete
- Sidebar resumen de memoria
- Botón flotante dashboard

**dashboard.html — Panel de Widgets**
- Grid de widgets (agregables por el agente)
- Widgets iniciales: reloj, calculadora, notas, clima
- Drag & drop
- Botón "+" para crear widget

**settings.html — Configuración**
- Selector de modelo
- Editor de personalidad
- Visor de memoria
- Git log de autoprogramaciones

---

## 10. MODELOS SELECCIONADOS

| Uso | Modelo Ollama | Tamaño | Razón |
|-----|---------------|--------|-------|
| Voz diaria | qwen3.5:latest | 6.6 GB | Versátil, rápido, chat + tools |
| Cirujano | carstenuhlig/omnicoder-9b:latest | 5.7 GB | Lee antes de editar, diffs mínimos |
| Arquitecto | qwen3.6:35b-a3b | 23 GB | Thinking preservado, agentic fuerte |

**Total en disco**: 35.3 GB (ya descargados)

**RAM recomendada**:
- 16 GB: qwen3.5 + omnicoder
- 32 GB: los 3 modelos
- 64 GB+: todos en paralelo

---

## 11. NOMBRES (decidido)

**Proyecto**: ESCARLATIA
**Agente**: VIOLETA

**Personalidad base**:
- Femenina
- Científica, curiosa
- Tono cálido pero preciso
- Piensa en voz alta
- Documenta sus decisiones
- Le encanta aprender del usuario

---

## 12. ROADMAP

**Semana 1**: Skeleton
- [ ] Carpeta del proyecto
- [ ] `app.py` con FastAPI
- [ ] `index.html` con chat básico
- [ ] Conexión con Ollama (qwen3.5)

**Semana 2**: Memoria
- [ ] SQLite con facts, decisions, preferences
- [ ] Cargar memoria al iniciar
- [ ] Test: "recuérdame el día siguiente"

**Semana 3**: Tools básicas
- [ ] file_ops.py (CRUD)
- [ ] shell_runner.py (sandboxed)
- [ ] Test: "crea notas.txt"

**Semana 4**: Multi-modelo
- [ ] router.py con intent detection
- [ ] Integrar omnicoder para coding
- [ ] Test: "programa una función"

**Semana 5**: Autoprogramación UI
- [ ] ui_modifier.py
- [ ] Test: "agrégale un botón de clima"

**Semana 6**: Autoprogramación Backend
- [ ] backend_modifier.py
- [ ] Test: "crea endpoint POST /api/notes"

**Semana 7**: Personalidad
- [ ] personality.json editable
- [ ] Test: "tu nombre es Violeta, salúdame"

**Semana 8**: Empaquetado
- [ ] PyInstaller → .exe
- [ ] Icono en escritorio
- [ ] Auto-inicio (opcional)

---

## 13. MÉTRICAS DE ÉXITO

- El agente recuerda el nombre del usuario después de cerrar y abrir la app
- El agente puede agregar un widget nuevo en menos de 30 segundos
- El agente puede crear un endpoint nuevo en backend sin romper nada
- El agente pasa el 90% de sus propios tests
- El .exe abre en menos de 3 segundos

---

## 14. RIESGOS

| Riesgo | Mitigación |
|--------|------------|
| El modelo se autoprograma mal y rompe la app | Git commits antes de cada cambio, rollback automático |
| Ollama crashea con modelos grandes | Router detecta RAM y desvía a modelos ligeros |
| Memoria crece sin límite | Compactación mensual (resumir sesiones viejas) |
| Usuario pierde confianza | Transparencia total: logs de todos los cambios |

---

## 15. DECISIONES PENDIENTES

- [x] **Nombre proyecto**: ESCARLATIA
- [x] **Nombre agente**: VIOLETA
- [ ] **Personalidad detallada**: backstory, profesión, valores
- [ ] **Lenguaje de la UI**: español / inglés / bilingüe
- [ ] **Icono**: emoji o diseño custom
- [ ] **Auto-inicio**: sí / no / configurable

---

## NOTA (2026-08-28): qué de este SPEC ya superó la realidad

La visión de este documento (agente autoprogramable, memoria acumulativa,
personalidad de Violeta) sigue vigente y no ha cambiado. Lo que **caducó**
es la arquitectura concreta descrita arriba — no la reimplementes:

- **Memoria**: no es SQLite + sqlite-vec (sección 3 y 6). Es JSON plano en
  `data/memory.json`, gestionado por `core/memory.py`. Funciona bien para el
  volumen actual; no hay vector store ni búsqueda semántica.
- **Router de modelos**: no detecta intent por palabras clave (sección 4).
  `core/router.py` es un selector explícito — el usuario elige backend/modelo
  desde la UI, no hay heurística de "voz/cirujano/arquitecto".
- **Estructura de carpetas**: no existen `models/`, `memory/` (paquete),
  `skills/` ni `tools/` como se describen en la sección 5. La lógica real
  vive en `core/` (agent.py, agent_mode.py, memory.py, personality.py,
  router.py, filesystem.py, shell.py) y `backends/`.

Para lo que sí existe hoy, lee `STATUS.md`.
