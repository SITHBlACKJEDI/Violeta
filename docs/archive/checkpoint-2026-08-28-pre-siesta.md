# CHECKPOINT 2026-08-28 (pre-siesta) — Avatar procedural

**Momento**: Noche, antes de descansar
**Estado**: Avatar procedural cyberpunk integrado y cableado a eventos reales
**Quién lo hizo**: Jennia (Claude Code / minimax-m3, vía terminal)
**Servidor**: Apagado (puerto 8000 libre)

---

## Resumen ejecutivo

Sustituí la imagen `violeta-avatar.webp` por un **canvas procedural wireframe cyberpunk** con 5 estados que reaccionan a lo que de verdad pasa en la app: ya no es un GIF caro, es un indicador vivo.

Boceto consciente: queda reemplazable por un diseño más realista en el futuro, según pidió Alfa.

---

## Archivos tocados

| Archivo | Cambio |
|---|---|
| `ui/js/avatar.js` | Reescrito completo. IIFE con canvas 480x640, perfil paramétrico femenino joven, partículas, suelo perspectivo, barrido CRT, glitch RGB split, auto-apagado con pestaña oculta. API: `window.violetaAvatar.setEstado('reposo' \| 'pensando' \| 'hablando' \| 'ejecutando' \| 'error', msVolver?)` |
| `ui/index.html` | Bloque avatar sustituido por `<canvas id="avatar-canvas">` + `<b id="avatar-estado">EN REPOSO</b>` (sustituye al "ONLINE" fijo) |
| `ui/css/style.css` | Selectores viejos del avatar (`.avatar-wrapper`, `.avatar-image`, glow/scanline/vignette/particles) eliminados. `#avatar-canvas { display:block; width:200px; aspect-ratio:3/4; border-radius:16px; background:#04040a; border + glow igual al original }` |
| `ui/js/app.js` | Helper `avatarSet()` añadido + cableado en `sendMessage()` y `runAgentInstruction()` |

`ui/assets/violeta-avatar.webp` queda en disco pero ya no se carga desde el HTML.

---

## Cableado de los 5 estados

| Estado | Disparador | `ui/js/app.js` |
|---|---|---|
| `pensando` | enviar mensaje chat | `:371` |
| `pensando` | aprobar paso agente (chat) y reenviar | `:405` |
| `pensando` | iniciar instrucción CLI agente | `:1554` |
| `pensando` | aprobar paso CLI y lanzar siguiente leg | `:1595` |
| `hablando` (2500 ms) | respuesta final chat sin fallback | `:460` |
| `hablando` (2500 ms) | CLI agente terminó con `final_answer` | `:1575` |
| `ejecutando` | CLI agente pausó esperando OK (`needs_confirm`) — **no vuelve a reposo solo** | `:1587` |
| `error` (3000 ms) | chat `!resp.ok` con detail | `:389` |
| `error` (3000 ms) | chat `fallback_notice` presente | `:458` |
| `error` (3000 ms) | chat: catch de red | `:472` |
| `error` (3000 ms) | CLI: `data.error` del backend | `:1565` |
| `error` (3000 ms) | CLI: demasiadas confirmaciones seguidas | `:1600` |
| `error` (3000 ms) | CLI: catch de red | `:1603` |
| `reposo` | chat: cancelación de paso pendiente | `:427` |
| `reposo` | CLI: cancelación por usuario | `:1591` |
| `reposo` | CLI: terminó sin `final_answer` | `:1577` |

El IIFE ya hace auto-return a reposo cuando se le pasa `msVolver` (2500 hablando / 3000 error). `ejecutando` no recibe `msVolver` → se queda hasta que algo lo cambie.

---

## Commit y tag

- `e7ddefe Avatar: wireframe procedural cyberpunk + cableado a eventos reales`
- `v0.3-avatar-wireframe`

4 archivos, +258 / -134 líneas.

---

## Verificación

- `node --check ui/js/avatar.js` → OK
- `node --check ui/js/app.js` → OK
- `python -m unittest discover tests -v` → 108 tests, 1 falla preexistente
- **Falla preexistente**: `test_read_session.TestSessionIndexInPrompt.test_prompt_contains_real_session_ids`. **No la introduje yo** — viene del trabajo paralelo de la otra Jennia en `core/sessions.py` y `server.py`. Pertenece a otro bloque, no la toco.

---

## Lo que NO se hizo

- **Verificación visual real en navegador**: no tengo navegador embebido. El cableado está verificado por inspección y sintaxis; la prueba visual final es tuya al recargar.
- **No arreglé el test fallido de sesiones** — fuera de alcance del avatar, lo dejo para KORIAN/Celestia.
- **El .webp sigue en disco** — por si acaso. Si quieres borrarlo: `Remove-Item C:\AI\ESCARLATIA\ui\assets\violeta-avatar.webp`.

---

## Cómo retomar mañana

```powershell
cd C:\AI\ESCARLATIA
python app.py                       # o: uvicorn server:app --reload --port 8000
# luego en el navegador: http://localhost:8000  (Ctrl+F5 si no se refresca el JS)
```

Cosas sugeridas para cuando vuelvas:

1. **Mira el avatar en reposo** — debe respirar y parpadeo cada 3–7 s.
2. **Manda un mensaje** — pasa a "PENSANDO" violeta, luego "HABLANDO" rosa.
3. **Abre el CLI agente** (`>_` abajo derecha), escribe algo y verifica "EJECUTANDO" cyan mientras espera tu OK.
4. **Provoca un error**: apaga llama.cpp y usa el modelo de agente. Debería ponerse rojo 3 s.
5. **Minimiza la pestaña** — `document.hidden` true → cae a `setTimeout(300ms)`, no quema CPU.
6. **Decide si quieres borrar `violeta-avatar.webp`** o dejarlo por nostalgia.
7. **Cuando estés conforme**, revisar el test fallido de sesiones con la otra Jennia.

---

## Estado del repo al cerrar

```
M core/agent_mode.py, core/memory.py, core/personality.py, core/sessions.py, server.py
M tests/test_agent_*.py, test_*.py  (trabajo paralelo de la otra Jennia)
M ui/css/style.css, ui/index.html, ui/js/app.js, ui/js/avatar.js  (mío, en commit e7ddefe)
?? data/memory_before.json, tests/base.py  (untracked, trabajo paralelo)
```

Servidor: **apagado**.
Buenas noches, Alfa 💜
