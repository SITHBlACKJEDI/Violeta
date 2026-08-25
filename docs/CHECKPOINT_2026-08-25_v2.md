# CHECKPOINT COMPLETO — 25/08/2026 13:00

## Para: Próxima Asistente (Claude Code / Opencode)
## Desde: Jennia (asistente anterior)
## Proyecto: Escarlatia — Agente IA "Violeta"

---

## ESTADO ACTUAL: v0.4.0

### Lo que funciona HOY:
1. ✅ Chat funcional con 3 backends (Ollama Local, Ollama Cloud, llama.cpp)
2. ✅ Selector de modelos en UI (dropdown)
3. ✅ Memoria persistente en `data/memory.json`
4. ✅ Violeta pregunta el nombre del usuario y lo almacena
5. ✅ Violeta recuerda el nombre en conversaciones posteriores
6. ✅ Prompt dinámico que incluye memoria real (no hardcoded)
7. ✅ UI cyberpunk con 3 paneles (sesiones, chat, memoria)
8. ✅ Avatar 3D con efectos CSS
9. ✅ Sesiones: crear, renombrar, eliminar, cambiar
10. ✅ Panel derecho muestra: Usuario, Aprendizaje, Bitácora, Proyectos
11. ✅ Encoding UTF-8 fix para emojis en respuestas
12. ✅ Git push funcionando a GitHub SITHBlACKJEDI/Escarlatia (branch Alfa)

### Modelo activo: `carstenuhlig/omnicoder-9b:latest` (Ollama Local)

---

## USUARIO
- **Nombre**: Alfa (Oscar Espinosa)
- **GitHub**: SITHBlACKJEDI (personal), OscarEspinosa26 (trabajo)
- **Avatar**: `C:\Users\USUARIO\OneDrive\Imágenes\IMAGENES PARA AVATAR IA\`
- **Modelo favorito para Violeta**: omnicoder-9b (herramientas, coding)

---

## PROYECTOS DEL USUARIO (en memoria de Violeta)
1. **ROUNDTABLE SYNTHIA + PIKEN** — Chat multiagente
2. **PERSEIACORE** — LLM desde cero (8M tokens → MoE → 9B)
3. **Galaxia-Code** — Harness agentic en desarrollo

---

## ARCHIVOS CLAVE

### Backend (Python)
- `server.py` — FastAPI v0.4.0, todos los endpoints
- `core/agent.py` — VioletaAgent: greeting, chat, end_session, _detect_name_in_message, _detect_learning_in_message
- `core/memory.py` — Sistema completo: identity, users, episodes, projects, learning, preferences, facts, skills, daily_log, search, extract_from_message
- `core/sessions.py` — SessionManager con CRUD
- `core/personality.py` — Loader desde `data/personality.json`
- `core/prompts.py` — `build_system_prompt()` dinámico (NO hardcoded)
- `core/router.py` — ModelRouter para backends
- `backends/ollama_backend.py` — Ollama local + cloud, fix UTF-8 encoding
- `backends/llamacpp_backend.py` — llama.cpp (NECESITA ACTUALIZAR a `/v1/chat/completions`)

### Frontend
- `ui/index.html` — UI principal con modales (name, settings, delete, rename)
- `ui/css/style.css` — Tema cyberpunk completo
- `ui/js/app.js` — Lógica: init, sessions, chat, memory tabs (Todo/Usuario/Aprendizaje/Bitácora/Proyectos)
- `ui/js/avatar.js` — Avatar con imagen real + efectos
- `ui/assets/violeta-avatar.webp` — Imagen del avatar

### Datos
- `data/memory.json` — Memoria persistente (usuario "Alfa" guardado)
- `data/personality.json` — Config de personalidad
- `data/sessions_index.json` — Índice de sesiones
- `data/sessions/` — Archivos de sesiones individuales

---

## MEMORIA.JSON — Estado Actual
```json
{
  "identity": {
    "name": "Violeta",
    "project": "Escarlatia",
    "needs_name": false,
    "user_name": "Alfa"
  },
  "users": {
    "Alfa": {
      "name": "Alfa",
      "first_seen": "2026-08-25T12:53:51",
      "session_count": 0,
      "notes": [{"note": "Nombre establecido por el usuario"}]
    }
  },
  "current_user": "Alfa",
  "episodes": [],
  "projects": [],
  "learning": [],
  "preferences": [],
  "facts": [],
  "skills": [],
  "daily_log": []
}
```

---

## ENDPOINTS API

### Chat y Sesiones
- `GET /api/greeting` — Saludo personalizado
- `POST /api/chat` — Enviar mensaje (message, backend, model, temperature)
- `POST /api/session/end` — Finalizar sesión
- `GET /api/sessions` — Listar sesiones
- `POST /api/sessions` — Crear sesión
- `GET /api/sessions/{id}` — Obtener sesión
- `PUT /api/sessions/{id}/rename` — Renombrar
- `DELETE /api/sessions/{id}` — Eliminar

### Usuario
- `GET /api/user/setup` — ¿Necesita nombre?
- `POST /api/user/setup` — Establecer nombre
- `GET /api/user/profile` — Perfil del usuario
- `PUT /api/user/profile` — Actualizar perfil
- `GET /api/users` — Todos los usuarios

### Memoria
- `GET /api/memory` — Toda la memoria
- `POST /api/memory` — Agregar (category, key, value)
- `DELETE /api/memory/{category}/{index}` — Eliminar
- `GET /api/memory/search?q=` — Buscar

### Categorías de Memoria
- `GET/POST/DELETE /api/learning` — Aprendizaje de Violeta
- `GET/POST/DELETE /api/preferences` — Preferencias del usuario
- `GET/POST/DELETE /api/facts` — Hechos
- `GET/POST/DELETE /api/skills` — Habilidades
- `GET/DELETE /api/episodes` — Episodios
- `GET/DELETE /api/daily-log` — Bitácora diaria
- `GET/POST/DELETE /api/projects` — Proyectos

### Backends
- `GET /api/backends` — Listar backends
- `POST /api/backends/select` — Seleccionar (backend, model)
- `GET /api/backends/health` — Health check

### Personalidad
- `GET /api/personality` — Obtener config
- `PUT /api/personality` — Actualizar (key, value)

---

## SISTEMA DE MEMORIA — Cómo funciona

### Flujo del nombre:
1. Al abrir app, `needs_name: true` → modal pregunta nombre
2. Usuario escribe nombre → `POST /api/user/setup` → guarda en memory.json
3. En cada chat, `agent._detect_name_in_message()` detecta patrones como "mi nombre es X", "me llamo X", "soy X"
4. Si detecta nombre → `memory.set_user_name()` → persiste

### Flujo de aprendizaje:
1. `agent._detect_learning_in_message()` busca patrones como "recuerda que...", "guarda que..."
2. Si detecta → `memory.add_learning()` → persiste
3. El system prompt incluye el aprendizaje via `memory.to_context_string()`

### Flujo de contexto:
1. `agent._build_context()` llama a `build_system_prompt(memory_text, conversation)`
2. `memory.to_context_string()` genera texto con: usuario, perfil, episodios recientes, proyectos, preferencias, aprendizaje, hechos, habilidades
3. El modelo recibe este contexto y puede usarlo para responder

---

## PROBLEMAS CONOCIDOS Y PENDIENTES

### CRÍTICO — Panel derecho no muestra todo:
- El panel derecho SOLO muestra: Nombre, Primera vez, Notas
- NO muestra: proyectos, aprendizaje, preferencias, hechos, habilidades
- El model (omnicoder) dice "no tengo acceso al panel derecho" — es porque la UI no los renderiza bien
- **FIX NECESARIO**: El JS renderiza pero el CSS puede estar ocultando contenido, o el modelo no tiene las tools para escribir/leer memoria directamente

### NECESITA FIX:
1. `llamacpp_backend.py` usa endpoint viejo `/completion` — necesita `/v1/chat/completions`
2. El modelo no puede "ver" el panel derecho — necesita tools para acceder a memoria
3. Memory tabs no muestran todos los tipos de datos (facts, skills, daily_log)
4. No hay forma de que Violeta EDITE memoria directamente desde el chat (necesita tool calling)

### FUTURO:
1. Tools/Skills para Violeta (file_ops, shell, web_search, memory_write)
2. Auto-programación (Violeta modifica su propio código)
3. Terminal/CLI integrado
4. Editor de código
5. Empaquetado como .exe

---

## COMANDOS ÚTILES

### Iniciar servidor:
```bash
cd C:\AI\ESCARLATIA
python run.py
# Server: http://localhost:8000
```

### Git push:
```bash
cd C:\AI\ESCARLATIA
git add -A
git commit -m "mensaje"
git push
```

### Probar modelo:
```bash
curl -s http://localhost:8000/api/greeting
curl -s -X POST http://localhost:8000/api/chat -H "Content-Type: application/json" -d '{"message":"hola","model":"carstenuhlig/omnicoder-9b:latest"}'
```

### Ver memoria:
```bash
curl -s http://localhost:8000/api/memory | python -m json.tool
```

---

## HISTORIAL DE COMMITS

```
9905298 feat: memoria acumulativa real - Violeta recuerda al usuario, prompt dinámico
4ce5a51 fix: handle UTF-8 encoding in ollama responses
bc90dbf fix: chat endpoint temperature parameter
97b73d7 feat: memoria dinámica - primer saludo, auto-detección, multi-usuario, pestañas UI
dc32ef4 checkpoint: v0.3-stable completo
9e433ee chore: remove screenshots from tracking
9f486bf feat: avatar realista 3D cyberpunk girl
089a7ee chore: ignore screenshot files
a152565 feat: cyberpunk avatar v3
c7a28b8 FASE 1: Memoria acumulativa real
c557976 Violeta v0.2 - Chat funcional
```

---

## RECOMENDACIONES PARA LA PRÓXIMA ASISTENTE

1. **Prioridad 1**: Arreglar que Violeta pueda LEER y ESCRIBIR memoria desde el chat (necesita tool calling o API interna)
2. **Prioridad 2**: Actualizar llamacpp_backend.py para usar `/v1/chat/completions`
3. **Prioridad 3**: Mejorar el panel derecho para que muestre TODA la memoria (no solo nombre)
4. **Prioridad 4**: Agregar tabs de "Hechos", "Habilidades", "Bitácora" al panel derecho
5. **Prioridad 5**: Considerar agregar function calling / tool use para que Violeta pueda modificar su propia memoria

### Nota sobre el modelo:
- Omnicoder-9b es bueno para coding pero no tiene tool calling nativo
- Para que Violeta modifique memoria necesitamos: o) Parsear JSON del output del modelo, o) Usar un modelo con tool calling (qwen3.6 tiene), o) Hacer que la UI envíe comandos especiales

---

## FIN DEL CHECKPOINT
