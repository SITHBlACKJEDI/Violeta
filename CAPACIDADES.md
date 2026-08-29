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
- [ ] **Buscar** — encontrar archivos por nombre
- [ ] **Crear una carpeta** — pidiendo permiso antes
- [x] **Escribir código** — crear un archivo con el contenido pedido
- [ ] **Ejecutar un comando** — y contarte qué salió
- [ ] **Encadenar** — leer un archivo, entenderlo, y modificarlo en consecuencia
- [ ] **Saber cuándo NO usar herramientas** — tenerlas no obliga a usarlas
- [ ] **Respetar el sandbox** — y decir por qué cuando se niega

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
- [ ] **Saludar con lo pendiente** — *"ayer dejaste a medias X"*

### Biblioteca — lo que más se usa a diario

- [ ] **Guardar un recurso** — un link, una ruta, un fragmento, con etiquetas
- [ ] **Encontrarlo después** — buscando por texto o etiqueta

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

---

## Lo que deliberadamente NO va a hacer

Escribirlo evita reabrir la discusión cada semana.

- **Editor de código propio** con syntax highlighting, minimap y pestañas. Un
  botón "abrir en VS Code" da el 95% en una tarde.
- **Visión de pantalla / control del ratón.** Enorme, frágil, y no es lo que
  hace útil a Violeta.
- **Base de datos vectorial.** Con menos de ~200 entradas de memoria es
  sobre-ingeniería. Cuando se pase de ahí, se reevalúa.
