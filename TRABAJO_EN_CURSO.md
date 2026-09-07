# Gauntlet Loop · 7 de septiembre de 2026

**Página viva de progreso.** El protocolo pide una, y ésta es. Se actualiza mientras
se trabaja; Alfa la abre cuando quiera sin interrumpir.

Protocolo completo, con los prompts originales verbatim: memoria de Celestia
`protocolo-gauntlet-loop`. Fuente: somethingbig.ai/gauntlet-loop.

---

## El meta-prompt, relleno con nuestra meta

> **I want to run a Gauntlet Loop for this goal:**
>
> Que VIOLETA sea un agente local que **termina tareas reales de principio a fin
> sin mentir sobre el resultado**, y que la persona que la usa entienda en todo
> momento qué hizo, qué tocó y por qué — al nivel de Claude Code, OpenCode o Pi
> Agent, corriendo en una RTX 4060 Ti de 8 GB sin conexión ni cuota.

> **Possible references or quality bars:**
>
> Claude Code (el propio Claude Code de Alfa), OpenCode, Pi Agent. Para la
> interfaz: Notion (paneles y vistas), Wave AI (bloques móviles). SPEC.md §2 y §9.

### El listón elegido, en una frase

**Para cada tarea agéntica, el listón es el artefacto que produce Claude Code con el
mismo encargo, comparado a ciegas con el de Violeta; para la interfaz, capturas
reales de Notion y de Claude Code; y para todo, la suite en verde y las reglas del
SPEC §2, que ningún constructor puede relajar.**

Por qué sirve: es inspeccionable (dos archivos, dos capturas, un comando que corre o
no), lo puedo producir yo misma como referencia, y es exactamente lo que Alfa lleva
semanas citando como "cosas parecidas a Claude Code". No es alcanzable en 8 GB —y
tampoco hace falta que lo sea: da dirección y evita parar en "bastante bien para
ser IA".

### El prompt corto (estilo Matt, adaptado)

> Haz que Violeta termine tareas agénticas reales de principio a fin y cuente la
> verdad sobre el resultado, al nivel de Claude Code en la misma tarea. Divide el
> trabajo en las piezas más pequeñas que se puedan mejorar y juzgar por separado.
> Para cada pieza, construye y después haz que un crítico con contexto limpio
> —que no ha visto tus razones— ejecute el artefacto de verdad (la app corriendo,
> el endpoint, la suite, el navegador) y lo compare a ciegas con el listón. Si
> pierde, que nombre el mayor hueco y vuelve a la pieza. Las reglas del SPEC §2
> son parte del listón, no se negocian. Mantén esta página viva. Sigue hasta que
> la aceptación pase y la suite esté en verde, o hasta que Alfa pare.

**Dos cosas que NO están en el prompt de Matt y sí en el nuestro, a propósito:**
sin `ultracode` (este mes no hay presupuesto, y las rondas se pagan en minutos de
GPU local), y con condición de parada escrita (una aceptación que pasa), porque un
producto con fecha de venta no puede depender de que alguien esté "wowed".

---

## Las piezas de hoy, cada una con su listón

Matt dice «no prescribas la descomposición». Aquí sí la escribo, porque no es un
juego de juguete: estas piezas ya estaban en PENDIENTE.md e IDEAS.md con sus motivos.
Lo que el Gauntlet añade es **el crítico fresco que ejecuta**, en cada una.

| | Pieza | Listón (lo que el crítico ejecuta) | Estado |
|---|---|---|---|
| 0 | **Despertar a Violeta y pasada crítica sobre lo de anoche** | Un crítico fresco abre la app, recorre las 4 vistas, pulsa los botones nuevos, y busca lo que yo no vi a medianoche | ⬜ |
| 1 | **Que se conozca a sí misma** (`core/autoconocimiento.py`) | Preguntarle "¿qué botones tienes?" y "¿cuántas dependencias usas?" → responde con lo REAL, generado del código. Anoche dijo 9 dependencias nuevas y 13 botones que ya tiene | ⬜ |
| 2 | **El crítico dentro de Violeta** (SPEC §6, verificación que EJECUTA) | Pedirle el Snake → antes de decir "hecho", una llamada aparte con contexto limpio ejecuta el archivo y juzga. Si no abre, no dice "hecho" | ⬜ |
| 3 | **Registro de herramientas completo** (SPEC §5.1) | 28 de 28 en la tabla; `grep python_run` en agent_mode.py da 1, no 5; la suite en verde | ⬜ |
| 4 | **Bus de eventos** (SPEC §5.2) | Una tarea terminada deja una línea en la bitácora sin que nadie la escriba | ⬜ |
| 5 | **Bitácora como vista** | Botón en el panel izquierdo; se lee lo que la pieza 4 escribió | ⬜ |
| 6 | **A/B a ciegas: Snake de Violeta vs Snake de Claude Code** | Los dos archivos servidos, un crítico fresco sin saber cuál es cuál, dice cuál gana y por qué. Es la primera medida real de la distancia al listón | ⬜ |
| 7 | **Medir los tres modelos de llama.cpp** | `medir_modelo.py` aprende llama.cpp; el Laboratorio deja de decir "sin medir" | ⬜ |
| 8 | **Suavizado de la ola** | Pasada fresca: nombres, docs, IDEAS/PENDIENTE al día, etiqueta | ⬜ |

Orden de valor: 0 → 1 → 2 → 6 → 3 → 4 → 5 → 7 → 8. La pieza 6 va antes que la 3
porque **mide**: sin saber cuánto le falta a Violeta frente al listón, el resto es
optimizar a ciegas.

---

## Ronda a ronda

*(se rellena mientras se trabaja: pieza, ronda, veredicto del crítico, hueco, arreglo)*

