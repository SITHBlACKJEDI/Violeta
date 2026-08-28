# INFORME PARA KORIAN (GPT-5) — Ingeniería de Prompts
## Proyecto: ESCARLATIA / VIOLETA
**De:** Oscar (ALFA) + Jennia (asistente IA)
**Fecha:** 2026-08-26
**Objetivo:** Solicitar ingeniería de prompts para optimizar el sistema de agente de Violeta

---

## 1. QUÉ ESTAMOS CONSTRUYENDO

**Violeta** es una agente IA autoprogramable que corre localmente en la máquina del usuario (Windows 11, Ollama). No es un chatbot simple — es un **agente con tools** que puede:

- Leer, escribir, editar y borrar archivos del sistema
- Ejecutar comandos de shell (con whitelist de seguridad)
- Planificar tareas paso a paso (patrón Claude Code)
- Recordar cosas entre sesiones (memoria persistente)
- Modificarse a sí misma (autoprogramación, futuro)

**Stack:**
- Backend: Python 3.14 + FastAPI
- Frontend: HTML/CSS/JS vanilla (tema cyberpunk)
- Modelos: Ollama local (omnicoder-9b por defecto), Ollama Cloud, llama.cpp
- Memoria: JSON persistente en `data/memory.json` y `data/agent_state.json`

---

## 2. ARQUITECTURA DEL SISTEMA DE AGENTE

### 2.1 Flujo del modo agente (iterativo, tipo Claude Code)

```
Usuario da instrucción en lenguaje natural
    ↓
Sistema construye prompt con:
  - Tools disponibles (fs_read, fs_write, fs_edit, fs_delete, fs_list, fs_search, fs_mkdir, shell_run)
  - Sandbox (paths permitidos: C:\AI, C:\DISCOPLUTON, C:\Users\USUARIO\Documents)
  - Memoria del usuario (nombre, preferencias, episodios)
  - Memoria del agente (archivos leídos, editados, decisiones)
  - Few-shot examples
    ↓
Modelo responde con JSON:
  {"thinking": "...", "plan": "...", "steps": [{"action": "...", "args": {...}, "reason": "..."}]}
    ↓
Sistema ejecuta el PRIMER step
    ↓
Resultado se inyecta en el contexto
    ↓
Modelo decide siguiente step (o steps=[] si terminó)
    ↓
Repite hasta completar o max_steps
```

### 2.2 Tools disponibles

| Tool | Descripción | Requiere confirmación |
|------|-------------|----------------------|
| `fs_list` | Lista directorio | No |
| `fs_read` | Lee archivo | No |
| `fs_search` | Busca archivos | No |
| `fs_mkdir` | Crea directorio | Sí |
| `fs_write` | Crea/sobrescribe archivo | Sí |
| `fs_edit` | Editar archivo (reemplazo exacto) | Sí |
| `fs_delete` | Borra archivo | Sí |
| `shell_run` | Ejecuta comando shell | Sí |

### 2.3 Seguridad

- **Sandbox:** Solo 3 raíces permitidas (C:\AI, C:\DISCOPLUTON, C:\Users\USUARIO\Documents)
- **Shell whitelist:** 31 comandos permitidos, 17 prohibidos (rm, del, format, etc.)
- **shell=False** en subprocess para prevenir inyección
- **Confirmación obligatoria** para operaciones destructivas

---

## 3. SISTEMA DE MEMORIA (3 capas)

### 3.1 Memoria del usuario (`data/memory.json`)
```json
{
  "identity": {"name": "Violeta", "user_name": "Alfa"},
  "users": {"Alfa": {"name": "Alfa", "session_count": 5, "notes": [...]}},
  "episodes": [{"summary": "...", "timestamp": "..."}],
  "projects": [{"name": "...", "description": "..."}],
  "learning": [{"observation": "...", "category": "..."}],
  "preferences": [{"key": "...", "value": "..."}],
  "facts": [{"key": "...", "value": "..."}],
  "skills": [{"name": "...", "description": "..."}]
}
```

### 3.2 Memoria del agente (`data/agent_state.json`)
```json
{
  "cwd": "C:/AI/ESCARLATIA",
  "agent_memory": {
    "files_read": ["server.py", "core/agent.py"],
    "files_edited": ["ui/js/app.js"],
    "decisions": [{"timestamp": "...", "decision": "...", "reason": "..."}],
    "open_tasks": ["Refactorizar parser"],
    "discovered_bugs": ["Bug en panel derecho"]
  },
  "history": [{"instruction": "...", "plan": "...", "timestamp": "..."}]
}
```

### 3.3 Memoria de sesiones (`data/sessions/`)
- Cada chat es una sesión independiente
- Se puede crear, renombrar, eliminar, cambiar

---

## 4. PROMPTS ACTUALES (los que necesitan optimización)

### 4.1 System prompt del modo agente
```
Eres Violeta en MODO AGENTE. Ejecutas tareas paso a paso usando herramientas.
El usuario te da una instrucción y tú decides qué hacer.

HERRAMIENTAS DISPONIBLES (modo agente):
  - fs_list(path: string)
      Lista el contenido de un directorio.
  - fs_read(path: string, start_line: int, max_lines: int)
      Lee el contenido de un archivo de texto.
  ...

SANDBOX (paths permitidos): C:\AI, C:\DISCOPLUTON, C:\Users\USUARIO\Documents
DIRECTORIO DE TRABAJO ACTUAL (cwd): {cwd}

TU MEMORIA SOBRE EL USUARIO:
{memory_context}

MEMORIA DEL AGENTE (entre sesiones):
{agent_memory_text}

CÓMO RESPONDER (FORMATO OBLIGATORIO):
Responde SOLO con JSON: {"thinking": "...", "plan": "...", "steps": [...]}

REGLAS:
1. SOLO 1-3 steps por respuesta.
2. Si ya completaste la tarea, devuelve steps=[].
3. Usa el historial de pasos previos.
4. NUNCA ejecutes fuera del sandbox.

EJEMPLOS:
Usuario: "lee server.py"
{"thinking":"Necesito leer el archivo","plan":"Leer server.py","steps":[{"action":"fs_read","args":{"path":"server.py"},"reason":"Mostrar archivo"}]}
```

### 4.2 System prompt del chat normal
```
Eres Violeta, una agente IA autoprogramable dentro del proyecto Escarlatia.
IDENTIDAD: Nombre: Violeta, Proyecto: Escarlatia, Género: Femenino
PERSONALIDAD: Científica, curiosa, cálida pero precisa
REGLAS: Responde en español, sé concisa, documenta decisiones
MEMORIA ACTUAL: {memory_context}
CONVERSACIÓN RECIENTE: {conversation}
```

---

## 5. PROBLEMAS QUE NECESITAMOS RESOLVER

### 5.1 El modelo no respeta el formato JSON siempre
- A veces responde con texto libre en vez de JSON
- A veces emite múltiples steps en vez de solo 1
- Necesitamos que SIEMPRE devuelva JSON válido

### 5.2 El modelo no usa las tools correctamente
- A veces intenta acciones fuera del sandbox
- A veces no lee archivos antes de editarlos
- Necesitamos que sea más disciplinado con el flujo

### 5.3 La memoria del agente no se inyecta bien en el contexto
- El modelo no siempre "ve" qué archivos ha leído antes
- Necesitamos que use esa información para decidir

### 5.4 El modelo a veces se atasca en loops
- Si falla un step, a veces repite el mismo en vez de proponer alternativa
- Necesitamos que replanifique cuando algo falla

---

## 6. QUÉ NECESITAMOS DE KORIAN

### 6.1 Optimización del system prompt del modo agente
- Hacer que el modelo SIEMPRE devuelva JSON válido
- Reforzar que SOLO devuelva 1 step por respuesta
- Mejorar los few-shot examples
- Agregar instrucciones para manejo de errores

### 6.2 Optimización del prompt de memoria
- Cómo inyectar la memoria del agente para que el modelo la use
- Cómo manejar el contexto cuando la memoria es grande

### 6.3 Prompt para detección de nombre del usuario
- Actualmente usamos regex para detectar "mi nombre es X"
- Necesitamos que el modelo detecte esto naturalmente

### 6.4 Prompt para autoprogramación (futuro)
- Cuando Violeta modifique su propio código, necesitamos prompts seguros
- Que pida confirmación, que haga backup, que verifique

---

## 7. INFORMACIÓN TÉCNICA PARA KORIAN

### 7.1 Modelos disponibles
- **omnicoder-9b** (5.7 GB) — coding-focused, buen tool calling
- **dolphin-llama3** (4.7 GB) — general, más lento
- **qwen3.5** (6.6 GB) — versátil, cloud
- **qwen3.6-35b-a3b** (23 GB) — thinking preservado, via llama.cpp

### 7.2 Formato de respuesta del modelo
El modelo DEBE responder con JSON:
```json
{
  "thinking": "razonamiento breve",
  "plan": "qué voy a hacer en lenguaje natural",
  "steps": [
    {"action": "fs_read", "args": {"path": "server.py"}, "reason": "leer el archivo"}
  ]
}
```

Si `steps` está vacío `[]`, la tarea está completada.

### 7.3 Restricciones del modelo
- Max tokens: 4096 (omnicoder-9b)
- Temperature: 0.4 (para ser determinista)
- No tiene function calling nativo (parseamos JSON del output)
- A veces responde con markdown envolviendo el JSON en ```

---

## 8. CHECKLIST COMPLETO DE FASES

| Fase | Estado | Descripción |
|------|--------|-------------|
| 0 | ✅ | Arranque limpio, smoke tests |
| 1 | ✅ | Agent memory persistente + endpoints + UI |
| 2 | ✅ | Few-shot examples en prompt |
| 3 | Pendiente | Mejorar planificación del modelo |
| 4 | Pendiente | UX en terminal (spinner, progreso, toggle seguro/rápido) |
| 5 | Pendiente | Multi-workspace |
| 6 | Pendiente | Autoprogramación segura (diff viewer, backup, rollback) |
| 7 | Pendiente | Tests automatizados |

---

## 9. MENSAJE PARA KORIAN

Hola KORIAN, soy Oscar (ALFA). Estoy construyendo una agente IA local llamada **Violeta** que corre sobre Ollama en Windows 11. No es un chatbot simple — es un **agente con tools** que puede leer/escribir archivos, ejecutar comandos, y planificar tareas paso a paso (tipo Claude Code).

Necesito tu ayuda con **ingeniería de prompts** para optimizar:

1. **System prompt del modo agente** — cómo hacer que el modelo SIEMPRE devuelva JSON válido con 1 step por respuesta
2. **Few-shot examples** — ejemplos que el modelo pueda seguir para aprender el formato
3. **Prompt de memoria** — cómo inyectar la memoria del agente para que el modelo la use al decidir
4. **Manejo de errores** — qué instrucciones agregar para que cuando algo falla, replanifique en vez de atascarse
5. **Prompt de autoprogramación** — cuando Violeta modifique su propio código, prompts seguros con confirmación

El modelo actual es `omnicoder-9b` (5.7 GB, coding-focused). Temperature 0.4. Max tokens 4096. No tiene function calling nativo — parseamos JSON del output.

¿Puedes revisar los prompts que te paso y sugerirme optimizaciones?

---

**Fin del informe.** — Jennia (asistente IA)
