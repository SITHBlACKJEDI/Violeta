# Reingeniería

**2026-09-02.** Lo que está mal en la estructura de Violeta, medido, y los
cinco movimientos que lo arreglan sin parar el proyecto. Esto no es un
rediseño: es quitar lo que duele dejando lo que funciona donde está.

La regla que manda sobre todo lo demás: **419 tests verdes después de cada
paso.** Un movimiento que rompe la suite se deshace, no se parchea encima.

---

## Diagnóstico

### A · Una herramienta vive en cinco sitios

```
$ grep -c '"python_run"' core/agent_mode.py
5
```

`AGENT_TOOLS` (la definición), `execute_step` (qué hace), `step_to_human`
(qué ve Alfa), `result_for_model` (qué lee el modelo), `result_to_human` (la
línea del terminal). Cinco `if action == "..."` que hay que mantener a mano y
en sincronía. Hoy añadí `python_run` y `mcp_servidores` y en las dos me faltó
un sitio a la primera.

**Coste:** cada herramienta nueva son cuatro oportunidades de olvidar algo. Y
las skills, los hooks y las herramientas MCP tienen que colarse por los mismos
cinco agujeros.

### B · Tres archivos gigantes

```
ui/js/app.js          2.467 líneas
core/agent_mode.py    1.416
server.py             1.342
```

`STATUS.md` ya lo marcaba como deuda el 28 de agosto: *«partir app.js antes
de habilitar que Violeta se edite a sí misma»*. Cinco días después tiene 800
líneas más. Un `fs_edit` sobre 2.400 líneas tiene mucha superficie para romper
algo sin que se note.

### C · Siete CRUD que son uno

```
$ grep -cE '@app\.(get|post|put|delete)\("/api/(projects|learning|preferences|facts|skills|episodes|daily-log)' server.py
19
```

Diecinueve endpoints para siete categorías de memoria, todos con la misma
forma: listar, añadir, borrar por índice. Un bug en el borrado se arregla
siete veces.

### D · La configuración está en seis archivos

`web.json`, `mcp.json`, `motores.json`, `model_selections.json`,
`reposo.json`, y la personalidad dentro de `memory.json`. Cada uno con su
función de lectura, su ruta, su fallback. Nadie sabe dónde va un ajuste
nuevo, así que se crea el séptimo.

### E · Once documentos de planificación

```
CAPACIDADES CHECKLIST IDEAS JENNIA LEEME_PRIMERO PLAN_PRODUCTO
PRUEBAS ROADMAP ROADMAP_20 SPEC STATUS
```

`LEEME_PRIMERO.md` dice que `STATUS.md` es la única fuente de verdad y que no
se creen checklists nuevos. Hoy se crearon cinco documentos y `STATUS.md`
lleva cinco días sin tocarse. Esto lo hice yo, y es el mismo error que el
proyecto ya había identificado y prohibido.

### Lo que NO está mal

Que quede escrito, porque la tentación en una reingeniería es tocarlo todo:

- El bucle del agente **funciona**: 419 tests, baterías que verifican contra
  disco, 14/15 en criterio. Tiene grasa (la repetición de hoy), no está podrido.
- El sandbox, los permisos, la bitácora, el aislamiento de tests: **intactos**.
- Memoria en JSON plano: **suficiente** para el volumen. No se pasa a SQLite.
- Cinco dependencias: **un activo**. No se añade ninguna.
- Sin bundler en la interfaz: **correcto** para poder autoeditarse.

---

## Los cinco movimientos

En este orden, porque cada uno hace más barato al siguiente.

### 1 · Registro de herramientas — el que más destraba

**Qué:** `core/herramientas/` con una clase base y un registro. Cada
herramienta en su archivo. Los cinco despachos de `agent_mode.py` pasan a
consultar el registro.

```
core/herramientas/
    __init__.py       registro: REGISTRO, registrar(), buscar(), todas()
    base.py           class Herramienta (nombre, descripcion, args, pide_permiso,
                      ejecutar, para_humano, para_modelo, resumen)
    archivos.py       fs_list fs_read fs_write fs_edit fs_mkdir fs_delete fs_search fs_cwd
    shell.py          shell_run
    codigo.py         python_run
    web.py            web_buscar web_leer web_cambio web_tiempo web_noticias web_fuentes
    cajones.py        biblio_buscar biblio_guardar tareas_ver tareas_crear bitacora_ver
    mcp.py            mcp_servidores + las prestadas, como instancias dinámicas
```

**Cómo, sin romper nada:**

1. Crear `base.py` y el registro vacío. Tests verdes.
2. Migrar `fs_cwd` (la más simple). `execute_step` consulta el registro
   **antes** de su cadena `elif`; si encuentra, despacha; si no, sigue como
   hoy. Tests verdes.
3. Migrar las siete de archivos. Tests verdes.
4. Migrar el resto, una familia por commit. Tests verdes en cada uno.
5. Cuando el registro tiene las 22, borrar las cinco cadenas `elif`.
   `AGENT_TOOLS` pasa a ser `[h.declaracion() for h in todas()]`.
6. `examen_herramientas.py` recorre el registro en vez de una lista a mano:
   una herramienta sin sus cinco pruebas **falla el examen**.

**Se sabe que está hecho cuando:** añadir una herramienta es crear un archivo
y una línea de registro, y el examen la exige.

**Coste:** un día. **Riesgo:** bajo, por lo incremental.

### 2 · Bus de eventos

**Qué:** `emitir(tipo, datos)` publica a una lista de suscriptores en vez de a
un solo callback. `core/eventos.py`: `suscribir(tipo, fn)`, `publicar(tipo,
datos)`. El SSE de la interfaz se suscribe. La bitácora se suscribe a `error`.

**Qué destraba:** hooks (un suscriptor declarado en configuración) y tareas
programadas (un suscriptor a un reloj) **sin tocar el bucle**.

**Coste:** medio día.

### 3 · Configuración

**Qué:** `core/config.py` con `leer(seccion)`, `guardar(seccion, datos)`,
sobre `data/config.json`. Migración automática: al arrancar, si existe
`web.json` y no hay sección `web`, se mueve y se borra el viejo.

**Coste:** medio día. Después, `web.py`, `mcp.py`, `motores.py`, `cerebro.py`
y `reposo.py` pierden cada uno su función de lectura.

### 4 · Servidor por dominios

**Qué:** `api/` con `chat.py`, `agente.py`, `memoria.py`, `sesiones.py`,
`modelos.py`, `sistema.py`, `archivos.py`. Cada uno un `APIRouter`.
`server.py` los monta y nada más.

En `memoria.py`, **un CRUD genérico**:
```
GET    /api/memoria/{categoria}
POST   /api/memoria/{categoria}
PUT    /api/memoria/{categoria}/{indice}
DELETE /api/memoria/{categoria}/{indice}
```
Los 19 endpoints viejos se mantienen como alias durante una versión, con
aviso de obsoleto, y se quitan en la siguiente.

**Coste:** un día.

### 5 · Interfaz por módulos

**Qué:** `app.js` se parte como ya empezó `barra.js`:

```
ui/js/
    nucleo.js       fetch, SSE, utilidades, estado compartido
    chat.js         hilo, burbujas, escritura en vivo
    terminal.js     modo agente, CLI, separador, tres tamaños
    sesiones.js     lista, renombrar, borrar, pestañas (cuando lleguen)
    paneles.js      izquierdo, derecho, resizers
    modelos.js      selector de cerebros
    reposo.js       el interruptor
    barra.js        ya existe
    avatar.js       ya existe
    markdown.js     ya existe
```

`css/piel.css` con **solo los tokens**: las cinco pieles demostradas son ese
archivo cambiando. El resto de `style.css` no lleva un solo color literal.

**Coste:** un día. **Prerequisito de** la autoedición y de las pieles.

---

## Orden y calendario

| Semana | Movimiento | Por qué ahora |
|---|---|---|
| **S1** (2-6 sept) | 1 · Registro de herramientas | Todo lo que sigue añade herramientas |
| **S1** | 2 · Bus de eventos | Medio día; destraba hooks y compactación |
| **S2** (9-13 sept) | 3 · Configuración | Antes del instalador, que necesita un solo archivo |
| **S2** | 5 · Interfaz por módulos | Antes de pieles y pestañas |
| **S3** (16-20 sept) | 4 · Servidor por dominios | El menos urgente: no bloquea nada visible |

Todo cabe antes del **30 de septiembre**, que es cuando se congelan las
capacidades. A partir de ahí la estructura tiene que estar quieta para
empaquetar.

---

## Lo que se decide NO hacer

- **No** reescribir el bucle del agente. Funciona.
- **No** adoptar Pi Agent. Decidido en PLAN_PRODUCTO.md.
- **No** pasar a SQLite. El JSON aguanta el volumen y se lee con un editor.
- **No** añadir un bundler a la interfaz. Sin build step es como puede
  autoeditarse.
- **No** hacer los cinco movimientos a la vez. Uno, verde, commit, siguiente.
