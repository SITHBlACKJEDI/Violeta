# Architecture Delta · Violeta → Agent Core + Dimensión V + Gauntlet

**Fecha:** 17 de septiembre de 2026 · **Autora:** Celestia · **Para:** Alfa y Korian
**Responde a:** la Directiva Maestra de Korian, §72 («antes de tocar código, un
Architecture Delta») · **Se apoya en:** la spec aprobada
`2026-09-17-dimension-v-nucleo-agente.md` y el plan `2026-09-17-gauntlet-m0-m1.md`

Todo lo de abajo está **leído del código**, no recordado. Cifras de hoy: 1.213
pruebas en verde, 127 endpoints, 40 herramientas, 74 botones, seis dependencias.

## 1. Qué existe (y ya soporta los conceptos de la directiva)

| concepto de la directiva | dónde vive hoy | estado |
|---|---|---|
| Agent loop pausable por paso, permiso por herramienta | `core/agent_mode.run_agent_loop` (pausa con `needs_confirm`, reanuda con `history` + `approved_step`) | hecho |
| Step memory / estado en disco | `data/agent_state.json`: historial por instrucción, `agent_memory` (archivos leídos/editados, decisiones, bugs, tareas abiertas) | hecho, sin contrato formal |
| Loop detection | `_huella(accion, args)`: el mismo paso con los mismos argumentos **no se ejecuta** y se avisa | hecho para «misma acción»; falta «sin cambios en disco» |
| Rollback | `core/versiones.py` + `/api/deshacer` (versión antes de cada escritura) | hecho por archivo; falta por tarea (git) |
| Task con estados | `core/tareas.py`: `pila · por_hacer · en_curso · en_revision · hecha`, etiquetas, prioridad, nota | hecho para tareas humanas; sin `intento`, `evidencia`, `checkpoint`, `dependencias` |
| Observabilidad | `campo.jsonl` (modelo, backend, modo chat/agente, primer token, total, razonados, tokens, tok/s, vacía, parado, etiqueta) | hecho; le faltan las columnas de ejecución/tests/autonomía |
| Sandbox | `core/filesystem.raices()` ← `data/carpetas.json` (opción C: por usuario, editable, avisa en vez de vetar); `shell.py` con lista blanca y `cwd` confinado | hecho **global**; falta por corrida |
| Experience memory | `core/cerebro_wiki.py` con `wiki/casos/` y **cita obligatoria** (`[^n]`) | estructura hecha (paso 1/4); falta que el modelo escriba |
| Capability registry | `core/autoconocimiento.py` (ficha generada del código), `herramientas_todas()`, habilidades (`data/skills/*.md`), `/api/motores`, `/api/modelos/estado` | hecho como lectura; sin `probada / última_prueba / salud` |
| Verificación | `core/verificar.py` (existe; alcance por revisar antes de reutilizar) + `shell_run`/`python_run` con rastro | parcial |
| Constitución | 9 «reglas que no negocia» en `SPEC.md`, inyectadas al prompt por `autoconocimiento` | hecho para el chat; no existe la de corridas |
| Reposo, un modelo a la vez, presupuesto de razonar | `core/reposo.py`, `core/exclusivo.py`, `reasoning-budget` en el preset, `core/ajustes.py` + Config › Motor | hecho hoy |
| Vistas del centro con × | `ui/js/vistas.js`: `VISTAS = {chat, biblioteca, tablero, laboratorio, memoria}`, botones `.btn-vista[data-vista]`, las × vuelven al chat, Esc vuelve al chat | hecho: **Dimensión V y Cerebro entran por aquí**, no como otra aplicación |

## 2. Qué falta

1. **La unidad TAREA como contrato** (id, objetivo de una frase, estado, intento, evidencia, checkpoint, dependencias) — no existe.
2. **Verificador que produce evidencia** (código de salida, conteos, diff, humo) y decide `verificada` — no existe.
3. **Checkpoint por tarea** (commit en el git del workspace + registro) — no existe.
4. **Raíz de sandbox por corrida** (por hilo) y **lista blanca de herramientas por corrida** — no existen.
5. **Límites por corrida** (tiempo, tareas, intentos, pasos, red) — no existen.
6. **Orquestador** (plan → tarea → ejecutar → verificar → checkpoint → reintento → informe) — no existe.
7. **Constitución de corridas** de sólo lectura — no existe.
8. **Vista Dimensión V** (manifiesto, Live Run, evidencia, informe, ×) y **vista Cerebro** — no existen.
9. Crítico con contexto limpio y herramientas de sólo lectura — no existe (M3).
10. Experiencia escrita desde la evidencia; registro de capacidades con `probada` — no existen (M4).
11. Context graph (tipo Graft) — no existe; sólo la tarea del tablero y `cerebro_wiki` como base.

## 3. Qué reutilizamos, sin duplicar

- `run_agent_loop` **es** el ejecutor de cada tarea (con `auto_confirm=True` dentro del workspace). No hay segundo bucle.
- `core/tareas.py` **es** el almacén visible: las tareas de una corrida llevan etiqueta `gauntlet:<id>` y el tablero general las oculta.
- `campo.jsonl` **es** la observabilidad: se le añaden filas `modo=gauntlet` con las columnas que ya tiene; las nuevas (tool calls, tests antes/después) entran como columnas nuevas de `COLUMNAS`, no como otro archivo.
- `cerebro_wiki` **es** la memoria de experiencia: una Experiencia es una página de `wiki/casos/` con sus citas a `evidencia/`.
- `vistas.js` **es** el mecanismo de paneles: Dimensión V y Cerebro son dos entradas más en `VISTAS`, dos botones `.btn-vista`, dos fondos con su ×.
- `versiones.py` sigue cubriendo el deshacer por archivo; el checkpoint por tarea es git **del workspace**, nunca del repo de Violeta.

## 4. Qué modificaremos (mínimo) y qué crearemos

| archivo | cambio |
|---|---|
| `core/filesystem.py` | `fijar_corrida(raiz)` / `soltar_corrida()` por hilo; `raices()` las respeta |
| `core/agent_mode.py` | `run_agent_loop(..., herramientas_permitidas, sistema_extra)`; `build_tools_block(..., herramientas)`; `execute_step(..., permitidas)` |
| `server.py` | `POST/GET /api/gauntlet`, `GET /api/gauntlet/{id}`, `POST /api/gauntlet/{id}/parar`; `GET /api/cerebro_wiki` (lectura) |
| `ui/index.html`, `ui/js/vistas.js`, `ui/js/app.js`, `ui/js/tareas.js` | botones DIMENSION V y CEREBRO bajo Memoria; fondos `dv-fondo` y `cw-fondo`; comandos `/gauntlet`; filtro `gauntlet:` |
| **crear** `core/gauntlet_contrato.py`, `core/gauntlet_fronteras.py`, `core/gauntlet_verificar.py`, `core/gauntlet.py`, `ui/js/dimensionv.js`, `ui/js/cerebro_vista.js` | los cuatro módulos del plan + las dos vistas |

## 5. Los contratos (los cinco de Korian, con los nombres de la spec)

`Manifiesto` (GauntletManifest) · `Tarea` (TaskState) · `Evidencia` (EvidenceRecord) ·
`Experiencia` (ExperienceRecord, como página del cerebro) · **`Checkpoint`**: en la
spec era un campo de `Tarea` (`checkpoint: <hash>`); por §14 de la directiva se
añade además `checkpoints/T003.json` con `{tarea, estado, cuando, archivos,
tests, git, evidencia, siguiente, reversible}` — es barato y hace que una caída
a las 3:17 se reanude desde el último válido. Ejemplos completos en la spec §5.

## 6. Dónde la directiva contradice lo decidido o lo real — propuesta · problema · alternativa · razón

1. **Workspace en `ESCARLATIA/gauntlets/G001/`** (§18) · *Problema:* dentro del
   repo de Violeta, «producción prohibida» pasa a ser una regla que el modelo
   debe respetar en vez de una imposibilidad. *Alternativa (decidida por Alfa):*
   `C:\AI\GAUNTLETS\` fuera del repo; `workspace_valido()` rechaza cualquier
   ruta bajo la carpeta de Violeta. *Razón:* la frontera más importante tiene
   que ser física.
2. **Gauntlet Zero = «crear el segundo cerebro»** (§7, §18, §60) · *Problema:*
   tocar algo que Violeta usa de verdad en el primer experimento mezcla
   «capacidad del agente» con «infraestructura nuestra», justo lo que Korian
   pedía separar en su primera parte. *Alternativa (decidida por Alfa):* Zero es
   una app CRUD desechable, 30 min → 2 h; el segundo cerebro es **G001**, después.
3. **Diez estados de tarea** (§9) frente a los seis de la spec · *Problema:*
   `READY`/`BLOCKED`/`RETRYING`/`SKIPPED` presuponen grafo y escalado humano,
   que no hay en M1. *Alternativa:* seis ahora (`pendiente · en_curso ·
   verificando · verificada · fallida · abandonada`), con `dependencias: []` ya
   en el contrato para que el grafo entre sin migrar datos, y `bloqueada` en
   M3 con la escalada humana. *Razón:* un estado que nada produce ni consume
   es un estado que se desincroniza.
4. **Dos modelos, constructor y crítico, «más adelante»** (§60) · Coincidimos:
   mismo modelo, prompts, contexto y permisos distintos. *Precisión:* en esta
   máquina no es una etapa, es una restricción física (un modelo cargado).
5. **`checkpoint/` como carpeta de JSON** (§14) · Se adopta **además** del
   commit (ver §5 arriba). No en lugar de: el commit es lo que permite `git
   revert`.
6. **Autonomy levels** (§6) · Se adopta el vocabulario (`observar · asistir ·
   ejecutar · autónomo · gauntlet`) como campo del manifiesto; en v0.1 sólo
   `gauntlet`, con confirmación explícita al pulsar INICIAR.

Todo lo demás de la directiva (loop/stall detection, budgets, escalada humana,
Live Run, informe final, experiencia, registro de capacidades, VioletaBench,
terminal, voz, sonidos, reloj, proyectos, navegador, proveedores, context
graph) **entra al tablero** con su prioridad P0/P1/P2, y se construye por
fases con evidencia, no de una vez.

## 7. Riesgos

- **RAM**: 0,2–1,3 GB disponibles con Ornith cargado y el escritorio abierto; una corrida nocturna necesita el navegador de Alfa cerrado y ningún otro modelo. Se comprueba al arrancar (`/api/reposo`), y se aborta si hay menos de 2 GB.
- **Primer token 55–65 s**: un ciclo de tarea son 6–10 pasos, no 30. M0 mide antes de fijar `max_pasos_por_intento`.
- **Eco del historial** en el prompt: cada tarea se construye limpia, sin la sesión de chat (`sistema_extra`, no conversación).
- **Qwen3.8 Flash Next** se quedó pensando sin responder en la prueba de Alfa: queda `experimental`, fuera del camino crítico, registrado en el tablero.
- **Git en el workspace**: `git` está en la lista blanca del shell y en la máquina; si un workspace lo pierde, `asegurar_git` lo recrea.

## 8. Pruebas que existen / que faltan

- Existen: 1.213, incluidas las del bucle pausable, permisos, reposo, un modelo a la vez, techos configurables, ficha sin cargar, humo contra la aplicación viva.
- Faltan (todas escritas **antes** del código, en el plan): contrato (13), fronteras (11), raíz por hilo y lista blanca (7), verificador y checkpoint (11), orquestador con router falso (10), API y terminal (7), más la vista Dimensión V y la vista Cerebro (texto y endpoints).

## 9. Orden de ejecución

Plan `2026-09-17-gauntlet-m0-m1.md`: Tareas 1→7 no necesitan modelo (router
falso) y se hacen ya; Tarea 8 (humo/checklist); **8b vista Dimensión V y 8c
vista Cerebro v0.1** (añadidas por la directiva y el dibujo de Alfa); Tarea 9
(M0, medir con Ornith, máquina libre); Tarea 10 (Gauntlet Zero, 30 min).
Después: M3 (crítico, escalada, Live Run completo), M4 (experiencia,
capacidades), y el resto del tablero por prioridad.
