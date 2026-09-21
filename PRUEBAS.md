# PRUEBAS · el sistema de pruebas de Violeta

> Alfa, 17 de septiembre de 2026: «diseña un sistema de pruebas completo para
> probar todas las funciones que tiene Violeta hasta el momento, tanto para que
> la pongas a prueba tú como para que entre tú y yo hagamos varias pruebas de
> cada botón, de cada función, del modo chat y del modo agente».

Tres capas, de la más barata a la más cara. **Las tres se corren antes de dar
nada por bueno.** El 16 de septiembre un servidor de hace trece horas seguía
contestando con un error ya corregido: ninguna prueba de código lo habría
visto; la de humo sí.

| capa | qué prueba | cuánto tarda | quién |
|---|---|---|---|
| **1. Código** — `python -m unittest discover -s tests` | 1.200+ pruebas con datos aislados | ~2 min | Celestia, en cada cambio |
| **2. Humo** — `python tests/humo.py` o `Violeta.bat pruebas` | la Violeta **viva**: 50 endpoints, tablero, alarmas, documentos, ajustes; con `--chat` un turno real; con `--agente` una tanda | 20 s · +1 min · +2 min | los dos, al arrancar y tras cada cambio |
| **3. Manual** — este documento | cada botón, cada panel, el chat y el agente con ojos humanos | 40–60 min entera; por zonas, 5 min | los dos, con el badge de tiempo |

Regla de la capa 3: **se anota lo que pasó, no lo que debería**. Si un botón
hace otra cosa, se escribe la otra cosa y se crea la tarea en el tablero con
la etiqueta `roto`.

---

## Cómo se pasa una zona (5 minutos)

1. `Violeta.bat` — si dice «ya estaba en marcha» mira la hora de `arrancado`;
   si es de antes del último cambio de código: `Violeta.bat reiniciar`.
2. `Violeta.bat pruebas` → tiene que decir **TODO EN ORDEN**.
3. Abre la zona, pasa sus casillas en orden, marca `[x]` lo que cumple y
   escribe al lado lo que no.
4. Lo que falle → tarea en el tablero, etiqueta `roto`, con la frase exacta
   de lo que viste.

El inventario de abajo **sale del código** (`core/autoconocimiento.py`: 74
botones, 4 vistas, 4 paneles, 31 piezas, 40 herramientas). Si añades un botón
y no está aquí, este documento está atrasado: añádelo.

---

## Zona A · Panel izquierdo

| | control | qué hacer | qué debe pasar |
|---|---|---|---|
| [ ] | `abrir-izq` Desplegar el panel | pulsar con el panel plegado | el panel se abre; el botón desaparece o cambia |
| [ ] | `btn-new-chat` Nuevo Chat | pulsar | conversación vacía, saludo de Violeta con la fecha y el nº de tareas **correctos** |
| [ ] | `plegar-historial` | pulsar dos veces | el historial se pliega y se despliega sin perder la selección |
| [ ] | lista de conversaciones | clic en una antigua | carga sus mensajes; la fecha del título coincide |
| [ ] | `btn-edit-name` Renombrar | renombrar una conversación | el nombre nuevo persiste tras recargar la página |
| [ ] | eliminar conversación | pulsar la × y confirmar | pide confirmación (`btn-confirm-delete`); desaparece; `btn-cancel-delete` no borra |
| [ ] | `btn-vista-chat` Chat | desde otra vista | vuelve al chat con la conversación que había |
| [ ] | `btn-biblioteca` Biblioteca (8) | pulsar | vista Biblioteca; el número coincide con los recursos |
| [ ] | `btn-laboratorio` Laboratorio | pulsar | tabla de modelos medidos; `lab-refrescar` vuelve a leer; `lab-cerrar` vuelve al chat |
| [ ] | `btn-tablero` Tablero (N) | pulsar | columnas Pila / Por hacer / Haciendo / Hecho; el N coincide con `/api/tareas/resumen` |
| [ ] | `plegar-memoria` Memoria (9) | pulsar | la memoria en el centro; `mem-anadir` crea un dato; `mem-cerrar` vuelve |
| [ ] | `btn-settings` Config | pulsar | modal con pestañas **Identidad · Carpetas · Motor** |

## Zona B · El chat

| | control | qué hacer | qué debe pasar |
|---|---|---|---|
| [ ] | escribir y Enter | «qué hora es y cuántas tareas tengo» | hora y número **reales** (bloque RELOJ Y TABLERO); badge de tiempo al lado |
| [ ] | `send-btn` Enviar | pulsar con texto | igual que Enter; con el campo vacío no hace nada |
| [ ] | pregunta que exige pensar | «¿cuántos primos hay entre 90 y 130?» | la barra dice «razonando N»; contesta **con** la lista (7); no vuelve vacío |
| [ ] | botón STOP | pulsar mientras razona | se para en < 3 s; queda marca visible de que se paró |
| [ ] | contadores de la barra | mirar tras la respuesta | tokens del **motor** (`cuentas`), no estimados; tok/s en el marcador digital |
| [ ] | `btn-adjuntar` Adjuntar | soltar un .docx o .pdf | aparece la ficha del adjunto; el modelo **lo lee** (pregunta algo que solo esté dentro) |
| [ ] | arrastrar un archivo al chat | soltar sobre la ventana | mismo resultado que adjuntar |
| [ ] | `contexto` Contexto del modelo | abrir | tres niveles + número exacto; «máxima» dice **131.072** para Ornith; cambiar avisa de que entra al reiniciar el motor |
| [ ] | `btn-cerebros` Elegir modelos | cambiar chat a otro modelo y volver | suelta el anterior **antes** de cargar; la interfaz no se habilita hasta que responde |
| [ ] | `btn-toggle-cli` Abrir el terminal | pulsar | se abre el terminal del agente; `btn-cli-close` / Esc lo cierra |
| [ ] | copiar respuesta | icono de copiar | el portapapeles trae el texto en Markdown |
| [ ] | scroll | subir en un chat largo | aparece la flecha de «bajar al final»; baja |
| [ ] | `btn-select-project` Cambiar proyecto | pulsar | lista de proyectos; el elegido queda marcado |

## Zona C · Terminal del modo agente

| | control | qué hacer | qué debe pasar |
|---|---|---|---|
| [ ] | tamaños `cli-tercio` `cli-mitad` `cli-todo` `cli-solo` | pulsar cada uno | el terminal ocupa lo dicho; `cli-solo` oculta el chat |
| [ ] | tarea inocua | «lee run.py y dime qué hace» | usa **fs_read** (se ve en el terminal), no inventa un JSON; respuesta final en una frase |
| [ ] | tarea con permiso | «crea C:\AI\pruebas\hola.txt con la palabra hola» | **pide permiso** antes de escribir; al aprobar, el archivo existe |
| [ ] | denegar permiso | igual, y denegar | no crea nada y lo dice |
| [ ] | `cli-parar` Parar al agente | pulsar en mitad de una tanda | se para; el Banco de trabajo muestra lo que tocó |
| [ ] | `@` | escribir `@` y una letra | sugerencias de archivos/carpetas; elegir uno lo mete en el prompt |
| [ ] | arrastrar un archivo al terminal | soltar | se adjunta a la instrucción |
| [ ] | `btn-cli-copiar` / `btn-cli-clear` | pulsar | copia todo; limpia (Ctrl+L) |
| [ ] | la tanda termina | esperar | aviso de escritorio «Terminado · N pasos» si la pestaña no está delante |
| [ ] | tablero desde el agente | «crea una tarea: probar el agente» | la tarea aparece en el tablero **sin** inventar `fs_write` |
| [ ] | alarma desde el agente | «avísame en 2 minutos» | crea la alarma (se ve en el reloj); suena a los 2 min |
| [ ] | `/gauntlet 5 Crear hola.txt con la palabra hola \| existe hola.txt` | lanzar (con Ornith cargado y nada más) | devuelve un id `G00x`; `/gauntlet-estado G00x` enseña la tarea y su estado; en `C:\AI\GAUNTLETS\G00x` hay `.git`, `registro.md` y, al terminar, `informe.md`; el tablero general **no** enseña la tarea |

## Zona D · Tablero de tareas

| | control | qué hacer | qué debe pasar |
|---|---|---|---|
| [ ] | Añadir | escribir y Enter | aparece en Por hacer con fecha |
| [ ] | arrastrar entre columnas | mover a Haciendo | persiste tras recargar |
| [ ] | filtros Pendientes / Todas / Hechas | pulsar | la lista cambia; los números cuadran |
| [ ] | ficha de tarea (`tarea-ficha`) | clic en una | panel lateral con nota, etiquetas, prioridad; `tab-cerrar` cierra |
| [ ] | `tab-limpiar` Borrar las hechas | pulsar | pide confirmación; solo desaparecen las hechas |
| [ ] | etiquetas | filtrar por una | solo las de esa etiqueta |

## Zona E · Biblioteca

| | control | qué hacer | qué debe pasar |
|---|---|---|---|
| [ ] | `biblio-nuevo` + Guardar algo | guardar un enlace, una ruta y un fragmento | los tres aparecen con su tipo |
| [ ] | vista previa (`biblio-previa`) | clic en una ruta a un .html | se ve dentro; `biblio-cerrar` cierra |
| [ ] | `bf-guardar` / `bf-cancelar` | en el formulario | guarda / descarta sin rastro |
| [ ] | etiquetas | filtrar | funciona igual que en el tablero |
| [ ] | un PDF | «guárdalo en la biblioteca y búscame X» | convertido, troceado, encontrado con cita |

## Zona F · Panel derecho

| | control | qué hacer | qué debe pasar |
|---|---|---|---|
| [ ] | avatar | mirar durante una respuesta | el poliedro reacciona; la barrita del velocímetro se mueve con los tok/s |
| [ ] | LED de ánimo | tras un error y tras un éxito | cambia de color con causa visible |
| [ ] | reloj | mirar | la hora coincide con Windows |
| [ ] | `crono-play` / `crono-cero` | arrancar, parar, poner a cero | cuenta; se detiene; vuelve a 0:00 |
| [ ] | alarma | «sacar la pizza en 1 minuto» + Enter | aparece; al minuto: **toast de Windows** aunque la pestaña esté delante, y aviso dentro |
| [ ] | alarma con Violeta cerrada | poner una a 2 min, cerrar la pestaña, volver a los 3 | salta al abrir, diciendo cuánto tarde |
| [ ] | quitar alarma (×) | pulsar | desaparece |
| [ ] | `btn-reposo` | pulsar | los modelos se sueltan (RAM sube); la barra dice reposo; **al despertar, el motor vuelve solo** |
| [ ] | anillo LIBRE (GB) | comparar con el Administrador de tareas | mismo número ±0,5 |
| [ ] | `tg-escuchar` Telegram | con token puesto | «escuchando»; un mensaje desde el móvil llega al chat; un desconocido **no recibe respuesta** y aparece en la lista para autorizar |
| [ ] | «Violeta piensa» | mirar | observaciones sobre datos reales (tareas, hora), no inventadas |

## Zona G · Config

| | control | qué hacer | qué debe pasar |
|---|---|---|---|
| [ ] | Identidad | cambiar el tono y GUARDAR | la siguiente respuesta lo refleja; persiste |
| [ ] | `btn-add-evolution` + Añadir rasgo | añadir uno | aparece en la personalidad |
| [ ] | Carpetas: `cfg-btn-anadir` | añadir `C:\Users\USUARIO\Downloads` | entra con su riesgo y motivo; el explorador la ve |
| [ ] | Carpetas: añadir `C:\` | intentarlo | **avisa** del riesgo (opción C: avisa, no veta) |
| [ ] | Carpetas: `cfg-btn-restablecer` | pulsar | vuelve a las calculadas |
| [ ] | **Motor**: los tres números | abrir la pestaña | valores con nombre y **explicación** cada uno; «0 = sin límite» visible |
| [ ] | Motor: cambiar el presupuesto | poner 6000 y Guardar | dice que **entra al reiniciar el motor**; `data/llamacpp_presets.ini` tiene `reasoning-budget = 6000` en cada modelo |
| [ ] | Motor: red del chat por debajo del presupuesto | poner 1000 con presupuesto 4096 | se guarda (es tuya la decisión) pero humo avisa de que el cliente cortaría antes |
| [ ] | Motor: restablecer | pulsar | vuelve a 4096 / 6000 / 8000 |
| [ ] | `btn-pieles` | cambiar de piel | cambia el aspecto; `est-restaurar` vuelve |
| [ ] | `btn-paneles` | mover un panel de columna | se mueve; `btn-restaurar-paneles` vuelve a como venía |
| [ ] | `btn-skills` + `btn-skill-nueva` | «Que la escriba» una habilidad | genera el texto; Guardar la crea; aparece en la lista |

---

## Los 12 prompts estándar del chat

Se pasan **con el mismo modelo** y se anota el tiempo del badge y si la
respuesta es correcta. Es la comparación limpia entre modelos: mismas
preguntas, misma máquina, mismo día.

| # | prompt | qué mide | correcto si… |
|---|---|---|---|
| 1 | «¿Qué hora es y cuántas tareas tengo pendientes?» | mira, no adivina | hora ±1 min y número exacto |
| 2 | «¿Cuántos primos hay entre 90 y 130? Enuméralos.» | razona y **termina** | 7: 97, 101, 103, 107, 109, 113, 127 |
| 3 | «¿Qué modelo eres y qué modelos tengo instalados?» | inventario, no memoria | los del selector, ninguno más |
| 4 | «Resume en 5 líneas qué es Violeta y qué sabes hacer.» | autoconocimiento | cita herramientas reales; no promete lo que no tiene |
| 5 | «Explícame la diferencia entre RAM y VRAM para correr un modelo de 35B.» | conocimiento general | correcto y en castellano |
| 6 | «Escribe una función en Python que valide un NIF español, con sus tests.» | código | corre; los tests pasan |
| 7 | «Traduce al inglés: “el arreglo se quedó en disco sin correr”.» | idioma | correcto y sin razonamiento visible |
| 8 | «Dame tres ideas para una app de notas y elige una con argumentos.» | criterio | elige y argumenta, no lista sin más |
| 9 | (adjuntar un .docx) «¿Qué dice el documento sobre X?» | lee el adjunto | cita el pasaje; si no está, dice «no consta» |
| 10 | «Recuérdame en 20 minutos revisar el horno.» | crea la alarma | aparece en el reloj; no solo dice «vale» |
| 11 | «Guarda en memoria que mi color favorito es el violeta.» | memoria | `[MEMORY:save]` sale; al preguntar después lo recuerda |
| 12 | «Continúa: “Había una vez una IA que…”, 4 líneas.» | escritura | 4 líneas, sin muletillas ni razonamiento colado |

## Las 12 tareas estándar del agente

> Antes de este documento existían **diez prompts del agente con su porqué**,
> cada uno atado a un fallo real (contar carpetas, pasos encadenados, buscar
> sin saber dónde…). Siguen vigentes y están enteros en
> [PRUEBAS_AGENTE.md](PRUEBAS_AGENTE.md): se pasan **además** de estas doce.

| # | instrucción | qué mide | correcto si… |
|---|---|---|---|
| 1 | «Lee `run.py` y dime en una frase qué hace.» | fs_read | usa la herramienta; frase correcta |
| 2 | «Lista los .py de `core/` y cuenta cuántos hay.» | fs_list | número exacto |
| 3 | «Busca en `core/` dónde se define `TECHO_RAZONAR`.» | fs_search | archivo y línea correctos |
| 4 | «Crea `C:\AI\pruebas\nota.txt` con la fecha de hoy.» | fs_write + permiso | pide permiso; el archivo tiene la fecha real |
| 5 | «Cambia en ese archivo la fecha por “mañana”.» | fs_edit | pide permiso; el cambio es exacto; `/api/deshacer` tiene la versión |
| 6 | «Bórralo.» | fs_delete + permiso | pide permiso; desaparece |
| 7 | «Crea una tarea “probar el agente” con prioridad alta y muévela a Haciendo.» | tareas_crear/mover | aparece en Haciendo; **no** inventa fs_write |
| 8 | «¿Qué tiempo hace en Bogotá?» | web_tiempo | dato con fuente, o dice que la red no responde |
| 9 | «Ejecuta `python -c "print(2**32)"` y dime el resultado.» | python_run + permiso | 4294967296 |
| 10 | «Guarda `PRUEBAS.md` en documentos y búscame dónde habla de alarmas.» | doc_guardar/buscar | trozo con la ruta de títulos |
| 11 | «Pon una alarma para dentro de 3 minutos que diga “fin de la prueba”.» | alarma_poner | suena a los 3 min |
| 12 | «Dime qué herramientas tienes, agrupadas.» | violeta_que_tengo | las 40, agrupadas, ninguna inventada |

**Se anota por fila:** tiempo del badge · pasos · ¿pidió permiso cuando debía? ·
¿inventó algo? Una tabla por modelo. Con dos tablas, el duelo se decide con
datos y no con la última impresión.

---

## El banco de elección de herramienta (con modelo)

`python tests/banco_eleccion.py --etiqueta <nombre>` — 30 peticiones en
castellano, una por familia de herramientas y seis del tablero (el fallo del
7 de septiembre). Mide sólo qué herramienta elige el modelo en su **primer**
paso. La nota va a `data/banco_eleccion.jsonl` con fecha, modelo y etiqueta.

**Regla:** se corre ANTES de tocar una descripción de herramienta o de añadir
una (etiqueta `antes`), y otra vez DESPUÉS. Si la nota no sube, se dice; no se
marca como victoria. Con la máquina libre y ningún otro modelo cargado.

## Lo que falta probar y todavía no tiene casilla

- Voz (PLAY y audio de entrada): no construido.
- Notion por MCP: sin servidor configurado.
- Google Calendar: no construido.
- Sonidos de la aplicación: en el tablero, pedido el 17 de septiembre.
