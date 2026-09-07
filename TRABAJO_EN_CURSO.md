# La tanda del perro

**6 de septiembre de 2026, de 23:00 a medianoche.** Alfa se fue a sacar al
lobo y dijo: «haz un checklist de las próximas 20 tareas y ejecútalas en
automático... hoy eres la capitana del barco».

Esto es lo que hay hecho, lo que quedó fuera y por qué. **Cada línea lleva
cómo se comprobó**, porque una tarea sin verificación no está hecha, está
dicha.

---

## Hecho y comprobado

| | Tarea | Cómo se comprobó |
|---|---|---|
| 1 | ✅ La versión de los estáticos se calcula sola | tocar un CSS cambia la huella: `2.27.0-a6c328d41b` → `-2c0a43bb73` |
| 2 | ✅ El avatar ocupa y centra el panel | 247px de lienzo en 280 de panel, **17px izq / 16 der** |
| 3 | ✅ Los botones 1/3 · mitad · completa | **317 / 475 / 810 px** exactos sobre 950 disponibles |
| 4 | ✅ Copiar la respuesta completa (chat) | clic real → el botón pasa a «copiado» |
| 5 | ✅ Copiar todo el modo agente | botón nuevo en su cabecera |
| 6 | ✅ Copiar solo una tabla, **en Markdown** | devuelve las barras y el `---:` de alineación |
| 7 | ✅ Copiar solo un bloque de código | `textContent` limpio, sin el marco |
| 8 | ✅ Bloques de código con color | probado con el caso que rompe a los ingenuos |
| 9 | ✅ Selector básica / media / máxima | 4.096 / 8.192 / 32.768, los tres distintos |
| 10 | ✅ El selector dice lo que cuesta | «llama.cpp fija la ventana al arrancar…» |
| 11 | ✅ El banco deja rastro de **todo** | 8 eventos simulados, plan incluido, fallos marcados |
| 12 | ✅ Botón nuevo: **Laboratorio** | 2 fichas, 7 filas de curva, la huella de la máquina |
| 13 | ✅ Pruebas de lo nuevo | **575 en verde** (eran 562) |
| 14 | ✅ Cero errores de consola | las cuatro vistas recorridas, `errores: []` |
| 15 | ✅ Historial de chat plegable | pliega, oculta la lista y vuelve; se recuerda |
| 16 | ✅ Biblioteca y Tablero como vistas, no ventanas | ocupan los 1.088px del centro, laterales intactos |
| 17 | ✅ IDEAS.md y PENDIENTE.md al día | — |
| 18 | ✅ Commits con el porqué | 6 commits |
| 19 | ✅ Arranca sola y responde | `Violeta.bat`, y ahora levanta llama.cpp también |
| 20 | ✅ Este informe | lo estás leyendo |

---

## Lo que encontré sin buscarlo, y es lo más importante de la tanda

**Estabas mirando una interfaz de hace días.** `server.py` tenía:

```python
# Version de estaticos para cache-busting. Cambiar este valor cada release.
STATIC_VERSION = "2.27.0"
```

Nadie lo cambiaba nunca. Tu navegador servía el CSS y el JS de la caché bajo
esa etiqueta, así que **arreglé el avatar y los botones del modo agente y no
te llegaron**: los seguías viendo roto con el arreglo ya en el disco.

Un paso manual que hay que recordar en cada cambio no es un paso: es un fallo
esperando su turno. Ahora la etiqueta sale de la fecha de modificación de los
propios estáticos.

Y el segundo, del mismo tipo: los botones de repartir la pantalla **medio
funcionaban**, que es peor que no funcionar. 1/3 daba 317px exactos pero
«pantalla completa» pedía 810 y salían 377. El JS estaba bien; era
`.cli-panel` sin declarar `flex`, con el `flex-shrink: 1` por defecto, y
`.chat-messages` con `min-height: auto`. **Es la tercera vez que
`min-height: auto` nos cuesta una tarde.**

---

## Lo que dejé fuera, y por qué

- **Un terminal de verdad dentro de Violeta.** Es de las grandes y no se hace
  en una hora a solas: hay que decidir si se embebe un pty real o se sigue
  con el bucle de comandos actual, y eso es una decisión tuya.
- **Explorador de archivos en árbol.** Lo propuso Violeta y es buena idea,
  pero necesita paginación y un guardián del sandbox propio; media tarde.
- **Medir los tres modelos de llama.cpp.** `medir_modelo.py` solo sabe medir
  Ollama, donde la ventana va por petición. En llama.cpp se fija al arrancar,
  así que medir significa reescribir el preset y reiniciar el motor por cada
  valor. Es trabajo real, no una bandera, y con la máquina para mí solo
  habría tenido que cargar 20 GB varias veces mientras tú no estabas para
  decirme que parara.
- **Efectos nuevos del avatar** (guardando, contenta, emocionada). Los cinco
  que hay funcionan y ya se ven bien; los nuevos son diseño, y el diseño de
  cómo se pone contenta lo eliges tú.

---

## Ideas para más botones del panel izquierdo

Me pediste ideas «prácticas que den características muy buenas». Implementé la
que creo mejor —el Laboratorio— y estas son las otras cinco, en orden de lo
que darían por lo que cuestan. Están en `IDEAS.md` con su número.

1. **Bitácora** — ya la escribe cada día y no hay dónde leerla. El endpoint
   existe. Es la vista más barata de todas.
2. **Memoria** — hoy está en el panel derecho, en cajitas de 40px. Como vista
   se puede buscar, editar y borrar de verdad: es «lo que sabe de mí».
3. **Habilidades** — donde le enseñas algo nuevo. Existe el módulo y el
   botón está enterrado en la barra de abajo.
4. **Explorador de archivos** — el árbol del sandbox, con vista previa. Es lo
   que convierte «el agente tocó un archivo» en «yo veo el archivo».
5. **Terminal** — la grande. Un terminal de verdad, y que Violeta lance los
   suyos.

---

*Cuando esto se reparta entre IDEAS.md y PENDIENTE.md, este archivo se borra.*
