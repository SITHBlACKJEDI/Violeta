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

**Pieza 0 · despertar + crítico fresco** — construido: Violeta despierta (2.6.0),
llama.cpp con los tres modelos listos. Crítico fresco lanzado como subagente con
contexto limpio: meta, listón, reglas del SPEC y la URL; sin mi historial.

**Veredicto (ronda 1): gana el listón.** 21 minutos, 72 acciones sobre la app
corriendo, cero errores de consola. Diez huecos con evidencia, los dos graves son
regresiones mías de anoche:

| # | Hueco | Estado |
|---|---|---|
| 1 | Biblioteca y Tablero se abren **vacíos** (mi `stopImmediatePropagation` cortó también la carga) | 🔨 arreglado, pendiente de verificar |
| 2 | Terminal «pantalla completa» **74 px fuera**; el `−140` a mano eran 174 reales | 🔨 arreglado midiendo, pendiente de verificar |
| 3 | Tipografías desde Google: viola SPEC §2 «todo local» | ⬜ decisión de Alfa: empaquetar ~500 KB de fuentes o ir a fuentes del sistema |
| 4 | Laboratorio: columna «VRAM» era RAM+VRAM de `ollama ps` | 🔨 rotulada «ocupa» |
| 5 | Contexto: botón dice 32.768, selector marca «Media 8.192» | ⬜ |
| 6 | Historial del agente: `steps: 0` haga o no haga | ⬜ investigar |
| 7 | 32 ids duplicados en `index.html` (dos copias divergentes de las modales; anterior a mí) | ⬜ |
| 8 | Config no cierra con Escape ni clic fuera | ⬜ |
| 9 | Dos versiones: health 2.6.0, estáticos 2.27.0-… | 🔨 una sola fuente |
| 10 | La lista de chats no refresca la fecha tras escribir | ⬜ |

Lo que el crítico confirmó que funciona (y no se toca): vistas en sitio, historial
plegable, copiar tabla/código/respuesta con clic real, colores del código, avatar
centrado **y escalando con el panel**, tercio y mitad exactos, rótulos de estado
coherentes, 5 dependencias, cero desbordes.

**Pieza 1 · que se conozca a sí misma** — construido y **cerrado** (`702db0d`).
`core/autoconocimiento.py` lee del repo: 5 dependencias, 71 botones con rótulo,
4 vistas, 103 endpoints, 29 herramientas, 9 reglas, carpetas reales. Ficha corta
de ~260 tokens en el system del chat, antes de lo variable (cacheable); detalle
detrás de la herramienta `violeta_que_tengo`. 22 pruebas atan ficha y realidad.
Hueco encontrado por el camino: una prueba de la gramática GBNF exigía «exactamente
AGENT_TOOLS» y habría dejado la herramienta nueva descrita en el prompt y
prohibida por la gramática. Ahora exige que gramática y prompt lean la misma lista.
*Listón (preguntarle a Violeta con el modelo real): pendiente de reiniciar el
servidor, que no puedo tocar mientras el crítico fresco inspecciona.*

**Pieza 2 · el crítico dentro de Violeta** — construido (`código en el commit
siguiente a 702db0d`). `core/verificar.py`: comprobación mecánica (existe /
compila / parsea / JS con `node --check`) + crítico con contexto limpio que no ve
el historial (probado). Se inserta antes de redactar; si no cumple, la respuesta
no puede decir «hecho». 22 pruebas. *Listón (el Snake por el bucle real con el
crítico encendido): pendiente, mismo motivo.*

**Pieza 6 · A/B a ciegas** — preparado: mi Snake de referencia escrito con la
misma instrucción (`C:/AI/gauntlet/serpiente_claude.html`, 8,6 KB); los dos
archivos copiados como `a.html` / `b.html` en orden aleatorio, con el mapa
guardado aparte y sin leerlo yo tampoco. La capa mecánica del crítico nuevo da
**ok** a los dos. *El juicio a ciegas necesita el navegador, que está ocupado por
el crítico fresco de la pieza 0.*

**Pieza 3 · registro de herramientas** — lote 2 **cerrado**: biblioteca, tablero,
bitácora, avisos, habilidades (8 → 17 de 25). Los 61 tests que fijan sus textos
pasan sin tocarlos; el bloque sigue en 29 y el orden se conserva. Quedan 9: web ×6,
shell_run, python_run, mcp_servidores. Las ramas muertas se borran cuando entren
las 25.


---

## Tanda del 7 de septiembre, tarde · las tres capturas de Alfa

Alfa mandó tres cosas: una captura de Jira, una de su Celestia anterior y la
transcripción entera de una sesión suya en modo agente. De cada una salió una
pieza, y de la tercera salió una decisión que no me toca a mí.

**El Tablero, por columnas.** Cinco estados con nombre en español (Pila, Por
hacer, En curso, En revisión, Hechas), arrastrando entre ellos. `estado` manda
y `hecha` es su sombra, así que las cinco tareas que ya existían entraron solas
en «Por hacer» sin script de migración y sin tocar ni un test.

**La Biblioteca, con pestañas y vista previa.** Links, Código y Notas siempre a
la vista aunque estén a cero — una pestaña que aparece y desaparece según lo
guardado no se aprende dónde está. Panel derecho con el contenido entero,
código coloreado y botón de copiar.

**El disco de Alfa, dentro de Violeta.** Pestaña «Disco» en el mismo panel. Las
raíces salen de `ALLOWED_ROOTS`, no de una lista escrita en la interfaz.
«Guardar en la biblioteca» convierte un archivo en un recurso de tipo `ruta`, y
eso es lo que hace que Violeta lo encuentre después: comprobado de punta a
punta con `biblio_buscar('serpiente')`. El botón de Windows lanza siempre
`explorer.exe` y nunca el archivo.

**Violeta no sabía la mitad de lo que tiene.** Su ficha se sacaba parseando
`index.html`, y el tablero por columnas, las pestañas y el explorador no ponen
ni un `<button>` ahí. Decía «4 vistas y 68 botones» sin saber que tiene un
explorador de disco. Ahora lee las cabeceras de `ui/js/*.js`: quince piezas con
su título, sacado del propio archivo.

**Dos cosas que la transcripción destapó y ya están arregladas.** El resumen de
`shell_run` tiraba `stderr`: Alfa vio `exit 129 · (sin salida)` para un comando
que había explicado el fallo en 1.250 bytes. Y todo el historial del agente
decía `steps: 0`, incluidas tandas de trece pasos, porque el endpoint del
terminal llamaba al guardado sin el contador.

**Una que no arreglo yo.** `python_run` y `shell_run` se saltan el sandbox de
la regla 3, y en la transcripción se ve al modelo darse cuenta y decirlo en voz
alta antes de rodearlo. Escrito en [PENDIENTE.md](PENDIENTE.md) con las tres
salidas, lo que cuesta cada una y mi recomendación. Es una decisión de producto
y la firma Alfa.

634 tests en verde.
