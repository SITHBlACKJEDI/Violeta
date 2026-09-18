# Dimensión V · el núcleo del agente autónomo — especificación

**Fecha:** 17 de septiembre de 2026
**Autores:** Alfa (decisiones), Celestia (diseño y código), Korian (segunda mirada)
**Estado:** aprobado por Alfa el 17-sep; pendiente de su lectura final antes del plan

## 1. Qué se construye, en una frase

Una capa de coordinación **encima del bucle de agente que ya existe** que convierte
un objetivo en tareas de una frase, ejecuta cada una dentro de un workspace
aislado, la **verifica con evidencia ejecutable**, la guarda con un checkpoint de
git, respeta límites (tiempo, tareas, intentos, herramientas) y termina con un
informe medible. Es lo que hace falta para dejar a Violeta trabajando una noche.

No es autoprogramación. Es **autonomía acotada y medible**. La autoprogramación
viene después y sólo cuando esto funcione con datos (ver §10).

## 2. Por qué así, y no de otra forma

- **No se reconstruye el agente.** `core/agent_mode.run_agent_loop` ya es pausable
  por paso, guarda historial y memoria de agente en disco, detecta pasos repetidos
  y tiene cuarenta herramientas. Korian lo vio y nosotros lo comprobamos: lo que
  falta es el ciclo formal por tarea, no otro bucle.
- **Medir antes de creer.** El primer token cuesta 55–65 s en esta máquina
  (RTX 4060 Ti 8 GB, 32 GB RAM, Ornith-1.5-35B a 19–22 tok/s). Un ciclo de
  tarea de 10–15 minutos son 6–10 pasos de agente, no 30. Cuántas tareas caben
  en una noche **no se estima: se mide** (Milestone 0).
- **Un solo modelo cargado.** Constructor y crítico son el mismo modelo con prompts,
  contexto y permisos distintos. No es una etapa: es una restricción física hasta
  que haya modelos en la nube.
- **Complejidad accidental es el riesgo ahora**, no la falta de funciones. Cada
  pieza nueva responde: qué problema resuelve, cómo se mide, qué cuesta, qué pasa
  si falla, cómo se revierte.

## 3. Decisiones tomadas (Alfa, 17-sep)

| # | decisión |
|---|---|
| 1 | Los workspaces viven en **`C:\AI\GAUNTLETS\`**, fuera del repositorio de Violeta. Producción queda prohibida por construcción. |
| 2 | **Gauntlet Zero**: una app CRUD desechable (FastAPI + HTML/JS + SQLite de la biblioteca estándar), **30 minutos con Ornith**, luego 2 horas, luego Qwen3.6 con la misma especificación. |
| 3 | **Dentro del workspace: autonomía total** (crear, editar, borrar, ejecutar) sin preguntar. **Fuera: permiso por paso**, como hoy. **Red apagada** salvo que el manifiesto la pida. |
| 4 | Las tareas del Gauntlet **no se mezclan** con el tablero general: tienen su propia vista. Comparten el almacén (`core/tareas.py`) con la etiqueta `gauntlet:<id>`, que el tablero general oculta por defecto. |

## 4. En disco

```
C:\AI\GAUNTLETS\
    CONSTITUCION.md            reglas de toda corrida; sólo lectura mientras corre
    G000\                      un Gauntlet = una carpeta = un repositorio git propio
        manifiesto.json        objetivo, modelo, límites, herramientas permitidas
        tareas.json            las TAREAS con estado, intentos, evidencia, checkpoint
        evidencia\
            T003-i1\           por tarea e intento: tests.txt, diff.patch, humo.txt
        registro.md            todo lo que pasó, en orden, con hora
        informe.md             el resultado: VTCR · HIR · RR · tests · commits · reversiones
        <la app>               lo que construye
```

`registro.md` sigue la regla del `log.md` del cerebro: si algo cambió y el registro
no dice por qué, pasó algo que nadie pidió.

## 5. El contrato de datos (lo que Korian pidió revisar)

Cuatro estructuras. Son el contrato entre el bucle, la interfaz, el informe y la
memoria de experiencia. **Campos en castellano**, como todo lo demás.

**Manifiesto** — `manifiesto.json`
```json
{
  "id": "G000",
  "objetivo": "Construir una app CRUD de notas con FastAPI, HTML/JS y SQLite, con tests y README.",
  "liston": "Todos los tests pasan; GET /notas devuelve 200; README explica cómo arrancarla.",
  "workspace": "C:/AI/GAUNTLETS/G000",
  "modelo": "ornith-1.5-35b",
  "duracion_min": 30,
  "max_tareas": 8,
  "max_intentos_por_tarea": 3,
  "max_pasos_por_intento": 12,
  "herramientas_permitidas": ["fs_list", "fs_read", "fs_search", "fs_mkdir", "fs_write", "fs_edit", "fs_delete", "python_run", "shell_run", "responder"],
  "red": false,
  "produccion": false,
  "creado": "2026-09-17T22:00:00"
}
```

**Tarea** — una entrada de `tareas.json`
```json
{
  "id": "T003",
  "objetivo": "Crear las pruebas del endpoint GET /notas",
  "estado": "verificada",
  "intento": 1,
  "pasos": 6,
  "archivos_tocados": ["tests/test_notas.py"],
  "tests_antes": {"pasados": 4, "fallados": 0},
  "tests_despues": {"pasados": 7, "fallados": 0},
  "checkpoint": "a1b2c3d",
  "evidencia": ["T003-i1"],
  "fallo": null,
  "empezo": "2026-09-17T22:14:02",
  "termino": "2026-09-17T22:21:40"
}
```
Estados: `pendiente · en_curso · verificando · verificada · fallida · abandonada`.
`verificada` sólo la pone el verificador, nunca el modelo.

**Evidencia** — `evidencia/T003-i1/evidencia.json`
```json
{
  "tarea": "T003", "intento": 1,
  "comando": "python -m pytest -q",
  "codigo_salida": 0,
  "pasados": 7, "fallados": 0, "errores": 0,
  "humo": {"comando": "GET http://127.0.0.1:8123/notas", "estado": 200},
  "diff": {"archivos": 1, "lineas_mas": 41, "lineas_menos": 0, "toca_tests_existentes": false},
  "cuando": "2026-09-17T22:21:38"
}
```
La regla del crítico de Korian, en código: **PASS sólo con evidencia**. Sin
`codigo_salida == 0` y `fallados == 0` no hay `verificada`, diga lo que diga el
modelo.

**Experiencia** — una página de `wiki/casos/` del cerebro, no un formato nuevo
```markdown
# G000-T005 · El servidor no arrancaba en las pruebas

Problema: el humo devolvía conexión rechazada[^1].
Causa: uvicorn se lanzaba sin esperar al puerto[^1].
Intento 1: dormir 1 s — falló, seguía rechazando[^2].
Solución: esperar a /health con reintentos antes del humo[^3].
Evidencia: humo 200 en los intentos 3 y 4[^3].
Estado: RESUELTO

[^1]: G000/evidencia/T005-i1/humo.txt
[^2]: G000/evidencia/T005-i2/humo.txt
[^3]: G000/evidencia/T005-i3/evidencia.json
```
Cada afirmación con su cita. Lo que no se puede citar no se escribe.

## 6. El bucle

```
MANIFIESTO
  → el modelo propone ≤ max_tareas tareas de UNA frase, ordenadas       (PLAN)
  → por cada tarea:
      run_agent_loop(auto_confirm=True, raíz=workspace, herramientas=permitidas)
                                                                         (EJECUTAR)
      verificador: suite del workspace + humo si lo hay → Evidencia     (VERIFICAR)
      PASS → git commit "G000/T003: <objetivo>" → estado verificada    (CHECKPOINT)
      FAIL → intento+1 con el diagnóstico en el prompt; a los 3, fallida (RECUPERAR)
  → límites en cada vuelta: tiempo, tareas, y «sin cambios en disco en K pasos → pausa»
  → informe.md + filas en campo.jsonl                                    (INFORMAR)
```

Sin grafo de tareas todavía: **lista ordenada**. El grafo llega cuando una noche
real enseñe que hace falta (§10).

## 7. Fronteras, todas en código y con prueba

1. **Producción prohibida por construcción**: el workspace tiene que estar bajo
   `C:\AI\GAUNTLETS\` y fuera de `ESCARLATIA`; si no, la corrida no arranca.
2. **Raíz por corrida**: `core/filesystem.raices()` acepta una corrida activa que
   **sustituye** las raíces globales dentro del bucle del Gauntlet. Fuera de la
   raíz, permiso por paso. Es la pieza nueva más importante y la más pequeña.
3. **Herramientas permitidas por corrida**: lista blanca del manifiesto. `web_*`
   fuera salvo `red: true`. Nada de tocar el tablero general ni las alarmas
   desde una corrida.
4. **Los tests existentes son intocables**: un diff que modifique o borre un
   archivo de pruebas ya existente → FAIL con motivo, aunque la suite pase.
   Sólo se pueden **añadir**.
5. **Constitución de sólo lectura** durante la corrida: se lee, se inyecta en el
   prompt, y cualquier paso que la toque es FAIL.
6. **Sin progreso → pausa**: K pasos sin cambios en disco ni en tests → pausa y
   diagnóstico; el detector de pasos repetidos que ya existe se mantiene.
7. **Todo reversible**: cada verificada es un commit; el informe lista qué
   revertir con `git revert`.

## 8. Métricas (salen de lo que ya hay: campo.jsonl + git + evidencia)

- **VTCR** (tareas verificadas / iniciadas) — la métrica principal.
- **HIR** (intervenciones humanas / tareas) — en la primera noche será 0 por
  definición; importa cuando haya pausas.
- **RR** (regresiones / cambios aceptados) — tests que pasaban y dejan de pasar.
- Por tarea: pasos, minutos, tokens razonados, primer token, tok/s.
- Por corrida: tareas iniciadas/verificadas/fallidas/abandonadas, commits,
  reversiones, minutos de pared, minutos de modelo.

## 9. Milestones

**M0 — Medir (sin construir nada).** Correr las 12 tareas estándar del agente
(`PRUEBAS.md`) con Ornith, una detrás de otra, y leer del ensayo de campo:
pasos/tarea, minutos/paso, tokens razonados, cuántas necesitaron permiso. Ese
dato fija `max_pasos_por_intento` y cuántas tareas caben en 30 minutos.
*Condición: ningún otro modelo cargado en la máquina.*

**M1 — El núcleo.** `core/gauntlet.py` con el bucle de §6, las fronteras de §7,
el contrato de §5, `CONSTITUCION.md`, el informe. Pruebas unitarias con un
modelo falso: plan, ejecución, verificación, checkpoint, reintentos, límites,
las siete fronteras. Endpoints `POST /api/gauntlet` (arrancar), `GET
/api/gauntlet/{id}` (estado), `POST /api/gauntlet/{id}/parar`. Lanzar desde el
terminal del agente con `/gauntlet`.

**M2 — Gauntlet Zero real.** 30 minutos con Ornith. Leer el informe. Corregir lo
que enseñe. Repetir a 2 horas. Repetir con Qwen3.6, misma especificación.
Comparar con datos, no con impresiones.

**M3 — Recuperación y crítico.** El diagnóstico entre intentos como paso propio;
el crítico con contexto limpio y herramientas de sólo lectura (mismo modelo);
la vista Gauntlet en la interfaz (§11).

**M4 — Experiencia y capacidades.** Las páginas `wiki/casos/` desde la
evidencia; el registro de capacidades con `probada / última_prueba`.

**Después, y sólo con datos de M2:** grafo de tareas si la lista ordenada no
basta; propuestas de automejora; sandbox de autoprogramación (Gauntlets 5–7 de
Korian).

## 10. Lo que NO entra ahora

Grafo de tareas · evaluador aparte del verificador · dos modelos · propuestas de
automejora · modificar Violeta desde una corrida · voz · Obsidian como motor.
Cada uno tiene su tarea en el tablero y su momento.

## 11. El sistema de tareas: tres vistas, un corazón (punto 4 de Alfa)

Alfa, 17-sep: «el tablero del Gauntlet aparte del general… ver la manera de
mejorar el tablero tipo kanban… un panel de listas tipo Google Keep… algo bien
sofisticado que supere a las demás aplicaciones».

**Un solo almacén** (`core/tareas.py`, que ya tiene estados, prioridad, etiquetas,
nota, fijada) y **tres vistas** que no se confunden porque cada una enseña un
subconjunto y unas acciones distintas:

| vista | qué es | qué enseña | qué le falta hoy |
|---|---|---|---|
| **Tablero** (kanban) | el trabajo con estados | tareas sin `gauntlet:` | subtareas con casillas, fecha límite y vencidas en rojo, límite WIP por columna, filtros guardados como pestañas, selección múltiple y arrastre en bloque, atajos de teclado, «tomar» una tarea (Violeta la ejecuta en modo agente), duplicar, archivar |
| **Listas** (Keep) | captura rápida | notas y listas de casillas, con color, fijadas, archivadas | todo: es una vista nueva sobre el mismo almacén con `tipo: nota | lista`; una nota se **convierte** en tarea con un clic y conserva su historia |
| **Gauntlet** | la noche | por corrida: manifiesto, tareas con estado e intentos, evidencia, línea de tiempo, informe; botones arrancar · pausar · parar | todo (M3) |

Lo que lo haría superar a las demás no son más botones: es que **Violeta está
dentro**. «Tomar» una tarea la ejecuta; una lista de la compra se convierte en
alarma; una tarea fallida del Gauntlet enseña su evidencia sin abrir archivos; y
el mismo dato se ve como kanban, como lista o como noche sin copiarlo. Eso no lo
tiene Keep ni Trello.

**Orden propuesto**: la vista Gauntlet en M3 (la necesita la noche); el kanban
profesional y las Listas como bloque propio después de M2, cuando la noche haya
enseñado qué necesita verse. Pendiente de la decisión de Alfa.

## 12. Riesgos que ya conocemos

- **RAM**: 0,2–1,3 GB disponibles con Ornith cargado y el escritorio de Alfa
  abierto. Una corrida nocturna con el navegador cerrado tiene más aire que una
  prueba de día. Ningún otro modelo cargado durante una corrida.
- **Primer token 55–65 s**: el prompt del agente hay que medirlo (M0) y recortar
  lo que sobre antes de la noche.
- **Eco del historial**: hoy se observó una frase de Alfa colada al final de una
  respuesta. En una corrida, el prompt de cada tarea se construye limpio: sin la
  sesión de chat.

## 13. Adenda · lo aprendido en Operiva (17-sep, tarde)

La Celestia del chat de Operiva dejó un documento con el protocolo Gauntlet de
Marc para Curiva y diez modos de fallo de dos días dirigiendo cuatro agentes
reales. Está en la bóveda (`Decisiones/Dimension V - lo aprendido en Operiva`),
**fuera del repo de Violeta** porque cita material de la empresa. Lo que cambia
aquí, con nuestras palabras:

| lección | qué hace en Violeta | cuándo |
|---|---|---|
| **La identidad se sostiene con un directorio propio**, no con un prompt | La memoria del agente (`agent_state.json`: archivos leídos, decisiones) de una corrida vive **en la carpeta del Gauntlet**, no en el `data/` de Alfa. Hoy el bucle la compartía: era la fuga exacta que costó dos días en Operiva. | **M1** |
| **Pausar es estado**, no una sugerencia: una corrida pausada **rechaza** trabajo nuevo; un override sin motivo se rechaza | Estado `pausada` en el orquestador y la API; reanudar exige motivo escrito en el registro. | M1.5 |
| **La compuerta re-deriva** desde la evidencia, no desde campos de estado; `INCOMPLETA` es un final legítimo | `compuerta(gid)`: recalcula cada tarea desde `evidencia/*.json` y `git log`; el informe la usa. Si falta evidencia, `INCOMPLETA`, nunca verde. | M1.5 |
| **Un gate que falla abierto es peor que ninguno** | Ya: suite que no termina → código 124 → FAIL; git o Python ausentes → FAIL. Se prueba. | hecho |
| **El estado almacenado no se le entrega a un shell** | Ya: la suite se lanza con lista de argumentos (`subprocess.run([...])`), sin pipes ni globs. | hecho |
| **Cada defecto → guardián permanente** o no pasa | Los tests del workspace sólo crecen (intocables); en M3 el crítico exige un test nuevo por defecto encontrado. | M3 |
| **Nunca destruir por patrón**; enumerar y destruir por id | Ya: `Violeta.bat reiniciar` mata por PID del puerto; `motores.parar` por PID. | hecho |
| **Tras tocar un test en un conflicto, revertir el src y comprobar que el test sabe fallar** | Comprobación de mutación en el verificador: un test nuevo que pasa también contra el checkpoint anterior no cuenta como guardián. | M3 |
| **Cuando matas una medición, mata sus conclusiones** | Regla de trabajo, en el registro de campo y en la bitácora. | siempre |
| **La pantalla no es un canal** | Ya: `registro.md`, `informe.md`, `evidencia/` en disco. El panel lee de ahí. | hecho |
| **El banco de trabajo se entiende sin leer una transcripción** | La vista Dimensión V enseña objetivo, listón, tarea actual, **mayor hueco actual** (el último diagnóstico), evidencia y reversiones. | 8b |

Y las cuatro cosas que no se hacen, ya en el código o en el plan: Violeta no
juzga su propio cambio (el verificador y el crítico son otros); un fallo del
juez no es un pase; nada almacenado se ejecuta con shell; no se mide con un
instrumento declarado roto.
