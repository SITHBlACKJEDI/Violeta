# CHECKPOINT COMPLETO — 25/08/2026 12:45 AM

## Estado Actual: Violeta v0.3-stable

### Versión Estable: `v0.3-stable` (tag git)
### Branch: `Alfa`
### Repo: https://github.com/SITHBlACKJEDI/Escarlatia

---

## COMPLETADO

### FASE 1: Memoria Acumulativa Real ✅
- `core/memory.py`: Sistema de memoria completo con:
  - Identity (nombre, usuario, proyecto)
  - Episodes (memoria episodica con auto-compact)
  - Facts (hechos aprendidos)
  - Decisions (decisiones tomadas)
  - Preferences (preferencias del usuario)
  - Skills (habilidades)
  - Work Context (proyecto actual, ultima tarea)
  - Learning (aprendizaje acumulativo)
- Guardado persistente en `data/memory.json`
- Greeting contextual basado en memoria
- Endpoint `/api/greeting` para saludo personalizado
- Endpoint `/api/session/end` para guardar episodios

### FASE 2: Avatar Cyberpunk ✅
- Imagen real 3D cyberpunk girl (de carpeta del usuario)
- Efectos CSS: glow cyan, scanline, viñeta, partículas
- Animación con Canvas para partículas flotantes
- Servidor sirve archivos estáticos de `/assets`

### UI Completa ✅
- Layout 3 paneles: sidebar izquierdo, chat central, sidebar derecho
- Sidebar izquierdo: lista de sesiones, crear/renombrar/eliminar
- Chat central: mensajes con estilo cyberpunk, input con botón enviar
- Sidebar derecho: avatar + memoria persistente
- Header con selector de backend y modelo
- Config modal para personalidad de Violeta
- Resizer entre paneles
- Tema cyberpunk completo (Orbitron, Share Tech Mono, Rajdhani)

### Backends ✅
- **Ollama Local**: `http://localhost:11434` - modelos locales
- **Ollama Cloud**: `https://api.ollama.com` - modelos en la nube
- **llama.cpp**: `http://localhost:8080` - pero con endpoint viejo (`/completion`)

### Git ✅
- Repo初始化 en GitHub SITHBlACKJEDI/Escarlatia
- Branch `Alfa` con 6 commits
- Tag `v0.3-stable`
- `.gitignore` configurado

---

## ARCHIVOS CLAVE

### Backend
- `server.py` — FastAPI server v0.3.0
- `core/agent.py` — VioletaAgent (chat, greeting, end_session)
- `core/memory.py` — Sistema de memoria acumulativa
- `core/sessions.py` — SessionManager
- `core/personality.py` — Loader de personalidad
- `core/prompts.py` — System prompt de Violeta
- `core/router.py` — ModelRouter para backends
- `backends/ollama_backend.py` — Ollama local + cloud
- `backends/llamacpp_backend.py` — llama.cpp (NECESITA ACTUALIZAR)

### Frontend
- `ui/index.html` — UI principal
- `ui/css/style.css` — Tema cyberpunk
- `ui/js/app.js` — Lógica del frontend
- `ui/js/avatar.js` — Avatar con imagen real + efectos
- `ui/assets/violeta-avatar.webp` — Imagen del avatar

### Datos
- `data/memory.json` — Memoria persistente
- `data/personality.json` — Config de personalidad
- `data/sessions_index.json` — Índice de sesiones

---

## CHECKLIST PENDIENTE (v0.4)

### FASE 1: Memoria Dinámica
- [ ] Eliminar datos hardcodeados de work_context
- [ ] Violeta detecta automáticamente archivos, tareas, proyectos
- [ ] Auto-guardado de episodios al final de cada sesión
- [ ] Botones de usuario para editar/borrar/agregar memorias
- [ ] Violeta pide "¿Quieres que guarde esto?"

### FASE 2: Backend Qwen3.6
- [ ] Actualizar llamacpp_backend.py para `/v1/chat/completions`
- [ ] Agregar Qwen3.6-35B-A3B al selector
- [ ] Health check contra `/health`
- [ ] Manejo de errores: connection refused, timeout, CUDA crash
- [ ] Advertencia de estabilidad para backend inestable

### FASE 3: Switching de Modelos
- [ ] Dropdown: Ollama Local → Ollama Cloud → llama.cpp
- [ ] Cambio automático de modelo al cambiar backend
- [ ] Cada backend recuerda último modelo
- [ ] Indicador de salud (verde/rojo)

### FASE 4: Terminal/CLI
- [ ] Panel inferior con terminal virtual
- [ ] Ejecución de comandos del sistema
- [ ] Output en tiempo real

### FASE 5: Panel de archivos
- [ ] Explorador de archivos del proyecto
- [ ] Abrir/editar archivos desde UI

### FASE 6: Editor de código
- [ ] Editor integrado con syntax highlighting

### FASE 7: Tools/Skills
- [ ] Violeta ejecuta tareas autónomas

### FASE 8: Auto-programación
- [ ] Violeta modifica su propio código

---

## INFO TÉCNICA PARA FASE 2

### Servidor llama.cpp (Qwen3.6)
- **Modelo**: `C:\DISCOPLUTON\EXPELABS\EXPERIMENTOS LLAMA\models\Qwen3.6-35B-A3B-UD-Q4_K_M.gguf`
- **Llama.cpp**: `C:\DISCOPLUTON\EXPELABS\EXPERIMENTOS LLAMA\llama.cpp\`
- **Endpoint**: `http://127.0.0.1:8080/v1` (OpenAI-compatible)
- **Model alias**: `qwen3.6-35b-a3b`
- **Contexto**: 64K tokens (`-c 65536`)
- **Tool calling**: Soportado vía `--jinja`

### Comando de lanzamiento
```
llama-server.exe -m "Qwen3.6-35B-A3B-UD-Q4_K_M.gguf" --jinja -ngl 99 -ncmoe 36 --no-mmap -fa on -np 1 -c 65536 -ctk q8_0 -ctv q8_0 --host 127.0.0.1 --port 8080 --alias qwen3.6-35b-a3b
```

### ⚠️ Known Issue
- Servidor ha crasheado 2 veces con CUDA "illegal memory access"
- Ocurrió con prompts grandes (30K+ tokens)
- Violeta debe manejar reconexión/reintento automáticamente

---

## PRÓXIMO PASO
Empezar FASE 1: Memoria Dinámica (eliminar hardcodes, hacer que Violeta aprenda sola)
