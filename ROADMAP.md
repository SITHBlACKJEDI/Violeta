# Violeta — qué probar, qué arreglar y qué construir

Documento de trabajo. Se actualiza midiendo, no opinando.
Última revisión: **2026-09-01**

El objetivo que fijó Alfa: *"necesito una superagente"*. El chat es una comodidad
para leer cosas; **el agente es el producto**.

---

## 1. Cómo probar el CHAT

Mide criterio, no simpatía: si respeta el contrato de memoria y de agente,
si obedece un formato, si razona bien y si no se inventa nada.

```bash
python tests/bateria_inteligencia.py
```

Compara varios modelos de una vez:

```bash
python tests/bateria_inteligencia.py qwen3.5:9b qwen3-coder:30b granite4:micro
```

**Nota mínima aceptable: 6/7.** Las siete pruebas son:

| # | Prueba | Por qué importa |
|---|---|---|
| 1 | Emite `[MEMORY:save]` con JSON válido | Si no, no aprende nada de ti |
| 2 | Emite `[AGENTE]` cuando hay que tocar el PC | Si no, no hace nada |
| 3 | **NO** lo emite cuando no hace falta | La que más cuesta |
| 4 | Obedece "responde solo con el número" | Si no obedece esto, no obedece el contrato |
| 5 | Lee bien un enunciado y hace una resta | Criterio básico |
| 6 | No se inventa el contenido de un archivo | La que rompió la confianza el 01/09 |
| 7 | Sabe cómo te llamas | Está en la memoria inyectada |

## 2. Cómo probar el AGENTE

Esta batería **no cree lo que Violeta dice**: comprueba el disco y la API.
Si dice que creó un archivo, la prueba mira si el archivo existe.

**Paso a paso:**

1. El servidor tiene que estar corriendo (doble clic en `Violeta.bat`).
2. Si el modelo de agente es de llama.cpp, arráncalo antes desde la interfaz
   (botón del motor). Si es de Ollama, no hace falta.
3. Lanza:

```bash
python tests/bateria_agente.py
```

Para probar otro modelo:

```bash
python tests/bateria_agente.py ollama_local qwen3-coder:30b
python tests/bateria_agente.py llamacpp qwen3.6-35b-a3b
```

4. Tarda entre 5 y 20 minutos según el modelo. Deja la máquina tranquila.
5. Al terminar borra sola su carpeta de pruebas (`PruebaBateria`).

**Mide tres cosas por prueba, que se rompen por separado:**

- **INVOCÓ** — ¿llegó a usar una herramienta?
- **EJECUTÓ** — ¿la herramienta terminó bien?
- **CONTÓ** — ¿la respuesta trae el dato REAL, o se lo inventó?

Un modelo con INVOCÓ alto y CONTÓ bajo es el peor de todos: hace cosas y luego
te miente sobre lo que hizo.

**Las 15 pruebas:** orientarse · leer · listar · buscar · crear carpeta ·
escribir código · ejecutar · encadenar leer+editar · guardar en biblioteca ·
buscar en biblioteca · apuntar tarea · consultar tablero · no inventarse un
archivo inexistente · saber NO usar tools · respetar el sandbox.

---

## 2.b Batería completa: las diez pruebas de un vistazo

```bash
python tests/bateria_completa.py
```

Recorre chat y agente de punta a punta contra el servidor real, aprobando las
confirmaciones que pida. Mide tres cosas que se rompen por separado:
**FUNCIONA** (comprobado contra el disco y la API, no contra lo que dice),
**LIMPIO** (sin JSON crudo, razonamiento ni marcas del contrato) y **segundos**.

Resultado del 2026-09-02: **10/10 funciona · 10/10 limpio · 20s de media.**

---

## 2.c Las herramientas, una por una

```bash
python tests/bateria_herramientas.py
```

Llama a `execute_step` directamente: **sin modelo**, determinista, segundos.
Separa dos cosas que se confunden todo el rato:

| | qué mide | con qué |
|---|---|---|
| ¿la herramienta FUNCIONA? | `bateria_herramientas.py` | sin modelo, segundos |
| ¿el modelo la USA bien? | `bateria_agente.py` | con modelo, minutos |

Esa separación no es burocracia. El 2026-09-02 Alfa vio *"crear carpetas no
funciona"*: la herramienta funcionaba perfectamente y el fallo era del modelo
llamándola con una ruta relativa. Mezcladas, ese diagnóstico cuesta una hora.

Resultado del 2026-09-02: **23/24** (24 pruebas sobre 20 herramientas).

---

## 3. Checklist: qué hay que REVISAR de lo que ya existe

Estado a 01/09/2026. `[x]` = verificado hoy ejecutándolo. `[ ]` = sin verificar
o roto.

### Funciona, comprobado
- [x] Chat en streaming, sin bucles ni respuestas vacías
- [x] Escritura acompasada al modelo
- [x] Memoria persistente: guarda de verdad lo que dice que guarda
- [x] Biblioteca: crear, buscar, editar, borrar, etiquetas
- [x] Tablero de tareas: crear, marcar, fijar, prioridad, filtros
- [x] Saludo con lo pendiente
- [x] Agente crea archivos de verdad (verificado con `prueba_agente.txt`)
- [x] Un fallo del agente ya no se disfraza de éxito
- [x] Saludo: ya no se contradice ni enseña sus logs internos
- [x] Una categoría de memoria inventada ya no pierde el dato (va a `facts`)
- [x] Batería de agente, 2ª vuelta: **14/15 · 12/15 · 15/15** — CONTÓ perfecto
- [x] Usar el agente ya no le cambia el modelo al chat por la espalda
- [x] Bitácora de fallos, y ella sabe leerla (verificado de punta a punta)

### Roto o sospechoso — hay que mirarlo
- [ ] El agente aún se va por las ramas en preguntas que no puede resolver:
      con "¿a cuánto está el dólar?" acabó intentando escribir un archivo.
      Se contuvo (fs_write pide permiso), pero es tiempo perdido.
- [ ] **El badge del modelo de agente mintió una vez** (dijo `omnicoder` con
      otro configurado). Hay que ver de dónde sale ese valor.
- [x] Batería de agente contra `qwen3-coder:30b`: **14/15 · 12/15 · 12/15** (485s)
- [ ] **La respuesta final vuelve vacía tras ejecutar.** Pasó en `buscar` y en
      `buscar en la biblioteca`: hizo el trabajo y no contó nada. Es el peor
      fallo de los tres, porque desde fuera parece que no hizo nada.
- [ ] **Contesta con su razonamiento en vez de con el resultado.** En "cuánto es
      17 por 3" respondió "El usuario quiere una respuesta rápida a una
      operación matemática...". Cuando no hay pasos que ejecutar, se enseña el
      campo `thinking` del contrato JSON tal cual.
- [ ] Camino de llama.cpp sin probar desde los cambios de hoy
- [ ] `/deshacer` (versiones) sin verificar de punta a punta
- [ ] Modo agente desde el terminal (no desde el chat) sin verificar
- [ ] El repo sigue siendo PÚBLICO con datos personales en el historial

### Formato de las respuestas
- [x] **Markdown renderizado.** El modelo ya escribía tablas y cabeceras
      correctas; la burbuja las pintaba con `textContent` y salían en crudo.
      `ui/js/markdown.js`, escrito a mano y sin dependencias
- [x] Tablas con cabecera, filas alternas y scroll propio
- [x] Bloques de código con su lenguaje etiquetado
- [x] Escapado antes de marcar: `<script>` y `javascript:` quedan inertes
- [ ] Resaltado de sintaxis dentro de los bloques de código
- [ ] Renderizar también en el terminal agéntico (hoy va en texto, que para
      un terminal es lo correcto — revisar si conviene cambiarlo)

### El terminal
- [x] **Se arrastra.** Era una franja fija de 380px; ahora hay separador, y
      tres medidas de siempre (tercio, mitad, completa) para no apuntar con el
      ratón. La altura se recuerda entre arranques
- [x] Cabecera sin emoji, con los mismos iconos SVG que el resto
- [x] La bienvenida ya no es un marco de guiones que se rompía al estrechar
- [ ] Resaltado de sintaxis en la salida del terminal
- [ ] Historial de comandos persistente entre sesiones

### Deuda conocida
- [ ] `ui/js/app.js` pasa de 2200 líneas. Partirlo como se hizo con
      `biblioteca.js` y `tareas.js`
- [ ] Los dos modelos no caben a la vez en 32 GB: se turnan, ~30s por cambio.
      Con 64 GB convivirían (hay 2 ranuras libres)

---

## 4. Checklist: qué vamos a PROGRAMAR

Ordenado por dependencia, no por ganas. Cada fase se apoya en la anterior.

### Fase 1 — Que lo que hay sea fiable (antes de añadir nada)
- [x] Arreglar el saludo
- [x] Validar categorías de memoria
- [x] Correr las dos baterías y anotar el marcador
- [x] La respuesta final ya no vuelve vacía tras ejecutar
- [x] Sin pasos, contesta en vez de enseñar su razonamiento (contrato con campo
      `respuesta`, separado de `thinking`)
- [x] El badge del agente: era peor de lo que parecía — `router.select()` le
      cambiaba el `.model` al backend compartido, así que tras usar el agente
      **el chat seguía hablando con el modelo del agente**
- [x] Bitácora de errores: los fallos quedan escritos con causa, sitio y fecha,
      y Violeta puede consultarla con `bitacora_ver` — primer eslabón de la Fase 7

### Fase 2 — Los sentidos (lo que más cambia el día a día)
- [x] **Buscar en internet.** `web_buscar` + `web_leer`, verificado de punta a
      punta ("¿quién fue Ada Lovelace?" → 1815, con la fuente).
      **Sin clave usa Wikipedia**, que es lo único que funciona: se midió y
      DuckDuckGo, Mojeek y searx devuelven captcha, y saltárselo no es opción.
      Para búsqueda general hace falta una clave de buscador (Brave: 2000
      consultas al mes gratis) en `data/web.json` como
      `{"brave_api_key": "..."}`. En cuanto esté, se usa esa y Wikipedia pasa a
      ser el respaldo.
- [x] **Buscadores enchufables.** Se probó a atar Violeta a Brave y salió mal:
      **Brave eliminó su plan gratuito en febrero de 2026** y hoy pide tarjeta
      y cobra por uso. El precio de buscar cambia cada pocos meses, así que no
      se ata a nadie: se configura el que haya y Wikipedia queda de última red.

      Estado medido a 2026-09-02 (esto caduca, comprobar antes de decidir):

      | proveedor | gratis | tarjeta | cuota |
      |---|---|---|---|
      | **Tavily** | sí | **no** | 1000/mes, renovable. **La mejor opción** |
      | Serper | sí | no | 2500 de una vez |
      | Brave | no | sí | $5 crédito ≈1000, luego $5/1000 |
      | Google CSE | 100/día | — | cerrado a nuevos clientes, muere en 2027 |
      | **SearXNG propio** | sí | no | **ilimitado**, lo hospedas tú |
      | Wikipedia | sí | no | siempre, sin datos de hoy |

- [x] **Búsqueda sin pagar ni registrarse.** Alfa estuvo enfermo y no le entró
      dinero: la regla pasa a ser *si no se puede gratis, no se puede*. Medido
      el 2026-09-02 sin cuenta y sin clave de nada:

      | fuente | qué da |
      |---|---|
      | **Marginalia** | buscador web independiente, 10 resultados. Bueno para lo técnico |
      | **Google News RSS** | titulares de hoy |
      | Wikipedia ES→EN | enciclopedia, y prueba inglés si en español no hay |
      | open.er-api.com | cotizaciones exactas |
      | wttr.in | el tiempo |

      Cero cuentas, cero claves, cero tarjetas. Y **Brave queda descartado**:
      quitó su plan gratuito en febrero de 2026.

- [ ] **Tavily, si algún día apetece.** Gratis y sin tarjeta, pero pide crear
      cuenta. Da mejores resultados generales y además redacta la respuesta. `tavily.com` → clave → y entonces:
      `python configurar_buscador.py tavily tvly-TUCLAVE`
      Se guarda y se **prueba en el acto**; si la clave no sirve, no se guarda.
- [x] **Datos de hoy sin buscador.** `web_cambio` y `web_tiempo`: fuentes
      autorizadas, gratis, sin clave y sin gastar cuota. "¿A cuánto está el
      dólar?" pasa de 14 pasos y una respuesta absurda a **1 paso y el número
      exacto**. Un buscador da páginas que hablan del dólar; esto da el dólar.
- [x] **Caché de búsquedas** (6 h). La misma pregunta dos veces no gasta dos
      consultas de la cuota mensual.
- [ ] Más fuentes directas del mismo estilo si aparece la necesidad: noticias
      (RSS), paquetes de PyPI/npm, documentación. Cada una que se añada es una
      pregunta que deja de depender del buscador.
- [ ] **Leer archivos desde el chat sin pasar por el agente.** Alfa lo pidió:
      lectura rápida de un archivo, de su memoria o de sesiones pasadas.
- [ ] **Buscar en sus propias sesiones.** *"¿qué hablamos del parser?"*

### Fase 3 — MCP, que es la palanca grande
- [ ] **Cliente MCP.** Es lo que convierte a Violeta en superagente sin escribir
      una integración por cada cosa: navegador, correo, calendario, bases de
      datos, GitHub — todo eso ya existe como servidores MCP.
      Violeta ya tiene un sistema de herramientas con permisos; un cliente MCP
      las añade en caliente.
- [ ] Permisos por servidor MCP (leer sí, escribir con confirmación)
- [ ] Panel para ver y activar servidores

### Fase 4 — Manos sobre el PC
- [ ] **Control del navegador.** Vía MCP (Playwright) antes que a mano.
- [ ] **Correo.** Leer primero, escribir después y siempre con confirmación.
- [ ] Terminal con más recorrido: hoy hay lista blanca de comandos

### Fase 5 — Que trabaje sola
- [ ] **Rutinas y tareas programadas.** Un planificador que dispare tareas del
      tablero a una hora, o cada día.
- [ ] **Ejecutar la lista de tareas en automático** con informe al terminar
- [ ] **Ciclo de sueño.** Al cerrar el día: consolidar memoria, resumir la
      sesión, limpiar lo que sobra.
- [ ] **Diario.** Una entrada en primera persona sobre lo que hicisteis.

### Fase 6 — Skills y hooks
- [ ] **Skills**: procedimientos suyos, en carpetas, que se cargan cuando hacen
      falta. Es como se le enseña a hacer algo sin tocar el código.
- [ ] **Hooks**: disparar algo antes o después de una herramienta (registrar,
      validar, pedir confirmación extra).

### Fase 7 — Autoprogramarse
Lo más difícil y lo que casi nadie ha hecho. No es un botón: es una cadena que
tiene que ser segura en cada eslabón.
- [ ] Que lea su propio código y sepa explicarlo
- [ ] Que proponga un cambio con su test
- [ ] Que lo aplique en una **rama**, nunca en la principal
- [ ] Que corra la suite y **se revierta sola** si algo se rompe
- [ ] Que avise siempre que toque su propio código
- [ ] Recién entonces: que lo haga sin pedir permiso para cambios pequeños

El orden importa. Sin la reversión automática y sin los tests verdes,
autoprogramarse es autodestruirse.

---

## 5. Qué modelos probar, y para qué

Medido el 01/09 en la máquina de Alfa (32 GB RAM, 8 GB VRAM):

| modelo | tamaño | dónde corre | chat | agente |
|---|---|---|---|---|
| qwen3.5:9b | 5,5 GB | **100% GPU** | **7/7** | sin medir |
| qwen3-coder:30b | 19 GB | 67% CPU / 33% GPU | 7/7 | **14/15 · 12/15 · 15/15** |
| dolphin-llama3 | 4,7 GB | GPU | 4/7 | no |
| granite4:micro | 2,1 GB | GPU | 3/7 | no |
| omnicoder-9b | 5,7 GB | GPU | se atasca | 8/10 (agosto) |
| Qwen3-Coder-Next 80B-A3B | 26,5 GB | llama.cpp | — | **descargado, sin probar** |
| Qwen3.6-35B-A3B | 20,6 GB | llama.cpp | — | 8/10 (agosto) |

**Lo que hay que medir a continuación**, por orden:

2. `Qwen3-Coder-Next` con llama.cpp. Es el techo de esta máquina.
3. `qwen3.6-35b-a3b` otra vez, para comparar con el marcador de agosto.

**Qué buscar en un modelo de agente:**
- Que soporte *function calling* nativo (llama.cpp con `--jinja`, o modelos con
  tools en Ollama). El contrato JSON por texto siempre sale peor.
- Que **no razone**: el razonamiento se filtra al chat y se guarda en la sesión.
- Que aguante 12 pasos sin perder el hilo.
- Que diga "no pude" cuando no pudo.

---

## 6. ¿Web o escritorio? La decisión, y cuándo tomarla

**Hoy: seguir en web. Y no es por inercia — es que el coste de cambiar no sube.**

Violeta ya está montada como la montan Electron y Tauri por dentro: un servidor
local en Python y una interfaz de HTML/CSS/JS. Pasarla a escritorio no es
reescribirla, es **envolverla**. Medido el 2026-09-01: de sus 5843 líneas de
frontend, la única API del navegador que usa es `navigator.clipboard`.

Así que la trampa que preocupa a Alfa —"programar de más en web y arrepentirme"—
no existe aquí, mientras se cumpla **una regla**:

> No meter nada que dependa de estar en un navegador: extensiones, varias
> pestañas, APIs exclusivas de Chrome. Si eso se respeta, la puerta sigue
> costando una tarde.

### Lo que el escritorio SÍ da
- Ventana propia, sin barra de direcciones ni pestañas
- **Bandeja del sistema y atajo global**: llamarla desde cualquier sitio
- **Notificaciones**: imprescindible cuando haya rutinas (Fase 5)
- Diálogos de archivo nativos, arrastrar y soltar
- **Un ejecutable** que se le pueda pasar a alguien

### Lo que NO da
- **Ni un gramo de poder agéntico.** La fuerza está en el backend de Python,
  que ya tiene acceso completo al sistema: archivos, terminal, red, modelos.
  El navegador nunca ha sido la limitación. Envolverla no añade capacidades.

### El disparador
No es una fecha, son señales. Cuando pase **cualquiera** de estas, toca:

1. Querer un atajo global o icono en la bandeja para llamarla sin buscar pestaña
2. Necesitar notificaciones porque ya hay rutinas corriendo solas (**Fase 5**)
3. Querer enseñársela a alguien

La Fase 5 es el momento natural, y no está lejos.

### Con qué, cuando toque
| | peso | esfuerzo | para qué |
|---|---|---|---|
| **PyWebView** | ~5 MB | una tarde | El primer paso. Es Python, que ya está |
| **Tauri** | ~10 MB | 2-3 días | Cuando haya que repartir un `.exe` |
| Electron | 150 MB+ | 2-3 días | No |

### Y una advertencia sobre "enseñársela a los compañeros"
Lo que separa esto de un juguete no es la ventana: es que **instalarlo no duela**.
Hoy hace falta Python, Ollama y 19 GB de modelo. Ese es el muro de verdad, y es
un problema de empaquetado que existe igual en web y en escritorio. Conviene
pensarlo aparte, y más tarde.
