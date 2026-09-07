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

### 4. Que lo adjuntado llegue al modelo 🔶
El botón, el arrastre y la lista funcionan. **El contenido no llega.** Texto
al prompt; imágenes solo si el modelo ve.

### 5. Contar tokens de verdad 🔶
Ahora son ~4 caracteres estimados. Por eso el rótulo lleva `~`.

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
