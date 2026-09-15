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

## LA COLA · las 20 siguientes, en orden

**15 de septiembre de 2026, por la noche.** Alfa: *«dame el checklist de las
siguientes 20 tareas que programaremos para saber qué es lo que estamos
haciendo y qué es lo que haremos en las próximas horas»*.

Van en orden de ejecución, no de importancia. El criterio, en tres reglas:

1. **Primero lo que está a medias.** Hay una tarea marcada «en curso» que no lo
   está y cuatro «en revisión» sin cerrar. Empezar cosas nuevas encima de eso
   es cómo se acumulan diez cosas al 80 %.
2. **Después lo que hace mentir a Violeta.** Un fallo que se ve se arregla; uno
   que suena seguro y es falso, no.
3. **Y luego, por dependencia.** Nada que necesite algo que aún no existe.

Las horas son de trabajo mío, medidas contra lo que han costado cosas
parecidas esta semana. Las cuatro primeras caben en una sesión.

### YA HECHO HOY · para saber contra qué se compara

| | | |
|---|---|---|
| ✅ | **60** El tablero completo al modelo | decía «los 15 sin empezar» de 32 |
| ✅ | **58** Un solo cerebro cargado | 13,4 GB devueltos · ×2,3 de velocidad |
| ✅ | **59** Techo de razonamiento | 6.431 tokens para cuatro líneas |

---

### BLOQUE 1 · lo que está a medias (≈ 3 h)

**1. Botón de parar el modo agente** · 30 min · *está marcado «en curso» y no
existe*
Comprobado hoy: `/api/parar` acepta `"agente"`, `agent_mode` mira la bandera en
cada paso y `server.py` registra el carril. **El backend está entero.** Lo único
que falta es el botón. Es la tarea más barata de toda la lista y lleva días
puesta como si estuviera empezada.

**2. Las cuatro herramientas de tablero** · 1,5 h · *mover, borrar, editar,
terminar*
Hoy sólo hay `tareas_ver` y `tareas_crear` de 30 herramientas. Violeta le dijo
a Alfa que podía «crear o eliminar tareas con confirmación» y **eliminar no
existe**. Permiso en las destructivas. Da igual el modo: el chat delega en el
agente con `[AGENTE]`, así que desde los dos se podrá lo mismo.

**3. Que lo adjuntado llegue también en modo agente** · 45 min
`_con_adjuntos` existe y funciona en el chat. Cerrar la que lleva en «en
revisión» y comprobar el camino del agente.

### BLOQUE 2 · lo que hace que Violeta mienta (≈ 2 h)

**4. El JSON inventado de las llamadas a herramientas** · 45 min · **nuevo, de
hoy**
Violeta imprimió `{"command": "list_models", "parameters": {…}}`. Esa llamada
**no existe**: la herramienta sólo acepta `{"tema": "modelos"}`. El contenido de
la respuesta era correcto —la herramienta sí se ejecutó—, así que lo que enseñó
encima era una traza **inventada por el modelo imitándose a sí misma**. Eso es
peor que un error visible: parece registro real. O se enseña la llamada de
verdad, o no se enseña ninguna.

**5. Que no afirme sobre lo que no ha mirado** · 1 h
El mismo patrón que el tablero recortado, generalizado. Toda herramienta que
devuelva una lista tiene que decir si la cortó. Una regla, no quince parches.

**6. Ficha medida de `ornith-1.5-35b`** · 20 min de trabajo, minutos de máquina
No tiene ficha: el chat cae a un valor a ciegas. Y Violeta le dijo a Alfa que
«la curva de cada uno está en Laboratorio» — de ornith no hay ninguna.

### BLOQUE 3 · Telegram (≈ 3 h)

**7. El conector como interfaz** · 45 min
`recibir`, `responder`, `adjuntar`. Se escribe primero para que WhatsApp
—y lo que venga— sea un archivo nuevo y no reabrir el chat entero.

**8. Telegram funcionando** · 2 h
API de bots por HTTPS, long polling con `getUpdates`, token gratis de
@BotFather. **No añade dependencias**: `requests` ya está.

**9. El candado del `chat_id`** · 30 min · **no es opcional**
Atado al `chat_id` de Alfa y a nadie más. Detrás de ese bot hay `python_run` y
`shell_run`: un bot abierto es una puerta a su PC. El token a `data/`, que no
se versiona. **Esto no se separa del 8: sale junto o no sale.**

### BLOQUE 4 · darle ojos y manos al agente (≈ 3 h)

**10. Arrastrar y soltar en la ventana del agente** · 1 h
Medido: el `drop` es de documento, pero los archivos acaban en la caja del
**chat**. El agente tiene la suya y no recibe nada.

**11. El arroba `@`** · 2 h
No existe en ninguna parte de la interfaz. Autocompletado de la carpeta de
trabajo y las autorizadas. **Adjuntar sube el contenido; `@` señala una ruta** y
deja que el agente decida si la lee entera, la trocea o sólo mira el nombre.

### BLOQUE 5 · afilar el agente, que es donde está el trabajo (≈ 6 h)

Aquí empieza lo que Alfa dijo que era la prioridad de verdad. Todo esto ya
estaba planeado como A1-A5.

**12. A1 · Calificación del agente por dimensión** · 1,5 h
Planificación, memoria entre pasos, rectificación, verificación, coste. **Una
nota por dimensión, no una global**: no se mejora lo que no se mide por partes.

**13. A2 · Plan explícito antes de actuar** · 1,5 h

**14. A3 · Memoria entre pasos** · 1,5 h · *el paso 7 no sabe qué hizo el 3*

**15. A4 · Rectificar** · 1 h · *que un paso fallido cambie el plan*

**16. A5 · Verificación que EJECUTA** · 1,5 h
No «parece correcto»: correrlo y leer lo que sale.

### BLOQUE 6 · que lea y escriba de todo (≈ 6 h)

**17. anydoc** · 1 h · *ya medido y decidido*
Rueda `cp310-abi3`, cero dependencias arrastradas, 8 de 8 archivos suyos, y con
la red cortada convierte igual. **El OCR de pago no se activa nunca.**

**18. Trocear y buscar** · 3 h · **la pieza de la que cuelga lo demás**
Un PDF suyo dio 9,2 millones de caracteres contra un techo de 8.192 tokens. Sin
esto, el 17 es un botón que la cuelga. De aquí dependen la Biblioteca y leer la
bóveda.

**19. El taller de formatos y el `.docx`/`.xlsx`** · 2 h · *ya demostrado*
Probado hoy: informe y hoja de cálculo escritos sólo con `zipfile` y
`xml.sax.saxutils`, leídos de vuelta por un lector independiente.

**20. Violeta escribe en la bóveda de Obsidian** · 2 h
Cada conversación, habilidad y bitácora como `.md` con `[[enlaces]]`. Su bóveda
tiene **un** archivo: se llena sola con trabajo real en vez de a mano.

---

### Lo que queda JUSTO detrás, para que no parezca olvidado

Leer la bóveda (21) · calendario propio (22) · DimensionV y Pensamiento (23-24)
· worktree del agente (25) · caída a otro motor (26) · `.pdf` y diagramas
(27-28) · compactación de contexto (29) · VRAM en la barra (30).

**Y lo que NO está en ninguna lista, a propósito:** empaquetar con Electron o
Tauri. Violeta es un servidor local con interfaz web; para diciembre basta con
que un doble clic arranque el servidor y abra el navegador.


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

## LA RUTA DE POTENCIACIÓN · de lo de fuera, lo que entra

**15 de septiembre de 2026.** Alfa: *«toma todas las ideas que encajan en
Violeta, y si son de pago pues nosotros mismos programaremos esos atributos…
que pueda leer diferentes formatos y que pueda crear diferentes formatos de
archivos… lo que veas que no nos sirve realmente, que sólo haría estorbo, no
lo incluyas»*.

Va en **cuatro fases y en este orden**, porque cada una necesita la anterior.
No es una lista de deseos: es el orden en que se puede construir sin
rehacer nada.

    FASE 0  que la máquina respire        ← sin esto lo demás va a 9 tok/s
    FASE 1  que Violeta LEA cualquier cosa
    FASE 2  que Violeta ESCRIBA cualquier cosa
    FASE 3  el segundo cerebro (Obsidian)
    FASE 4  que el agente pueda de verdad

**Nada de lo que sigue es de pago y nada mete Node en el instalador.** Lo que
en los repos originales costaba dinero o traía un runtime entero, aquí se
programa en casa — y en el punto 65 ya está demostrado que se puede.

---

### FASE 0 · Que la máquina respire

Medido hoy mientras Alfa esperaba nueve minutos por cuatro líneas.

#### 58. Un modelo a la vez ⬜ · **lo primero de todo**
`llama-server` con el modelo del agente tenía **12,88 GB de RAM** ocupados
mientras Alfa usaba el **chat**. VRAM en 7.480 de 8.188 MiB. La tarjeta
marcaba 98 % de uso con **56 W de 160**: eso no es calcular, es esperar
memoria por PCIe.

Resultado: **9,4 tok/s** en un 9B que en esa tarjeta debería dar 40-60.

Que al cambiar de chat a agente (o al revés) el que no se usa **suelte la
tarjeta**. `core/reposo.py` ya sabe parar llama-server; lo que falta es que
alguien lo llame solo. Y que el globo que ya dice *«quedan 3,5 GB libres»*
deje de ser un cartel y sea un botón que lo arregla.

#### 59. Presupuesto de razonamiento ⬜
La respuesta que tardó nueve minutos gastó **6.431 tokens de salida** para
mostrar cuatro líneas. Todo lo demás fue razonamiento invisible, y el techo
(`num_predict = 8192`) casi se alcanza.

Hacen falta tres cosas: un tope de razonamiento **separado** del de respuesta;
que al rozarlo corte y conteste con lo que tenga en vez de seguir; y que la
barra diga **«razonando, 3.400 tokens»** en vez de «pensando», que no informa
de nada.

Y `TOK_S_LENTO = 15` está mal calibrado: su máquina real da 9,4 cuando pelea
por memoria. El tiempo de espera sale de ahí.

#### 60. El tablero completo ✅ · **hecho hoy**
Alfa preguntó qué tareas tenía y Violeta contestó *«los 15 siguen sin
empezar, no hay nada marcado como hecho o verificado»*. Había **32**, con 4 en
revisión y 1 en curso. Las dos mitades de la frase eran falsas y ninguna la
inventó el modelo: `TareasVer.para_modelo` cortaba a 15 **sin decirlo** y
aplastaba los cinco estados a dos etiquetas.

Arreglado: el tope avisa cuando corta y cada estado va por su nombre.
Cuatro pruebas en `tests/test_tablero_al_modelo.py`.

---

### FASE 1 · Que Violeta LEA cualquier cosa

#### 61. Leer .docx, .pdf, .xlsx, .pptx, .epub, .odt, .rtf, .csv ⬜
Con **anydoc** (Rust con rueda de Python, MIT). Medido en esta máquina:
rueda `cp310-abi3` —vale en su 3.14 **sin instalar Rust**—, **cero
dependencias arrastradas**, 8 de 8 de sus archivos convertidos, un `.docx` de
300 KB en 107 ms, un `.xlsx` de 1,4 MB en 261 ms.

Y lo que decide: **con la red cortada convirtió igual**, incluido un PDF de
9,2 MB. Corté los sockets, comprobé que el corte funcionaba, y siguió.

Es la sexta dependencia. La defiendo porque hace una cosa, no arrastra árbol,
es MIT y no llama a casa.

> **Regla dura: el OCR de pago NO se activa nunca.** Existe
> (`NeedsOcrError`, `HostedError`) y hay que pedirlo. Un PDF escaneado **se
> avisa**, no se paga. Va escrito en el código, no en la documentación.

#### 62. Trocear y buscar ⬜ · **la pieza clave de todo esto**
Ese PDF de 9,2 MB dio **9,2 millones de caracteres**. El techo son 8.192
tokens. Sin esto, el 61 es un botón que cuelga Violeta con el primer PDF
gordo.

Partir por títulos, guardar los trozos con su procedencia, y que el agente
**pida el trozo que necesita** en vez de tragarse el archivo. Búsqueda por
palabras primero (stdlib, sin modelo de embeddings, sin base de datos): con
8 GB de tarjeta ocupada por el modelo, meter un segundo modelo para vectores
es justo lo que no cabe.

**El 63, el 69 y media FASE 3 dependen de esto.** Es el cimiento.

#### 63. La Biblioteca se lo traga ⬜
Soltar un `.pdf` en la Biblioteca y que quede convertido, troceado,
buscable y citable — con el original intacto al lado. Hoy la Biblioteca lee
`.md` y `.txt`, y el disco de Alfa está lleno de lo otro.

---

### FASE 2 · Que Violeta ESCRIBA cualquier cosa

Aquí es donde «si es de pago lo programamos nosotros» deja de ser una frase.

#### 64. El taller de formatos: `.md`, `.csv`, `.html`, `.json` ⬜
Los que son texto. Un solo sitio, `core/formatos.py`, con la misma forma para
todos: Violeta produce una estructura y el taller la escribe. Cero
dependencias.

#### 65. Escribir `.docx` y `.xlsx` de verdad ⬜ · **ya demostrado**
Un `.docx` es un ZIP con XML dentro. `zipfile` es stdlib. **Lo probé hoy**:
escribí un informe con títulos, acentos, eñes y comillas españolas, y una hoja
de cálculo con números y texto — **1.183 y 1.768 bytes, sin una sola
dependencia** — y se los di a leer a anydoc, que es un lector independiente
y estricto. Los leyó enteros, la hoja con su tabla bien formada.

O sea: la capacidad que en otras herramientas se paga, aquí son unas
doscientas líneas nuestras. Falta `.pptx` (mismo mecanismo) y ponerle estilos.

#### 66. Escribir `.pdf` ⬜
El único que no es ZIP+XML, pero un PDF de texto con títulos, párrafos y
tablas son unas trescientas líneas de stdlib. Sin `reportlab`, sin navegador
headless, sin nada que instalar.

#### 67. Diagramas ⬜ · la idea de **Archify**, sin Archify
Lo bueno de Archify no es el código: es que **el modelo no dibuja**. Emite
JSON con tipos y un compilador determinista lo convierte en SVG. Eso ya es lo
nuestro — `[MEMORY:*]`, `[AGENTE]…[/AGENTE]`, `[ANIMO: x]` son ese patrón. Un
modelo de 9B no da SVG fiable; `{"nodos": […], "flechas": […]}` sí sabe darlo.

`core/diagramas.py` en stdlib: SVG es texto y Python escribe texto. Se pinta
en el espacio de trabajo del centro, que ya existe, y se exporta con el 64.
Del repo se mira **sólo cómo nombraron los campos**: ese diseño ya está hecho
y es gratis.

---

### FASE 3 · El segundo cerebro (Obsidian)

Alfa lo ha visto en vídeos y quiere probarlo. Antes de diseñar nada fui a
mirar su disco, y lo que hay cambia el orden:

**Su bóveda está vacía.** Obsidian instalado, una bóveda, `C:\AI\BUNKER`,
con **un solo `.md`** — `Bienvenido.md`, 204 bytes, el de fábrica — y cuatro
«Sin título» vacíos. Sin tocar desde el 13 de abril.

Conectar no es lo difícil: una bóveda es una carpeta de `.md`, la Biblioteca
ya lee carpetas y `data/carpetas.json` ya autoriza carpetas. **Lo que no hay
es qué leer.** Por eso va al revés de como suena.

#### 68. Violeta ESCRIBE en la bóveda ⬜ · **primero esto**
Cada conversación que merezca la pena, cada habilidad creada, cada entrada de
bitácora, cada informe: sale como `.md` con `---frontmatter---` y enlaces
`[[así]]` dentro de `C:\AI\BUNKER`.

La bóveda **se llena sola con trabajo real** en vez de a mano. Y es argumento
de venta el 2 de diciembre: *escribe sus notas en tu Obsidian*.

#### 69. Violeta LEE la bóveda ⬜
Cuando haya algo dentro. Indexar con el 62, seguir los `[[enlaces]]`, y que
**cite de qué nota sale** lo que dice. Sin la cita esto es un loro con más
contexto.

#### 70. El grafo como mapa de lo hecho ⬜
Si el 68 escribe con enlaces bien puestos, la vista de grafo de Obsidian
acaba siendo el mapa de todo lo que Violeta ha hecho — gratis, sin programar
el grafo. Sólo hay que enlazar con cabeza.

---

### FASE 4 · Que el agente pueda de verdad

#### 71. Gestionar el tablero entero ⬜ · **Alfa se topó con esto hoy**
Violeta le dijo: *«para crear o eliminar tareas necesito tu confirmación»*.
**`eliminar` no existe.** De 30 herramientas registradas sólo hay dos de
tablero: `tareas_ver` y `tareas_crear`. No hay `tareas_mover`,
`tareas_borrar`, `tareas_editar` ni `tareas_terminar`.

Y da igual el modo: el chat delega en el agente con `[AGENTE]`, así que desde
los dos se puede lo mismo — leer y crear. Lo demás no se puede desde ninguno.

Faltan las cuatro, con permiso las destructivas. Es la tarea que Alfa ya tenía
apuntada: *«Violeta gestiona el tablero: crear, editar, mover, borrar, tomar y
ejecutar»*.

#### 72. El agente edita en un `git worktree` ⬜ · lo único de **ORCA ADE**
`git worktree add` es un comando y es la red de seguridad que le falta a A5 y
A6: si el agente se equivoca editando, se tira la rama y no ha pasado nada.

#### 73. Caída a otro motor ⬜ · lo único de **OmniRoute**
Si el grande no contesta a tiempo, caer al pequeño **y decirlo**, en vez de
devolver vacío. Treinta líneas en `motores.py`.

---

### LO QUE NO ENTRA, y por qué

Alfa pidió que lo que sólo estorbe no se incluya. Esto es lo que dejo fuera,
dicho con su motivo para no volver a discutirlo:

| | |
|---|---|
| **OpenNotebook / SurfSense** | Sería un **tercer sitio** donde viven los hechos, junto a la memoria de Violeta y la bóveda. Tres sitios que se separan. Además quiere Postgres y SearXNG permanentes en Docker, peleando por unos 32 GB que hoy están a 2,4 libres. En su disco sólo hay un `postgresql.conf`: **no está instalado**. |
| **OmniRoute como pasarela** | Reparte entre proveedores **de pago**. `motores.py` ya es eso para local. Sólo se salva la caída (73). |
| **Agentes en paralelo (ORCA)** | Con 8 GB un modelo ya llena la tarjeta — hoy se ha visto lo que pasa con dos. Y en agosto se decidió: Violeta es un agente único. |
| **Archify como dependencia** | Node en el instalador mata el ejecutable de un clic del 42. Se coge el patrón (67), no el repo. |
| **OMARCHY** | Es una distro Arch + Hyprland; Violeta va en Windows. Cero código. |
| **El OCR de pago de anydoc** | Hay dinero de por medio. Se avisa y no se paga. |

**De OMARCHY sí queda una cosa, y no es código.** Lo que vende Omarchy es
*criterio ya tomado*: un comando, todo configurado, elige tema y a trabajar.
Es gratis y tiene una comunidad enorme. Eso apunta directo al 42, 45 y 46:
**la competencia de Violeta no son otros agentes, son las dos horas que
alguien pierde configurando Ollama.** Y valida los cinco estilos de terminal y
el editor de pieles (21): Omarchy pone el selector de temas como titular.

---

### Lo que encontré de paso

`docs$f.pdf`, en la raíz del repo, commit `fcfd5a0`. Son 59 KB de un
*«No se encuentra el archivo — ERR_FILE_NOT_FOUND»* impreso a PDF desde el
navegador. El `$f` del nombre es una variable de shell sin expandir: salió de
un heredoc mío. Está versionado. **Hay que borrarlo.**

---

## LO AGÉNTICO PRIMERO · la tanda de la tarde del 15

Alfa: *«prioriza la arquitectura agéntica… siento que ahí está la mayoría del
trabajo»*. De acuerdo, y con una corrección sobre el empaquetado que él mismo
pidió que dijera si la tenía.

### 74. Arrastrar y soltar en la ventana del modo agente ⬜ · **alta**
Funciona en el chat y **no en el agente**, y está medido por qué: el `drop` de
`ui/js/barra.js` es de documento, pero `anadir()` mete los archivos en
`#user-input` / `.input-wrapper`, que es la caja del **chat**. El terminal del
agente tiene la suya y no recibe nada.

### 75. El arroba `@` para señalar archivos y carpetas ⬜ · **alta**
**Hoy no existe en ninguna parte de la interfaz**, ni en el chat ni en el
agente. Escribir `@` y que salga un autocompletado de la carpeta de trabajo y
de las autorizadas en `data/carpetas.json`.

Y una distinción que hay que respetar al construirlo: **adjuntar sube el
contenido; `@` señala una ruta**. No son la misma cosa y no deben acabar en el
mismo sitio — con `@` el agente decide si lo lee entero, lo trocea o sólo mira
el nombre.

### 76. Telegram ⬜ · **alta, y se puede hoy**
La API de bots es HTTPS y nada más: `requests` ya es dependencia, así que
**no añade ninguna**. Long polling con `getUpdates`, token gratis de
@BotFather.

> **Condición de seguridad, no opcional: atado al `chat_id` de Alfa y a nadie
> más.** Un bot abierto es una puerta a su PC con `python_run` y `shell_run`
> detrás. El token va a `data/`, que no se versiona.

### 77. La puerta abierta a WhatsApp ⬜
Necesita la Cloud API de Meta: cuenta de empresa, verificación de número y se
paga pasado un tramo. Hoy no toca. Lo que sí toca hoy es escribir Telegram
como **una implementación de un `canal`** —recibir, responder, adjuntar— para
que añadir WhatsApp sea escribir un archivo y no reabrir el chat entero.

### 78. Calendario propio dentro de Violeta ⬜
Primero el suyo, en `data/`, con su herramienta de agente (ver, crear, mover,
borrar), igual que el tablero. Sin cuenta, sin OAuth y sin internet: funciona
el primer día y se puede vender el 2 de diciembre sin depender de nadie.

### 79. Y después sincronizarlo con Google Calendar ⬜
La API es gratis pero pide OAuth: pantalla de consentimiento, `client_id` y un
navegador de por medio. **Va encima del 78, no en su lugar**: sincronizar, no
depender. Queda por mirar si un `.ics` publicado llega sin OAuth.

### 80. El botón de DimensionV ⬜
Sólo la puerta: el botón debajo de Memoria y el panel vacío en el espacio de
trabajo del centro. Lo de dentro ya está diseñado en
[IDEAS 3.61](IDEAS.md) y no cambia.

### 81. El botón PENSAMIENTO ⬜ · **panel nuevo**
Alfa: *«que explore pensamientos y vaya reflexionando sobre esos pensamientos
y converse consigo misma… donde yo la pueda activar y desactivar e ir mirando
qué cosas piensa»*.

Es **lo contrario de la burbuja** del panel derecho, y por eso son dos cosas y
no una: la burbuja habla cuando hay una condición medible y se calla si no
la hay. Esto lo enciende Alfa a propósito y se queda mirando.

Cinco requisitos, y el último es el que importa:
interruptor visible · cada vuelta se ve mientras pasa · se puede parar en
seco · queda escrito · **y no corre si está apagado**, que no se coma la
tarjeta a escondidas — hoy sabemos lo que cuesta un modelo de más.

### 82. CEREBRO, dentro de DimensionV 🔶 · **estudiado, y acotado**
La idea de Alfa: además de la red del modelo, **una segunda red acumulativa**
que Violeta se construye con su propia experiencia.

En lenguaje técnico eso son **tres cosas distintas**, y sólo una cabe hoy:

| | Qué es de verdad | ¿Cabe? |
|---|---|---|
| **LoRA / QLoRA** sobre sus conversaciones | Literalmente la idea: pesos nuevos entrenados sobre el modelo congelado | **No hoy.** Arrastra PyTorch + peft + transformers (varios GB) y no entra en 8 GB con el modelo cargado |
| **Memoria por recuperación** | Lo que hacen de verdad los productos que dicen «aprende de ti» | **Sí** — es la tarea 62, trocear y buscar |
| **Una red PEQUEÑA sobre UNA decisión** | Entrenada con su propio historial, unos cientos de líneas | **Sí, y es la buena** |

El tercero es el único que es **de verdad una segunda red** y además cabe. Y
ya existe la decisión por donde empezar, porque ya la estamos midiendo:
*«medir cuántas veces de diez el modelo elige la herramienta correcta»*.

Con eso hay ejemplos de sobra —cada paso del agente es uno— y hay una
**etiqueta objetiva**: la herramienta funcionó o no. Eso es lo que separa
aprender de acumular texto.

### 83. Empaquetado: ni Electron ni Tauri por ahora ⬜ · **y una opción mejor**
Alfa lo pidió aparcado y estoy de acuerdo. Pero pidió también que dijera si
tenía algo mejor, y lo tengo:

**Violeta es un servidor local con interfaz web.** Para vender el 2 de
diciembre no hace falta empaquetar un escritorio: hace falta que **al hacer
doble clic arranque el servidor y se abra el navegador**. Eso es Python
embebido y un lanzador, no un runtime entero — y no cambia ni una línea de lo
que ya funciona.

Tauri se queda apuntado para cuando se quiera una ventana propia sin barra de
navegador. Entonces envuelve lo mismo, y no habremos tirado nada.


---

## EN REMOJO · ni malas ni descartadas

- Mercado de pieles entre usuarios
- Estudio de gustos en internet
- Ejemplos de aciertos propios para el prompt
- Que se reprograme sin supervisión — **no antes de que 29 y 30 estén**
- Multiagente — decidido en agosto: Violeta es un agente único
- Qwen3.8 — no cabe en 8 GB, y el motivo está medido en [IDEAS 3.63](IDEAS.md)
- OpenNotebook / SurfSense — el porqué, en el 57
- Tauri / Electron — aparcado a propósito; la alternativa está en el 83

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
