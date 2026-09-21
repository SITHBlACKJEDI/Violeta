# Lo que queda por hacer, en orden

**Rehecho el 7 de septiembre de 2026.** La lista anterior era del 2 de
septiembre y ya mentía: daba por pendientes cosas hechas y por hechas cosas a
medias. Esta se escribió comprobando cada línea contra el código, no contra la
memoria.

    ✅ hecho y comprobado   🔶 a medias, y se dice en qué
    ⬜ sin empezar          🧊 en remojo, con motivo
    ⛔ decide Alfa

**El orden.** Primero lo que Alfa tiene que decidir, porque bloquea. Después lo
que **parece funcionar y no funciona**, que es peor que lo que falta. Luego lo
que pidió hoy. Después lo que le impide aguantar una sesión de trabajo de
verdad. Al final la forma y lo de vender, que no sirve de nada si lo anterior
no está.

Fecha de venta: **2 de diciembre de 2026.** Trece semanas.

---

## LA COLA · lo siguiente, en este orden

Alfa, 7 de septiembre: «las ideas que te vaya dando simplemente ve poniéndolas
en orden de ejecución, no dejes de hacer nada de lo que estés haciendo solo
porque te pongo ideas, simplemente las pones en cola».

Esto es esa cola. Lo de arriba se hace antes que lo de abajo, y el motivo del
orden está en cada línea. Lo que entra nuevo se coloca donde le toque, no al
final por ser nuevo.

| # | Qué | Por qué va aquí |
|---|-----|-----------------|
| ~~1~~ | ~~**Que lo adjuntado llegue al modelo** (B1)~~ · **hecho el 10 de sept** | Es lo único de la lista que hace que Violeta MIENTA. Y desbloquea tres cosas: la visión, arrastrar desde el explorador, y que «ver» deje de ser un interruptor sobre nada |
| 2 | **`/parar`, y el botón** (B2) | Sin él, una tanda mal encaminada se mira hasta el final. Doce pasos son varios minutos |
| 3 | **Tokens de verdad, del motor** (3.46b) | Ollama y llama.cpp devuelven `prompt_eval_count` y `eval_count`. Sustituye la estimación de caracteres partido por cuatro y es la base de los otros indicadores. Sin dependencias nuevas |
| 4 | **La barra de indicadores** (3.46) | Velocidad en vivo, fase con su reloj, carpeta de trabajo, RAM y VRAM. Se apoya en la 3 |
| 5 | **Ocho estados de Violeta, con causa** (3.44) | El avatar ya está cableado a eventos reales; esto le da color y ritmo a lo que ya pasa. Y arregla el «escribo y no pasa nada y no sé por qué» |
| 5b | **Bloque 0 · la memoria que olvida en silencio** (IDEAS 4.5–4.7) · plan `docs/superpowers/plans/2026-09-21-bloque-0-memoria-y-eleccion.md` | Verificado el 21-sep: `to_context_string` recorta a 10 hechos y hay 10 —el once se cae sin aviso— y `[MEMORY:search]` se ejecuta DESPUÉS de contestar. Mismo animal que la 6: la información estaba y el modelo no la encontró. Sin modelo: se hace en los huecos sin RAM, en paralelo con Gauntlet Zero |
| 6 | **Que el modelo encuentre las herramientas del tablero** (C6a) · **con báscula**: banco de 30 peticiones → herramienta, medido ANTES y DESPUÉS (IDEAS 5.15) | Medido: pedirle en chat que lea el tablero y usó `fs_list` tres veces. Antes de darle seis nuevas hay que arreglar que no encuentra las dos que tiene. Y sin la medida delante no sabremos si mejoramos o nos convencimos de que mejoramos |
| 7 | **Las otras herramientas del tablero** (C6b) | Editar, mover, borrar, tomar y ejecutar. Depende de la 6 |
| 8 | **`/revisar` y los cuatro comandos siguientes** (3.48) | La mecánica de comandos ya está hecha; cada uno cuesta poco y `/revisar` es el que Alfa pidió por nombre |
| 9 | **El minipanel de observaciones** (3.45) | Coste cero en modelo porque sale de la bitácora, las fichas y el tablero. Se puede hacer en cualquier momento y no bloquea nada |
| 10 | **La Bitácora como vista** (E1) | La más barata, y la 9 va a dar ganas de abrirla |
| 11 | **`/gauntlet` con sus tres niveles** (3.47, C7) | Depende de la 7: un objetivo se descompone en tareas, y las tareas viven en el tablero. Y de la 2: un proceso largo que no se puede parar no se lanza dos veces |
| 12 | **Memoria entre instrucciones del terminal** (D1) | Lo que más tiempo de modelo desperdicia hoy |
| 13 | **Servir las tipografías en local** (B3) | Media hora, y cierra la regla 1 |
| 13b | **Escribir mientras trabaja, con el mensaje en cola visible** (3.60) | Depende del STOP, que ya está. La cola de uno, que se ve y se cancela, resuelve el 80% sin adivinar nada |
| 13c | **DimensionV** (3.61) | El panel donde Violeta aprende a programarse con el radio de explosión acotado. Va después del bucle de verificación porque ES el bucle de verificación, en pequeño |
| 14 | **Clase base «herramienta de panel»** (3.51) | Veinte huecos en la tabla de qué puede manejar Violeta. Veinte no se arreglan uno a uno |
| 15 | **Reorganizar el panel derecho** (3.56) | Nueve categorías planas compitiendo por la misma atención, y la bitácora ahí sin ser memoria |
| 16 | **Las cinco pestañas del borde** (3.57) | Depende de la 15: las pestañas son el sitio donde va lo que se saque del panel |
| 17 | **Los iconos del agente** (3.58) | Barato, y de paso mata el emoji duplicado en dos sitios |
| 18 | **Panel IDE** (3.53) | Sus cuatro piezas ya existen. Es una disposición, no una construcción |
| 19 | **ÓPTICA** (3.54) | Arranca útil sin modelo de visión: SVG, mermaid y la curva del Laboratorio |
| 20 | **Correr sus tests y deshacer sola** (3.52) | Los dos peldaños que quedan para que la autoprogramación no sea fe |

**Lo que Alfa eligió el 8 de septiembre y ya está:** la opción C del sandbox.
Las carpetas son de cada usuario, se editan en Config → Carpetas, por
`/api/carpetas`, o pidiéndoselo a Violeta en modo agente con
`violeta_carpetas`. Y todo `python_run` y `shell_run` deja rastro en la
bitácora.

**APLAZADAS · lo que decidimos dejar para después, y qué lo devuelve**

Alfa, 10 de septiembre: «esos después debes apuntarlos y recordármelos cuando
vayamos avanzando». Un aplazado sin **disparador escrito** es un abandono con
mejores modales, así que cada uno lleva el suyo.

| Aplazada | Por qué no ahora | Qué la devuelve a la cola |
|---|---|---|
| **Detectar el hardware** y sugerir modelos | Violeta se diseña para la máquina de Oscar | Cuando Marc haya usado Violeta una semana en la suya |
| **Primera ejecución guiada** | Depende de la anterior | Con la anterior hecha |
| **Pestañas de chat** | Las sesiones ya viven en el panel izquierdo: sería una segunda forma de lo mismo | Si Oscar dice que echa de menos tener dos abiertas a la vez |
| **Editar archivos dentro del IDE** | Es un editor, no un panel: guardar, deshacer, conflictos con el agente. Multiplica por cinco | Cuando el panel IDE lleve dos semanas usándose para leer |
| **Editor de pieles** | Las pieles ya existen; un editor es para una decisión que se toma una vez | Después de diciembre |
| **Modelos de imagen** en ÓPTICA | No cabe uno decente en 8 GB junto a un 35B | Si aparece uno que quepa, o si hay segunda tarjeta |
| **Subagentes** | Con un modelo cargado, «paralelo» significa «más lento» | Si algún día hay dos modelos cargados a la vez |
| **Clasificar el segundo mensaje** (corrección / añadido / cola) | Es otra vez el problema de que el modelo elija bien, y no está medido | Cuando exista la báscula de elección de herramienta |
| **Adelgazar el bloque de herramientas** | Medido: llama.cpp cachea el prefijo, cuesta 0,3 s | Si un día el prefijo deja de cachearse |
| **Partir server.py y agent_mode.py** | Se saca por patrones, no por la mitad | Con cada patrón nuevo que se lleve su parte |

El juicio de cada idea, con lo que le quitaría y por qué, está en
[IDEAS.md](IDEAS.md) sección 3B.

Hecho el 7 de septiembre: el tablero por columnas, la biblioteca con pestañas y
vista previa, el explorador de disco, el selector de contexto con número a
mano, los tres botones de la barra reordenados, y el contador de contexto del
modo agente —que no faltaba: decía el número del modelo de chat—.

---

## BLOQUE A · Decidido

### A1. El sandbox: opción C, elegida el 8 de septiembre ✅
Alfa: «sigamos tu recomendación, siempre y cuando los directorios mencionados
no pasen a ser únicamente dominio de Violeta y haz que eso lo pueda redefinir o
modificar».

Hecho. Las carpetas viven en `data/carpetas.json`, que no se versiona, y sin
archivo se **calculan** para el usuario que esté delante. Marc clona el
repositorio y ve las suyas, no las de Oscar. Tres formas de cambiarlas:
Config → Carpetas, `/api/carpetas`, o pidiéndoselo a Violeta en modo agente.

Y la otra mitad de la C: todo `python_run` y `shell_run` queda en la bitácora,
y si la ruta de fuera aparece escrita, el resumen lo dice primero.

Tres pruebas vigilan que los avisos **no** se conviertan en vetos. El día que
alguien lo cambie, la aplicación empieza a prometer una seguridad que un
intérprete de Python no puede dar.

### A2. Lo que sigue abierto del sandbox ⬜
La regla 3 del SPEC hay que reescribirla: ya no son tres carpetas fijas, es una
lista del usuario, y `python_run` puede salir dejando rastro. El documento
todavía promete lo de antes.
Las herramientas de archivos respetan `C:\AI`, `C:\DISCOPLUTON` y
`Documentos`. `python_run` y `shell_run` no, porque abren un proceso real con
los permisos de Alfa. Comprobado a mano. Y en la transcripción del 7 de
septiembre se ve al modelo darse cuenta y decirlo antes de rodearlo.

Tres salidas escritas con su coste en
[PENDIENTE.md](PENDIENTE.md#decisión-de-alfa--el-sandbox-tiene-una-puerta-trasera-).
Recomendación: **C**, sandbox declarado y ampliable con rastro en la bitácora.
**Hace falta una letra: A, B o C.** Con C, además, la lista inicial de
carpetas.

Bloquea a: el explorador de archivos ampliado, la regla 3 del SPEC, y lo que
se pueda prometer en la caja del producto.

---

## BLOQUE B · Parece que funciona y no funciona

Esto va antes de todo lo demás. Un botón que no está se busca en otro sitio;
un botón que está y no hace nada se usa, se cree, y se descubre tarde.

### B1. Lo adjuntado ya llega al modelo ✅ · **10 de septiembre**
Comprobado de punta a punta con una palabra que el modelo no podía saber si no
leía el archivo:

    sin adjunto:  «No sé el código interno del equipo.»
    con adjunto:  «WUTTERFLAIE-7734»

Y lo que no cabe **se dice**, que era la otra mitad del problema. Un `.log` de
3.000 líneas en una ventana de 16K: el modelo contestó solo, sin que nadie se
lo pidiera, «veo las primeras 390 líneas de 3.000, el resto no cabe en mi
ventana de contexto actual».

El presupuesto sale de la ventana medida y se reparte entre los archivos. Las
imágenes van en base64 cuando el modelo ve, y **se dicen** cuando no. Los
binarios se mencionan y no se mandan.

Un fallo encontrado por el camino, y era el mismo de siempre disfrazado: un
archivo de **una sola línea** de 40.000 caracteres se recortaba a 3.800 y
salía «entero, 1 de 1 líneas», porque la línea que quedaba y la que había eran
la misma. Un JSON o un JS minificado son exactamente eso. Recorte silencioso
reportado como completo, dentro del módulo que venía a arreglar justo eso.

### B1-viejo. Lo adjuntado nunca llegaba al modelo
El botón adjunta, se puede arrastrar, se pinta la lista de archivos con su
tamaño y se pueden quitar. Y ahí muere: `window.violetaAdjuntos` se escribe en
`ui/js/barra.js:195` y **no lo lee nadie en toda la aplicación**. Comprobado
con una búsqueda del proyecto entero. Adjuntar un CSV y preguntar por él da una
respuesta inventada con toda la confianza del mundo, que es la regla 4 del SPEC
rota por un botón decorativo.

### B2. No hay forma de parar el modo agente ⬜
No existe ningún control de parada en la interfaz. Comprobado. Una tanda de
doce pasos que arranca mal se mira hasta el final. Es lo que más falta hace de
todo lo que no está.

### B3. Las tipografías vienen de Google y la regla 1 dice que no 🔶
`ui/index.html:13` pide tres familias a `fonts.googleapis.com`. La regla 1 del
SPEC es «funciona sin internet salvo para lo que el usuario pida buscar», y una
tipografía no es algo que el usuario pida buscar. Sin red, la consola da tres
errores y la aplicación cae a `system-ui`, que en Windows 11 es Segoe UI: se
degrada bien, así que no está roto, pero está incumpliendo.

El arreglo es servirlas de `ui/fonts/`. Son cuatro archivos `.woff2` y no
necesita ninguna dependencia nueva; hace falta descargarlas una vez.

### B4. El contador hablaba del otro modelo en modo agente ✅
Alfa: «falta el indicador de contexto del modo agente». Tenía razón, y era peor
que faltar: enseñaba el número **equivocado**. Las tres funciones de la barra
leían `cerebro.chat` siempre, así que con el terminal abierto decía 16.384 —la
ventana del modelo de chat— mientras el agente trabajaba con 32.768. La mitad,
y en la dirección que hace pensar que queda menos sitio del que hay.

Los dos números existían desde el principio: `/api/cerebro` devuelve `chat` y
`agente`, y `contexto_agente` se calculaba y **no lo leía nadie**.

Ahora el contador dice de quién habla, y los interruptores y el selector siguen
al mismo modelo.

### B4b. El contador pintaba un porcentaje sobre un número inventado ✅
Lo encontró **Violeta**, leyendo su propio código, cuando Alfa le pidió opinión
el 7 de septiembre: «si el denominador es una suposición, el contador te va
mintiendo toda la sesión». Y añadió lo honesto: «no verifiqué que nadie la esté
leyendo abajo».

Comprobado: `contexto_seguro` se pone en tres sitios de `cerebro.py` y lo lee
**uno**, `_frase()`, que construye una oración para humanos. El contador no lo
miraba: pintaba `CONTEXTO_SUPUESTO = 8192` con la misma barra y el mismo
porcentaje que un número medido. Ahora un contexto supuesto sale con `?`
delante, en otro color, y sin barra.

Las otras dos cosas que dijo siguen abiertas y son suyas: que `describir()`
devuelve ficha vacía con un modelo que no encaje en ningún backend conocido, y
que `server.py` (1.960 líneas) y `agent_mode.py` (1.242) hay que tenerlos en el
radar. Van en D7 y D8.

### B5. El botón de «ver» aparece y no sirve de nada 🔶
Alfa preguntó si se había perdido. No: sale cuando el modelo de chat declara
`vision`, y el que tiene puesto no la declara. Comprobado modelo por modelo
contra `/api/show` de Ollama:

    ornith-1.5:35b        tools thinking completion VISION
    qwen3.5:9b            completion VISION tools thinking
    omnicoder-9b          completion tools thinking      <- el que tiene puesto
    qwen3-coder:30b       completion tools
    granite4:micro        completion tools
    ornith:latest         completion tools thinking
    dolphin-llama3        completion

Cambiando el chat a `qwen3.5:9b` el botón sale, probado y devuelto a como
estaba. Así que el mecanismo está bien.

Lo que está mal es que **encender «ver» no habilita nada**: para mandarle una
imagen hay que adjuntarla, y adjuntar no llega al modelo (B1). O sea que hoy es
un interruptor honesto sobre una capacidad que la aplicación no puede usar. Se
cierra con B1, no por separado.

### B6. El contador de tokens es una estimación y lo parece a medias 🔶
`ui/js/barra.js` cuenta caracteres partido por cuatro. Lleva su `~` delante, lo
cual es honesto, pero con código o con acentos se desvía bastante. Falta un
tokenizador de verdad, o preguntarle al motor.

---

## BLOQUE C · Lo que Alfa pidió el 7 de septiembre

### C1. El tablero por columnas con nombre ✅
Cinco columnas en español, arrastrando entre ellas: Pila, Por hacer, En curso,
En revisión, Hechas. Las cinco tareas que ya existían entraron solas sin script
de migración.

### C2. La biblioteca con pestañas y vista previa ✅
Links, Código y Notas siempre visibles aunque estén a cero, más las que
existan. Panel derecho con el contenido entero, código coloreado y copiar.

### C3. El explorador de archivos ✅
Pestaña «Disco» en el panel de la biblioteca. Las raíces salen del sandbox, no
de una lista escrita en la interfaz. «Guardar en la biblioteca» convierte el
archivo en un recurso que Violeta encuentra luego con `biblio_buscar`,
comprobado de punta a punta. Y abre el Explorador de Windows sin abrir nunca el
archivo.

### C4. La longitud de contexto: número a mano y los tres niveles ✅
Se puede escribir el número, se valida y se dice por qué cuando no vale, y hay
camino de vuelta a lo que decida Violeta. Para llama.cpp se escribe el
`ctx-size` del preset sin llevarse por delante sus comentarios. El panel enseña
una tabla con **cada** modelo local, su ventana en vigor y de dónde sale ese
número. Y el contador de la barra se entera al momento, no a los veinte
segundos.

### C5. Reordenar los botones del promptiador ✅
Adjuntar a la izquierda de la barra, enviar justo a su derecha, terminal al
final. Y lo que Alfa veía como desorden no era el orden: eran tres botones de
31, 44 y 38 píxeles, con tres radios y tres pesos visuales, y el del terminal
pidiendo una tipografía que la aplicación no carga. Ahora los tres miden 46,
lo mismo que la barra vacía, y solo se distinguen en el color: enviar destaca
porque es la acción principal.

De paso, dos que no decían nada: el del terminal se queda encendido con el
panel abierto, y el de adjuntar lleva la cuenta de archivos en una chapa.

### C6. Violeta gestiona el tablero ⬜ · **en el tablero**
Hoy solo tiene `tareas_ver` y `tareas_crear`, y esa segunda apunta **una** por
llamada. Faltan editar, mover de columna y borrar, y las dos que cambian de qué
sirve el tablero: **tomar** una tarea y **ejecutarla** en modo agente. Con esas
dos el tablero pasa de ser una lista que mira Alfa a ser la cola de trabajo de
Violeta.

**Y hay un problema antes que ese, medido el 7 de septiembre.** Alfa preguntó
si puede pedírselo desde el chat. El camino existe: el system del chat lleva el
bloque `[AGENTE]`, y cuando Violeta lo emite, `core/agent.py` llama al bucle
del agente con las 26 herramientas. Probado de verdad, dos veces:

    «¿qué tengo pendiente en el tablero?»    250 s   usó fs_list, fs_list, fs_list, fs_read
    «apunta estas tres tareas...»            174 s   usó fs_read.  Tareas creadas: 0

O sea que no falla el camino: **falla la elección de herramienta**. El modelo
se va a leer archivos en vez de usar `tareas_ver`, que existe, está registrada
y está descrita en su prompt. Así que C6 son dos trabajos y el primero no es
añadir herramientas:

- **C6a. Que encuentre las que ya tiene.** Sospechas por orden de coste:
  la descripción de `tareas_ver` dice «mira el tablero de tareas de Alfa» y la
  palabra que Alfa usa es «pendiente»; y el bloque `[AGENTE]` da dos ejemplos y
  los dos son de archivos, así que el modelo generaliza de lo que ve. Antes de
  tocar nada hay que medir cuál de las dos pesa más.
- **C6b. Las seis herramientas nuevas.** Después. Darle seis más a un modelo
  que no encuentra las dos que tiene es empeorar el problema.

También hay una respuesta corta para Alfa: **en modo agente sí funciona** —ahí
las herramientas están declaradas en la gramática GBNF, que le obliga a elegir
de la lista— y **en chat hoy es una lotería**.

### C7. Modo Gauntlet ⬜ · **en el tablero**
Un botón para ponerle un objetivo y que programe sola, alternando constructor y
crítico. El protocolo ya está escrito y probado a mano, y el crítico ya vive en
`core/verificar.py`. Falta el bucle que alterne los dos sin que Alfa lo lleve
de la mano, y una página donde se vea el avance en vivo. Depende de C6: un
objetivo se descompone en tareas, y las tareas viven en el tablero.

---

## BLOQUE D · Que aguante una sesión de trabajo

### D1. Memoria entre instrucciones del terminal ⬜
Cada `$>` empieza de cero. En la transcripción del 7 de septiembre el modelo
gastó tres búsquedas encontrando una carpeta que ya había visto en la
instrucción anterior. Lo que hace falta no es más contexto: es que el resumen
de la tanda anterior entre en la siguiente.

### D2. Reanudar desde un paso ⬜
Cuando el paso 7 de 12 falla se repite la instrucción entera y se pagan otra
vez seis pasos que salieron bien. El Banco de Trabajo ya enseña los pasos uno a
uno, así que el sitio donde pulsar ya existe.

### D3. El crítico EJECUTA lo que se escribió 🔶
`core/verificar.py` comprueba que el archivo existe, que compila y que el JS
pasa `node --check`. Eso es leer, no ejecutar, y por eso hoy no pide permiso.
Un Snake que compila puede no ser un Snake. Ejecutarlo es una acción y necesita
permiso, así que esto es tanto código como decisión de diseño.

### D4. Compactación automática de contexto ⬜
Sin esto, una conversación larga se corta por arriba en silencio. Con el
selector de contexto ya se ve cuánto queda, que es la mitad del problema; la
otra mitad es qué hacer cuando se acaba.

### D5. Reintentos ante fallos pasajeros ⬜
Un timeout del motor mata la tanda entera. Un reintento con espera arregla la
mayoría, y los que no se arreglan hay que distinguirlos de los que sí.

### D6. Aprobar varios pasos de una vez ⬜
Hoy el permiso se pide paso a paso. En una tanda de doce escrituras eso son
doce clics para autorizar una sola cosa.

### D7. Un modelo que no encaja en ningún backend deja ficha vacía ⬜
Lo señaló Violeta el 7 de septiembre: «si un modelo nuevo no encaja en los
backends conocidos, te quedas sin ficha, sin más. Para un producto que se vende
en diciembre, con modelos que van a cambiar, eso es frágil». Tiene razón: hoy
`describir()` devuelve `{error: ...}` y la interfaz se queda sin contexto, sin
capacidades y sin tamaño, sin decir por qué.

### D8. `server.py` y `agent_mode.py` son demasiado grandes 🔶
1.960 y 1.242 líneas. Violeta: «no os apresuréis a partirlos, pero tenedlo en
el radar». Suscrito, y con el orden que ella misma señaló: la migración de
herramientas al registro ya abrió el camino, así que lo siguiente que salga de
`server.py` sale por ahí y no por un corte arbitrario.
Hoy el permiso se pide paso a paso. En una tanda de doce escrituras eso son
doce clics para autorizar una sola cosa.

---

## BLOQUE E · La forma

### E1. La Bitácora como vista ⬜ · **la más barata de todas**
Ya se escribe entera y no hay dónde leerla. La regla 6 dice «deja rastro»; el
rastro existe y es invisible.

### E2. Cinta de pestañas verticales en el lateral ⬜
Lo pidió Alfa el 6 de septiembre y lo llamó «la clave»: un separador de agenda
en el borde del panel, para cambiar de vista sin ir al menú.

### E3. La Memoria como vista, buscable y editable ⬜
Hoy son nueve categorías en el panel derecho. Buscar dentro no se puede.

### E4. Las Habilidades como vista ⬜
Donde se le enseña algo nuevo. Existe el mecanismo, no la pantalla.

### E5. Exportar la conversación ⬜
Lo que Violeta produce se queda dentro de Violeta. Un informe que no sale de la
aplicación no es un informe.

### E6. Rehacer con otro modelo ⬜
La misma pregunta al grande cuando el pequeño contesta flojo. Con tres modelos
en el router es un clic.

### E7. Deshacer lo que escribió el agente ⬜
`core/filesystem.py` ya guarda una versión en cada escritura. Está el dato y
falta el botón.

### E8. Pestañas de chat estilo navegador ⬜
Varias conversaciones abiertas a la vez.

### E9. Una columna, dos modos ⬜
Que chat y agente compartan la columna del centro en vez de turnarse.

### E10. Terminal de verdad dentro de Violeta ⬜
Hoy el `$>` es el modo agente, no un shell. Son dos cosas y conviene que se
distingan.

### E11. Editor de pieles ⬜
Existen las pieles; no hay dónde hacer una nueva.

---

## BLOQUE F · Que se pueda vender

### F1. Ejecutable ⬜
Hoy se arranca con un `.bat`. Nadie compra un `.bat`.

### F2. Primera ejecución guiada 🧊
Aparcado el 6 de septiembre con F3: mientras Violeta se diseñe para **esta**
máquina, una pantalla de bienvenida que pregunte por el hardware no tiene a
quién preguntar.

### F3. Detectar el hardware y sugerir modelos 🧊
Aparcado por decisión de Alfa el 6 de septiembre: «diseñemos Violeta con base a
mi máquina». Se retoma cuando haya una segunda máquina de verdad donde
probarlo.

### F4. Que cambie de modelo sola ⬜
Que el modelo pequeño conteste lo corto y el grande lo largo, sin que Alfa
elija cada vez. Depende de tener con qué medir «flojo», y eso es el
Laboratorio.

### F5. Licencias ⬜
Qué se vende, con qué permiso y qué pasa con los modelos, que no son nuestros.

### F6. Plantillas de instrucción ⬜
Alfa repite las mismas cinco frases. El Promptiador está a medio camino.

---

## Fuera de la lista, a propósito

**Un botón de «modo rápido / modo listo».** Suena bien y es el selector de
modelo con otro nombre. Con dos nombres para lo mismo nadie sabe cuál manda.

**Un tablero de estadísticas de uso.** Bonito. No cambia ninguna decisión.

**Más temas de color** más allá de las pieles que ya hay. Es tiempo que no va a
diciembre.

**Adelgazar el bloque de herramientas.** Lo puse como «lo más rentable que
queda» y estaba equivocado: llama.cpp cachea el prefijo del prompt, así que
cuesta 12,6 s una vez y 0,3 s después. Medido, no supuesto.
Ver [PENDIENTE.md](PENDIENTE.md) punto 0.

---

## Dónde está cada cosa

| Para | Documento |
|---|---|
| Qué funciona hoy | [STATUS.md](STATUS.md) |
| El detalle de un pendiente, con números | [PENDIENTE.md](PENDIENTE.md) |
| Una idea que alguien dijo, con juicio de viabilidad | [IDEAS.md](IDEAS.md) |
| Qué ES Violeta y las nueve reglas | [SPEC.md](SPEC.md) |
| El diario de lo que se programó cada día | [TRABAJO_EN_CURSO.md](TRABAJO_EN_CURSO.md) |
| Las trece semanas hasta la venta | [PLAN_PRODUCTO.md](PLAN_PRODUCTO.md) |
