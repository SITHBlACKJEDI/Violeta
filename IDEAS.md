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

## 4 · Memoria y conocimiento

| | Idea | De | Estado |
|---|---|---|---|
| 4.1 | **Conectar con Obsidian** o equivalente libre | Alfa | ❓ ver abajo |
| 4.2 | Compactación automática de contexto | Celestia | 📋 #8 |
| 4.3 | Biblioteca, tablero, bitácora | — | ✅ |
| 4.4 | Limpiar el ruido de la memoria | Celestia | ✅ |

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
| 5.1 | 22 herramientas propias | ✅ |
| 5.2 | Cliente MCP | ✅ |
| 5.3 | `python_run` | ✅ |
| 5.4 | **Skills**: paquetes de instrucciones para tareas repetidas | 📋 |
| 5.5 | **Hooks**: que algo se dispare solo al ocurrir X | 📋 |
| 5.6 | **Conectores** a servicios (correo, calendario, GitHub) — vía MCP | 📋 |
| 5.7 | Tareas con hora: «cada día a las 8, mírame las noticias» | 📋 |
| 5.8 | Que lo adjuntado llegue al modelo | 🔨 #6 |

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
