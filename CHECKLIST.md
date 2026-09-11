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

## AHORA MISMO · lo que Alfa tiene delante y no está

### 1. El suelo del avatar no se mueve ⬜ · **a comprobar**
Alfa, hoy: *«el efecto del suelo en movimiento a tokens por velocidad no se ve
aún, creo, lo voy a comprobar»*.

El código está y la fórmula está medida (2,4 s por vuelta a 33 tok/s; 12,1 a
6). **Pero nunca lo he visto correr**: lo verifiqué con el panel del navegador
oculto, y ahí `requestAnimationFrame` está congelado —1 fotograma en 500 ms— así
que ninguna animación avanza. O sea que no tengo prueba de que funcione.
Lo primero es que Alfa mire; si no se mueve, se mide con la ventana delante.

### 2. Los sub-botones de Memoria, ¿a la mitad de ancho? ⬜
Alfa pidió *«de la mitad de amplitud horizontal de los otros»*. Están a 228 de
263 px, no a la mitad literal (~130), porque a esa anchura «Preferencias» y
«Personalidad» se cortan. **Pendiente de que él decida** si lo quiere literal.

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

## EN REMOJO · ni malas ni descartadas

- Mercado de pieles entre usuarios
- Estudio de gustos en internet
- Ejemplos de aciertos propios para el prompt
- Que se reprograme sin supervisión — **no antes de que 29 y 30 estén**
- Multiagente — decidido en agosto: Violeta es un agente único
- Qwen3.8 — no cabe en 8 GB, y el motivo está medido en [IDEAS 3.63](IDEAS.md)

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
