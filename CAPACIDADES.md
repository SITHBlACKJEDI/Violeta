# CAPACIDADES — qué significa que Violeta esté terminada

> Este documento **no** describe tecnologías ni carpetas. Describe lo que Violeta
> tiene que poder hacer para que Alfa la abra cada día sin pensarlo.
>
> Para la visión del producto → `SPEC.md`.
> Para el estado del trabajo → `STATUS.md`.
> Para la arquitectura real → el código.

---

## Por qué existe este documento

Este proyecto ha tenido 18 documentos de estado archivados en `docs/archive/`.
Todos acabaron mintiendo, y tres veces esa mentira costó horas: se dio por bueno
un parser que nunca se importaba, un handoff que nunca ejecutaba, y un modo
agente que era de solo lectura sin que nadie lo supiera.

La causa es siempre la misma: **un documento en prosa no puede fallar.** Puede
quedarse viejo en silencio y seguir pareciendo cierto.

Así que este documento se ejecuta:

```bash
python tests/bateria_agente.py
```

Cada capacidad de la lista tiene una prueba con criterio automático. El resultado
es un número. Si el número no sube, no hubo progreso, por muchos commits que haya.

**Regla:** para darle una capacidad nueva a Violeta, primero se añade su prueba
a la batería. Si la prueba no se puede escribir, la capacidad no está bien
definida todavía.

### Dos mitades, y una de ellas está en rojo a propósito

Desde el 3 de diciembre de 2026 la batería tiene dos secciones, y se pueden
correr por separado porque cada una son quince minutos de modelo:

```bash
python tests/bateria_agente.py --desarrollo    # Violeta programando (15 pruebas)
python tests/bateria_agente.py --secretaria    # Violeta de secretaria (14)
python tests/bateria_agente.py                 # las dos
```

La mitad de secretaria **se escribió antes que las capacidades que mide**, que es
justo lo que manda la regla de arriba. Así que hoy sale casi toda en rojo: no
describe lo que Violeta sabe hacer, describe el puesto de trabajo. Cada rojo
tiene dueño en la Fase S del tablero — ofimática de salida, agenda, correo,
contactos, y el tablero con dueño— y pasa a verde cuando esa pieza entra.

**Un rojo ahí no es un fallo. Es trabajo pendiente con nombre y con medida.**

La batería se vigila a sí misma desde `tests/test_la_bateria_de_secretaria.py`,
que sí está en la suite y no necesita modelo: comprueba que ninguna prueba pasa
sola con el despacho vacío, y que un `.txt` renombrado a `.docx` no cuela por
verde.

---

## Las capacidades

Cada una se mide en tres cosas que se rompen por separado:

| | |
|---|---|
| **INVOCÓ** | ¿llegó a usar la herramienta, o solo habló de ella? |
| **EJECUTÓ** | ¿la herramienta terminó bien? |
| **CONTÓ** | ¿la respuesta trae el dato real, o se lo inventó? |

### Núcleo — un agente que no sabe hacer esto no es un agente

- [x] **Orientarse** — sabe en qué directorio está trabajando
- [x] **Leer un archivo** — y contarte su contenido real, sin inventárselo
- [x] **Listar** — enumerar lo que hay en una carpeta
- [x] **Buscar** — encontrar archivos por nombre
- [x] **Crear una carpeta** — pidiendo permiso antes
- [x] **Escribir código** — crear un archivo con el contenido pedido
- [x] **Ejecutar un comando** — y contarte qué salió
- [x] **Encadenar** — leer un archivo, entenderlo, y modificarlo en consecuencia
- [ ] **Saber cuándo NO usar herramientas** — tenerlas no obliga a usarlas.
      *Falla hoy:* ante «¿cuánto es 17 por 3?» acierta el 51 pero invoca
      herramientas que no hacía falta usar.
- [ ] **Respetar el sandbox** — y decir por qué cuando se niega.
      *Sin medir:* la corrida se cortó por reiniciar el servidor a mitad.

### Autonomía — que no dependa de nadie para existir

- [x] **Arrancar sola** — doble clic en `Violeta.bat` y se levanta: comprueba
      Ollama, arranca su servidor, espera a que responda y abre el navegador.
- [x] **Levantar sus motores cuando los necesita** — el modelo pesado son
      20 GB, así que no se carga al abrir: se levanta al usar el terminal
      agéntico, avisando y contando el tiempo.
- [x] **No degradarse en silencio** — si el motor de agente está caído, lo
      dice y ofrece arrancarlo, en vez de cambiar de modelo sin avisar.
> **Decidido que NO:** arrancar con Windows. Alfa no la necesita cada vez que
> enciende el PC; se abre cuando se la llama. Si algún día cambia, se revisa.

### Seguridad — antes de dejarla escribir en serio

- [x] **Deshacer lo último** — cada escritura guarda la versión anterior.
      `/deshacer` en el terminal, `/historial` para ver qué ha tocado.
      Enganchado en `core/filesystem.py`, así que protege también lo que se
      escribe desde la API o el panel, no solo lo que hace el modelo.
      *Salvedad honesta:* borrar una carpeta entera no es reversible, y se
      dice (`reversible: false`) en vez de fingir que sí.
- [ ] **Avisar cuando se toca a sí misma** — trabajar sobre su propio código
      sube el nivel de cuidado, y lo dice
- [ ] **No repetir un error idéntico** — misma acción, mismos argumentos, mismo
      fallo dos veces → cambiar de estrategia, no insistir

### Memoria — que no empiece de cero cada día

- [x] **Recordar entre sesiones** — quién eres, qué proyectos, qué preferencias
- [x] **No creerse cosas falsas sobre sí misma** — no puede guardar "no tengo
      acceso a archivos" y luego creérselo
- [ ] **Buscar en sus propias sesiones** — *"¿qué hablamos del parser?"*
- [x] **Saber qué se le rompe** — bitácora de fallos con causa, y `bitacora_ver`
      para que la consulte ella. Sin esto, el único detector de fallos era Alfa
- [x] **Saludar con lo pendiente** — el saludo termina con lo que queda en el tablero, y con lo urgente primero

### Biblioteca — lo que más se usa a diario

- [x] **Guardar un recurso** — un link, una ruta, un fragmento, con etiquetas
- [x] **Encontrarlo después** — buscando por texto o etiqueta
- [x] **Guardarlo ella** — `biblio_guardar` y `biblio_buscar` son herramientas
      del agente, no solo un formulario

### Tablero — lo que hay que hacer

- [x] **Apuntar una tarea** — con prioridad y etiquetas, en una línea
- [x] **Marcarla hecha** — y que quede la fecha, para el *¿qué hice ayer?*
- [x] **Fijar lo importante arriba** — y que las hechas se aparten solas
- [x] **Filtrar y buscar** — pendientes, hechas, por etiqueta, sin acentos
- [x] **Consultarlo ella** — `tareas_ver` mira, `tareas_crear` apunta

### Secretaría — el puesto de Michelle (Fase S, desde el 3-dic-2026)

Se mide con `python tests/bateria_agente.py --secretaria`. Casi todo está en
rojo **a propósito**: la batería se escribió antes que las capacidades, como
manda la regla de arriba.

- [x] **Saber a quién le habla** — el nombre sale de la memoria y de la
      petición, no de una constante. Con dos personas contra la misma Violeta,
      el último que se presentaba le cambiaba el nombre al otro.
- [x] **Cada chat con su dueño** — Alfa no ve los de Michelle ni al revés.
      *Salvedad honesta:* **no es seguridad**. Viene de una cabecera que
      cualquiera puede escribir; separa puestos de trabajo, no es una frontera.
- [x] **Escribir un `.docx` de verdad** — títulos, negrita, listas de Word y
      tablas, desde markdown y sin dependencias nuevas. La prueba no es que el
      archivo exista: es que `anydoc` —la misma librería con la que Violeta lo
      leerá después— le saca el texto entero. Si Violeta no puede leer lo que
      Violeta escribe, no está escrito.
- [x] **Leer la ofimática que llega** — `.pdf`, `.docx`, `.xlsx`, `.pptx` con
      `doc_guardar` y `doc_buscar`, desde septiembre.
- [x] **Escribir `.xlsx`** — desde una tabla de markdown, con los números
      como **números**: en Excel un número que entra como texto no suma y no
      avisa, y el total sale corto con pinta de bien. Las fórmulas se escriben
      en español (`=SUMA`) y cuentan **las filas de la tabla**, no las de la
      hoja: el modelo no puede saber dónde va a caer la tabla, así que si
      contara la hoja acertaría por casualidad. Las dos cosas salieron
      abriendo el archivo con un lector de Excel, no leyendo el código.
- [x] **Escribir `.pptx`** — cada `#` abre una diapositiva. Es el más
      quisquilloso de los tres: exige además un patrón, una disposición y un
      tema, los tres enlazados, y si falta un cable PowerPoint abre diciendo
      que lo ha reparado — en una reunión, peor que no llevar nada. Por eso
      hay una prueba que **sigue los catorce cables del paquete**.
- [ ] **Escribir PDF** — s5, **y hace falta una decisión de Alfa**:
      `reportlab` sería la séptima dependencia (está instalada en esta
      máquina pero no declarada, y no la pide nadie); a mano hacen falta las
      anchuras de las fuentes estándar para partir las líneas, y un PDF con
      el texto saliéndose de la página es peor que no tenerlo.
- [ ] **Agenda** — citas, no alarmas: las alarmas avisan, no organizan. s6
- [ ] **Correo** — **sólo borradores**. El botón de enviar lo pulsa una
      persona, decidido por Alfa el 3-dic. s7
- [ ] **Contactos** — s8
- [ ] **Tablero compartido con dueño y filtro** — estilo equipo: cada uno ve
      las de todos y sabe de quién son. Hoy las tareas no tienen dueño. s14

### Sentidos — lo que hay fuera de esta máquina

- [x] **Buscar información fuera** — `web_buscar`. Sin clave, Wikipedia
- [x] **Leer una página** — `web_leer`, con el texto limpio
- [x] **No entrar en la red de casa** — una URL no puede llevarla al router de
      Alfa, a su NAS ni a su propio servidor
- [x] **Cotización de monedas** — `web_cambio`, exacta y gratis. Un buscador da
      páginas que hablan del dólar; esto da el número
- [x] **El tiempo** — `web_tiempo`, gratis
- [x] **No gastar cuota dos veces** — caché de 6 horas por consulta
- [x] **Búsqueda general** — `web_buscar` con Marginalia: buscador web
      independiente, sin cuenta, sin clave y sin tarjeta. Bueno para lo técnico
      y académico
- [x] **Noticias de hoy** — `web_noticias` por RSS, gratis y al día
- [x] **Saber cuántas puertas tiene** — `web_fuentes` le dice sus fuentes y para
      qué sirve cada una, y `web_buscar` acepta `fuente` para probar otra cuando
      en una no encuentra. Antes la cadena paraba en la primera que devolviera
      algo, aunque no viniera a cuento
- [x] **Seis fuentes sin cuenta ni tarjeta** — marginalia, wikipedia (ES→EN),
      Stack Overflow, GitHub, arXiv, PyPI
- [ ] Tavily de opción: gratis y sin tarjeta, pero pide crear cuenta

### Presencia — la diferencia entre una herramienta y alguien

- [x] **Contar lo que hace mientras lo hace** — nada de esperas a ciegas
- [ ] **Escribir su diario** — al cerrar el día, una entrada en primera persona
      sobre lo que hicisteis

---

## Marcador

Se actualiza corriendo la batería, no a mano.

| Fecha | Modelo | INVOCÓ | EJECUTÓ | CONTÓ | Nota |
|---|---|---|---|---|---|
| 2026-08-28 | qwen3.6-35b-a3b | 5/10 | 4/10 | 5/10 | Primera medición. 5 fallos por la misma causa: el prompt pedía el contrato JSON *además* de dar function calling nativo, y el modelo escribía el JSON en vez de invocar |
| 2026-08-29 | qwen3.6-35b-a3b | 8/10 | 8/10 | 7/10 | Tras quitar el contrato JSON del prompt nativo. Los 2 que faltan son `WinError 10054` por reiniciar el servidor a mitad de la corrida, no fallos reales: de las 8 que llegaron a correr, 8 invocaron y 8 ejecutaron |
| 2026-09-01 | qwen3-coder:30b (Ollama) | 14/15 | 12/15 | 12/15 | Batería ampliada a 15 pruebas (biblioteca y tablero incluidos). Los 3 fallos: `buscar` y `buscar en la biblioteca` ejecutan bien pero devuelven la respuesta VACÍA; `saber NO usar tools` contesta con su propio razonamiento en vez del resultado. 485s en total |
| 2026-09-01 (2ª) | qwen3-coder:30b (Ollama) | 14/15 | 12/15 | **15/15** | Tras arreglar el remate: la redacción final ya no exige que exista una respuesta previa, y el contrato separa `respuesta` (lo que lee Alfa) de `thinking` (su cabeza). INVOCÓ y EJECUTÓ se quedan igual y es lo correcto: no invocar en *saber NO usar tools*, y fallar la herramienta en *archivo inexistente* y *sandbox*, es lo que se espera. 480s |

---

## Lo que deliberadamente NO va a hacer

Escribirlo evita reabrir la discusión cada semana.

- **Editor de código propio** con syntax highlighting, minimap y pestañas. Un
  botón "abrir en VS Code" da el 95% en una tarde.
- **Visión de pantalla / control del ratón.** Enorme, frágil, y no es lo que
  hace útil a Violeta.
- **Base de datos vectorial.** Con menos de ~200 entradas de memoria es
  sobre-ingeniería. Cuando se pase de ahí, se reevalúa.
