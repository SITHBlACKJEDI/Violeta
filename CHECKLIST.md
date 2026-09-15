# Checklist · todo lo que queda

**11 de septiembre de 2026.** Alfa lo pidió así: *«haz un checklist de todo lo
pendiente además de lo que estamos arreglando ahora, recoge de toda nuestra
conversación desde este momento hasta todo lo anterior que se nos ha quedado en
el camino»*.

Esto es **una sola lista con todo**, ordenada por lo que duele. Los archivos
siguen donde estaban — el detalle y el porqué de cada idea está en
[IDEAS.md](IDEAS.md), lo hecho y medido en [PENDIENTE.md](PENDIENTE.md) — pero
aquí está el recuento completo, sin que haya que abrir tres sitios.

    ⬜ sin empezar   🔶 a medias   🧊 en remojo   ✅ hecho hoy

---

## LA TANDA DEL AGENTE · lo siguiente, y lo más grande

Alfa, 11 de septiembre: *«vamos a detectar todo el funcionamiento del agente,
cómo está funcionando, y le daremos una calificación de agente, y haremos
mejoras para potenciarlo más; quiero afilar muchísimo al agente que quede casi
perfecto para empezar a hacer trabajo en SKILLS Y MCP»*.

### A1. La auditoría del agente ⬜ · **lo primero**
Leer su comportamiento real —la tanda de 9 pasos que Alfa mandó ya está
analizada— y ponerle **una calificación por dimensión**, no una nota global: no
se mejora lo que no se mide por partes.

Las dimensiones que propongo medir, contra OpenCode / Claude Code:
planificación · memoria entre pasos · rectificación · verificación · coste ·
transparencia · recuperación de fallos.

### A2. Plan explícito antes de actuar ⬜
Hoy decide paso a paso sin enseñar el plan entero. Encadenó 9 pasos sin
perderse, que ya es mucho — pero Alfa no puede ver a dónde va hasta que llega.

### A3. Memoria entre pasos ⬜
Cada paso recibe el historial como texto. No hay estructura: lo que aprendió en
el paso 3 no está disponible como *dato* en el paso 7, sólo como transcripción.

### A4. Rectificar ⬜
Si un paso sale mal, sigue. No hay «esto no era, vuelvo atrás», que es la
diferencia entre encadenar y razonar.

### A5. Verificación que EJECUTA ⬜
Dice «tarea completada» sin comprobarlo. Escribir un archivo y no volver a
leerlo es declarar victoria sin mirar.

### A6. Ver los archivos editándose en vivo ⬜ · **la grande**
Alfa: *«que se vea cuando está editando el código, que encienda o ilumine el
archivo que está trabajando y las franjas que está escribiendo»*.

**Y aquí hay un problema de fondo, no de pintura:** hoy el agente escribe el
archivo de golpe con `fs_write`, así que **no hay un «mientras escribe» que
mostrar**. Para verlo en vivo hay que cambiar *cómo escribe* —por trozos, con
eventos— no sólo cómo se pinta. Es una tanda entera, y va después de A2–A5
porque esas son las que lo hacen buen agente; ésta lo hace *mirable*.

### A7. Un roadmap nuevo si hace falta 🔶
Alfa lo dejó abierto: *«traza un nuevo plano o un roadmap si es necesario»*.
Se decide al terminar A1: con las calificaciones delante se sabrá si lo que
queda cabe en el ROADMAP_20 o pide uno propio.

---

## AHORA MISMO · lo que Alfa tiene delante y no está

### 1. El suelo del avatar ✅ · **11 de septiembre**
Se mueve, se ve, y ahora lleva **su cifra en el borde del marco** con barrita de
escala. Alfa tenía razón en dudar: la rejilla marcaba los tok/s reales, pero un
velocímetro sin escala es una animación — no hay contra qué comparar.

~~*Lo que decía antes:*~~
Alfa, hoy: *«el efecto del suelo en movimiento a tokens por velocidad no se ve
aún, creo, lo voy a comprobar»*.

El código está y la fórmula está medida (2,4 s por vuelta a 33 tok/s; 12,1 a
6). **Pero nunca lo he visto correr**: lo verifiqué con el panel del navegador
oculto, y ahí `requestAnimationFrame` está congelado —1 fotograma en 500 ms— así
que ninguna animación avanza. O sea que no tengo prueba de que funcione.
Lo primero es que Alfa mire; si no se mueve, se mide con la ventana delante.

### 2. Los sub-botones de Memoria, ¿a la mitad de ancho? ⬜ · **sigue pendiente**
Alfa pidió *«de la mitad de amplitud horizontal de los otros»*. Están a 228 de
263 px, no a la mitad literal (~130), porque a esa anchura «Preferencias» y
«Personalidad» se cortan. **Pendiente de que él decida** si lo quiere literal.

### 2b. Los sub-botones al centro ✅ · **11 de septiembre**
Idea de Alfa: que los sub-botones de memoria abran el panel completo, como
Chat, Biblioteca y Tablero. Hecho — y es mejor que lo que había, no sólo más
grande: pone **el centro como espacio de trabajo y el panel izquierdo como
índice**, que es cómo funcionan VS Code y Antigravity.

### 2c. Lo mismo para lo demás ⬜
Si funciona para la memoria, funciona para la bitácora, las habilidades y los
avisos. Cada botón del panel izquierdo, su panel en el centro.

### 3. Los tres botones del pie, sueltos ⬜
*«El cambio en los botones inferiores te quedó muy bien pero ahí debemos
trabajar aún más, están como muy sueltas esas tres opciones, ahí añadiremos más
luego.»* Esperando a saber qué más va, porque la agrupación se decide con la
lista completa, no con tres.

### 4. La burbuja de pensamientos, segunda vuelta ⬜
*«Me gustó, el globo de mensajes está bonito, aún se puede mejorar, ya lo
haremos en las siguientes rondas.»* Pendiente de que diga qué le cambiaría.

---

## LA ESPERA · el problema más caro que queda

### 5. La primera respuesta tarda 45-65 segundos 🔶
Medido hoy: de 65 s, **20 son sólo leerse el prompt de sistema**, que son 9.814
caracteres. Ya está a la vista en la barra de indicadores; lo que falta es
atacarlo.

- Adelgazar el prompt de sistema — es lo que más rinde y hay con qué medirlo
- Precalentar el modelo al arrancar, en segundo plano, como ya se hace con MCP

### 6. Compactación automática de contexto ⬜
Cuando la ventana se llena, resumir lo que llevamos en vez de tirar el
principio en silencio. El aviso ya existe (la burbuja lo dice al 75%); falta
que se pueda hacer.

---

## EL TABLERO Y EL PANEL DERECHO · lo que falta de lo de hoy

### 7. Combinar piezas y armar tu propio tablero ⬜
Alfa: *«si le añade algo que le guste de los otros tableros y personalizar su
propio tablero también sería interesante»*. Las piezas ya están sueltas
—anillo, aguja, barra, cifra, curva, LEDs— justo para esto. Falta la lista que
deje elegir cuáles van.

### 8. VRAM de la tarjeta ⬜ · **su límite más duro, y no se ve**
8 GB, y hoy no aparece en ninguna parte de la aplicación. Hace falta leer
`nvidia-smi`. Es el dato que explica la mitad de los «va lenta hoy».

### 9. La curva de las últimas respuestas 🔶
La consola de telemetría la dibuja, pero sólo con lo que se acumula en esta
sesión: al recargar se pierde. Falta guardar el historial.

### 10. «Qué está haciendo ahora», condensado 🔶
La torre de control lo enseña cuando el agente trabaja, pero sale de la fase
del chat. Lo bueno está en el Banco de Trabajo y falta resumirlo en una línea.

### 11. Minutos de modelo en el tablero ⬜
Se acumulan ya en la barra de indicadores; falta llevarlos arriba.

### 12. LED de «Red» ⬜
Saber si hay internet. Es el único de los cuatro LEDs del cuadro de mandos que
hoy no tiene dato detrás.

### 13. Temperatura de la GPU 🧊
Bonito, poco accionable. Después de la VRAM, si acaso.

---

## LA INTERFAZ · lo pedido y no hecho

### 14. Configuración por pestañas ⬜ · [IDEAS 3.65](IDEAS.md)
General · Personalidad · Modelos · Agente · Interfaz · Memoria · Carpetas y
permisos · Avanzado. Con un **«cómo estaba esto antes»** por pestaña, que es lo
que hoy no existe y hace falta.
*(Sonido y Voz fuera hasta que haya algo que configurar en ellas.)*

### 15. La cinta de opciones vertical ⬜ · [IDEAS 3.67](IDEAS.md)
La pestaña acostada del Banco replegado le gustó: *«es bonita, le da estilo»*.
Va después de las pestañas de Config, porque las dos tocan lo mismo —dónde vive
cada cosa— y hacerlas seguidas evita moverlas dos veces.

### 16. Perfiles de interfaz, fuera del navegador 🔶 · [IDEAS 3.68](IDEAS.md)
Funcionan, pero viven en `localStorage`: son de ese navegador. El día que dos
personas usen la misma Violeta —que es medio caso de uso que él nombró— tienen
que ir a `data/`.

### 17. Pestañas de chat ⬜
### 18. Una columna, dos modos ⬜
### 19. Terminal de verdad dentro de Violeta ⬜
### 20. Paneles al estilo Wave AI ⬜
### 21. Editor de pieles ⬜
Aquí irían el **Cuadro de mandos** y la **Consola de telemetría** como pieles
del tablero: son dos gustos del mismo dato, y eso debería elegirlo cada
usuario.

### 22. Reorganizar el panel derecho 📋 · [IDEAS 3.56](IDEAS.md)
### 23. Las pestañas del borde 📋 · [IDEAS 3.57](IDEAS.md)
### 24. Iconos del modo agente 📋 · [IDEAS 3.58](IDEAS.md)
### 25. La cinta inferior del modo agente 📋 · [IDEAS 3.59](IDEAS.md)

---

## EL AVATAR

### 26. `[GESTO: giro]` — las piruetas ⬜ · [IDEAS 3.64](IDEAS.md)
Que las pida **ella**, por el mismo canal del ánimo. Una pirueta automática
cada cinco minutos es un salvapantallas; una que ella decide es un gesto.

### 27. Aburrimiento por reloj ⬜
El único que NO ataría a su declaración: llevar diez minutos sin que Alfa
escriba es un dato objetivo.

---

## EL AGENTE · lo que le falta para trabajar en serio

### 28. Memoria entre instrucciones del terminal ⬜
### 29. Verificación que EJECUTA ⬜
### 30. Reintentos ante fallos pasajeros ⬜
### 31. Aprobar varios pasos de una vez ⬜
### 32. «Sigue escribiendo» y marca de parada en el terminal 🔶
El botón ya está en los dos sitios; la marca visible de parada sólo en el chat.

### 33. Mandarle otro mensaje mientras trabaja ⬜ · [IDEAS 3.60](IDEAS.md)
Con la distinción que ya está pensada: **corregir** / **añadir** / **encolar**.

---

## LO QUE VIOLETA HACE POR SÍ MISMA

### 34. El arranque, lo que le falta 🔶
Las seis comprobaciones están. Faltan, en orden de lo que más valdría:
- **Aprendizaje**: cuántas cosas nuevas guardó ayer. Es el único de la lista
  que Alfa pidió y no está
- **Las herramientas**: que las 30 respondan, no sólo que estén registradas
- **Comparar con ayer**: «tienes 4 GB menos libres que ayer» vale más que
  «4 GB libres», porque una tendencia es una noticia y un número no
- **Que lo cuente ella**, con su voz, sin sustituir la tabla

### 35. DimensionV ⬜ · [IDEAS 3.61](IDEAS.md)
El panel donde aprende a programarse. V0 / V1 / V2, y sólo con los modelos
buenos (ornith, qwen3.6, qwen3.8 cuando quepa).

### 36. Violeta maneja TODA la aplicación 🔶 · [IDEAS 3.51](IDEAS.md)
### 37. El índice maestro 🔶 · [IDEAS 3.50](IDEAS.md)
Que cualquier modelo sepa todo lo que puede hacer.

### 38. `/gauntlet` como comando ⬜ · [IDEAS 3.47](IDEAS.md)
### 39. La lista de comandos del terminal ⬜ · [IDEAS 3.48](IDEAS.md)
### 40. Panel IDE ⬜ · [IDEAS 3.53](IDEAS.md)
### 41. Panel de gráficos (ÓPTICA) ⬜ · [IDEAS 3.54](IDEAS.md)

---

## PRODUCTO · para poder venderla el 2 de diciembre

### 42. Ejecutable ⬜
### 43. Licencias ⬜
### 44. Que cambie de modelo sola ⬜
### 45. Detectar el hardware y sugerir modelos 🧊
### 46. Primera ejecución guiada 🧊
### 47. MCP: los siete servidores, probados ⬜
### 48. Las 30 ideas innovadoras ⬜ · **se las debo desde agosto**

---

## LA PUERTA TRASERA DEL SANDBOX 🔶

Sigue abierta y **es la deuda más seria de esta lista**, porque no se nota
hasta que se nota. Decisión tomada (opción C): las carpetas son por usuario en
`data/carpetas.json`, `python_run` y `shell_run` pueden salir de ellas, y todo
queda registrado. El detalle está en [PENDIENTE.md](PENDIENTE.md).

---

## LO DE FUERA · cinco repos, dos programas, y qué entra

**15 de septiembre de 2026.** Alfa: *«necesito que hagamos una pausa y me
ayudes a estudiar los siguientes repos si podemos integrar algo de ellos a
Violeta… quiero tu opinión de cada uno»*.

De los cinco, **entra uno entero, dos entran como idea suelta, y dos no
entran**. La vara de medir fue siempre la misma y no la elegí yo: cinco
dependencias, local, gratis, y vendible el 2 de diciembre.

### 49. ANYDOC ✅ decidido · **el único que entra de verdad**
Rust con rueda de Python, MIT, de Firecrawl. Convierte Word, PowerPoint,
Excel, OpenDocument, RTF, EPUB, CSV y PDF a markdown limpio.

Medido en esta máquina, no leído:

| | |
|---|---|
| rueda | `cp310-abi3` — vale en 3.14 sin compilar, **sin Rust** |
| dependencias que arrastra | **cero** |
| convertidos | **8 de 8** de sus archivos reales |
| .docx de 300 KB | 107 ms |
| .xlsx de 1,4 MB | 261 ms |
| con la red **cortada** | convirtió igual, incluido un PDF de 9,2 MB |

Esa última fila es la que decide: `to_markdown` no sale a internet. El OCR de
pago existe (`NeedsOcrError`, `HostedError`) pero hay que pedirlo. **Regla
dura: nunca activarlo.** Un PDF escaneado se avisa, no se paga.

Lo que arregla: la Biblioteca hoy lee `.md` y `.txt`. El disco de Alfa está
lleno de `.docx` y `.pdf` que el agente **no puede abrir**.

**El pero, y es serio:** ese PDF de 9,2 MB dio 9,2 millones de caracteres.
El techo son 8.192 tokens. Convertir es lo fácil; **anydoc sin trocear y
buscar no sirve de nada**. Va junto con el 50, o no va.

### 50. Trocear y buscar lo convertido ⬜ · **no es opcional**
Partir por títulos, guardar los trozos, y que el agente pida el trozo que
necesita en vez de tragarse el archivo. Sin esto el 49 es un botón que cuelga
Violeta con el primer PDF gordo.

### 51. Diagramas: la idea de Archify, sin Archify ⬜
Archify (Node, MIT) hace que el agente emita **JSON con tipos** y un
compilador determinista dibuje el HTML/SVG. Exporta PNG, SVG, WebM.

La idea es buena y ya es la nuestra: `[MEMORY:*]`, `[AGENTE]…[/AGENTE]`,
`[ANIMO: x]` son exactamente eso. Un modelo de 8 GB no dibuja SVG fiable;
emitir `{"nodos": […], "flechas": […]}` sí sabe.

**No se coge el repo: se coge el patrón.** Un `core/diagramas.py` de stdlib
que reciba ese JSON y escriba SVG. SVG es texto y Python escribe texto: cero
dependencias, cero Node en el instalador de diciembre. Del repo se mira sólo
**cómo nombraron los campos** — ese diseño ya está pensado y es gratis.
Se pinta en el espacio de trabajo del centro, que ya existe.

### 52. Caída a otro motor cuando el bueno no contesta ⬜
Lo único de **OmniRoute** que vale aquí. El repo es una pasarela Node para
repartir entre proveedores de pago: Violeta ya tiene eso en `motores.py` +
`data/motores.json`, y no hay proveedores de pago.

Pero el 11 de septiembre **2 de cada 3 respuestas salieron vacías** a los
390 s. Si el motor grande no contesta a tiempo, caer al pequeño y decirlo, en
vez de devolver nada. Treinta líneas en `motores.py`, no una dependencia.

### 53. El agente edita en un `git worktree`, no en la carpeta viva ⬜
Lo único de **ORCA ADE** (MIT, escritorio) que vale: aísla cada agente en su
propio worktree de git.

Lo de correr **agentes en paralelo no cabe**: con 8 GB de VRAM un modelo ya
llena la tarjeta, y en agosto se decidió que Violeta es un agente único. Eso
no se toca.

Lo que sí: `git worktree add` es **un comando**, y es la red de seguridad que
le falta a A5 y A6. Si el agente se equivoca editando, se tira la rama y no ha
pasado nada. Violeta ya registra todo y ya usa git.

### 54. OMARCHY: cero código, una lección de producto 📋
Alfa acertó — es una distro Arch + Hyprland de DHH, y Violeta corre en
Windows. No hay nada que copiar.

Pero lo que vende Omarchy no es software: es **criterio ya tomado**. Un
comando, todo configurado, elige tema y a trabajar. Es gratis y aun así tiene
una comunidad enorme detrás.

Eso apunta directo al 42, 45 y 46. **La competencia de Violeta no son otros
agentes: son las dos horas que alguien pierde configurando Ollama.** Si el
instalador mira la tarjeta, elige los modelos que caben y abre algo que ya
funciona, ése es el movimiento de Omarchy.

Y lo otro: Omarchy pone el **selector de temas** como titular. Los cinco
estilos de terminal y el 21 (editor de pieles) no eran un capricho — un
proyecto con comunidad masiva los vende como argumento principal.

---

## OBSIDIAN Y OPENNOTEBOOK · lo que hay de verdad en el disco

Alfa: *«exploremos la posibilidad de conectar Violeta a Obsidian y a
OpenNotebook, estos dos los tengo en mi PC»*. Fui a mirar antes de diseñar
nada, y lo que encontré cambia el orden de las cosas.

**Obsidian** está instalado, con **una** bóveda: `C:\AI\BUNKER`. Dentro hay
**un solo `.md`** — `Bienvenido.md`, 204 bytes, el que trae Obsidian de
fábrica — y cuatro «Sin título» vacíos. Sin tocar desde el 13 de abril.

**OpenNotebook** en `C:/DISCOPLUTON/OpenNotebook` tiene `SurfSense/docker/`
con un `postgresql.conf` y una carpeta `searxng`. **No hay compose, ni código,
ni aplicación.** Es una descarga a medias: no está instalado.

Conectar no es lo difícil. Una bóveda es una carpeta de `.md`, la Biblioteca
ya lee carpetas y `data/carpetas.json` ya autoriza carpetas. Es una tarde.
**Lo que no hay es qué leer.**

### 55. Violeta ESCRIBE en la bóveda ⬜ · **primero esto**
Al revés de como suena. Cada conversación que merezca la pena, cada habilidad
creada, cada entrada de bitácora, sale como `.md` con enlaces `[[así]]` en
`C:\AI\BUNKER`.

Así la bóveda **se llena sola con trabajo real** en vez de a mano, y la vista
de grafo acaba siendo el mapa de lo que Violeta ha hecho. Y es argumento de
venta el 2 de diciembre: *escribe sus notas en tu Obsidian*.

### 56. Y después la lee ⬜
Cuando haya algo dentro: indexar la bóveda, seguir los `[[enlaces]]`, y que el
agente cite de qué nota sale lo que dice. Con el 50 ya hecho, esto es poco más
que apuntar la Biblioteca a esa carpeta.

### 57. OpenNotebook 🧊 · **en remojo, y con motivo**
SurfSense quiere Postgres con pgvector y SearXNG en Docker, permanentes.
Docker está (29.3.1), pero esos contenedores pelean por los 32 GB con el
modelo que ya ocupa la tarjeta.

Y el problema de fondo no es la RAM: sería **un segundo sitio donde viven los
hechos**, al lado de la memoria de Violeta. Dos sitios que se separan. Eso es
justo lo que la regla de Alfa avisa. Si algún día hace falta búsqueda
semántica, mejor dentro de Violeta que en una torre aparte.

---

## Lo que encontré de paso

`docs$f.pdf`, en la raíz del repo, commit `fcfd5a0`. Son 59 KB de un
*«No se encuentra el archivo — ERR_FILE_NOT_FOUND»* impreso a PDF desde el
navegador. El `$f` del nombre es una variable de shell sin expandir: salió de
un heredoc mío. Está versionado. **Hay que borrarlo.**


---

## EN REMOJO · ni malas ni descartadas

- Mercado de pieles entre usuarios
- Estudio de gustos en internet
- Ejemplos de aciertos propios para el prompt
- Que se reprograme sin supervisión — **no antes de que 29 y 30 estén**
- Multiagente — decidido en agosto: Violeta es un agente único
- Qwen3.8 — no cabe en 8 GB, y el motivo está medido en [IDEAS 3.63](IDEAS.md)
- OpenNotebook / SurfSense — el porqué, en el 57

---

## Hecho hoy, 11 de septiembre

Para que se vea contra qué se compara lo de arriba.

**Lo que se rompía sin verse**
- Parar antes del primer token contaba como no parar
- Se comía el presupuesto razonando: **2 de 3 respuestas vacías** tras ~390 s
- El contador de contexto iba **70 veces corto** (decía ~51, eran 3.619)
- Los avisos no se corrían: se **aplastaban** de 60 px a 4
- El banco no llenaba el alto en las cuatro posiciones verticales
- `addMessage` arrastraba el scroll 2.982 px
- Cuatro modales **duplicados** en el HTML, ocho `id` repetidos
- El texto de Hechos salía **en vertical**, letra por letra
- El modal de memoria: `.edit-row` **nunca tuvo estilo**
- El segundo LED del avatar **no era un LED**: era el carácter `●`
- El LED de ánimo no estaba roto: **mi instrucción le impedía declararlo**
- Personalidad a 0, por lo mismo
- El «tabla» suelto al copiar era mi botón de copiar

**La segunda tanda de la tarde**
- **El modo agente no sabía quién era**: decía «Soy Claude, desarrollado por
  Anthropic». Su prompt tenía «Violeta» 4 veces y no le decía qué modelo
  llevaba; el del chat, 18 veces y arranca diciéndoselo. Hicieron falta **dos
  pasadas**: con la identidad sólo al principio pasó a decir «Me llamo
  OmniCoder, no Violeta»
- **Cinco estilos de terminal** elegibles: Neón, Glifos, Bitácora, Ámbar, Papel
- **El visor de la Biblioteca**: separador arrastrable, scroll horizontal
  (era `overflow-x: hidden`, escondía a propósito) y pestañas con su ×
- **El velocímetro de la rejilla** y los anillos que se explican al pasar
- **El separador del banco**, que rompí yo por olvidar `rzbanco` en el grid

**Lo que se construyó**
- Las comprobaciones del arranque · Los tokens de verdad · La barra de
  indicadores · El suelo-carretera · Los paneles con perfiles · El tablero con
  cinco montajes · La burbuja de pensamientos · El SkillKreator · La memoria en
  el panel izquierdo

**Errores míos, apuntados porque cuentan**
- Di por roto el «sigue escribiendo» midiendo con el panel del navegador
  oculto, donde rAF está congelado. Escribí el reemplazo y lo justifiqué como
  medido. Revertido.
- Escribí que «hay UNA habilidad creada»: hay tres. Confundí las habilidades de
  Violeta con la categoría de memoria que se llama igual.
- Puse los selectores como `.nav-memoria` con el elemento llevando
  `nav-memoria` de **id**. Seis reglas que no seleccionaban nada.

---

*Las 802 pruebas en verde. Todo subido a GitHub, commit a commit.*

*Actualizado el 11 de septiembre de 2026, por la tarde.*
