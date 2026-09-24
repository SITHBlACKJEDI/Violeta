# Violeta · de proyecto a producto

> **LA FECHA QUEDA LIBERADA — 24 de septiembre de 2026, decisión de Alfa.**
>
> Se retira el **2 de diciembre** como fecha de venta y el congelamiento de
> capacidades del **30 de septiembre**. Violeta vuelve a ser un **proyecto
> personal**, con **marzo de 2027 como intención** y sin camisa de fuerza.
>
> El motivo no es que se abandone el producto: es que Alfa tiene dos frentes
> que sí dan ingresos —Operiva y la asistente personal que construye con Marc
> para Curiva— y la presión de diciembre le impedía construir bien lo único
> que de verdad necesita de Violeta hoy: **que le funcione como secretaria**.
>
> **El criterio de prioridad ya no es el calendario, es el uso:** ¿esto hace
> que Violeta le sirva mañana por la mañana? Todo lo que este documento dice
> sobre las trece semanas, el congelamiento y el orden de octubre queda como
> historial, no como plan vigente.

**Del 2026-09-02 al 2026-12-02.** Trece semanas. Un ejecutable que se instala,
con licencias que se venden.

Alfa dio carta abierta para decidir. Esto es lo que decido y por qué. Donde me
he apoyado en un dato lo digo; donde estoy apostando, también.

---

## 0 · ESTO ANTES QUE NADA (hoy)

**El repositorio es PÚBLICO y tiene tu nombre completo dentro.**

```
github.com/SITHBlACKJEDI/Escarlatia   ·   visibility: PUBLIC
data/memory.backup-20260828-012308.json  →  tu nombre legal completo
data/biblioteca.json                     →  8 commits con tus datos
```

Cualquiera puede leer hoy tu nombre legal, tu hardware, tu profesión y tus
notas de trabajo. Y no hay archivo `LICENSE`, así que el código que piensas
vender está publicado sin condiciones de uso escritas.

Esto no es una tarea del plan. Es de hoy, y son veinte minutos:

- [ ] Repo a **privado**
- [ ] `data/*.json` fuera del control de versiones, y del **historial**
- [ ] `LICENSE` propietaria (no MIT: esto se vende)
- [ ] `.gitignore` que impida que vuelva a pasar

---

## 1 · Lo de Pi Agent: sí, pero no todavía, y por otra razón

El análisis que te dio la otra instancia es bueno y la licencia está bien
verificada (MIT, se puede vender). Pero **creo que atribuye la fluidez a la
variable equivocada**, y eso importa mucho cuando tienes trece semanas.

Mira lo que estabas comparando de verdad:

| | Violeta hoy | Lo que probaste en Zed |
|---|---|---|
| Modelo | `qwen3-coder:30b` | `Qwen3.6-35B-A3B` |
| Parámetros **activos** | 30B, densos | **3B** (MoE) |
| Reparto | **67% CPU / 33% GPU** | llama.cpp bien repartido |
| Velocidad | lenta | 23-28 tok/s |

Ese `A3B` significa **tres mil millones de parámetros activos por token**. Un
30B denso empujado 67% a la CPU contra un MoE de 3B activos no es una
diferencia de harness: es un orden de magnitud de diferencia en el motor. Lo
que sentiste fluido casi seguro es **el modelo**, no el bucle de Pi.

Y hay un dato mío que apoya esto: hoy mismo encontré que el bucle de Violeta
repetía pasos al reanudar tras un permiso. Arreglado, la misma tarea pasó de
**112 s a 43 s** sin tocar el modelo. El bucle tenía grasa, no estaba podrido.

**Decisión: el modelo primero, Pi después de medir.** Un día contra semanas.
Ya tienes el GGUF en `C:\DISCOPLUTON\EXPELABS\EXPERIMENTOS LLAMA\models\`.

Y hay una razón de producto además de la técnica: hoy Violeta tiene **cinco
dependencias de Python** —fastapi, uvicorn, requests, pydantic, aiohttp— y
nada más. Eso es un instalador pequeño. Meter Pi significa meter **un runtime
de Node entero** dentro del ejecutable que vas a vender, mantenerlo
funcionando sin internet, y heredar sus fallos en la máquina de un cliente que
te ha pagado. No es que no valga la pena: es que hay que saber lo que cuesta
antes de firmarlo.

**Lo que sí me llevo de Pi, decidido ya: la compactación automática.** Ese
dato tuyo —68,3% de 65K tokens después de solo 6 tareas— es el más útil de
todo el informe. Violeta **no tiene** compactación, y sin ella una sesión
larga se muere. Eso lo construyo yo en Python, sin Node, porque es un
mecanismo de doscientas líneas, no un motor entero.

**Cuándo reconsidero Pi:** si después del cambio de modelo y de la
compactación sigues sintiendo que Violeta va peor que Pi con el mismo cerebro,
entonces el problema sí es el harness y hacemos el spike. Con evidencia.

---

## 2 · Lo que estás vendiendo (la pregunta incómoda)

LM Studio es gratis. Jan es gratis. AnythingLLM es gratis. Msty es gratis. Si
Violeta es "otra ventana de chat local", no se vende: se descarga la gratis.

Lo que Violeta tiene y esas no:

1. **Español de verdad.** No traducido: pensada en español. Es un hueco real,
   todas las buenas son inglés primero.
2. **Hace cosas en tu ordenador.** Archivos, código, comandos, tareas. Las
   otras son chat con documentos. Violeta *ejecuta*.
3. **Se acuerda de ti.** Memoria persistente y personalidad, entre sesiones.
4. **Se le enchufan herramientas** (MCP) sin programar.

Eso es un producto. "Chat local con tu modelo" no lo es.

**Mi apuesta para la frase de venta:** *tu agente de escritorio en español,
que trabaja en tu ordenador y no manda nada a internet.* Privacidad + hace
cosas + español. Los tres a la vez no los tiene nadie ahora mismo.

Lo de trading lo dejo fuera del núcleo y dentro como **plantilla**: si el
producto es "para trading" el mercado se estrecha muchísimo, y si es "un
agente que además trae una plantilla de trading" se amplía sin perderte a ti
como usuario.

---

## 3 · El modelo: la decisión que define el instalador

El GGUF que te gusta pesa **21 GB**. Eso decide casi todo:

**No se puede meter el modelo en el instalador.** Nadie descarga un .exe de
21 GB, y no lo puedes servir tú.

Tres caminos, y elijo:

| | Instalador | Fricción | Coste para ti |
|---|---|---|---|
| A · Exige Ollama/LM Studio | ~40 MB | alta: que se lo monte el cliente | ninguno |
| **B · Trae llama.cpp, baja el modelo al arrancar** | **~80 MB** | **baja** | ancho de banda (o HuggingFace) |
| C · Nube con clave | pequeño | ninguna | mata el argumento de privacidad |

**Decidido: B, con A detectado automáticamente.** El instalador trae
`llama.cpp`; la primera vez, Violeta detecta si ya tienes Ollama o LM Studio y
te ofrece usar lo que ya tienes; si no, te descarga un modelo con barra de
progreso desde HuggingFace (que sirve el ancho de banda, no tú).

Y dos tamaños, porque no todos tus clientes tienen tu máquina:

- **Ligero** (~4 GB, un 9B): funciona en cualquier portátil con 16 GB
- **Completo** (el Qwen3.6-35B-A3B): para quien tenga hardware

---

## 4 · Trece semanas

### Mes 1 · Septiembre — que se SIENTA bien (el producto es la sensación)

Esto es lo que decide si alguien paga. Un instalador perfecto de algo que se
siente lento no vende.

| | |
|---|---|
| **S1** | Privacidad y legal (punto 0). Backend de llama.cpp. Qwen3.6-35B-A3B por defecto. **Medir** contra el estado de hoy: tokens/s, tiempo por tarea, las 6 pruebas que ya hiciste en Pi |
| **S2** | **Compactación automática.** Es lo que impide sesiones largas. Cuando el contexto llega al 70%, resume y sigue, sin que tengas que limpiar a mano |
| **S3** | Una columna, dos modos (lo del checklist). Que chat y agente sean una aplicación, no dos ventanas peleándose 120 px |
| **S4** | Reintentos, streaming decente, y la segunda verificación en autoprogramación — por lo del Flask: llegó al resultado bien por un razonamiento equivocado |

**Al final del mes 1 tiene que pasar esto:** abres Violeta, le pides algo, y
sientes lo mismo que sentiste en Zed. Si no, no seguimos: se arregla eso.

### Mes 2 · Octubre — que se pueda instalar y cobrar

| | |
|---|---|
| **S5** | Ejecutable con PyInstaller. Solo cinco dependencias: esto es más fácil de lo normal |
| **S6** | Instalador de Windows (Inno Setup), primera ejecución guiada, descarga del modelo con progreso |
| **S7** | **Licencias.** Clave firmada, activación offline, periodo de prueba. Sin llamar a casa constantemente: es un producto de privacidad |
| **S8** | Actualizaciones y un canal de errores que no te obligue a que el cliente te cuente lo que pasó |

### Mes 3 · Noviembre — que alguien que no seas tú lo use

| | |
|---|---|
| **S9** | **Cinco personas de verdad instalándolo.** Aquí es donde se encuentran los fallos que ninguna batería encuentra |
| **S10** | Arreglar lo que salga de eso. Salen cosas. Siempre |
| **S11** | Web, precio, pasarela de pago, documentación en español |
| **S12** | Endurecer: qué pasa sin GPU, sin internet, con 8 GB de RAM, en un Windows en inglés |
| **S13** | Lanzamiento. Colchón para lo que se tuerza |

---

## 5 · Lo que puede matar el proyecto

Sin adornos, porque para eso me diste carta abierta:

**El hardware del cliente.** Tu PC ya es justa para esto. Si tu cliente tiene
8 GB de RAM y GPU integrada, Violeta va a ir mal y va a pedir un reembolso.
→ *Detectar el hardware en la instalación y ser honesto antes de cobrar.*

**Las tres semanas de packaging son optimistas.** PyInstaller con FastAPI y
subprocesos siempre da guerra. → *Por eso va en el mes 2 y no en el 3.*

**Vender contra software gratis.** El precio tiene que ser bajo y de pago
único. Una suscripción para algo que corre en tu propio ordenador no la paga
nadie. → *Mi apuesta: 30-50 € pago único. Pero el precio lo decides tú.*

**Que te dé por ampliar.** Trece semanas dan para terminar lo que hay, no para
añadir. Cada capacidad nueva de aquí a diciembre es una semana que le quitas
al instalador. → *El checklist de superagente se congela donde esté el 30 de
septiembre.*

---

## 5b · Lo que NO entra, por licencia

**Mark-LIV (github.com/FatihMakes/Mark-LIV) es CC BY-NC 4.0: uso comercial
prohibido.** Violeta se vende. **Ni una línea de su código entra aquí, ni
adaptada ni «inspirada línea a línea».** Del análisis del 21 de septiembre
(chat REPOS) se toman IDEAS y DIAGNÓSTICOS —la memoria que olvida en silencio,
el deshacer estrecho, decir lo que no se puede— y todo se escribe desde cero,
con nuestras convenciones y nuestras pruebas. Si una sesión futura propone
copiar de ahí, la respuesta es no.

Regla general para el chat REPOS y los que vengan: **antes de leer el código de
un repositorio se lee su LICENSE.** MIT, Apache-2.0 y BSD permiten vender lo
que se haga con ellos; GPL obliga a liberar lo nuestro con la misma licencia;
CC BY-NC y «source-available» no permiten uso comercial. De los que no
permiten, se aprende. No se copia.

---

## 6 · Tres cosas que no puedo decidir yo

1. **El precio y a quién se lo vendes.** ¿Desarrolladores? ¿Gente de oficina
   que quiere privacidad? Cambia la interfaz, el modelo por defecto y el
   texto entero.
2. **Tu nombre en el producto.** Vendes tú, y tu cuenta de GitHub personal es
   `SITHBlACKJEDI`. ¿Va a tu nombre, o creas una marca?
3. **Cuánto soporte estás dispuesto a dar.** Un producto que se instala en el
   ordenador de otro genera correos. Con trabajo y salud de por medio, eso
   pesa.

Ninguna bloquea el mes 1. Las necesito en octubre.

---

## Lo que hago ahora, sin esperarte

1. El punto 0 — repo privado, historial limpio, LICENSE
2. El backend de llama.cpp y el Qwen3.6 conectado
3. La compactación automática

Cuando vuelvas de tus pruebas de contexto me dices qué tal fue con el máximo,
y ese número entra directo en cómo dimensiono la compactación.
