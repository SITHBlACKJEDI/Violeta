# Las próximas 20 cosas

**Empezado el 2026-09-02.** Alfa dio carta abierta para el orden. Aquí está,
con el motivo de por qué cada una va donde va. Se tacha lo que se termina.

    ✅ hecho     🔶 a medias     ⬜ pendiente

**El criterio del orden.** Primero lo que está roto y ya lo has tocado con la
mano. Después la barra de escribir, porque es lo que se toca cada minuto y hoy
no dice nada. Luego lo que le impide aguantar una sesión de trabajo de verdad.
Después la forma. Y al final lo de vender, que no sirve de nada si lo anterior
no está.

---

## BLOQUE 0 · Lo que rompió el juego de serpiente

Eran veinte. Son veintidós: el Snake que Alfa le pidió la noche del 2 de
septiembre encontró dos que no estaban en la lista, y son **anteriores a
todo lo demás** — sin ellos el agente no puede escribir un programa real ni
seguir una conversación de más de un turno.

### 0a. Memoria entre instrucciones del terminal ⬜
Cada `$>` empieza de cero. «Dentro de esa carpeta que creaste» → fue a su cwd.
«¿No has creado el juego?» → no sabía qué juego. `history` hoy solo sirve
para reanudar tras un permiso dentro de una misma instrucción.

- [ ] El bucle recibe un resumen de las últimas N instrucciones: qué se pidió
      y qué quedó hecho (rutas absolutas creadas/escritas)
- [ ] «Esa carpeta», «el juego», «lo de antes» resuelven a lo que fue
- [ ] Prueba fija: dos instrucciones encadenadas por referencia

### 0b. Techo de tokens por modo ✅
`TECHO_TOKENS = 1536` es un freno del chat que aplica al agente. Un archivo
de 300 líneas dentro de `args.content` no cabe: el JSON se corta, el parser
falla, el bucle muere. **Hoy el agente no puede escribir ningún archivo
real.**

- [x] `num_predict` alto en agente, 1536 solo en chat
- [ ] Detectar truncado y decírselo al modelo: «escribe el archivo en partes»

**HECHO, y hacían falta DOS arreglos.** Subir el techo a 8192 destapó el
siguiente límite: 8192 tokens a 26 tok/s son 315 segundos, y el tiempo de
espera eran 180 en llama.cpp y **120 en Ollama**. La petición moría justo
cuando el modelo escribía lo importante. Ahora la espera sale del techo, no
de un número suelto.

**Comprobado con el prompt de Alfa tal cual:** `serpiente.html`, 28 KB, en la
carpeta que pidió. Y no solo existe — se abre, se dibuja, cero errores de
consola, con inicio, pausa, reiniciar, tres dificultades, selector de
velocidad, puntos y récord. 413 s, 4 pasos.
- [x] Prueba fija: el Snake, tal cual lo pidió Alfa. El archivo existe, pesa
      más de 5 KB, se abre

---

## BLOQUE 1 · Lo que ya te ha fallado hoy

### 1. Que sepa qué modelo lleva puesto ✅
Le preguntaste en el chat qué modelo era y no supo. Es de las cosas que más
delatan a una aplicación: la que corre el modelo debería ser la primera en
saber cuál es.

- [x] Chat y agente saben su modelo, su backend y su tamaño de contexto
- [x] Si cambias de modelo a mitad de sesión, lo nota y lo dice
- [x] Preguntárselo no gasta una vuelta del modelo: se contesta con el dato

**HECHO.** `core/cerebro.py` le pregunta a quien sirve el modelo, nunca adivina
por el nombre del archivo. Probado: *«qué modelo usas en el chat y cuál en modo
agente»* → los dos, con servidor, tamaño y contexto.

### 2. Avisar cuando los dos cerebros no caben ✅
Tu `[error de conexión con Ollama: Read timed out]` no era de red. llama.cpp
tenía 22 GB con Qwen3.6 y a Ollama le quedaban 4,5 GB libres para meter los
6,6 de qwen3.5. **Se estaban peleando por la RAM**, y la aplicación no dijo ni
una palabra: dejó que se agotaran 300 segundos.

- [x] Antes de cargar, mirar si cabe
- [x] Si no cabe, decirlo y ofrecer soltar el otro
- [x] Que se vea en el panel cuánta memoria queda

**HECHO, y era peor de lo que parecía.** Ollama no tenía NADA cargado: con
llama.cpp ocupando 22 GB, expulsaba qwen3.5 después de cada mensaje y el
siguiente lo releía del disco entero. Medido:

    chat por Ollama, modelo expulsado cada vez      62 s
    chat por llama.cpp, modelo ya en memoria        16 s

**Cuatro veces más lento** por repartir la memoria entre dos runtimes que no se
hablan. Ahora, si no caben, el chat se muda al runtime que ya tiene el modelo
dentro — y lo dice en un aviso, porque cambiar el modelo por debajo en silencio
hace que la aplicación parezca embrujada.

### 3. El terminal muere sin decir por qué ✅
El `network error` **ya está resuelto**: era el par descuadrado
`llamacpp + qwen3-coder:30b` en disco — llama-server recibía un modelo que no
tenía. `cerebro.par_valido()` lo impide desde hoy.

Lo que queda es peor: el Snake terminó en `🏁 Terminado · undefined pasos ·
undefined`. **Cuatro salidas del bucle no emiten `fin`.** Rompe la regla 6 del
SPEC: dejar rastro.

- [x] `network error`: causa encontrada y cerrada
- [x] Una sola salida del bucle, `terminar(motivo)`, que siempre emite `fin`
- [x] El motivo llega a la interfaz en castellano: «me corté a mitad de la
      respuesta», «el modelo no contestó», no `undefined`

**HECHO.** Y sirvió de inmediato: al reintentar el Snake, el fallo salió como
*«El modelo falló en el paso 1: Timeout: llama.cpp no respondió en 180s»* en
vez de `undefined`. Eso es lo que permitió encontrar el segundo problema en
un minuto en vez de a ciegas.

---

## BLOQUE 2 · La barra de escribir

Es lo que más tocas y hoy es una caja muda. Todo esto va junto porque es una
sola pieza de diseño, no cinco parches.

### 4. Contador de caracteres y palabras ✅
Con el tope de lo que cabe en una interacción. Lo pediste como
«importantísimo» y lo es: sin él, pegas un texto largo y te enteras de que no
cabía cuando ya falló.

- [x] Caracteres · palabras · cuánto queda hasta el tope
- [x] Avisa antes de pasarse, no después
- [x] El tope sale del modelo que esté puesto, no de un número inventado

### 5. Contador de tokens, como en Pi 🔶
Cuántos tokens tiene de contexto el modelo y cuántos van gastados. Tus propios
datos dicen por qué importa: **68% de 65K tras seis tareas**.

- [x] Contexto total del modelo y gastado, en vivo
- [x] Cambia de color según se llena
- [ ] Cuenta de verdad, no estima por caracteres

**A MEDIAS.** Se ve `32.768 de 262.144`, con barra que cambia de color, y al
pasar el ratón dice cuánto aguanta el modelo y con qué `-c` relanzarlo. Pero
son **~4 caracteres por token estimados**, no contados: por eso el rótulo lleva
`~`. Contarlos de verdad necesita el tokenizador.

### 6. Botón de adjuntar 🔶
Con un icono que no sea el clip de todo el mundo.

- [x] Arrastrar y soltar, además del botón
- [x] Imágenes, texto, PDF, código
- [x] Se ve lo adjuntado antes de enviarlo, y se puede quitar
- [ ] Que lo adjuntado llegue al modelo

**A MEDIAS.** El botón —una carpeta abriéndose, no el clip de siempre—, el
arrastrar y soltar y la lista funcionan. Falta que el contenido llegue al
modelo, que es otro trabajo: texto va en el prompt, imágenes solo si el modelo
ve.

### 7. Interruptores del modelo ✅
Razonar sí o no, visión sí o no, y lo que cada modelo traiga. Y solo aparecen
**los que ese modelo tenga de verdad**: un ojo apagado en un modelo sin visión
es una promesa falsa.

- [x] Detectar qué soporta el modelo puesto
- [x] Interruptor de razonar (afecta a la velocidad; que se note)
- [x] Ojo de visión solo si lo tiene
- [x] Lo que elijas se recuerda por modelo

**HECHO.** Y el dato es real, no adivinado. Ollama publica `capabilities`;
llama.cpp lo tiene repartido en tres sitios —`modalities`,
`chat_template_caps`, `meta`— y la primera versión daba capacidades vacías
porque busqué una lista al estilo de Ollama. Ahora salen `herramientas` y
`razonar` en Qwen3.6, y el ojo aparecería solo si el modelo viera imágenes.

---

## BLOQUE 3 · Que aguante trabajar

### 8. Compactación automática ⬜
El hueco grande. Sin esto, una sesión larga se muere.

- [ ] Al 70% del contexto, resume lo viejo y sigue
- [ ] Lo resumido se puede desplegar: nada desaparece a tus espaldas
- [ ] Se ve cuándo ocurre

### 9. Verificación que EJECUTA ⬜
De tu experimento: dijo «100% funcional» de una app que se cae al instante,
porque `py_compile` no dio error. **Compilar no es funcionar.**

- [ ] Antes de decir «hecho», arrancar o importar lo que construyó
- [ ] Si asume algo del entorno para saltarse una comprobación, comprobarlo
- [ ] Comparar lo construido con lo planificado

### 10. Reintentos ante fallos pasajeros ⬜
Un corte de red o un modelo que tarda no pueden acabar la tarea.

### 11. Aprobar varios pasos de una vez ⬜
Hoy cada permiso corta el bucle. Ya bajó de 112 s a 43 s; esto lo baja más.

---

## BLOQUE 4 · La forma

### 12. Una columna, dos modos ⬜
Chat y agente dejan de pelearse 120 píxeles. El split pasa a ser **estado**:
aparece solo mientras ella trabaja.

### 13. Pestañas de chat ⬜
Tu idea, y es buena: varias conversaciones abiertas como en el navegador.

- [ ] Pestañas con cerrar, sin borrar el chat
- [ ] Clic derecho en el historial → abrir en pestaña
- [ ] Se recuerdan al reabrir

### 14. Reorganizar los tres paneles ⬜
Izquierda navega. Centro conversa. Derecha vigila. La memoria baja a la
izquierda; la derecha se queda solo con lo que pasa ahora.

### 15. Bloques de código con color y copiar ⬜
Resaltado por lenguaje y un botón de copiar. Barato y se nota en cada
respuesta.

---

## BLOQUE 5 · Que se pueda vender

### 16. Detectar el hardware y sugerir modelos ⬜
Que al instalarse mire la RAM, la GPU y la CPU, y **diga qué modelos le van a
ir bien a esa máquina**. Es lo que hace que alguien con un portátil normal no
se sienta estafado.

### 17. Primera ejecución guiada ⬜
Un modelo pequeño de arranque que ayude a configurar la aplicación y a
aprender a usarla. Que Violeta se presente a sí misma.

### 18. Que cambie de modelo sola ⬜
Que puedas decirle «cámbiate al grande» y lo haga. Y que ella proponga el
cambio cuando la tarea lo pida.

### 19. Ejecutable ⬜
PyInstaller. Cinco dependencias juegan a favor.

### 20. Licencias ⬜
Clave firmada, activación sin llamar a casa constantemente. Es un producto de
privacidad: no puede depender de pedir permiso a un servidor.

---

## Fuera de la lista, a propósito

**No entra Pi Agent.** Ni dentro ni conectada. Se toman tres mecanismos
—compactación, reintentos, verificación real— y se escriben en Python. Meter
Pi es meter un runtime de Node en el ejecutable que vas a vender.

**El 30 de septiembre se congelan las capacidades.** De ahí en adelante, todo
va al 19 y al 20. Cada función nueva en octubre es una semana menos de
instalador.
