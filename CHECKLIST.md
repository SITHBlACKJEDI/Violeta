# De Agente a SuperAgente

**Sesión del 2026-09-02.** Alfa dio carta abierta. Esto es lo que le voy a
programar a Violeta y en qué orden, con lo que hay que ver funcionando en
cada punto para poder tacharlo.

El criterio para elegir estos cinco y no otros: **un agente hace lo que le
pides; un superagente amplía lo que puede hacer, actúa sin que se lo pidas, y
no te hace esperar.** Todo lo que no empuje en una de esas tres direcciones
es adorno, y ya tiene bastante.

---

## 1 · MCP — que use herramientas que yo no le escribí ✅

**El multiplicador.** Hoy tiene 20 herramientas y todas las escribí yo a mano.
Cada capacidad nueva cuesta un rato de programación. Con un cliente MCP, se
enchufa cualquier servidor que exista —GitHub, Postgres, Slack, Blender, lo
que sea— y sus herramientas aparecen en su lista como si fueran suyas.

Deja de ser "20 herramientas" y pasa a ser **todas las que alguien escriba**.

Sin dependencias nuevas: MCP habla JSON-RPC por stdin/stdout, y eso es
`subprocess` y `json`, que ya están.

- [x] Cliente JSON-RPC por stdio, con tiempos de espera
- [x] `data/mcp.json` para declarar servidores
- [x] Sus herramientas se mezclan con las de ella al arrancar
- [x] `execute_step` sabe enrutar a qué servidor va cada llamada
- [x] Un servidor caído no tumba a Violeta: se anota y sigue
- [x] Herramienta `mcp_servidores` para que sepa qué tiene enchufado

- [x] Filtro `solo`/`excepto`: un servidor de 14 herramientas hacía crecer el
      prompt un 80%, y encima duplicaban las suyas

**HECHO.** `npx @modelcontextprotocol/server-filesystem` arranca en 11 s y
ofrece 14 herramientas. Se le declaran 3 —`directory_tree`, `move_file`,
`get_file_info`— que son justo las que NO sabía hacer, y el prompt sube 17%
en vez de 80%. Comprobado con el modelo de verdad: *"muéstrame el árbol de
C:/AI/ESCARLATIA/core"* → llama a `mcp_archivos_directory_tree`, una
herramienta para la que no escribí una sola línea.

16 tests propios, contra un servidor MCP que vive en `tests/` para que la
prueba no dependa de que hoy haya red.

---

## 2 · `python_run` — que escriba y ejecute su propio código ✅

En su descripción pone **autoprogramable**, y hoy es la única cosa de su
descripción que no es verdad. Puede escribir un `.py` y puede lanzarlo con
`shell_run`, pero no puede *pensar en código*: calcular, transformar, leer un
CSV, sacar una cuenta.

Un agente que solo llama a herramientas hechas está limitado a lo que alguien
previó. Uno que escribe código resuelve lo que nadie previó.

- [x] Ejecuta Python en un proceso aparte, con límite de tiempo
- [x] Devuelve stdout, stderr y el valor de la última expresión
- [x] Corre en el sandbox y pide permiso, como todo lo que puede romper algo
- [x] Los errores vuelven al modelo para que corrija y reintente

- [x] La traza apunta a SU código, no a mi andamio
- [x] UTF-8 en el proceso hijo: `ñandú` volvía roto

**HECHO.** *"de los números 47, 12, 89, 3, 56 dime la media y la desviación
estándar"* → escribe Python, lo ejecuta, y contesta 41.4 y 34.82. Ninguna
herramienta suya sabía hacer eso.

En proceso aparte y nunca con `exec()`: con `exec()` un `while True` cuelga el
servidor entero y no hay forma de matarlo sin matar a Violeta. 21 tests.

---

## 3 · El bucle — que no tarde el triple por pedir permiso 🔶

Medido: una tarea de ~15 s tarda 48 s u 85 s si hay confirmaciones, porque
**cada pausa reinicia el bucle entero** y el modelo vuelve a leer todo el
historial desde el principio.

Pedir permiso es innegociable. Pagarlo tres veces no.

- [x] Al reanudar, no rehacer el trabajo ya hecho
- [ ] Poder aprobar varios pasos de una vez
- [x] Medir antes y después, con números

**MEDIO HECHO, y la causa era peor de lo que pensaba.** No era solo lentitud:
`hechos` —el conjunto de pasos ya dados— arrancaba VACÍO en cada vuelta. Como
cada confirmación corta el bucle y lo vuelve a llamar, al reanudar se le
olvidaba todo y el modelo proponía otra vez lo mismo, sin que nada se lo
impidiera. Y el paso recién aprobado se ejecutaba sin quedar marcado.

Medido con la misma pregunta: **112 s y dos ejecuciones → 43 s y una.**

Falta aprobar varios pasos de una vez.

---

## 4 · Una columna, dos modos ⬜

Lo que le recomendé y aprobó. Hoy el chat está arriba y el agente abajo en
120 px, y hay que racionar pantalla entre dos cosas que se usan de una en una.

- [ ] Un solo hilo a pantalla completa
- [ ] El interruptor cambia la identidad del input: prosa ↔ `▸` mono
- [ ] Los pasos del agente como tarjetas dentro del hilo, con sitio
- [ ] El split deja de ser mueble y pasa a ser estado: solo mientras trabaja
- [ ] Que no se pierda nada de lo que ya funciona

**Se tacha cuando:** los dos modos se sienten como una sola aplicación y no
como dos ventanas compartiendo pantalla.

---

## 5 · Que actúe sin que se lo pidas ⬜

Lo último que la separa de ser un chat con manos. Una agente personal que
solo existe cuando escribes no es una agente: es una herramienta.

- [ ] Tareas con hora: "todos los días a las 8, mírame las noticias"
- [ ] Se ejecutan aunque no haya nadie mirando
- [ ] Lo que hizo queda apuntado y te lo cuenta cuando vuelves
- [ ] Se pueden ver, pausar y borrar desde la interfaz

**Se tacha cuando:** vuelvo después de un rato y hay trabajo hecho que no
pedí en ese momento.

---

## Cómo se prueba cada cosa

Nada se tacha por parecer que funciona. Cada punto entra en las baterías que
ya hay, y las baterías no tocan los datos de Alfa:

```bash
python tests/examen_herramientas.py    # 5 por herramienta, sin modelo, segundos
python tests/examen_interfaz.py        # botones muertos y referencias fantasma
python -m unittest discover -s tests   # la suite
python tests/bateria_agente.py         # con el modelo de verdad, minutos
```

Y lo de siempre: **se verifica contra el disco y contra la API, nunca contra
lo que el modelo dice que hizo.**
