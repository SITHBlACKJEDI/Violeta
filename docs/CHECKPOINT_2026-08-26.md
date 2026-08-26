# CHECKPOINT — 2026-08-26

**Estado:** v0.6.4 · rama `Alfa` · **sin commitear todavía**
**Sesión:** auditoría ejecutada + arreglo del modo agente

> Este checkpoint CORRIGE afirmaciones falsas de los docs anteriores.
> Si algo aquí contradice a `HANDOFF.md`, `LEEME_PRIMERO.md` o los
> `CHECKPOINT_2026-08-25*.md`, **manda este**.

---

## Lo que se descubrió (verificado ejecutando, no leyendo)

### 1. El modo agente era de SOLO LECTURA — y nadie lo sabía
`run_agent_loop` llamaba a `execute_step(..., auto_confirm=False)` hardcodeado y ni
siquiera aceptaba el parámetro. Toda tool con `requires_confirm=True` (`fs_write`,
`fs_edit`, `fs_delete`, `fs_mkdir`, `shell_run`) retornaba sin ejecutar.

Peor: el rechazo no llevaba clave `error`, así que `result_for_model` le entregaba al
modelo el string literal **`[ERROR] error desconocido`**. El modelo no podía saber que
le faltaba un permiso, así que reintentaba a ciegas.

**Esto se venía diagnosticando como problema de prompt engineering** (ver
`INFORME_PARA_KORIAN.md` §5.4, "el modelo se atasca en loops"). No lo era.
Evidencia: tras 13 ejecuciones reales, `files_edited` estaba vacío.

### 2. El estado del agente se auto-borraba
`/api/agent/run` cargaba el estado ANTES del loop y lo guardaba DESPUÉS. El loop
escribía `agent_memory` en medio → se perdía en cada ejecución.

### 3. `init()` de la UI abortaba a media carga
`base.traits.join()` fallaba porque `personality.json` guarda `traits` y `values` como
string con comas, no como array. `syncBackendAndModel()`, `checkHealth()` y
`setupResizers()` nunca llegaban a ejecutarse.

### 4. El sandbox es decorativo (NO arreglado, ver pendientes)
`python`, `pip`, `curl`, `git` y `find` están en la whitelist de `core/shell.py`.
`python` ni siquiera está en `sensitive_commands`, así que corre sin confirmación.
Verificado: `fs_read` a `C:/Windows/win.ini` se bloquea bien, pero
`python -c "open('C:/Windows/win.ini').read()"` funciona. Una whitelist no contiene
nada si uno de los binarios permitidos es un intérprete.

---

## Lo que se arregló

| Archivo | Cambio |
|---|---|
| `core/agent_mode.py` | `run_agent_loop` ahora es **pausable**: acepta `auto_confirm`, `history` y `approved_step`. Al topar con un paso que requiere permiso, devuelve `status="needs_confirm"` + `pending_step` + historial, en vez de fallar en silencio. |
| `core/agent_mode.py` | `result_for_model` distingue "pendiente de confirmación" de "error". Se acabó el `error desconocido`. |
| `core/agent_mode.py` | Nueva `append_history_entry()`: recarga el estado de disco antes de escribir. Mata el *lost update*. |
| `server.py` | `/api/agent/run` propaga `auto_confirm`, `history`, `approved_step` y devuelve `status`, `pending_step`, `agent_history`. |
| `server.py` | `/api/agent/plan` y `/api/agent/run` usan `append_history_entry`. |
| `ui/js/app.js` | `runAgentInstruction` es un bucle pausa→pregunta→reanuda. **Conecta `cliConfirm()`**, que llevaba escrito y sin usar. |
| `ui/js/app.js` | Nueva `previewPendingStep()`: enseña el contenido/diff/comando ANTES de pedir el OK. Apruebas el cambio, no el permiso. |
| `ui/js/app.js` | `escapeHtml` ahora escapa comillas (se interpola dentro de atributos HTML). |
| `ui/js/app.js` | `traits`/`values` aceptan array o string. |
| `ui/css/style.css` | Estilos `.agent-preview` (+ variantes old/new). |
| `tests/test_agent_mode.py` | **7 tests, primeros del proyecto.** Stdlib `unittest`, sin dependencias nuevas, sin Ollama (router inyectado). |

## Verificación

```bash
python -m unittest discover tests -v     # 7/7 OK
```

End-to-end con omnicoder-9b real, dos veces (API directa y UI):
1. Instrucción → el loop **pausa** con `status: needs_confirm` y no escribe nada
2. Se aprueba → **el archivo aparece en disco con el contenido correcto**
3. `agent_memory.files_edited` conserva el registro tras el append del historial

---

## Pendientes reales (en orden)

### 🔴 Pérdida de datos, en vivo
**No uses el botón "Editar" del panel de memoria.** Manda la categoría en singular
(`fact`) y `showEditModal` compara contra plural (`facts`): el modal abre vacío y al
guardar hace `PUT /api/memory/fact/{i}` con `value: ""`. El server lo acepta y **vacía
el registro**. (`ui/js/app.js` ~611 vs ~637). Añadir sí funciona.

### 🔴 La pestaña "🤖 Agente" renderiza en blanco
`renderMemory` empuja items planos para `user` y `agent_memory`, pero el bucle de
pintado solo acepta objetos con `.html`. La feature entera de v0.6.2 no se ve.

### 🟡 Contención
Sacar `python`/`pip`/`curl`/`find`/`git` de la whitelist, **o** asumir que
`/api/shell/run` es ejecución arbitraria y protegerlo como tal. La aprobación por
diff (ya implementada para el modo agente) es la mitigación real.

### 🟡 El servidor es síncrono disfrazado de async
Handlers `async def` con `requests.post()` bloqueante dentro (timeout 120s). Un chat
congela el servidor entero. `checkHealth` cada 30s consulta los 3 backends en serie.
Arreglo: `httpx.AsyncClient` (ya instalado).

### 🟡 Calidad de planificación del modelo
Con el cableado arreglado, queda el problema REAL: omnicoder-9b a veces vuelve a
proponer un paso que ya completó, aunque el historial dice que salió bien. Esto sí es
prompt engineering / gramática restringida. **Es lo que hay que pasarle a KORIAN**,
con el diagnóstico corregido.

### 🟢 Menores
- `POST /api/daily-log` no existe → 405 desde la UI
- `server.py` reporta `version="0.4.0"`; `index.html` dice "v0.2" en un sitio
- `data/agent_state.json` está trackeado y se reescribe en cada run → repo siempre sucio
- `eval()` en `core/agent.py` sobre contenido derivado de mensajes de usuario
- `ollama_cloud` no manda API key: los 12 modelos cloud del selector no deberían funcionar
- `shlex.split(posix=False)` conserva las comillas: `git commit -m "x"` recibe `"x"` con comillas
- `/api/agent/plan` + `/api/agent/execute` siguen siendo código muerto (la UI usa `/run`)

---

## Decisión de arquitectura tomada hoy

Se evaluó matar `/api/agent/run` y quedarse con `plan`+`execute` (que ya tenían
confirmación por paso). **Se descartó:** `/api/agent/plan` llama al modelo UNA sola vez
y devuelve todos los steps de golpe — el modelo planifica a ciegas, sin ver ningún
resultado. Eso cambia iteración por confirmación, y la iteración es lo que hace agente
a un agente.

La solución adoptada —loop pausable— conserva las dos: itera Y pide permiso por paso.
Es el patrón de Claude Code.
