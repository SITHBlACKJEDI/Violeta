# CHECKLIST PARA CONTINUAR — Escarlatia / Violeta

## Instrucciones para la próxima asistente:

Lee primero: `docs/CHECKPOINT_2026-08-25_v2.md`

---

## ESTADO ACTUAL: v0.4.0

### ✅ LO QUE FUNCIONA:
- Chat con 3 backends (Ollama Local/Cloud, llama.cpp)
- Selector de modelos en UI
- Memoria persistente en JSON
- Violeta pregunta nombre y lo almacena
- Violeta recuerda el nombre
- Prompt dinámico con memoria real
- UI cyberpunk 3 paneles
- Sesiones CRUD
- Panel derecho con tabs (Usuario, Aprendizaje, Bitácora, Proyectos)
- Git push a GitHub

### 🔄 MODELO ACTIVO:
- `carstenuhlig/omnicoder-9b:latest` via Ollama Local
- Usuario dijo que quiere usar omnicoder para v0.1 y qwen3.6 con llama.cpp para v0.2

---

## TAREAS PENDIENTES (en orden de prioridad):

### 🔴 CRÍTICO — Memoria no accesible desde chat:
**Problema**: Violeta dice "no tengo acceso al panel derecho" cuando el usuario le pide ver/guardar memoria. El modelo no tiene tools para interactuar con la memoria.

**Solución necesaria**: 
- Opción A: Agregar tool calling / function calling (qwen3.6 lo soporta)
- Opción B: Parsear JSON del output del modelo (si el modelo responde con JSON)
- Opción C: Comandos especiales en la UI que el modelo pueda invocar
- Opción D: Hacer que la UI envíe comandos de memoria basados en el texto del modelo

### 🟡 ALTO — llamacpp_backend.py desactualizado:
**Problema**: Usa endpoint viejo `/completion` en vez de `/v1/chat/completions`
**Fix**: Actualizar `backends/llamacpp_backend.py` para usar el endpoint OpenAI-compatible

### 🟡 ALTO — Panel derecho incompleto:
**Problema**: Solo muestra nombre, primera vez, y notas. No muestra proyectos, aprendizaje, preferencias, hechos, skills.
**Fix**: Mejorar `renderMemory()` en `ui/js/app.js` para mostrar todos los tipos

### 🟢 MEDIO — Auto-detección de nombre:
**Problema**: Solo detecta patrones regex simples ("mi nombre es X")
**Mejora**: Agregar más patrones y detectar apodo

### 🟢 MEDIO — Memoria de episodios:
**Problema**: Episodes están vacíos aunque hay chats
**Fix**: Verificar que `end_session()` se llama correctamente

### 🔵 FUTURO — Tools/Skills:
- file_ops.py (CRUD archivos)
- shell_runner.py (comandos)
- web_search.py (búsqueda)
- memory_write.py (escribir memoria)
- memory_search.py (buscar memoria)

### 🔵 FUTURO — Auto-programación:
- ui_modifier.py (modificar UI)
- backend_modifier.py (modificar backend)
- code_reviewer.py (revisar código)
- test_runner.py (ejecutar tests)

---

## NOTAS TÉCNICAS:

### Para push a GitHub:
```bash
cd C:\AI\ESCARLATIA
git add -A
git commit -m "mensaje"
git push
```

### Para reiniciar servidor:
```bash
taskkill /F /IM python.exe
cd C:\AI\ESCARLATIA
python run.py
```

### Para probar:
```bash
curl -s http://localhost:8000/api/health
curl -s http://localhost:8000/api/greeting
curl -s http://localhost:8000/api/memory
```

---

## ARCHIVOS QUE NECESITAN ATENCIÓN:
1. `backends/llamacpp_backend.py` — Actualizar endpoint
2. `ui/js/app.js` — Mejorar renderMemory()
3. `core/agent.py` — Agregar tools para memoria
4. `core/memory.py` — Ya está bien, solo necesita integración con tools

---

## FIN
