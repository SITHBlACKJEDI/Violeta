# STATUS — Escarlatia / Violeta

_Última actualización: 2026-08-28 · ZEL (Sonnet 5, sesión remota)_

Esta es la **única fuente de verdad** sobre el estado del proyecto. Toda sesión
(Jennia, Celestia, ZEL, KORIAN, o cualquier otra) la lee primero, y la
actualiza al cerrar un bloque de trabajo — nadie crea un `CHECKPOINT_<fecha>.md`
nuevo. El historial viejo vive en `docs/archive/` y no es fuente de verdad.

---

## Estado actual

Violeta es un agente de escritorio autoprogramable sobre Ollama/llama.cpp
local, con memoria persistente, modo agente iterativo (estilo Claude Code) y
un avatar procedural cyberpunk. Último tag: `v1.2.0-tests-aislados` (commit
`7a44a9e`), con un commit sin tag encima (`257f0b2`, saneamiento de datos
personales). 108/108 tests en verde (`python -m unittest discover -s tests`).

**Funciona hoy:**
- Chat con memoria persistente (usuarios, episodios, proyectos, preferencias,
  hechos, skills, diario de Violeta) — `core/memory.py`
- Modo agente iterativo pausable (`core/agent_mode.py`): planifica paso a
  paso, pide confirmación en lo destructivo, function calling nativo si el
  backend es llama.cpp
- Sandbox de filesystem (`C:\AI`, `C:\DISCOPLUTON`,
  `C:\Users\USUARIO\Documents`) y shell con whitelist, sin `shell=True`
- 3 backends: `ollama_local` (omnicoder-9b), `ollama_cloud`
  (deepseek-v4-flash), `llamacpp` — con fallback automático entre ellos
- Selectores de modelo separados para chat y para agente
- Avatar procedural wireframe cyberpunk con 5 estados, cableado a eventos
  reales del chat/agente

## En curso ahora mismo

_(Se borra la línea cuando se termina — así evitamos choques como el que
ya tuvimos hoy: dos sesiones commiteando sobre los mismos archivos sin
saberlo.)_

- **Celestia** (código): streaming SSE en `server.py`/`core/`/`ui/` para que
  Alfa vea los pasos del agente en vivo en vez de esperar 60-146s a ciegas.
  Después: `/undo` con `data/code_versions/`.
- **ZEL** (proyecto/docs): reorganización de documentación completada esta
  sesión (ver changelog). Pendiente: terminar el walkthrough de SSH con Alfa
  para que los repos personales (`SITHBlACKJEDI`) autentiquen sin tocar el
  git global de la empresa (`OscarEspinosa26`).

## Decisiones pendientes de Oscar

- **Autor de commits en repos personales**: hoy figura `OscarEspinosa26
  <oscar@example.com>` en el `.git/config` local de este repo (un placeholder
  que dejó una sesión anterior). Falta que Oscar diga qué nombre/email quiere
  como autor real en sus proyectos personales.
- **Visibilidad del repo**: es público en GitHub. Ya se sacaron del índice los
  backups de memoria con datos personales (commit `257f0b2`), pero siguen
  presentes en commits anteriores del historial hasta que se reescriba. Celestia
  recomendó ponerlo en privado como primer paso, antes de decidir si se
  reescribe el historial (`git filter-repo`/BFG).
- **Llave `id_ed25519_escarlatia`**: sin usar, parece un intento anterior de
  llave específica solo para este repo. Se puede borrar si Oscar confirma que
  no la necesita (una sola llave de cuenta, `id_ed25519_sithblackjedi`, alcanza
  para todos los repos personales).

## Próximos pasos (priorizados)

1. Registrar la llave `id_ed25519_sithblackjedi` en la cuenta GitHub personal
   (`SITHBlACKJEDI`) — paso manual de Oscar, luego ZEL apunta el remoto de
   este repo (y de GALAXIA-CODE) a `git@github-sith:...`
2. Streaming SSE del modo agente (Celestia)
3. Partir `ui/js/app.js` (1684 líneas) en módulos ES **antes** de habilitar
   que Violeta se edite a sí misma (Fase "autoprogramación" del `SPEC.md`) —
   ver deuda técnica abajo
4. `/undo` con `data/code_versions/` (Celestia)
5. Decidir privacidad del repo + eventual reescritura de historial

## Bugs conocidos / deuda técnica

- **`ui/js/app.js` (1684 líneas) y `ui/css/style.css` (1702 líneas) como
  archivos únicos.** Un `fs_edit` sobre un archivo de ese tamaño tiene mucha
  superficie para romper algo sin que se note — hay que partirlos en módulos
  por responsabilidad (chat, terminal-agente, panel-memoria, avatar) antes de
  que Violeta pueda autoeditarse.
- **`SPEC.md` describe una arquitectura que la implementación real ya
  superó** (SQLite + sqlite-vec, carpeta `models/`, router por palabras
  clave). Ver nota al pie del propio `SPEC.md`.
- **`requirements.txt` sin versiones fijadas** (`>=`). Razonable en desarrollo
  activo; fijar exacto antes de empaquetar con PyInstaller.
- **Repo público con historial que contuvo datos personales** — ver
  "Decisiones pendientes" arriba.

## Proyecto vecino: la FORJA ÉLFICA

Proyecto personal de Oscar, **fuera de este repo**: `C:\AI\FORJAELFICA`
(carta fundacional en `C:\AI\FORJAELFICA\FORJA.md`). Fusión de modelos con
MergeKit, enjambre de agentes y, más adelante, Perseia.

Toca a Violeta en un solo punto: el experimento **E4 (Enjambre)** — añadir el rol
_Inquisidor_ y el router del _Oráculo_ sobre `core/agent_mode.py`, sin frameworks
externos. Es el único código de la Forja que vive aquí; el diseño y los resultados
se anotan allá.

## Changelog corto

- 2026-08-28 · Jennia (Opus 5): abierta la FORJA ÉLFICA como proyecto aparte en
  `C:\AI\FORJAELFICA`, a partir del brainstorming de Oscar con AVA (Qwen) y
  KORIAN. Corrección clave: `mergekit-moe` no puede fusionar familias distintas
  (Qwen+Llama+Phi) — el "Frankenstein multi-familia" es un router de
  orquestación, no un merge de pesos.
- 2026-08-28 · ZEL (Sonnet 5): resuelto el enrutamiento GitHub personal/empresa
  para siempre — llave `id_ed25519_sithblackjedi` vieja quedó inservible
  (passphrase olvidado), se generó una nueva sin passphrase, registrada en
  `SITHBlACKJEDI`. Regla global en `~/.gitconfig` (`insteadOf` +
  `includeIf hasconfig:remote.*.url`) hace que cualquier repo con remoto
  `https://github.com/SITHBlACKJEDI/...` use SSH + identidad personal
  automáticamente, sin configurar nada por repo. `OscarEspinosa26` (global,
  empresa) no se tocó.

_(Se poda a las últimas ~10 entradas cuando alguien lo nota al cerrar sesión — sin ceremonia semanal.)_

- 2026-08-28 · ZEL (Sonnet 5): reorganización de documentación — creado este
  `STATUS.md`, archivados 18 documentos viejos a `docs/archive/`, renombrados
  6 tests de `test_bug_*` a nombres por comportamiento, cabecera de "esto es
  visión, no estado" en `SPEC.md`, limpieza del token de GitHub embebido en
  `.git/config` local.
- 2026-08-28 · Celestia (Opus 5): aislamiento de tests de datos reales de
  producción (`7a44a9e`), backups de memoria con datos personales sacados del
  índice de git (`257f0b2`).
- 2026-08-28 · avatar procedural wireframe cyberpunk integrado y cableado a
  eventos reales (`e7ddefe`, `061ee30`).
