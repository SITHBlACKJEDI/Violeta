# El cuaderno

**Todo lo que Alfa ha dicho que quiere para Violeta.** Nada se pierde aquí: si
una idea entra en este archivo, existe aunque tarde meses en programarse.

Cada idea lleva **de quién salió** y **en qué estado está**, porque «ya lo
hablamos» no es lo mismo que «ya está hecho», y confundir las dos cosas es como
se pierden los proyectos.

    ✅ hecho        🔨 en marcha      📋 planificado, con sitio en el roadmap
    🧊 en remojo    ❓ hay que decidir algo antes

Actualizado: 2026-09-07 (madrugada)

---

## 1 · El cerebro y los modelos

| | Idea | De | Estado |
|---|---|---|---|
| 1.1 | Que sepa qué modelo lleva puesto, en chat y en agente | Alfa | ✅ |
| 1.2 | Que note si cambias de modelo a mitad de sesión | Alfa | ✅ |
| 1.3 | Avisar cuando dos modelos no caben en la RAM a la vez | Celestia | ✅ |
| 1.4 | Qwen3.6-35B-A3B por defecto en el agente, cambiable | Alfa | ✅ |
| 1.5 | Interruptores de razonar / ver / herramientas, según lo que soporte | Alfa | ✅ |
| 1.6 | **Que Violeta cambie de modelo sola**, o cuando se lo pidas hablando | Alfa | 📋 #18 |
| 1.7 | **Detectar el hardware y sugerir modelos** que le vayan a esa máquina | Alfa | 📋 #16 |
| 1.8 | Un modelo pequeño incluido en la instalación, que ayude a configurar | Alfa | 📋 #17 |
| 1.9 | Poder usar APIs de pago (Anthropic, OpenAI, quien sea) si el usuario quiere | Alfa | 📋 |
| 1.10 | Máximo contexto (262K) solo para trabajo largo; documentarlo en el manual | Alfa | 📋 |
| 1.11 | Contar tokens de verdad, con tokenizador, no estimando por caracteres | Celestia | 📋 #5 |
| 1.12 | **Selector de longitud de contexto: básica / media / máxima** | Alfa | ✅ ver nota |
| 1.13 | Medir qué ventana le cabe a cada modelo en esta máquina y recordarlo | Celestia | ✅ |

> **Sobre 1.12, y hay que saberlo antes de programarlo:** los dos motores no
> lo cobran igual. En **Ollama** la ventana va en cada petición (`num_ctx`):
> cambiarla es gratis y se nota en el mensaje siguiente. En **llama.cpp** se
> fija al arrancar el servidor, así que cambiarla obliga a reescribir el
> preset y **reiniciar el motor: unos 10 segundos y el modelo se recarga.**
>
> O sea que el selector es viable, pero con dos comportamientos distintos y
> hay que decirlo en el botón. Y los tres niveles no son números redondos
> sino lo medido para cada par (modelo, máquina) — eso ya lo guarda
> `core/ficha.py`: básica = la rápida, máxima = la que aún cabe.

> **El principio de Alfa, y es el que define el producto:** que funcione con
> solo instalarla, gratis, en un ordenador normal. Lo de pago es una opción
> para quien la quiera, nunca un requisito. Esto decide el instalador, el
> modelo por defecto y a quién se le vende.

---

## 2 · Empoderar al modelo (la idea grande de Alfa)

> *«Un modelo que parece que falla en ciertas cosas no es que no pueda
> hacerlas, sino que le falta que lo configuremos, entrenemos, programemos,
> direccionemos y le demos todo lo que necesite para ser la mejor versión de
> sí mismo.»*

Tiene razón, y hay siete formas concretas de hacerlo. Cada una es programación
nuestra, no un modelo más grande.

| | Idea | Estado |
|---|---|---|
| 2.1 | **Que el arnés verifique, no el modelo.** Ejecutar lo construido, no leerlo | 📋 #9 |
| 2.2 | **Sacarle la aritmética.** Contar lo hace el código (ya hecho con `fs_list`) | ✅ |
| 2.3 | **Que consulte en vez de recordar.** El error de Flask fue memoria, no tontería: con la documentación delante no habría pasado | 📋 |
| 2.4 | **Segunda pasada.** Que revise su propio trabajo con ojos nuevos antes de entregar | 📋 #9 |
| 2.5 | **Gramática que le impida equivocarse de formato** (ya parcialmente) | 🔨 |
| 2.6 | **Enseñarle sus propios fallos.** La bitácora, metida en el prompt | 📋 |
| 2.7 | **Ejemplos de sus aciertos**, no de los de otro modelo | 🧊 |

---

## 3 · La interfaz: aspecto y personalización

| | Idea | De | Estado |
|---|---|---|---|
| 3.1 | **4 diseños alternativos** al actual, para comparar | Alfa | 🔨 hoy |
| 3.2 | **5 versiones de interfaz** para elegir la primaria | Alfa | 📋 |
| 3.3 | Estudio de gustos en aplicaciones agénticas, en internet | Alfa | 🧊 |
| 3.4 | **Selector de skins**, mínimo 5 completas | Alfa | 📋 |
| 3.5 | Personalizar colores, paneles, tipografía, grosor de líneas, separadores | Alfa | 📋 |
| 3.6 | **Que Violeta te cambie la skin ella misma**, con un cuestionario | Alfa | 📋 |
| 3.7 | Que los usuarios creen skins, las intercambien y **las vendan** | Alfa | 🧊 |
| 3.8 | Tamaño de letra y de paneles desde Config | Alfa | 📋 |
| 3.9 | Una columna, dos modos | Celestia | 📋 #12 |
| 3.10 | Pestañas de chat estilo navegador | Alfa | 📋 #13 |
| 3.11 | Reorganizar los tres paneles: izquierda navega, centro conversa, derecha vigila | Celestia | 📋 #14 |
| 3.12 | Bloques de código con color y botón de copiar | Celestia | ✅ |
| 3.16 | **Biblioteca y Tablero como panel o pestaña, no ventana emergente** | Alfa | ✅ |
| 3.17 | **Cinta de pestañas verticales en el lateral**, tipo separador de agenda | Alfa | 📋 la clave |
| 3.18 | **Poder ocultar el historial de chat** para dejar sitio a otras cosas | Alfa | ✅ |
| 3.19 | Botón de copiar la respuesta completa, en chat y en agente | Alfa | ✅ |
| 3.20 | Copiar por trozos: solo la tabla, solo el código, solo el `.md` | Alfa | ✅ tabla y código |
| 3.21 | Regenerar respuesta · Detener a mitad · Exportar la conversación | Violeta | 📋 |
| 3.22 | Explorador de archivos en árbol, dentro de la aplicación | Violeta | 📋 |
| 3.23 | Atajos de teclado y comandos rápidos guardados | Violeta | 📋 |
| 3.26 | **Laboratorio**: la curva medida de cada modelo en esta máquina | Celestia | ✅ |
| 3.27 | **Bitácora** como vista — ya la escribe y no hay dónde leerla | Celestia | 📋 la más barata |
| 3.28 | **Memoria** como vista, buscable y editable de verdad | Celestia | 📋 |
| 3.29 | **Habilidades** como vista — donde le enseñas algo nuevo | Celestia | 📋 |
| 3.30 | **Explorador de archivos** en árbol, con vista previa | Violeta | 📋 |
| 3.31 | El banco deja rastro de las 28 herramientas, no de 8 | Celestia | ✅ |
| 3.22 y 3.30 | **Explorador de archivos con vista previa** — hecho el 7 de sept., dentro del panel de la Biblioteca | Alfa · Violeta | ✅ |
| 3.32 | **Tablero por columnas con nombre**, arrastrando entre ellas | Alfa | ✅ |
| 3.33 | **Pestañas por tipo en la Biblioteca** y vista previa a la derecha | Alfa | ✅ |

### Qué otros botones, de verdad · respuesta del 7 de septiembre

Alfa: «revisa qué otros botones y opciones debería tener VIOLETA que sean de
utilidad». Aquí van, ordenados por **lo que cambia el día a día partido por lo
que cuesta**, y no por lo que luce en una demo. Las cinco primeras las
programaría en este orden.

| # | Botón | Qué resuelve HOY | Coste |
|---|-------|------------------|-------|
| 3.34 | **Detener** en modo agente | Ahora mismo una tanda de doce pasos no se puede parar. Si arranca mal, se mira hasta el final. Es el botón que más falta hace y no está | bajo |
| 3.35 | **Reanudar aquí** sobre un paso del Banco | Cuando el paso 7 de 12 falla, se repite la instrucción entera y se pagan otra vez seis pasos que ya salieron bien | medio |
| 3.36 | **Bitácora** como vista | Ya se escribe entera y no hay dónde leerla. La regla 6 dice «deja rastro»; el rastro existe y es invisible. Es la más barata de todas | muy bajo |
| 3.37 | **Fijar carpeta de trabajo** en la barra | Cada `$>` empieza en `C:/AI/ESCARLATIA` y el modelo gasta pasos buscando dónde está. Es el punto 6 de PENDIENTE visto desde la interfaz | bajo |
| 3.38 | **Rehacer con otro modelo** | La misma pregunta al modelo grande cuando el pequeño contesta flojo. Con tres modelos cargados en el router, es un clic | bajo |
| 3.39 | **Exportar la conversación** a `.md` | Lo que Violeta produce se queda dentro de Violeta. Un informe que no sale de la aplicación no es un informe | bajo |
| 3.40 | **Comparar dos respuestas** lado a lado | Es la mitad del Gauntlet dentro de la aplicación, y lo que convierte el Laboratorio en algo que decide y no solo mide | medio |
| 3.41 | **Plantillas de instrucción** | Alfa repite las mismas cinco frases. El Promptiador ya está a medio camino | bajo |
| 3.42 | **Deshacer lo que escribió el agente** | `core/filesystem.py` ya guarda versiones en cada escritura. Está el dato y falta el botón | bajo |
| 3.43 | **Adjuntar arrastrando** un archivo a la barra | Hoy hay que dar la ruta a mano, y el explorador nuevo ya sabe qué archivo se está mirando | bajo |

**Las tres que NO haría, y por qué.** Un botón de «modo rápido / modo listo»:
suena bien y en realidad es el selector de modelo con otro nombre, y con dos
nombres para lo mismo nadie sabe cuál manda. Un tablero de estadísticas de uso:
bonito, no cambia ninguna decisión. Y temas de color más allá de las pieles que
ya hay: eso es tiempo que no va a diciembre.

> **3.26, el Laboratorio, y por qué lo programé antes que los otros cinco:**
> es lo único de esta aplicación que ninguna otra tiene, y no porque sea
> difícil — es que nadie mide. Todas las apps de agentes locales te dejan
> elegir modelo y ventana a ciegas. Violeta carga el modelo, sube la ventana
> escalón a escalón, apunta la VRAM y los tokens por segundo, y guarda la
> curva bajo una huella de ESTA máquina. Ese trabajo estaba invisible en
> `data/fichas.json`. Ahora se ve, y se ve la diferencia que importa: **qué
> está medido y qué es una suposición.**

> **3.17 es la que ordena a las demás, y por eso está marcada.** Alfa lo vio
> mirando la pestaña minimizada de BANCO DE TRABAJO: si el lateral es una
> cinta de pestañas verticales, entonces 3.16 (biblioteca y tablero) deja de
> ser una ventana emergente y pasa a ser dos pestañas más, 3.18 (ocultar el
> historial) es plegar una, y el avatar tiene sitio. Una sola decisión de
> diseño resuelve cuatro ideas. Se programa esta primero.

### El avatar

| | Idea | Estado |
|---|---|---|
| 3.13 | Poder elegir la forma: átomo, molécula, figuras geométricas | 📋 |
| 3.14 | **Mascota virtual** — abre la aplicación a los niños | 📋 |
| 3.15 | Que Violeta te pregunte cuál prefieres | 📋 |
| 3.24 | **Que ocupe el ancho del panel derecho**, no una caja pequeña | ✅ |
| 3.25 | **Efectos según lo que hace**: responder, pensar, guardar, alegre, emocionada | 📋 |

> **3.25 está medio hecho y no se ve.** `ui/js/avatar.js` ya tiene cinco
> estados con su color, su giro y su nivel de caos —`reposo` (hoy «lista»),
> `pensando`, `hablando`, `ejecutando`, `error`— y el bucle del agente ya los
> emite. Lo que falta es sitio para que se aprecien (3.24) y estados nuevos
> para los ánimos: guardando, contenta, emocionada.

---

## 3B · La tanda del 7 de septiembre por la noche

Alfa mandó tres capturas del Claude Code de Marc y dos ideas propias, y pidió
lo de siempre: juicio, no entusiasmo. «Cuando las veamos hechas te diré qué me
gustó y qué no me gustó».

---

### 3.44 · Indicador de estado emocional de Violeta | Alfa | 🔶 sí, pero no inventado

**Lo que veo mal si se hace a la ligera.** Una emoción que sale de un contador
aleatorio o de una rueda de estados es una mentira, y Violeta entera está
construida sobre no mentir: la regla 4 dice «no inventa» y hoy lleva tres
arreglos de esta semana que salieron justo de ahí (el contador con denominador
supuesto, `exit 129 sin salida`, `steps: 0`). Un icono que diga «contenta» sin
que nada la haya puesto contenta es la misma familia de fallo, con carita.

**Lo que veo bien, y es que la mitad ya está construida.** Violeta tiene estado
real y medible que hoy no se enseña en ningún sitio:

| estado | de dónde sale, ya hoy |
|---|---|
| cargando | `core/motores.py` sabe si el modelo está subiendo |
| pensando | el evento `pensando` del bucle del agente |
| escribiendo | el streaming del chat |
| esperando permiso | `needs_confirm` |
| atascada | el bucle ya detecta que da vueltas (`test_agente_no_da_vueltas`) |
| sin sitio | el contador de contexto, ahora que dice la verdad |
| dormida | `core/reposo.py` |
| a oscuras | el motor no responde |

Ocho estados, todos derivados de algo que pasó. **Eso** es lo que yo pondría, y
lo llamaría estado y no emoción, aunque se pinte con el color y el pulso del
avatar. La diferencia no es de nombre: es que cada cara tiene una causa que se
puede señalar con el dedo.

**Y hay un premio.** El avatar ya está cableado a eventos reales. Darle ocho
estados con su color y su ritmo cuesta poco y arregla un problema que Alfa ya
ha tenido: «escribo y no pasa nada, y no sé por qué».

---

### 3.45 · El minipanel de pensamientos bajo el avatar | Alfa | 🔶 sí, pero de datos, no de humo

Alfa: «un pequeño minipanel muy elegante donde dé pequeños mensajes para el
usuario, como intercambiando pequeños pensamientos que se le ocurren de vez en
cuando, para tener una relación más íntima».

**El riesgo, dicho claro.** Pensamientos generados por el modelo cada pocos
minutos son llamadas al modelo cada pocos minutos, en una máquina donde la
primera respuesta tarda 45 segundos y el modelo del agente ocupa 20 GB. Iría a
competir con el trabajo de Alfa. Y un pensamiento pedido cuando no hay nada que
pensar es literalmente inventar: el modelo rellenará.

**Lo que hace la idea buena, y no es lo que parece.** Violeta ya SABE cosas que
no le cuenta a nadie:

- La **bitácora** se escribe entera y no hay dónde leerla. Ahí hay fallos de
  hoy que Alfa no ha visto.
- Las **fichas** tienen la curva medida de cada modelo en esta máquina.
- El **tablero** sabe qué lleva días sin moverse.
- El **Laboratorio** sabe que A-XMP dio un 22%.
- La **biblioteca** sabe qué guardó y no volvió a abrir.

Con eso, sin una sola llamada al modelo:

    «Llevas cuatro días sin tocar "Decidir si el repo pasa a privado".»
    «Ornith va un 22% más rápido desde que encendiste A-XMP en la BIOS.»
    «Hoy fallaron dos comandos. Están en la bitácora y no los has abierto.»
    «Esto que estás editando lo guardaste en la biblioteca el 2 de septiembre.»

Eso no es charla: es alguien que se fija. Y es más íntimo que un pensamiento
bonito, porque demuestra que ha estado mirando.

**Cómo lo haría.** Dos fuentes en el mismo panel, y se distinguen:

1. **Observaciones** (por defecto): plantillas sobre datos reales, coste cero,
   una cada pocos minutos y nunca la misma dos veces seguidas.
2. **Un pensamiento del modelo** (opcional, con interruptor): solo cuando hay
   una observación concreta que comentar, y aprovechando que el modelo ya está
   caliente por otra cosa. Nunca en frío, nunca sin material.

Con interruptor para apagarlo entero, porque un panel que habla solo mientras
intentas concentrarte es un panel que se odia a la semana.

---

### 3.46 · La barra de indicadores de Marc, filtrada | Alfa | 📋 lo bueno, sí

Lo que se lee en su captura, elemento por elemento:

    V | ● PR #407 | ▓▓▓░░░░ 9% | Model: Sonnet 5 | Gen: 59s  Idle: 12s
      | Speed: 0.3 tok/s | Tokens: 913.755 in / 3.956 out
    ?? auto mode on (shift+tab to cycle) · PR #407 · ← for agents

**Lo que le queda bien a Violeta y además le falta:**

| # | Indicador | Por qué sí, para ELLA |
|---|---|---|
| a | **Velocidad en vivo, tok/s** | Es el único número que dice al instante si el modelo se desbordó a la CPU. Violeta ya lo mide, pero solo en el Laboratorio y a posteriori. En vivo convierte «va lento hoy» en un dato |
| b | **Tokens de entrada / salida, del motor** | No es adorno: es el tokenizador que falta. Hoy el contador estima caracteres partido por cuatro; Ollama y llama.cpp devuelven `prompt_eval_count` y `eval_count`. Esto cierra el punto B5 del roadmap sin dependencias nuevas |
| c | **Cargando / pensando / escribiendo, con su reloj** | Su «Gen / Idle» partido como le sirve a Violeta. El dolor real de Alfa es la primera respuesta de 45 segundos: saber en cuál de las tres fases está es la diferencia entre «está roto» y «está subiendo 20 GB» |
| d | **La carpeta de trabajo** | Su equivalente honesto del «PR #407». Cada instrucción del terminal empieza en `C:/AI/ESCARLATIA` y hoy eso no se ve en ninguna parte, que es medio punto 6 de PENDIENTE |
| e | **RAM y VRAM libres** | Su límite más duro son 8 GB de tarjeta y 32 de sistema. El dato ya existe en el panel derecho («4 GB libres de 31,9»); en la barra se mira sin girar la cabeza |
| f | **Qué está haciendo ahora, en una línea** | El Banco condensado. «Leyendo server.py», «esperando permiso» |
| g | **Minutos de modelo en esta sesión** | Su versión del coste. No hay dinero que contar porque todo es local, pero el tiempo sí se gasta, y es el número que dice si un modelo merece la pena |

**Lo que NO copiaría, y por qué:**

- **PR y rama de git.** Claude Code vive dentro de un repositorio; Violeta es
  una aplicación de uso diario. Un indicador de PR estaría vacío el 95% del
  tiempo, y un hueco permanente en la barra enseña a no mirarla. Su equivalente
  útil es la carpeta de trabajo, que es la (d).
- **«shift+tab to cycle».** Una chuleta de teclado en la barra de estado es lo
  correcto en una aplicación de terminal. Violeta tiene ratón y botones a la
  vista; eso va en el tooltip, no ocupando sitio fijo.
- **«← for agents».** Violeta no tiene subagentes. Ponerlo sería prometer algo
  que no existe, que es el fallo que más veces hemos arreglado esta semana.

**Dónde va.** En la regla que ya existe debajo del promptiador, que hoy lleva
caracteres, palabras y contexto. Y con la misma división que el contador
aprendió hoy: en chat habla del modelo de chat, en el terminal del modelo del
agente.

---

### 3.47 · `/gauntlet` como comando | Alfa | 📋 sí, y con la forma que ya tiene Marc

De sus capturas, la sintaxis literal:

    /gauntlet <goal> [--mode gauntlet-lite|gauntlet|full-gauntlet]
                     [--reference <what to beat>]

    /gauntlet-status [status|board|render|verify|pause|resume|cancel
                      |approve <id>|override] [--run <id>]

**Lo que esa sintaxis dice, y es lo importante.** No es un botón: es un
proceso largo con estado, que se puede mirar, pausar, reanudar, cancelar y del
que hay que aprobar cosas. Eso encaja con lo que ya tiene Violeta —el tablero
para el estado, el Banco para el avance, `core/verificar.py` para el `verify`—
y explica por qué el modo Gauntlet no es «un botón» sino la pieza 6 de la cola.

Los tres niveles, traducidos a lo que significan aquí:

| nivel | qué hace | cuándo |
|---|---|---|
| **ligero** | una vuelta: construir, criticar, arreglar | algo pequeño y ya sabido |
| **normal** | vueltas hasta que el crítico no encuentre nada, con tope | el uso de todos los días |
| **completo** | además, dos construcciones distintas y A/B a ciegas | cuando importa de verdad |

Y `--referencia`, que es la mitad del método y la que se olvida: **el listón
tiene que ser concreto e inspeccionable**. «Mejor que el Snake de ayer» sirve;
«que quede bien» no. Sin referencia, el crítico se conforma.

Los comandos en español, y `estado` en vez de `status`:

    /gauntlet <objetivo> [--modo ligero|normal|completo] [--referencia <qué batir>]
    /gauntlet-estado [estado|tablero|ver|verificar|pausa|seguir|cancelar
                      |aprobar <id>|forzar] [--tanda <id>]

---

### 3.48 · La lista de comandos del terminal | Alfa | 📋 los cinco primeros

Hoy hay cinco: `/deshacer`, `/historial`, `/limpiar`, `/ayuda` y `/motor`. La
mecánica está bien hecha —una tabla de `{ayuda, run}` en `app.js`— así que
añadir uno cuesta muy poco. Los que faltan, por orden de lo que se usaría:

| comando | qué hace | por qué |
|---|---|---|
| `/parar` | corta la tanda en curso | Hoy NO hay forma de parar. Es el punto 2 de la cola |
| `/revisar [ruta]` | el `/review` que pide Alfa: lee, no toca, y da una lista de fallos con archivo y línea | Es lo que Violeta acaba de hacer con su propio código, a mano y bien. Convertirlo en comando lo hace repetible |
| `/probar` | corre la batería y resume | 647 pruebas y hoy hay que salir a una consola para verlas |
| `/carpeta <ruta>` | fija dónde trabaja | Cada instrucción empieza de cero. Con el explorador nuevo, además, ya se sabe qué carpeta se está mirando |
| `/contexto <n>` | la ventana, desde el terminal | El panel ya existe; esto es lo mismo sin soltar el teclado |
| `/modelo <nombre>` | cambia de cerebro | Está en el selector; desde aquí es un tirón menos |
| `/arreglar <qué falla>` | pega el error y que lo persiga | El caso más repetido de todos |
| `/explicar <archivo>` | qué hace esto y por qué | Para volver a un módulo de hace un mes |
| `/bitacora` | los fallos de hoy | Existen y no se leen |
| `/tareas` | el tablero sin cambiar de vista | Cuando estás en medio de algo |

Uno que **no** pondría: `/limpiar-todo` o cualquier cosa que borre sin
preguntar. La regla 2 es pedir permiso antes de romper, y un comando de una
palabra que destruye es la forma más fácil de romperla.

---

## 3C · La tanda del 8 de septiembre · Violeta se maneja a sí misma

Alfa mandó ocho ideas y una pregunta directa. Empiezo por la pregunta, porque
es la que decide la forma de todo lo demás.

---

### 3.49 · «¿Puede Violeta configurarse a sí misma?» | Alfa | ✅ sí, y ya está la primera

Alfa: «si por alguna razón el usuario quiera configurar esas rutas principales
debería poder en modo agente pedirle a Violeta misma, sin importar el modelo,
que le ayude a configurar las rutas... y ella debería poder hacerlo por el
usuario. Dime si esto es posible».

**Es posible, está hecha, y se llama `violeta_carpetas`.** Se le pide en modo
agente «cambia tus carpetas permitidas» y hace exactamente la coreografía que
Alfa describió: enseña la lista, pregunta cuáles quiere, las repite y pide
confirmación antes de tocar nada.

Dos decisiones dentro que parecen de menos y son las importantes:

**No adivina.** Sin ruta, devuelve la lista y pregunta. Un agente que elige por
ti dónde puede escribir es justo lo que no queremos, y pedir permiso no basta:
aprobar una acción cuyos argumentos se inventó el modelo es aprobar a ciegas.

**Los textos están escritos para que el modelo la ENCUENTRE.** El 7 de
septiembre se midió que, pidiéndole «qué tengo pendiente en el tablero», el
modelo usó `fs_list` tres veces en vez de `tareas_ver`, que existía y estaba
descrita. La descripción lleva las seis palabras que puede usar Alfa —rutas,
directorios, carpetas, sandbox, permisos, configurar— porque cualquiera de
ellas puede ser la que escriba.

---

### 3.50 · El índice maestro: que CUALQUIER modelo sepa todo lo que puede hacer | Alfa | 🔶 medio hecho, y el resto es medible

Alfa: «sin importar si cargo Qwen3.5 o Qwen3.6, sea Ollama o llama.cpp, o así
sea un modelo que luego salga nuevo, cualquier modelo fácilmente debería
adquirir un índice maestro de funciones, botones, habilidades, cualidades,
comandos, y ser consciente de todo lo que puede hacer la aplicación».

**La mitad existe y funciona.** `core/autoconocimiento.py` lee el repositorio
en el momento y saca las dependencias, los botones con su rótulo, las vistas,
los endpoints, las herramientas, las reglas y las piezas de interfaz. No hay
nada escrito a mano: si mañana añadimos un panel, aparece solo. La ficha corta
(~260 tokens) va en el prompt de todos los modelos, y el detalle está detrás de
`violeta_que_tengo`. Eso ya es independiente del modelo, que es lo que Alfa
pide.

**La otra mitad es el problema de verdad, y no es «saber»: es ENCONTRAR.** Está
medido y es incómodo: el modelo tenía `tareas_ver` en su prompt y se fue a
listar carpetas. Saber que una herramienta existe y elegirla en el momento
justo son dos cosas distintas, y la segunda no se arregla escribiendo más
prompt. Tres cosas que sí la mueven, por orden de coste:

| # | Qué | Por qué |
|---|---|---|
| 1 | **Gramática GBNF también en el chat** | En modo agente el modelo acierta porque la gramática le obliga a elegir de la lista. En chat no hay gramática y es una lotería. Esto es lo que más cambia por lo que menos cuesta |
| 2 | **Las descripciones con las palabras de Alfa** | «Pendiente», «apuntar», «rutas», «configurar». Hoy varias dicen lo que la herramienta ES y no lo que Alfa PIDE |
| 3 | **Un índice buscable, no una lista** | Con 27 herramientas la lista entera cabe en el prompt. Con 60 no, y entonces hace falta que el modelo pueda preguntar «¿qué tienes para X?» antes de elegir. Es la puerta a lo demás y no hace falta todavía |

Y una medida que hay que tomar antes de tocar nada: **cuántas veces de diez
elige bien**. Sin ese número, cualquier cambio en las descripciones es fe.

---

### 3.51 · Violeta maneja TODA la aplicación por el usuario | Alfa | 🔶 el patrón está, faltan las herramientas

Alfa: «que si el Usuario le pide que haga algo con la Biblioteca Violeta lo
pueda hacer, que si el Usuario quiere hacer algo en el laboratorio Violeta lo
pueda hacer por él, y así con el Tablero, con la memoria persistente, con el
historial de chats y con todo el resto».

**Esto ya no es una idea: es un patrón que se repite y conviene verlo así.**
Cada panel de Violeta necesita las mismas cinco cosas, y hoy están a medias:

| panel | ver | crear | editar | borrar | actuar |
|---|---|---|---|---|---|
| Biblioteca | ✅ | ✅ | ⬜ | ⬜ | — |
| Tablero | ✅ | ✅ | ⬜ | ⬜ | ⬜ tomar y ejecutar |
| Laboratorio | ⬜ | — | — | — | ⬜ medir un modelo |
| Memoria | ✅ | ✅ | 🔶 | ⬜ | — |
| Historial | ⬜ | — | — | ⬜ | ⬜ retomar una sesión |
| Carpetas | ✅ | ✅ | — | ✅ | — |
| Contexto | ⬜ | — | ✅ | — | — |

Cinco huecos en una fila se arreglan uno a uno; una tabla con veinte se
arregla con un patrón. Lo que propongo: una clase base para «herramienta que
maneja un panel», con las cinco acciones y el permiso ya puesto, de modo que
añadir el Laboratorio o el Historial sea rellenar cuatro métodos y no escribir
otra herramienta desde cero. Es exactamente lo que ya hicimos con
`core/herramientas/base.py` para las 27 de hoy, y funcionó.

**Con una regla que no negocio: las de leer no piden permiso, las de escribir
sí, y las de borrar enseñan qué se va a borrar antes.** «Violeta, limpia mi
tablero» no puede ser un clic.

---

### 3.52 · Que Violeta se programe a sí misma | Alfa | 🧊 no todavía, y el orden importa

Alfa: «sé que va a ser difícil que logremos que llegue a tener funciones
avanzadas de autoprogramarse... que Violeta pueda programar dentro de su propia
aplicación cualquier panel nuevo que el usuario quiera agregar».

**Lo digo claro: hoy no, y no por falta de ambición.** Ya se midió lo que pasa
cuando escribe código sin verificar: el 2 de septiembre dijo que había escrito
el Snake y no existía el archivo. Por eso está `core/verificar.py`. Un agente
que se edita a sí misma con esa tasa de acierto se rompe y se lleva por delante
la única cosa que podría arreglarla.

**Pero el camino tiene un orden, y las tres primeras están hechas o casi.** No
es un salto, son seis peldaños:

1. **Se lee a sí misma.** ✅ `autoconocimiento.py`.
2. **Se configura a sí misma.** ✅ hoy, con las carpetas. Y la clave está en
   que fue con datos, no con código.
3. **Verifica lo que escribe.** 🔶 `verificar.py` comprueba que existe, que
   compila y que el JS pasa `node --check`. Falta ejecutarlo.
4. **Se prueba a sí misma.** ⬜ que pueda correr los 668 tests y leer el
   resultado. Es el peldaño que convierte «he cambiado algo» en «he cambiado
   algo y sigue funcionando».
5. **Se deshace a sí misma.** 🔶 `filesystem.py` ya guarda versión en cada
   escritura; falta que ELLA pueda volver atrás sola cuando la prueba falla.
6. **Escribe una pieza nueva.** ⬜ y entonces sí, y con red.

El 4 y el 5 son los que faltan de verdad, y son mucho más baratos que el 6.
Con esos dos puestos, «Violeta se programa» deja de ser un salto de fe y se
convierte en un bucle que se puede dejar corriendo: escribe, prueba, si falla
deshace y lo cuenta. Ese bucle es el Gauntlet, y por eso el Gauntlet va antes
que la autoprogramación y no después.

---

### 3.53 · Panel IDE | Alfa | 📋 no es descabellada, es la consecuencia

Alfa: «podríamos agregar un Panel completo tipo IDE donde podamos tener todo un
entorno dedicado a modo Agente avanzado... no tiene que ser tan supercompleto
de momento».

**No es descabellada y además ya está medio construida sin que lo pareciera.**
El explorador de disco es el árbol de archivos, la vista previa con código
coloreado es el visor, el terminal es el terminal, y el Banco de Trabajo es lo
que ninguna de las tres aplicaciones que nombra tiene: el registro de lo que el
agente hizo, paso a paso. Lo que falta no son las piezas: es una disposición
donde quepan las cuatro a la vez.

**Cómo lo empezaría, y qué NO haría al principio.** Tres columnas —árbol,
archivo, conversación— con el Banco abajo, plegables las laterales, y un botón
para volver. Lo que no haría todavía: editar archivos dentro. En el momento en
que se puede escribir en el visor hay que resolver guardar, deshacer, conflictos
con lo que escribe el agente y qué pasa si los dos tocan la misma línea. Eso es
un editor, no un panel, y multiplica el trabajo por cinco. **Primero leer bien;
escribir después.**

Y una cosa a favor que no es técnica: es el panel que hace que Alfa no tenga que
salir de Violeta para trabajar. Todo lo que le obliga a irse a otra aplicación
es una razón para no volver.

---

### 3.54 · El panel de gráficos | Alfa | 📋 sí, y propongo llamarlo ÓPTICA

Alfa pidió un nombre: «MESA DE DIBUJO o MODO DIBUJO o MODO GRÁFICO, no sé,
invéntate un nombre genial».

**Mi propuesta: «ÓPTICA».** Una palabra, encaja con Biblioteca, Laboratorio y
Tablero —todos sustantivos de sitio, ninguno un verbo— y dice de qué va sin
prometer un editor de dibujo. «Mesa de dibujo» promete que dibujas tú; esto es
para que Violeta te enseñe algo que ha calculado. Segunda opción si suena
raro: **«PIZARRA»**, que es más caliente y menos preciso.

**Lo que sí puede hacer hoy, sin dependencias nuevas y sin un modelo de
visión.** Esto es importante porque la idea suena a que hace falta un modelo
especial y no:

- SVG generado por el modelo. Es texto, se pinta directo, y los modelos de
  código lo escriben bien.
- Mermaid para diagramas de flujo y arquitectura, con un intérprete pequeño.
- Gráficas de datos con `<canvas>`, alimentadas por lo que ya mide el
  Laboratorio: la curva de tokens por segundo contra la ventana de contexto es
  la primera gráfica que Violeta puede dibujar de sí misma.

O sea que el panel arranca útil el primer día con lo que ya hay, y lo de los
modelos de imagen se le añade encima cuando haya uno que quepa en 8 GB.

---

### 3.55 · Qué es el Laboratorio, y para qué lo programé | Celestia

Alfa: «el LABORATORIO no sé, deberías explicarme la idea que tienes para ese
botón, pero sí me gustó que lo programaras».

**Es lo único de esta aplicación que ninguna otra tiene, y no porque sea
difícil: es que nadie mide.** Todas las aplicaciones de agentes locales te
dejan elegir modelo y ventana a ciegas. Tú eliges «32K» porque suena bien y no
sabes que a 32K ese modelo se desborda a la CPU y va a 12 tok/s en vez de 27.

El Laboratorio carga el modelo de verdad, le sube la ventana por escalones y
apunta qué pasa: cuánto ocupa, dónde corre, a qué velocidad va. Eso produce
tres cosas que ya se están usando hoy:

1. **Los tres niveles del selector de contexto** salen de esa curva, no de
   potencias de dos. Por eso ofrecen números que caben.
2. **La prueba de que A-XMP daba un 22%.** Sin medida antes y después, esa
   casilla de la BIOS habría seguido apagada.
3. **El argumento de venta que no se puede copiar fácil.** «Violeta sabe cuánto
   aguanta TU máquina» no lo dice ninguna.

**Y hacia dónde va, que es lo que preguntas.** Tres cosas, por orden:

- **Comparar dos modelos con la misma tarea**, no con la misma pregunta.
  Velocidad ya se mide; acierto todavía no, y es el número que de verdad
  decide.
- **Recomendar con motivo.** «Para esta tarea usa ornith a 16K: es un 30% más
  lento que a 8K pero es el único que termina.» Eso es el punto 4 del bloque F
  del roadmap, y depende de medir acierto.
- **Volverse la báscula del Gauntlet.** El listón del Gauntlet tiene que ser
  concreto e inspeccionable; el Laboratorio es donde se pesa.

---

### 3.56 · Reorganizar el panel derecho | Alfa | 📋 con plan, porque hay un motivo detrás

Alfa: «todos los botones que tienes debajo de memoria persistente haz que se
puedan replegar en ese botón para que liberemos espacio... la forma en cómo
organiza la información me parece que no se visualiza bien, está como muy
desordenada».

**Tiene razón y el motivo es concreto: nueve categorías planas compitiendo por
la misma atención.** Usuario, Agente, Hechos, Preferencias, Proyectos,
Habilidades, Aprendizaje, Episodios, Bitácora. Todas al mismo nivel, todas con
su contador, ninguna diciendo cuál importa ahora. Y no todas son lo mismo: unas
son cosas que Violeta SABE de Alfa, otras son cosas que Violeta sabe de SÍ
MISMA, y una —la bitácora— no es memoria: es un registro de fallos.

**El plan, en cuatro pasos y en este orden:**

1. **Agrupar por a quién describen**, no por tipo de dato. «De ti» (usuario,
   preferencias, hechos, proyectos), «De mí» (agente, habilidades,
   aprendizaje), «Lo que pasó» (episodios, bitácora). Tres grupos plegables en
   vez de nueve botones planos.
2. **Que la Memoria Persistente sea el plegable de los tres**, como pide Alfa.
   Cerrada, una línea con el total. Abierta, los tres grupos.
3. **Que cada categoría enseñe la información como es.** Hoy todas se pintan
   igual, y no lo son: una preferencia es una frase, un proyecto tiene estado y
   fecha, un episodio tiene un cuándo. Esto es lo que Alfa llama «no se
   visualiza bien», y es lo que más se nota.
4. **Sacar la bitácora de ahí.** No es memoria. Su sitio es una vista propia,
   que ya está en la cola.

---

### 3.57 · Las pestañas del borde | Alfa | 📋 cinco nombres provisionales

Alfa quiere cinco pestañas más junto al Banco de Trabajo, con nombre editable y
una pestaña `+` al final, para ir decidiendo qué pone en cada una. Mis cinco
propuestas, elegidas porque cada una tiene ya datos que enseñar y ninguna
necesita código nuevo para tener sentido:

| pestaña | qué enseñaría | por qué esta |
|---|---|---|
| **BANCO** | lo que existe hoy | — |
| **PULSO** | tok/s, RAM, VRAM, fase, minutos de modelo | Los indicadores del punto 3.46 necesitan una casa que no sea la barra |
| **BITÁCORA** | los fallos, que ya se escriben | Es la más barata de toda la lista |
| **RASTRO** | qué archivos ha tocado, con Deshacer al lado | El dato existe en `filesystem.py` y no se ve |
| **NOTAS** | lo que Alfa escribe al margen mientras trabaja | Lo único de las cinco que no sale de datos: sale de él |
| **ÓPTICA** | lo que Violeta dibuja | Enlaza con 3.54 |

Y la `+` al final, con el nombre editable, que es lo que pidió: así decide sobre
algo que ya puede tocar en vez de sobre una lista mía.

---

### 3.58 · Iconos del modo agente | Alfa | 📋 propuesta, para que elija

Alfa: «unos iconos menos de chat de adolescentes, digamos unos iconos más
profesionales más cibernéticos».

Hoy son emoji: 📄 📁 ✏️ 🔍 💻 🐍 📚 ✅ 🌐 🪞 🗂️. El problema no es que sean
alegres: es que **son de otra fuente y de otro estilo que todo lo demás de la
aplicación**, y en Windows los pinta Segoe UI Emoji, a todo color, dentro de una
interfaz que por lo demás es monocroma con dos acentos. Se ven pegados.

**La propuesta: SVG de un solo trazo, heredando el color del acento**, como los
del promptiador que ya se cambiaron hoy. Mismo grosor de línea (1.7), mismo
tamaño, y el color diciendo la categoría en vez del dibujo:

| acción | trazo | color |
|---|---|---|
| leer, listar, buscar | corchete, líneas, lupa angular | cian, el acento de «mirar» |
| escribir, editar | pluma, cursor de bloque | violeta, el de «cambiar» |
| ejecutar, shell, python | `>` con guion bajo, chevron | rosa, el de «actuar» |
| borrar | cruz fina | rosa, y el único con el trazo más grueso |
| red, web | círculo con meridianos | cian |
| mirarse, configurarse | anillo concéntrico | violeta |

Esto además arregla algo que hoy no se nota y molesta: **el emoji está
duplicado**, una vez en el atributo `icono` de la herramienta y otra vez
escrito a mano dentro de su texto `para_humano`. Si un día no coinciden, la
misma acción sale con dos iconos distintos en dos sitios de la pantalla.

---

### 3.59 · La cinta inferior del modo agente | Alfa | 📋 con lo de Pi filtrado

De su captura, la línea de estado de Pi:

    π | ◈ carstenuhlig/omnicoder-9b:latest | think:med | 📁 USUARIO
      | ▤ 0.0%/262k | ⚡

Seis elementos, y los seis tienen sentido aquí porque son de estado y no de
adorno: quién eres, qué modelo, cuánto piensa, dónde estás, cuánto contexto
llevas, y si hay actividad. El `Violeta@DISCOPLUTON` de hoy tiene dos de los
seis.

Lo que le pondría a Violeta en esa cinta, y ya está casi todo medido:

    ◈ ornith-1.5-35b · llama.cpp   el cerebro del AGENTE, no el del chat
    ▤ 12% de 32.768                contexto, con el número de verdad
    ⚡ 27 tok/s                     en vivo, dice si se desbordó a la CPU
    ⏱ pensando 4s                  la fase, que es lo que falta cuando tarda
    📁 C:/AI/ESCARLATIA            la carpeta, que hoy no se ve en ningún sitio
    ⌁ 4,1 GB libres                la RAM, su límite más duro

Y el `think:med` de Pi es interesante y no lo copiaría igual: en Violeta el
esfuerzo de razonamiento ya es el interruptor «razonar», así que en la cinta
sobra. Lo que sí falta es el **contador de tokens del agente**, que es el punto
3 de la cola.

---

## 3D · La tanda del 10 de septiembre

---

### 3.60 · Mandarle otro mensaje mientras trabaja | Alfa | 📋 sí, y hay que elegir el modelo mental

Alfa: «cuando ya está procesando una tarea debería poder enviarle otro mensaje
y Violeta debería ponerlo en cola o leerlo inmediatamente si es una
prioridad... que aprenda a gestionar varias tareas en secuencia».

**La idea es buena y la parte difícil no es la cola: es decidir qué significa
el segundo mensaje.** Hay tres cosas distintas que un humano hace con el mismo
gesto, y si no se distinguen, el resultado sorprende:

| lo que Alfa quiere decir | ejemplo | qué debería pasar |
|---|---|---|
| **corregir** lo que está haciendo | «no, en la otra carpeta» | parar, y rehacer con lo nuevo |
| **añadir** a lo que está haciendo | «y de paso mira el log» | seguir, y meterlo en el mismo trabajo |
| **encolar** algo aparte | «luego revisa los tests» | terminar esto y empezar aquello |

Adivinar cuál de las tres es con un modelo de 9B es una lotería, y equivocarse
en la primera es caro: sigue trabajando en la carpeta mala.

**Lo que haría, y en este orden.** Primero lo aburrido y seguro: que el
promptiador acepte escribir mientras trabaja y el mensaje quede **en cola con
su chip visible**, con un botón para «mandarlo ya» que equivale a parar y
reenviar. Una cola de uno que se ve y se puede cancelar resuelve el 80% del
caso real sin adivinar nada.

Lo listo —clasificar corrección, añadido o cola— después, y midiéndolo, porque
es otra vez el problema de que el modelo elija bien. Y con la regla de siempre:
si no está seguro, pregunta en vez de suponer.

**Depende del STOP**, que ya está: sin poder parar, «corregir» no se puede
implementar de ninguna manera.

---

### 3.61 · DimensionV: el panel donde Violeta aprende a programarse | Alfa | 📋 **sí, y resuelve el bloqueo que yo mismo señalé**

Alfa: «un panel Experimental, DimensionV, de dimensión Violeta... que ese panel
esté completo a disposición de Violeta y vamos a empezar a diseñar ahí la forma
en que Violeta podría autoprogramarse... para mantener controlada la
experimentación».

**Entiendo la idea, y es mejor de lo que parece de entrada.** En la hoja 6 del
PDF de visión escribí que la autoprogramación no era viable todavía, y el
motivo exacto era este: *«un agente que se edita a sí misma con esa tasa de
acierto se rompe y se lleva por delante la única cosa que podría arreglarla»*.

El problema **nunca fue que escriba mal código**. Fue el **radio de la
explosión**. DimensionV lo acota, y eso no es una versión descafeinada de la
autoprogramación: es la forma correcta de hacerla. Con recursos infinitos
también querrías un radio acotado.

**Las cinco cosas que necesita, y ninguna es el modelo:**

1. **Una carpeta suya y solo suya.** `ui/dimension/`. Es lo único donde puede
   escribir para esto. Un error ahí rompe un panel, no la aplicación.
2. **Que se cargue sin reiniciar.** El panel se pide y se inyecta, así que un
   cambio suyo se ve al momento. Sin esto, cada experimento cuesta un
   reinicio y no hay bucle.
3. **Una red que ella NO pueda cortar.** Cada versión se guarda fuera de su
   alcance y el botón de restaurar no es una herramienta suya. Si la red
   estuviera dentro de lo que puede tocar, no es una red.
4. **El bucle de verificación, que es lo único que importa de verdad.**
   Escribe → se comprueba (`node --check`, ¿pinta algo?, ¿hay errores en
   consola?) → si falla, **se deshace sola** y lo apunta. Esos son los dos
   peldaños que en el PDF dije que faltaban —correr la prueba y deshacer—, y
   acotados a un panel **se pueden hacer ya**.
5. **Un registro de lo que intentó.** Qué escribió, qué falló, qué arregló. Sin
   eso no aprendemos nosotros, que somos la mitad del experimento.

**La decisión de diseño que yo pelearía: el contrato del panel tiene que ser
diminuto.** Una función que devuelve HTML y otra que se llama al montarlo. Si
el contrato es pequeño, un modelo de 9B lo acierta. Si es «haz lo que
quieras», no lo acierta ninguno. La libertad va DENTRO del panel, no en cómo
se engancha.

**Y lo que no es:** no es que Violeta escriba JavaScript. Eso ya lo hace
cualquier modelo. Lo interesante es el **bucle**: escribe, comprueba, conserva
o deshace, y cuenta qué pasó. Sin bucle, es un generador de texto apuntando a
un archivo.

**Por qué me convence como experimento y no como capricho:** todo lo que
aprendamos aquí —el contrato, el bucle, la red, el registro— es exactamente lo
que hace falta para el resto de la aplicación. Estamos construyendo el método,
no un panel.

---

## 4 · Memoria y conocimiento

| | Idea | De | Estado |
|---|---|---|---|
| 4.1 | **Conectar con Obsidian** o equivalente libre | Alfa | ❓ ver abajo |
| 4.2 | Compactación automática de contexto | Celestia | 📋 #8 |
| 4.3 | Biblioteca, tablero, bitácora | — | ✅ |
| 4.4 | Limpiar el ruido de la memoria | Celestia | ✅ |
| 4.5 | **Índice de claves de lo que no cabe en el prompt**, intercalando categorías para que 40 preferencias no tapen el único hecho | Celestia (REPOS) | 📋 Bloque 0 · plan 21-sep |
| 4.6 | **La búsqueda de memoria informa la respuesta**: `memoria_buscar` como herramienta del registro, y segunda pasada en chat cuando emite `[MEMORY:search]` | Celestia (REPOS) | 📋 Bloque 0 |
| 4.7 | El almacén nunca pierde nada por caber en el prompt; el recorte lo dice en vez de callarse | Celestia (REPOS) | 📋 Bloque 0 |

> **Sobre Obsidian, decidido:** no se integra con Obsidian, **se integra con
> su formato**. Un vault es una carpeta de archivos `.md` con `[[enlaces]]`, y
> eso Violeta ya sabe leerlo y escribirlo con las herramientas que tiene.
> Obsidian es gratis para uso personal pero **no es código abierto** y para
> uso comercial se paga; atarse a él sería atarse a una licencia ajena. Al
> formato no se ata nadie: lo leen Obsidian, Logseq, Foam, y un `cat`.

---

## 5 · Herramientas, skills y conectores

| | Idea | Estado |
|---|---|---|
| 5.1 | 40 herramientas propias en el registro (`core/herramientas/`, siete familias) | ✅ |
| 5.2 | Cliente MCP | ✅ |
| 5.3 | `python_run` | ✅ |
| 5.4 | **Skills**: paquetes de instrucciones para tareas repetidas | 📋 |
| 5.5 | **Hooks**: que algo se dispare solo al ocurrir X | 📋 |
| 5.6 | **Conectores** a servicios (correo, calendario, GitHub) — vía MCP | 📋 |
| 5.7 | Tareas con hora: «cada día a las 8, mírame las noticias» | 📋 |
| 5.8 | Que lo adjuntado llegue al modelo | ✅ 10-sep |
| 5.9 | **Extensiones de un fichero**: un `.py` en `extensiones/` con `HERRAMIENTA` + `ejecutar(args, cwd)` y al arrancar existe; errores aislados. *No confundir con las habilidades, que son los procedimientos `.md`* | 📋 Fase C · octubre |
| 5.10 | **Deshacer ancho y en lote**: `fs_mkdir` (quitar sólo si sigue vacía), configuración (leer el valor anterior antes; si no, no registrar), y una tanda entera de vuelta con «deshaz lo último» | 📋 Fase C |
| 5.11 | **«Lo que no puedo»** generado del sistema vivo en la ficha del prompt | 📋 Fase C |
| 5.12 | Reversibilidad como criterio de confirmación: libre / reversible con rastro / irreversible | 🧊 después de Zero, y sólo si ahorra confirmaciones **medidas** en una semana |
| 5.13 | Herramientas que no bloquean: `no_bloquea` + cuándo vuelve el resultado | 🧊 con el bus de eventos |
| 5.14 | **Violeta como servidor MCP** sobre el registro: que Claude Code o Cursor usen sus herramientas | 📋 Fase D · argumento de venta al desarrollador |
| 5.15 | **Banco de 30 peticiones → herramienta esperada**, medido ANTES y DESPUÉS de tocar una descripción | 📋 Bloque 0 · es la «báscula» que las aplazadas de ROADMAP_20 esperan |

> **Sobre Mark-LIV (21-sep, chat REPOS), decidido:** CC BY-NC 4.0, uso
> comercial prohibido: se toman los diagnósticos, no el código (regla en
> PLAN_PRODUCTO §5b). Y de lo suyo, aunque se pudiera, no: su avatar (`.obj` de
> MediaPipe con licencia de terceros; el nuestro es procedural desde el
> 28-ago), su arquitectura (dos ficheros de 233 y 113 KB), su cerebro en la
> nube (Gemini; su cliente local es código muerto), su panel por móvil
> (superficie de ataque), su voz (mientras Violeta no hable). Lo que sí se
> toma de la voz: **medir el dispositivo en vez de creer lo que declara.**

---

## 6 · Producto

| | Idea | Estado |
|---|---|---|
| 6.1 | Ejecutable que se instala | 📋 #19 |
| 6.2 | Licencias que se venden | 📋 #20 |
| 6.3 | Instalador pequeño; el modelo se baja al arrancar | 📋 |
| 6.4 | Repositorio privado y LICENSE propietaria | ✅ |
| 6.5 | Manual, con lo del contexto máximo | 📋 |
| 6.6 | Fecha: **2 de diciembre de 2026** | — |

---

## 7 · En remojo

Ni malas ni descartadas: **hoy no tocan**. Se sacan cuando lo de arriba esté.

- Mercado de skins entre usuarios (3.7)
- Estudio de gustos en internet (3.3)
- Ejemplos de aciertos propios para el prompt (2.7)
- Que Violeta se reprograme a sí misma sin supervisión — **no antes de que
  9 y 10 estén, o vende reembolsos**
- Multiagente (ya se decidió en agosto: Violeta es un agente único)

---

## Las versiones que funcionaron

Idea de Alfa del 6 de septiembre: guardar con nombre las versiones que van
bien, para poder volver. **Ya se estaba haciendo**, con etiquetas de git —hay
21 y van por la **2.5**—:

    git for-each-ref --sort=creatordate --format='%(refname:short) %(subject)' refs/tags
    git checkout v2.4.0-nucleo     volver a una para mirarla
    git checkout Alfa              y volver al presente

**Ordenadas por FECHA, no por nombre.** `git tag -l` las lista alfabéticamente
y ahí `v1.9` sale después de `v1.10`; yo mismo me equivoqué el 6 de septiembre
leyendo esa lista y creí que íbamos por la 1.3 cuando iban por la 2.4.

Se etiqueta cuando algo grande queda funcionando, no cada commit. La etiqueta
lleva el numero **y una frase** de qué cambió, porque «v1.2» a los dos meses
no le dice nada a nadie.

Las últimas, por fecha:

| Etiqueta | Qué quedó funcionando |
|---|---|
| `v1.9.0-arranca-sola` | Doble clic y Violeta se levanta sola |
| `v2.0.0-biblioteca` | Violeta sabe dónde está todo |
| `v2.2.0-chat-en-vivo` | El chat escribe delante de ti |
| `v2.3.0-prompt-corto` | 43% menos prompt, 10 s menos de espera |
| `v2.4.0-nucleo` | Avatar geométrico: un núcleo que piensa |
| `v2.5.0-un-motor-tres-modelos` | El router de llama.cpp, todo medido, y 4 veces más rápida |

---

## Cómo se usa este cuaderno

**Aquí entra todo.** [ROADMAP_20.md](ROADMAP_20.md) es lo que se está haciendo
ahora, en orden; esto es el depósito completo. Una idea puede vivir aquí meses
antes de subir al roadmap, y eso está bien: lo que no puede es perderse.

Cuando algo pasa a 🔨 o ✅, se anota también en el roadmap. Cuando algo lleva
mucho en 🧊, se revisa si sigue teniendo sentido.

---

### 3.62 · La autoprogramación, solo con los modelos buenos | Alfa | ✅ acordado

Alfa, 10 de septiembre: «la autoprogramación solo la manejaríamos con modelos
buenos como el ornith y el qwen3.6, a futuro con el qwen3.8... con reglas, con
programación, con protocolos, pero sin limitar su avance».

**Acordado, y lo escribo porque es una regla de diseño, no una preferencia.**
Un modelo de 9B escribiendo en su propio código es el caso que no queremos
probar. `DimensionV` pide explícitamente un modelo de la lista buena, y si el
puesto no lo está, lo dice en vez de intentarlo.

Hoy la lista es **ornith-1.5-35b** y **qwen3.6-35b-a3b**, los dos por
llama.cpp con sus banderas del preset. Y la puerta queda abierta: lo que
califica a un modelo para esto es medible, no una lista a mano. Ver el punto
de la báscula de elección de herramienta.

---

### 3.63 · Qwen3.8 en esta máquina | Alfa · buscado el 10 de septiembre | 🧊 no cabe, y el motivo importa

Alfa: «parece que salió un qwen3.8 flash next, no sé si para mi pc aplique
alguna de sus versiones, toca investigar». Buscado con la propia Violeta:

| Lo que hay | Dato |
|---|---|
| `QwenLM/Qwen3.8` | el repositorio oficial, 4.095 estrellas |
| Qwen3.8-27B | **denso**, 27B, visión-lenguaje, 954K descargas |
| `syv-ai/qwen38-27b-rtx3090` | receta para una RTX 3090, o sea **24 GB** de tarjeta |
| `julianmb/haloq38flash` | Flash-Next en Strix Halo: **cuantización de 91 GB**, 56 tok/s, 262k de contexto |
| `sxuff/qwen38-flash-next-dgx-spark` | receta GGUF verificada para DGX Spark |

**Flash-Next queda descartado sin discusión:** 91 GB de cuantización contra 8
de tarjeta y 32 de sistema.

**Y el 27B denso tampoco, pero por un motivo que conviene entender porque vale
para el futuro.** No es el tamaño: es que es **denso**. Los dos modelos que
funcionan hoy en esta máquina son **MoE con 3B activos** (`35B-A3B`), y por eso
`n-cpu-moe` hace el milagro: los expertos que no se usan viven en la RAM y no
cuestan nada. Un 27B denso no tiene expertos que apartar — cada token pasa por
todos los parámetros —, así que la mitad que no cabe en la tarjeta hay que
leerla de la RAM en **cada token**. A 51,2 GB/s eso son unos 6 tok/s siendo
optimista, contra los 33 de ornith.

**La regla que saco, y sirve para todo lo que venga:** en esta máquina no hay
que buscar modelos *pequeños*, hay que buscar modelos **MoE con pocos
parámetros activos**. Un 35B-A3B corre mejor que un 27B denso, y eso es
contraintuitivo hasta que se mide.

Lo que sí habría que mirar cuando aparezca: un **MoE visión-lenguaje con GGUF
y su mmproj**. Sería el único camino real para que el botón de «ver» sirva con
llama.cpp, que hoy no puede porque falta ese archivo.


---

### 3.64 · Que el avatar se mueva por gusto, no solo por estado | Alfa | 📋 después del ánimo

Alfa, 11 de septiembre: «quizás después podamos hacer que la IA de vez en
cuando tome el avatar y haga piruetas o movimientos que representen felicidad,
alegría, aburrimiento cuando está esperando; y cuando esté haciendo búsquedas o
trabajando debería empezar a pasar el plano de abajo, el piso del avatar, a
pasar rápido, como a girar o pasar como una carretera: eso le da velocidad a la
aplicación».

**Las dos cosas son buenas y una es mucho más barata que la otra.**

**El suelo como carretera: barato y muy efectivo.** ✅ hecho el 11 de
septiembre. (Aquí escribí que la rejilla «ya se desplaza» y era falso: existía
y estaba QUIETA, con las líneas en posiciones fijas. Se vio abriendo el
archivo, no leyendo esta nota.) Y tiene una ventaja que no es estética: **la velocidad del suelo
puede ser los tokens por segundo de verdad**. Entonces no es un adorno que
sugiere velocidad, es el velocímetro. Va en cuanto estén los tokens del motor,
que es el punto 6 de la cola.

**Las piruetas: sí, y con una condición.** Que las pida ELLA, por el mismo
canal del ánimo, no un temporizador que las lance cada tantos minutos. Un
`[GESTO: giro]` junto al `[ANIMO: contenta]` y el avatar hace una vuelta.
Porque una pirueta automática cada cinco minutos es un salvapantallas; una
pirueta que ella decide es un gesto.

**El aburrimiento esperando** es el único que yo NO ataría a su declaración,
sino al reloj: llevar diez minutos sin que Alfa escriba es un dato objetivo, no
una opinión. Ahí sí vale un temporizador, porque lo que mide es real.


### 3.65 · Configuración por pestañas | Alfa | 📋 con una lista, porque él la pidió

Alfa, 11 de septiembre: «apunta que tenemos que reorganizar el botón de
configuración; debería haber pestañas de diferentes opciones de configuración;
dime qué ideas se te ocurren que debería tener configuración».

Hoy Config es **una columna larga** donde conviven el modelo, el tema, las
carpetas y los permisos. Eso funciona con seis ajustes y deja de funcionar con
treinta: no es que estén mal puestos, es que no hay dónde ponerlos, así que
cada ajuste nuevo va al final y el archivo se convierte en un cajón.

**Las pestañas que propongo, y por qué esas:**

| Pestaña | Qué vive ahí | Por qué separada |
|---|---|---|
| **General** | Nombre de usuario, idioma, arranque, qué se abre al empezar | Lo que se toca una vez y no se vuelve a mirar |
| **Personalidad** | Tono, cómo se dirige a ti, instrucciones permanentes | Es de Violeta, no de la aplicación |
| **Modelos** | Los dos cerebros, ventana de contexto, temperatura | Es lo que más se toca, merece su sitio |
| **Agente** | Pasos máximos, qué pide permiso, reintentos | Decisiones de riesgo, no de gusto |
| **Interfaz** | Tema, avatar, densidad, qué paneles se ven | Lo estético, junto |
| **Memoria** | Qué recuerda, qué olvida, borrar, exportar | Toca datos suyos: separado a propósito |
| **Carpetas y permisos** | Dónde puede leer y escribir, qué queda en la bitácora | **Lo único que puede hacer daño.** Nunca mezclado con el tema de colores |
| **Avanzado** | Puertos, rutas de motores, diagnóstico | Para que lo de arriba no dé miedo |

**Sonido y Voz los dejo fuera a propósito**, aunque Alfa los nombró: hoy no hay
nada que configurar en ellos. Una pestaña vacía enseña que las pestañas mienten.
Entran el día que haya voz.

**Lo que yo añadiría y no está en ninguna lista:** un botón de
**«cómo estaba esto antes»** por pestaña. Config es donde más fácil es romper
algo sin saber qué tocaste, y hoy no hay vuelta atrás.

---

### 3.66 · Los protocolos de cada mañana | Alfa | ✅ hecho el 11 de septiembre

Alfa: «he estado preguntándome qué protocolos debería ejecutar Violeta todos
los días al empezar, qué debería revisar; ella debería ser de alguna forma
capaz de verificar sus funciones: el avatar, el modelo, el modo agente,
historial de conversaciones, aprendizaje, tablero de tareas».

Hecho en `core/arranque.py`. Seis comprobaciones en 200 ms, y lo que hace que
no acabe siendo una pantalla de «cargando»:

1. **Cada punto devuelve lo que midió**, no un visto bueno. Un arranque que
   siempre sale verde es una animación, y se aprende a ignorar en tres días
2. **Lo que está mal dice qué hacer.** Un diagnóstico sin salida es una
   preocupación. Y lo que está bien NO da consejos: el ruido enseña a no leer
3. **Ninguna comprobación puede tumbar a las demás.** El día que de verdad haya
   un problema es el día que no arrancaría

**Lo que queda por añadirle**, en orden de lo que más valdría:

- **Aprendizaje**: cuántas cosas nuevas guardó ayer. Lo pidió y es el único de
  su lista que falta
- **Las herramientas**: que las 28 respondan, no solo que estén registradas
- **Comparar con ayer**: «tienes 4 GB menos libres que ayer» vale más que
  «4 GB libres», porque una tendencia es una noticia y un número no
- **Que ella lo cuente**, en vez de la tabla: pasarle los seis puntos y que
  escriba el parte del día con su voz. Con los modelos buenos, y sin que
  sustituya a la tabla — la tabla es la que no se puede inventar nada


### 3.67 · La cinta de opciones vertical | Alfa | 📋 sí, y le veo el sentido

Alfa, 11 de septiembre, describiendo la pestaña del Banco de Trabajo cuando se
repliega:

> «me gusta esa pestaña acostada en forma vertical, es bonita, le da estilo a
> la aplicación, y como es la única pestaña en ese estilo ahí podemos ubicar
> más opciones que sean coherentes con esa cinta de opciones».

**Por qué es más que estética, que es lo que la hace buena.** Esa pestaña
existe hoy por un motivo concreto: el banco replegado tenía que dejar una
manija para volver a abrirlo, y una manija vertical en el borde no roba ancho
al contenido. Esa propiedad —*cuesta casi nada de sitio*— es exactamente la que
necesita cualquier cosa que quiera estar siempre a mano sin estorbar.

**Qué pondría ahí, y por qué esas.** El criterio: cosas que se abren y se
cierran, no cosas que se miran. Lo que se mira necesita superficie; lo que se
abre necesita una manija.

| Pestaña | Qué hace | Por qué encaja |
|---|---|---|
| **Banco de trabajo** | La que ya está | Es la que define el estilo |
| **Terminal** | Abre y cierra el modo agente | Hoy se abre desde un botón del promptiador que no dice que sea un panel |
| **Arranque** | Las comprobaciones del día | Se mira una vez y se cierra: el caso exacto |
| **Avisos** | Lo que se recortó, lo que falló | Hoy aparecen y se van solos; poder volver a ellos es lo que falta |
| **Tablero** | Las tareas, en cajón | Es una vista entera hoy; como cajón sirve para consultar sin salir del chat |

**Lo que NO metería.** Config y Skills: se abren una vez cada muchas sesiones y
su sitio es el pie del panel. Una cinta con ocho pestañas deja de ser una cinta
y pasa a ser un menú vertical, que es otra cosa y peor.

**Y la parte que Alfa ya pidió y encaja aquí.** Dijo que los «visualizadores de
pestañas de herramientas» deberían poder colocarse como todo lo demás. La cinta
es su respuesta natural: la fila de Chat / Biblioteca / Laboratorio / Tablero
puede vivir en el lateral (como hoy) o en la cinta del borde, y eso es una
opción más en Paneles.

**Cuándo.** Después de las pestañas de Config (3.65). Las dos tocan el mismo
sitio —dónde vive cada cosa— y hacerlas seguidas evita moverlas dos veces.

---

### 3.68 · Los perfiles de interfaz | Alfa | ✅ hechos el 11 de septiembre

> «Podríamos hacer que el usuario reubique los paneles y las cintas de opciones
> y pueda personalizar un perfil y guardarlo como OrganizacionTrabajo,
> Organizacion2, darle un nombre personalizado y añadir otro perfil con otra
> organización de pestañas, así el usuario puede ir haciendo perfiles de su
> interfaz a su gusto para diferentes usos, o en caso de que en el mismo
> computador varios usuarios usen la aplicación.»

Hecho en `ui/js/paneles.js`. Se coloca todo, se guarda con nombre, y se vuelve
de un clic. Sobreviven a «volver a como venía», porque restaurar no debería
borrar lo que guardaste.

**Lo que le falta, para cuando toque.** Hoy viven en `localStorage`, o sea que
son de ese navegador y no salen de él. El día que dos personas usen la misma
Violeta —que es medio caso de uso que Alfa nombró— tendrían que ir a
`data/`, junto al resto de lo que es del usuario. No se hizo ya porque hoy
Violeta no tiene noción de «quién está delante», y un perfil por usuario sin
usuarios es una carpeta vacía con nombre bonito.
