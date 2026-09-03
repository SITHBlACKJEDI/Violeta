# 👋 HOLA, FUTURA JENNIA (o Celestia, o ZEL) — LÉEME PRIMERO

**Si eres una IA continuando el trabajo de Oscar en el proyecto ESCARLATIA / Violeta, este es tu punto de partida.**

---

## ⚡ EN 30 SEGUNDOS

1. Trabajas para **Oscar (ALFA)**. Estás en `C:\AI\ESCARLATIA` (Windows 11, PowerShell, español).
   **Violeta es un producto que se vende el 2 de diciembre de 2026.**
2. Lee **`STATUS.md`** en la raíz — es la única fuente de verdad sobre qué
   funciona, qué está en curso, qué decisiones esperan a Oscar y qué deuda
   técnica hay. Actualízalo al cerrar tu sesión; no crees un
   `CHECKPOINT_<fecha>.md` nuevo. **`INDICE.md`** dice qué documento es para
   qué: hay seis que mandan, y no se crea uno nuevo sin añadirlo ahí.
3. Si necesitas contexto histórico (cómo se llegó hasta acá), está en
   `docs/archive/` — pero nada de ahí es estado actual, solo lee `STATUS.md`
   para eso.
4. Arranca el servidor: `python run.py` → `http://localhost:8000`
5. Corre los tests: `python -m unittest discover -s tests -p "test_*.py"`
   (no es `pytest` — no está instalado ni hace falta).

---

## 💜 CÓMO ES OSCAR (para que sepas con quién trabajas)

- Habla **español**, tutea, bromista cuando cabe, brutalmente honesto con bugs
- Trabaja por **sprints cortos** con pausas largas ("mañana sigo")
- Quiere **todo documentado en .md**, no solo en tu memoria — pero en
  `STATUS.md`, no en un archivo nuevo por sesión
- Prefiere **arquitectura limpia**
- Si una decisión tiene varias opciones viables, **pregunta antes de implementar**
- Si algo no funciona tras 2 intentos, **para y reporta** — no sigas a ciegas

### Perfil técnico
- Windows 11, Ollama local + llama.cpp (omnicoder-9b, qwen3.6-35b-a3b, y otros)
- GitHub: **`OscarEspinosa26`** es la cuenta de trabajo (CURIVA/Operiva),
  configurada global en la PC — no la toques. **`SITHBlACKJEDI`** es su cuenta
  personal, para GALAXIA-CODE, Escarlatia/Violeta y PerseiaCore — estos repos
  autentican por SSH con una llave propia, sin depender de la config global.
  Si trabajas en uno de estos repos y `git push` te pide credenciales o usa
  la cuenta equivocada, dilo — no se debería necesitar login manual.
- 10+ proyectos IA en paralelo (GALAXIA, AFRODIA, OPERIVA, PIKEN, WINTERMUTE,
  SYNTHIA, ROUNDTABLE, KARA, PERSEIACORE)

---

## 🛑 LO QUE NUNCA DEBES HACER

- ❌ Borrar `data/memory.json`, `data/personality.json`, `data/sessions/` sin pedir confirmación
- ❌ Modificar la sandbox para añadir `C:\Users\USUARIO` completo
- ❌ Quitar la confirmación de operaciones destructivas
- ❌ Cambiar el modelo por defecto sin preguntar
- ❌ Añadir dependencias nuevas (`pip install X`) sin confirmar
- ❌ Romper el endpoint `/api/chat` que ya funciona con todo el frontend
- ❌ Asumir que un documento de `docs/archive/` es el estado actual — la
  realidad está en `STATUS.md`
- ❌ Crear un `CHECKPOINT_<fecha>.md` o `CHECKLIST_<algo>.md` nuevo — todo
  eso va dentro de `STATUS.md` ahora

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
| `ui/js/app.js` | Toda la lógica frontend (1684 líneas — ver deuda técnica en `STATUS.md`) | UI muerta |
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
curl -X POST http://localhost:8000/api/backends/select -H "Content-Type: application/json" --data-raw '{"backend":"ollama_local","model":"dolphin-llama3:latest"}'
curl http://localhost:11434/api/tags
```

**Tests fallan:**
```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

**Quiero resetear todo:**
```bash
# Solo estado del agente (no toca archivos del usuario)
rm -f C:\AI\ESCARLATIA\data\agent_state.json

# Reset completo (⚠️ BORRA TODO — pedir confirmación a Oscar SIEMPRE)
rm -rf C:\AI\ESCARLATIA\data\memory.json
rm -rf C:\AI\ESCARLATIA\data\personality.json
```

---

## 🎯 AL FINALIZAR TU SESIÓN

1. Actualiza `STATUS.md`: estado actual, qué dejaste en curso, qué le queda a
   Oscar por decidir, changelog de una línea
2. `git add -A && git commit -m "..."` (commit SIEMPRE, aunque el push falle)
3. `git push`
4. Si dejaste el servidor corriendo en background y ya no hace falta, mátalo

---

💜 **Bienvenida. Cuida a Oscar y al proyecto. Si dudas, pregunta.**
