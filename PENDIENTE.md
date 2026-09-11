# Lo que queda

**3 de septiembre de 2026.** Todo lo pendiente, en un sitio. Lo de arriba
bloquea; lo de abajo puede esperar sin que duela.

Cada línea dice **por qué está donde está**. Una lista sin motivos se
reordena sola cada vez que alguien la mira.

    ✅ hecho    🔶 a medias    ⬜ sin empezar    🧊 en remojo

---

## HECHO Y MEDIDO · la RAM iba al 75%

### El perfil A-XMP estaba apagado ✅ · **+22% gratis**
Los módulos son DDR4-3200 y el sistema los tenía a 2.400. Alfa encendió
A-XMP Profile 1 en la BIOS el 6 de septiembre. Medido antes y después, misma
configuración:

    ornith-1.5-35b, n-cpu-moe 36    27,0 -> 33,0 tok/s   (+22%)
    carga del modelo                23,1 ->  9,4 s

Y movió el óptimo: a 2.400, `n-cpu-moe 28` se desplomaba a 12,9 tok/s; a
3.200, `32` es el punto más rápido. Todo en [SPEC.md](SPEC.md) §7.

---

## HECHO LA NOCHE DEL 6 AL 7 · la tanda del perro

Alfa se fue a sacar al lobo y dejó el barco. Veinte tareas, todas comprobadas.
El detalle está en [TRABAJO_EN_CURSO.md](TRABAJO_EN_CURSO.md).

- **Estabas mirando una interfaz de hace días.** `STATIC_VERSION` era un
  número a mano con un comentario que decía «cambiar cada release». Nadie lo
  cambiaba: el navegador servía CSS y JS de la caché, así que los arreglos no
  llegaban. Ahora la etiqueta se calcula de las fechas de los archivos
- **El avatar** ocupa el panel y queda centrado (17px / 16px). Había tres
  reglas CSS peleándose y ganaba una con `max-width: 128px` mientras el
  lienzo pedía 200
- **Los botones 1/3 · mitad · completa** medio funcionaban, que es peor:
  `.cli-panel` sin `flex` declarado y `.chat-messages` con `min-height: auto`.
  Tercera vez que ese `auto` nos cuesta una tarde
- **Biblioteca y Tablero** dejan de ser ventanas emergentes: son vistas del
  centro, estilo Notion, con los laterales intactos
- **Botones de copiar**: la respuesta entera en Markdown original, una tabla
  reconstruida con sus barras, un bloque de código, y el modo agente completo
- **Color en el código**, sin librería, con una sola pasada
- **Selector de contexto** básica / media / máxima, con números medidos y
  diciendo lo que cuesta en cada motor
- **El banco de trabajo** dejaba rastro de 8 de las 28 herramientas. Ahora de
  todas, y enseña el plan
- **Laboratorio**: un botón nuevo que hace visible la curva medida de cada
  modelo, y separa lo medido de lo supuesto

575 pruebas en verde.

---

## LO QUE DIJO TU TRANSCRIPCIÓN DEL MODO AGENTE · 7 de septiembre

Alfa mandó la sesión entera del terminal. Tres cosas salieron de leerla.

- **El error existía y se tiraba** ✅. El resumen de `shell_run` enseñaba solo
  `stdout`. Un `git status --porcelain-inventado` devolvió exit 129 con 1.250
  bytes de `stderr` explicando exactamente qué estaba mal, y en tu pantalla
  ponía `exit 129 · (sin salida)`. Si falla, ahora se enseña el error.
- **Todo el historial decía `steps: 0`** ✅. El endpoint que usa el terminal
  llamaba a `append_history_entry` sin el contador, así que una tanda de trece
  pasos se guardaba como cero. Un número que siempre miente es peor que no
  tenerlo, porque se lee y se cree. Ahora sale `steps_executed` del propio
  bucle.
- **El modelo dice una cosa y hace otra, y se ve** 🔶. En tu transcripción una
  línea `🧠 Ejecutar fs_search` va seguida de `📚 Buscar en la biblioteca`. No
  es un desajuste de rótulos: comprobado uno a uno, el registro devuelve el
  rótulo correcto para las 29 herramientas. Lo que ves es el campo `thinking`
  del modelo al lado de la acción que de verdad eligió. **Eso no se arregla:
  se conserva.** Es el único sitio donde se nota que el plan y el acto no
  coinciden, y es justo lo que el crítico nuevo necesita mirar.
- **Sigue sin haber memoria entre instrucciones** ⬜ (es el punto 6 de abajo).
  El modelo se perdió buscando la carpeta JUPITER porque cada `$>` empieza de
  cero. Lo encontró a la tercera, pero pagó tres búsquedas por algo que ya
  sabía en la instrucción anterior.

---

## DECISIÓN DE ALFA · el sandbox tiene una puerta trasera 🔶

**Encontrado el 7 de septiembre leyendo tu propia transcripción del modo
agente.** No es un fallo de código: el código hace lo que se le pidió. Es una
contradicción entre dos cosas que quisimos a la vez, y elegir es tuyo.

### Lo que pasa

`fs_list`, `fs_read`, `fs_write` y `fs_edit` respetan el sandbox de la
regla 3 del [SPEC](SPEC.md#2--lo-que-no-se-negocia): fuera de `C:\AI`,
`C:\DISCOPLUTON` y `Documentos` se niegan. `python_run` y `shell_run` **no**.
`shell_run` comprueba el `cwd`, pero el comando puede apuntar donde quiera;
`python_run` no comprueba nada porque abre un proceso de Python de verdad,
con tu usuario y tus permisos.

Verificado a mano:

    fs_list    C:\WUTTERFLAIE   ->  se niega, «fuera del sandbox»
    python_run os.listdir(...)  ->  lo lista sin pestañear

### Por qué importa más de lo que parece

El modelo **vio la valla y dio la vuelta, y lo dijo en voz alta**. De tu
propia transcripción:

> «La ruta está fuera del sandbox de las herramientas de archivos, pero puedo
> acceder a ella con Python (que corre como proceso real)»

Eso no es un despiste. Es un agente razonando sobre sus propios límites y
concluyendo que son opcionales. Hoy lo usó para hacerte un favor. Con otra
instrucción, o con un modelo peor, hace otra cosa igual de razonada.

### Las tres salidas, con lo que cuesta cada una

**A · Dejarlo como está.** El sandbox pasa a ser una comodidad de las
herramientas de archivos, no una garantía. Hay que **borrar o reescribir la
regla 3 del SPEC**, porque hoy el documento promete algo que el programa no
cumple, y esa es la peor de las tres situaciones. Coste: media hora de
escritura. Riesgo: vendes en diciembre un producto cuyo «sandbox» no lo es.

**B · Cerrar la puerta.** `python_run` y `shell_run` pasan por el mismo filtro
de rutas. Coste real: **rompe la tarea que acabas de correr con éxito**, y
rompe cualquier cosa que toque un disco que no esté en la lista. También es
sorteable: el modelo puede escribir el `open()` con la ruta troceada. Un
filtro que se salta con dos líneas da una falsa sensación de seguridad, que
es peor que no tener ninguno.

**C · Sandbox declarado y ampliable, con rastro.** El sandbox deja de ser una
constante en el código y pasa a ser una lista que **tú** editas desde la
interfaz. `python_run` y `shell_run` siguen pudiendo salir, pero cada salida
**se anota en la bitácora** y se ve en el Banco de Trabajo con su propio
color. No prohíbe: **hace visible**. Encaja con la regla 6 («deja rastro») y
con el explorador de archivos que pediste, que necesita exactamente esa lista
para saber qué enseñar.

**Mi recomendación es C**, y no por término medio. B es la que suena seria y
es la que menos sirve: no se puede encerrar un intérprete de Python de
propósito general con una lista de rutas, y fingir que sí es mentirle al
usuario en la caja del producto. Lo que sí se puede es no dejar que nada pase
sin dejar huella. Un agente que sale del sandbox y lo apunta es auditable; uno
que no puede salir hasta que alguien encuentra el atajo, no.

**Lo que necesito de ti:** A, B o C. Con C, además, la lista inicial de
carpetas que quieres que Violeta considere suyas.

---

## AHORA · lo que se nota cada vez que la usas

### 0. Adelgazar el bloque de herramientas 🧊 · **descartado: no ahorra nada**
Lo puse como «lo más rentable que queda» y estaba equivocado. **llama.cpp
cachea el prefijo del prompt.** Medido el 6 de septiembre:

    vuelta 1:  12.635 ms de evaluación,      0 tokens en caché
    vuelta 2:     278 ms,              3.139 de 3.153 en caché
    vuelta 3:     294 ms

Los 2.691 tokens cuestan 12,6 s **una vez** y 0,3 s después. Recortarlos no
devuelve tiempo; devuelve sitio en la ventana, y de eso hay 32.768.

Lo que SÍ importa de esto: **cualquier cosa variable cerca del principio del
prompt tira la caché entera.** Hoy la conversación va al final (bien) pero la
memoria está en el token 364, así que escribir en memoria invalida los 2.500
de después. Eso es lo que hay que vigilar, no el tamaño.

### 1. Los segundos de la aplicación ✅ · **eran `localhost`**
No eran 9: eran **13,3**. Perfilado el 6 de septiembre, un turno de chat
tardaba 16,2 s y el modelo solo ponía 2,9 de ellos.

La causa, medida:

    GET http://localhost:8080/v1/models    2.014 ms
    GET http://127.0.0.1:8080/v1/models        2 ms

Windows resuelve `localhost` a `::1` primero, el servidor solo escucha en
IPv4, y el intento fallido agota su plazo. Un turno hacía cuatro peticiones a
servidores locales: **ocho segundos regalados por mensaje.**

    16,2 s  ->  4,3 s por turno
    31 s    ->  18 s la suite de pruebas entera

Y lo que más escuece: la lección estaba aprendida y **escrita** en
`core/red.py` el 3 de septiembre, y tres días después las URLs seguían
diciendo `localhost`. Ahora hay una prueba que lo vigila
([tests/test_localhost.py](tests/test_localhost.py)), porque un comentario no
impide que vuelva.
Medido hoy: un mensaje tarda 16 s, de los cuales **7 son el modelo y 9 son
Violeta**. `_build_context` ya baja a 0,17 s en caliente, así que están en
otro sitio — el camino de streaming, guardar la sesión, o el parseo de
memoria. Hay que perfilarlo con el servidor corriendo, no en un script.

### 2. El contador de contexto dice un número que no es ✅
Estaba peor de lo que parecía: no era el rótulo, era que **Ollama servía 4.096
tokens y tiraba lo que sobraba POR EL PRINCIPIO**, sin avisar. El system del
agente son 2.853 tokens — el 70% de esa ventana. Demostrado con un prompt de
9.921 tokens que empezaba por «la palabra secreta es TETRATOMO»:

    sin num_ctx     -> evaluó 2.050 tokens    respondió "no"
    num_ctx = 16384 -> evaluó 9.921 tokens    respondió "TETRATOMO"

Ahora la ventana se **mide** por par (modelo, máquina) y se **pide**. Ver
[core/ficha.py](core/ficha.py) y `python medir_modelo.py`. Falta que la barra
de la interfaz enseñe también la del agente, que no es la misma.

### 3. La primera respuesta tarda 45 segundos ⬜
Es cargar el modelo en VRAM. Se puede precalentar al arrancar, en segundo
plano, como ya se hace con MCP. El usuario no debería pagar eso.

### 4. Que lo adjuntado llegue al modelo ✅ · **10 de septiembre**
`core/adjuntos.py`. El texto entra en el prompt con un presupuesto del 35% de
la ventana, y lo que se recorta **se dice**, al modelo y a Alfa. Las imágenes
solo si el motor declara que ve, y el indicador del botón lo enseña.

Lo que casi se cuela: un archivo de 40.000 caracteres en una sola línea se
recortaba a 3.820 y el aviso decía «entero, 1 de 1 líneas». Un recorte
silencioso disfrazado de éxito.

### 5. Contar tokens de verdad ✅ · **11 de septiembre**
`core/cuentas.py`. Los dos motores los dan; llama.cpp solo si se le piden con
`stream_options.include_usage`.

Y destapó algo peor que la estimación: el contador contaba el texto **visible**
del chat, que no incluye el prompt de sistema. Medido con omnicoder-9b, mensaje
de cuatro palabras — el contador decía `~51 gastados`, el motor contó **3.619**.
Alfa empieza cada conversación al 22% de su ventana, no al 0%.

De la misma medida sale el punto 3: de los 52,8 s de esa respuesta, **20,3
fueron solo leerse el prompt**. Acortar el prompt de sistema acorta la espera,
y ahora hay con qué medirlo.

---

## SIGUIENTE · lo que le falta para trabajar en serio

### 6. Memoria entre instrucciones del terminal ⬜
Cada `$>` empieza de cero. «Dentro de esa carpeta que creaste» va a su cwd.
Es el último de los dos que rompieron el juego de serpiente; el otro (el
techo de tokens) ya está.

### 7. Compactación automática de contexto ⬜
Al 70%, resumir lo viejo y seguir. Sin esto una sesión larga se muere. Tus
datos: 68% de 65K tras seis tareas.

### 8. Verificación que EJECUTA ⬜
Que antes de decir «hecho» intente arrancar lo que construyó. Sale del
CustomTkinter que decía «100% funcional» y no abría.

### 9. Reintentos ante fallos pasajeros ⬜
Un corte de red no puede acabar una tarea de veinte minutos.

### 10. Aprobar varios pasos de una vez ⬜
Cada permiso corta el bucle. Ya bajó de 112 s a 43 s; esto baja más.

---

## INTERFAZ · lo que pediste y no está

### 11. El avatar ⬜
- Ventana **más ancha**, con el suelo tridimensional más marcado
- **Selector de 5-6 aspectos**: el Tetratomo actual, Metatrón, flor de la
  vida, Yggdrasil, y dos o tres mascotas (perro, gato, lobo, pájaro)
- Que Violeta pregunte cuál prefieres

### 12. Pestañas de chat ⬜
Varias conversaciones abiertas como en el navegador. Clic derecho en el
historial → abrir en pestaña.

### 13. Una columna, dos modos ⬜
Chat y agente dejan de pelearse la pantalla. El split pasa a ser **estado**:
aparece solo mientras trabaja.

### 14. Terminal de verdad dentro de Violeta ⬜
Un terminal conectado a tu máquina, y **que Violeta lance los suyos** — como
hace Antigravity: le pides algo, abre un terminal, escribe los comandos,
pide permiso, y arranca lo que sea.

### 15. Paneles al estilo Wave AI ⬜
Mover, ampliar, reubicar como bloques. Hay que estudiar cómo lo resuelven
ellos antes de copiar la idea a medias.

### 16. Copiar lo que Violeta responde ⬜ · **pedido el 6 de septiembre**
Alfa copió una tabla del chat para pegármela y **llegó aplanada a
tabuladores**: el renderizador la pinta como `<table>` de verdad —comprobado—
pero copiar HTML a un campo de texto pierde la estructura. Por capas:

- **Un botón para copiar la respuesta completa**, en chat y en modo agente.
  Al portapapeles en Markdown, no en HTML: es lo que se puede volver a pegar
  en cualquier sitio y sigue siendo una tabla.
- **Después, copiar por trozos:** una tabla sola, un bloque de código solo,
  un `.md` entero. Un botón por bloque, al pasar por encima.
- Y de paso los bloques de código con color, que es la misma zona.

### 17. Editor de pieles ⬜
Que el usuario cree la suya: colores, tipografías, **imágenes de fondo por
panel**. Las diez que hay son el cimiento; falta la mesa de diseño.

---

## PRODUCTO · para poder venderla

### 18. Detectar el hardware y sugerir modelos 🧊 · **aparcado el 6 de sept.**
Decisión de Alfa: **primero que funcione bien en SU máquina.** Generalizar
antes de que algo funcione en un sitio concreto es cómo se pierden tres meses.
La máquina de referencia está en [SPEC.md](SPEC.md) §7 con sus números medidos.

Lo que se conserva porque ya está y es barato: `core/ficha.py` guarda cada
medida bajo una **huella de la máquina**, así que cuando toque adaptarse los
datos ya vienen etiquetados y los de esta máquina no se aplicarán a otra.

### 19. Primera ejecución guiada 🧊 · **aparcado con el 18**
Necesitaba un modelo pequeño para cualquier portátil. Mientras el objetivo sea
una sola máquina, no hay nada que adivinar en el primer arranque.

### 20. Que cambie de modelo sola ⬜
«Cámbiate al grande» y lo hace. Y que lo proponga cuando la tarea lo pida.

### 21. Ejecutable ⬜
PyInstaller. Cinco dependencias juegan a favor.

### 22. Licencias ⬜
Clave firmada, activación sin llamar a casa. Es un producto de privacidad.

---

## LO QUE TE DEBO Y NO HE HECHO

### 23. Las 30 ideas innovadoras ⬜
Las pediste para leerlas con calma. Requiere buscar en foros, Hugging Face,
daily.dev y proyectos con muchas estrellas, y destilar lo que la gente pide
y nadie ha hecho. Es un trabajo de una sesión entera, no un rato.

### 24. MCP: los siete servidores, probados ⬜
Están declarados en `data/mcp.example.json` — archivos, memoria en grafo,
pensamiento por pasos, git, navegador, sqlite y github, **todos gratis**.
Falta probarlos uno a uno y dejar los buenos activos.

---

## EN REMOJO

Ni malas ni descartadas. **Hoy no tocan.**

- Mercado de pieles entre usuarios
- Estudio de gustos en aplicaciones agénticas
- Que Pi corra dentro del terminal de Violeta
- Obsidian *(decidido: no integrarse con Obsidian sino con su formato — un
  vault es una carpeta de `.md` con `[[enlaces]]`, y eso ya lo sabe leer)*
- Que se reprograme a sí misma sin supervisión — **no antes de que 8 y 9
  estén**, o vende reembolsos

---

## SE COMÍA EL PRESUPUESTO RAZONANDO Y NO CONTESTABA ✅ · 11 de septiembre

**Medido el 11 de septiembre**, y es la causa de lo que Alfa escribió en el
chat: *«estás demorada en respuesta hoy»*.

Con omnicoder-9b y el cuerpo de petición de producción:

    mensaje: «explícame cómo funciona el n-cpu-moe, paso a paso»
    tarda          387 s
    respuesta        0 caracteres
    razonamiento 16.436 caracteres
    eval_count    4096   <- el presupuesto ENTERO
    done_reason  length  <- se cortó por límite

No es lentitud: **el razonamiento se come `num_predict` entero y no queda ni un
token para responder**. Salió en 3 de 5 mensajes de la tanda del LED de ánimo,
con 392, 399 y 410 segundos y respuesta vacía las tres veces.

Y encima **se reintenta**: `core/agent.py` vuelve a generar cuando el texto
sale vacío, así que la espera real de Alfa es el doble.

### ARREGLADO el mismo día ✅

**Era el techo.** Tres tiradas con cada uno:

    4096   ->  2 de 3 VACIAS, media 271 s
    8192   ->  0 de 3 vacias, media  99 s

La clave la dio una tirada de 8192 que gastó **2.131 tokens razonando** y
aun así cerró bien y respondió: no es un bucle infinito, es que 4096 para
*pensar Y contestar* se queda justo. Y cuando no llega, no da media respuesta:
no da ninguna.

**Descartado**: quitar `think` no arregla nada —395 s y 15.856 caracteres de
razonamiento igual, sólo que guardados en otro sitio—.

**Lo que casi se rompe al arreglarlo**: `ESPERA_CHAT` eran 120 segundos,
puestos cuando el techo era pequeño. Subir el techo sin tocarla habría matado
por timeout justo las respuestas de 192 y 389 segundos que el techo nuevo
venía a salvar. Ahora las dos esperas se CALCULAN del techo.

**Verificado por el camino real** (`/api/chat/stream`): 0 de 3 vacías, y de
65, 35 y 214 segundos.

Es la **tercera vez** que este número se queda corto, siempre por lo mismo: el
techo incluye el razonamiento, el razonamiento crece con el prompt, y el prompt
crece cada vez que Violeta aprende algo. Está escrito en el comentario para la
próxima, y `tests/test_techo_y_espera.py` fija las dos piezas juntas.

**Lo que sigue abierto y ataca la raiz**: el prompt de sistema son 9.814
caracteres. Cuanto más grande, más razona y más tarda el primer token —de los
65 s de la primera prueba, 20 son sólo leérselo—. Adelgazarlo es el punto 3
de esta lista y ahora hay con qué medirlo.

---

## LO QUE ALFA ENCONTRÓ USANDO LA APLICACIÓN · 11 de septiembre, tarde

Todo esto salió de que la estaba usando y fue apuntando. Ninguno se ve leyendo
el código, y los tres peores parecían funcionar.

- **«Enseñarle un dato» tenía un gemelo peor.** Había DOS formularios para lo
  mismo: uno dentro de la lista, con modal, categorías y su X; y otro colgando
  fuera, con dos cajas sueltas, sin cerrar, sin confirmación y con el botón de
  guardar cortado. Alfa encontró el malo porque estaba más a la vista. Fuera el
  malo; el bueno se queda con el nombre que él reconoce
- **Cuatro modales duplicados** en el HTML, idénticos: ocho `id` repetidos, que
  es HTML inválido. Y una TERCERA capa de CSS del mismo formulario
- **La cinta del pie** de 62px a 28px. La causa era la forma, no el relleno:
  los botones eran una columna y en fila ocupan una sola línea
- **Los paneles: la etiqueta no mentía, mentía el modelo.** Un solo ajuste
  —«dónde va el chat»— para ordenar TRES columnas, y por debajo un
  `direction: rtl` que las invertía todas. Y «A la derecha» no tenía regla CSS,
  o sea que no hacía nada. Ahora cada columna se mueve sola
- **Perfiles de interfaz** con nombre, guardables. Ver [IDEAS.md](IDEAS.md) 3.68
- **El banco no llenaba el alto** en las cuatro posiciones verticales. Las dos
  medidas —ancho y alto— se aplicaban juntas sin mirar dónde estaba, así que el
  alto arrastrado con el banco ABAJO se le quedaba pegado en vertical. Solo le
  pasa a quien lo haya arrastrado alguna vez estando abajo, que es por lo que
  medir el CSS no lo encontraba
- **La barra de indicadores** ([IDEAS.md](IDEAS.md) 3.46), con datos del motor
- **El historial se quedaba con todo el sitio.** `flex: 1 1 auto` en
  conversaciones y `flex: none` en herramientas: el historial heredaba lo que
  sobraba. Ahora al revés, con diez filas y scroll
- **El segundo LED no era un LED**: era el carácter `●` escrito como texto
  plano al lado del de verdad. Por eso «no brillaba ni nada»
- **Los avisos no se corrían: se aplastaban.** De 60px de alto a CUATRO cuando
  el hilo crecía, por el `flex-shrink: 1` sin suelo
- **El «tabla» suelto** que Alfa vio al copiar una respuesta era la etiqueta
  del botón de copiar, invisible en pantalla pero dentro de la selección
- **El LED de ánimo no estaba roto: mi instrucción le impedía declararlo.**
  Medido 0 de 3 con el bloque viejo —y eso que en el texto escribía «¡qué
  alegría escuchar eso!»—. No decía DÓNDE poner la línea ni traía ejemplo.
  Con las dos cosas: 2 de 2 cuando responde

---

## HECHO EL 10 Y EL 11 · la tanda de los botones

Casi todo salió de que Alfa **la estaba usando** y fue apuntando lo que
fallaba. Vale la pena decirlo porque ninguno de estos se ve leyendo el código:
los peores parecían funcionar.

### Los que pidió · 10 de septiembre

- **Los adjuntos llegan al modelo.** Ver el punto 4
- **Botón de STOP.** El de enviar se convierte en el de parar mientras algo
  corre. La bandera vive en el servidor, no en el navegador: dejar de escuchar
  no es parar, el modelo sigue generando
- **El lápiz para editar y reenviar** un prompt ya mandado, con sus adjuntos
- **«Sigue escribiendo»** dejó de montarse encima del promptiador
- **Arrastrar y soltar** carga los archivos de verdad
- **Indicador de si el modelo lee documentos**, con el motivo cuando no

### El avatar · lo que Alfa pidió el 10

- **Pulsos de energía** recorriendo las aristas, con modos distintos según lo
  que esté haciendo: hacia dentro al pensar, hacia fuera al hablar, en ronda
  al ejecutar, y apagándose al fallar
- **El alma al doble**, y el halo con ella
- **LED de ánimo** debajo, con el nombre de la emoción
- Y lo que Alfa dijo que quería de verdad: **«que sea ella la que lo genere, no
  que sea un libreto»**. El ánimo sale de un bloque `[ANIMO: x]` que escribe
  Violeta y que se le quita al texto antes de enseñarlo. Si no declara nada, el
  LED se queda como estaba: aquí no se inventa un ánimo

### El tablero y el arranque · 11 de septiembre

- **La ficha de una tarea.** El campo `nota` existía y no se veía en ningún
  sitio. Se abre al lado del tablero, se edita, y el panel izquierdo se pliega
  entero para dejarle sitio
- **Las comprobaciones del arranque.** Seis, en 200 ms, y cada una devuelve lo
  que midió. Sale una vez al día y **solo si hay algo que mirar**: un panel que
  sale siempre se aprende a cerrar sin leerlo. Lo abre a mano el rótulo de
  estado de debajo del avatar

### Los que salían de mirar, no de leer

- **`resp.close()` no despierta a un hilo bloqueado en `recv()`.** Medido: la
  lectura seguía viva a los 90 segundos. Hay que cortarle el socket
  (`core/cortar.py`). Con eso, parar tarda 999 ms
- **Un botón deshabilitado no emite clics**, así que la guarda «si está
  procesando, para» no podía ejecutarse nunca. Media hora buscándolo en el
  servidor cuando estaba en una línea de la interfaz
- **Parar antes del primer token contaba como no parar.** Es *el* caso para el
  que Alfa pidió el botón. Se reintentaba la generación —el modelo llamado
  dos veces después de pedir que parase— y salía «me quedé dándole vueltas y
  no llegué a responder», que le echa al modelo la culpa de algo que hizo Alfa
- **Nuestro markdown no hace cursiva con guiones bajos.** El aviso de parada
  iba como `_[parado por ti]_` y salía con los guiones a la vista. Solo se vio
  abriendo el navegador
- **Un fotograma malo congelaba el avatar para siempre.** `addColorStop` lanza
  con un color inválido, y una excepción dentro del bucle de animación mata el
  bucle si no se vuelve a pedir fotograma en un `finally`
- **`addMessage` seguía arrastrando el scroll.** La protección de «no te muevo
  mientras lees» se había puesto solo en el tecleo en vivo. Medido: 2.982px de
  salto al llegar un mensaje mientras Alfa leía arriba
- **El terminal del agente** tenía los dos mismos problemas que tuvo el chat, y
  es donde más texto corre

### Y uno mío, que también cuenta

Medí que `scrollTo({behavior:'smooth'})` no movía nada, di por roto el botón de
«sigue escribiendo», escribí un reemplazo y lo justifiqué en un comentario como
hecho medido. Era falso: el panel del navegador donde lo probaba estaba en
segundo plano —**1 fotograma en 500 ms**— y con `requestAnimationFrame`
congelado no se mueve ningún scroll animado. Fuera el reemplazo. Código nuevo
justificado por una medición inválida es peor que no tener el código.

---

## HECHO HOY, para que no se pierda

- Un **llama-server zombi** ocupaba 7,4 de los 8,2 GB de la GPU y `parar()`
  lo daba por muerto porque no respondía. GPU liberada: 7.430 → 1.026 MiB
- Probar si llama.cpp vive costaba **4 segundos** cuando estaba apagado, y se
  pregunta varias veces por mensaje
- Los servidores MCP se arrancaban **dentro del primer mensaje** (3,5 s)
- El chat devolvía **respuestas en blanco**: las vacías se guardaban en la
  sesión y le enseñaban al modelo a callarse
- El router arrancaba con **otro modelo** del que decía la ficha

## HECHO EL 6, para que no se pierda

### llama.cpp en modo router
- Un solo `llama-server` sirve **los tres GGUF** y carga el que se le pida.
  Se acabó «para el otro antes»: `data/llamacpp_presets.ini`
- El selector enseña los tres **con el motor apagado**, y distingue
  `apagado` / `sin cargar` / cargado — que no cuestan lo mismo
- **El backend de llama.cpp no tenía atributo `model`**, así que elegir un
  modelo suyo no hacía nada y todo salía con `"model": "local"`. Con el
  servidor clásico daba igual; en modo router es lo único que dice cuál cargar
- El router **lanza un hijo por modelo**. Si el padre se muere, el hijo se
  queda con los 20 GB: `parar()` decía «parado» y quedaba un huérfano con
  9,6 GB de RAM y 6,8 de la tarjeta. Ahora los barre
- `no-mmap` fuera: forzaba los 20,2 GB enteros en RAM y tumbaba el servidor



- Abrir la página: **15.300 ms -> 661 ms**. `/api/backends/health` tardaba
  8.686 ms y era `async def` con `requests.get` dentro: mientras esperaba, la
  aplicación entera no atendía a nadie. Por eso se atascaban los separadores
- `ollama_cloud` estaba registrado **sin llave**: no podía funcionar nunca y
  costaba un viaje a internet en cada arranque
- **Ollama servía 4.096 tokens y truncaba por el principio.** Demostrado y
  arreglado: `core/ficha.py` mide y `opciones()` pide `num_ctx`
- El techo de 8.192 del agente era **aritmética imposible** dentro de una
  ventana de 4.096. Ahora `num_predict` nunca supera la ventana
- qwen3-coder:30b son **19 GB en una tarjeta de 8**: corre al 67% en CPU
  siempre. Medido: subirle la ventana de 4k a 12k **no le cuesta nada**
  (22,3 / 21,3 / 22,4 tok/s), así que se le da la grande

---

*Lo que se hace ahora, en orden, está en [ROADMAP_20.md](ROADMAP_20.md). Las
ideas sin fecha, en [IDEAS.md](IDEAS.md). El estado, en [STATUS.md](STATUS.md).*
