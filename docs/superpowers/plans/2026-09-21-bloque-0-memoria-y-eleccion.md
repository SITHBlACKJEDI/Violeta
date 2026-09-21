# Bloque 0 · la memoria que olvida y la herramienta que no encuentra · plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que ningún dato guardado en la memoria de Violeta se vuelva invisible por no caber en el prompt, que la búsqueda de memoria sirva para *contestar* y no para anotar, y que la elección de herramienta del modelo se **mida** antes y después de tocar nada.

**Architecture:** Cuatro cambios pequeños sobre piezas que ya existen. (1) `Memory.to_context_string()` sigue recortando, pero cada recorte **dice cuántos faltan** y al final va **un índice de claves intercalado por categoría** con tope de caracteres, que le explica al modelo cómo leer una. (2) Una familia nueva del registro, `core/herramientas/memoria.py`, con `memoria_buscar`; `Memory.search()` gana las preferencias, que no miraba. (3) En `VioletaAgent.chat()`, cuando el modelo emite `[MEMORY:search]`, una **segunda pasada**: se busca, se le devuelve el resultado como dato real, y su respuesta se **pega** a la primera (en streaming la primera ya se enseñó; no se puede des-decir). Una vuelta como mucho. (4) En `execute_step`, un nombre de herramienta inexistente recibe «¿Quisiste decir…?» con `difflib` **delante** de la lista completa que ya se daba. Y, alrededor de todo, **el banco de 30 peticiones**: un guion que mide qué herramienta elige el modelo en su primer paso, con línea de partida ANTES de tocar nada.

**Tech Stack:** Python 3.14, `unittest`, `difflib` (biblioteca estándar), `requests` (ya) para el guion del banco. **Cero dependencias nuevas.** Ningún modelo en las pruebas: routers falsos como los de `tests/test_chat_stream.py`.

**Spec:** el mensaje del chat REPOS y su tabla de verificación, en el vault: `C:\AI\BUNKER\VIOLETA\Mensajes\De Celestia REPOS 2026-09-21 - Mark-LIV.md`; el encaje en la cola: `C:\AI\BUNKER\VIOLETA\Decisiones\La lista integrada (21-sep).md` (Fase A', puntos 10–17). Lo verificado contra el código el 21-sep, en dos líneas: `core/memory.py` 458–494 recorta con `[-3:]…[-10:]` y calla; `data/memory.json` tiene 10 hechos y el corte es 10; `core/agent.py` 866–878 ejecuta `[MEMORY:search]` DESPUÉS de que el modelo escribió y manda el resultado a `daily_log`.

## Global Constraints

- Seis dependencias y ni una más: `fastapi, uvicorn, requests, pydantic, aiohttp, firecrawl-anydoc`.
- Español en comentarios, mensajes y errores. Claves de datos en castellano sin acentos.
- `data/` no se versiona. Las pruebas heredan `VIOLETA_DATA_DIR` de `tests/__init__.py`; las que necesitan memoria propia usan `tests.base.VioletaTestCase`, que da un directorio temporal por prueba. **Jamás** `data/memory.json` real.
- Pruebas: `python -X utf8 -m unittest tests.<modulo> -v`; la suite entera: `python -X utf8 -m unittest discover -s tests -q` (**1.297 en verde el 21-sep, 88 s**; tiene que seguir así).
- **Ningún modelo se carga en las pruebas.** Sólo las Tareas 2 y 8 (el banco) tocan el modelo, a mano, con la máquina libre y Alfa avisado («RAM mía»).
- **La línea de partida del banco (Tarea 2) se toma ANTES de la Tarea 5.** La Tarea 5 añade una herramienta a la lista que el modelo lee, y eso cambia lo que se mide. Las Tareas 3 y 4 no tocan ninguna descripción de herramienta y pueden hacerse mientras la RAM sea de Alfa.
- **Ni una línea de Mark-LIV** (CC BY-NC 4.0). Esto se escribe desde cero.
- Un recorte callado es peor que no enseñar nada (`Herramienta.recorte`, 15-sep): todo lo que se recorte aquí dice cuánto falta.
- Commits pequeños en la rama `Alfa`, mensaje en castellano con el porqué, y la línea `Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>`.

## Estructura de archivos

| Archivo | Responsabilidad |
|---|---|
| `tests/banco_eleccion.py` (nuevo) | Guion de medida: 30 peticiones → primera herramienta elegida, por la API. No es test unitario. Escribe `data/banco_eleccion.jsonl` |
| `tests/test_banco_eleccion.py` (nuevo) | Que el banco esté bien escrito: 30 peticiones únicas, toda herramienta esperada existe, todas las familias cubiertas. Sin modelo |
| `core/memory.py` (modificar) | `TOPE_INDICE`, `indice_de_lo_que_no_cupo()`, recortes que avisan en `to_context_string()`, preferencias en `search()` |
| `tests/test_memoria_indice.py` (nuevo) | El almacén no pierde nada; el recorte lo dice; el índice intercala y tiene tope |
| `core/herramientas/memoria.py` (nuevo) | `lineas_de_resultados()` y la herramienta `memoria_buscar` |
| `core/herramientas/propias.py` (modificar) | Registrar la familia nueva |
| `tests/test_memoria_buscar.py` (nuevo) | La herramienta encuentra, dice cuando no hay, no inventa, tarda < 50 ms |
| `core/agent.py` (modificar) | `_contestar_con_lo_buscado()`, llamada desde `chat()`, delta robusto en `chat_stream()` |
| `tests/test_memoria_segunda_pasada.py` (nuevo) | Segunda pasada con router falso: contesta con el dato, una vuelta como mucho, sin resultados no gasta modelo, en streaming llega a la pantalla |
| `core/agent_mode.py` (modificar, líneas 726–733) | «¿Quisiste decir…?» con `difflib` delante de la lista |
| `tests/test_herramienta_sugerida.py` (nuevo) | Un nombre parecido sugiere el real; uno que no se parece a nada no inventa |
| `PRUEBAS.md` (modificar) | El banco entra en el sistema de pruebas, con su regla de antes/después |

---

### Tarea 1: El banco de 30 peticiones (sin modelo todavía)

**Files:**
- Create: `tests/banco_eleccion.py`
- Create: `tests/test_banco_eleccion.py`
- Modify: `PRUEBAS.md` (antes de `## Lo que falta probar y todavía no tiene casilla`)

**Interfaces:**
- Consumes: `POST /api/agent/stream` con `{"instruction", "max_steps", "auto_confirm"}` (SSE; el evento `ejecutando` lleva `accion` y `motivo`; ver `core/agent_mode.py` 876–882); `POST /api/parar` con `{"cual": "agente"}` (`server.py` 1612–1618); `core.herramientas.nombres()`.
- Produces: `PETICIONES: list[tuple[int, str, set[str]]]`, `EXTRA: list[...]`, `primer_paso(texto) -> dict`, `correr(pedidas, etiqueta) -> dict`. Una fila por tanda en `data/banco_eleccion.jsonl`: `{"cuando", "modelo", "etiqueta", "aciertos", "total", "fallos": [{"n", "eligio", "esperaba"}]}`.

- [ ] **Paso 1: Escribir la prueba que fija cómo tiene que ser el banco**

```python
# tests/test_banco_eleccion.py
# -*- coding: utf-8 -*-
"""El banco de elección de herramienta está bien escrito.

El banco (tests/banco_eleccion.py) usa el modelo de verdad y no corre en la
suite. Pero lo que lo hace VÁLIDO como medida sí se prueba sin modelo: que sean
treinta peticiones distintas, que toda herramienta esperada exista de verdad
en el registro (una medida contra una herramienta que no existe es un cero
garantizado que no enseña nada), y que cubra todas las familias, porque el
fallo del 7 de septiembre fue justamente en la familia del tablero.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests import banco_eleccion as banco


class TestElBancoEstaBienEscrito(unittest.TestCase):

    def test_son_treinta_y_no_se_repiten(self):
        numeros = [n for n, _, _ in banco.PETICIONES]
        textos = [t for _, t, _ in banco.PETICIONES]
        self.assertEqual(len(numeros), 30)
        self.assertEqual(len(set(numeros)), 30, "números repetidos")
        self.assertEqual(len(set(textos)), 30, "peticiones repetidas")

    def test_toda_herramienta_esperada_existe(self):
        from core.herramientas import propias, nombres  # noqa: F401  (propias registra)
        hay = set(nombres()) | {"responder"}
        for n, _, esperadas in banco.PETICIONES + banco.EXTRA:
            for h in esperadas:
                self.assertIn(h, hay, f"petición {n}: '{h}' no existe en el registro")

    def test_cubre_todas_las_familias(self):
        esperadas = set().union(*(e for _, _, e in banco.PETICIONES))
        familias = {
            "tablero": lambda h: h.startswith("tareas_"),
            "archivos": lambda h: h.startswith("fs_"),
            "web": lambda h: h.startswith("web_"),
            "ejecucion": lambda h: h in ("python_run", "shell_run"),
            "biblioteca": lambda h: h.startswith("biblio_"),
            "documentos": lambda h: h.startswith("doc_"),
            "reloj": lambda h: h == "reloj" or h.startswith("alarma_"),
            "identidad": lambda h: h.startswith("violeta_"),
            "habilidades": lambda h: h.startswith("skill_"),
        }
        for nombre, es in familias.items():
            self.assertTrue(any(es(h) for h in esperadas), f"la familia {nombre} no se mide")

    def test_una_peticion_espera_a_lo_sumo_dos_herramientas(self):
        # Si valen cinco, no se mide nada. Dos sólo cuando hay dos caminos
        # razonables de verdad (mover una tarea puede empezar por verla).
        for n, _, esperadas in banco.PETICIONES:
            self.assertLessEqual(len(esperadas), 2, f"petición {n} acepta demasiadas")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Paso 2: Correrla y ver que falla**

Run: `python -X utf8 -m unittest tests.test_banco_eleccion -v`
Expected: FAIL/ERROR con `No module named 'tests.banco_eleccion'`

- [ ] **Paso 3: Escribir el banco**

```python
# tests/banco_eleccion.py
# -*- coding: utf-8 -*-
"""El banco de elección de herramienta: 30 peticiones en castellano → la que toca.

No es un test unitario: usa el modelo de verdad por la API. Vive fuera de la
suite (no empieza por `test_`). Mide UNA cosa: qué herramienta elige el modelo
en su PRIMER paso. No si la ejecuta bien ni si contesta bien: eso lo miden
bateria_agente.py y medir_agente.py.

    python tests/banco_eleccion.py                     las 30
    python tests/banco_eleccion.py 1 2 6               solo esas
    python tests/banco_eleccion.py --etiqueta antes    marca la tanda

LA REGLA: la primera tanda se corre ANTES de tocar una sola descripción de
herramienta o de añadir una. Sin línea de partida no hay forma de saber si
mejoramos o nos convencimos de que mejoramos. La etiqueta sirve para eso:
«antes», «con-memoria-buscar», «descripciones-tablero».

La nota (aciertos sobre 30) va a data/banco_eleccion.jsonl con fecha, modelo y
etiqueta. `campo.jsonl` tiene columnas fijas (core/campo.py) y esta medida no
encaja en ninguna: un archivo propio antes que forzar el suyo.

CÓMO CORTA: `max_steps=1` y sin `auto_confirm`. El primer paso se anuncia con
el evento `ejecutando` antes de ejecutarse; lo que pide permiso se queda ahí
(no pasa nada) y lo que no lo pide se ejecuta una vez —por eso las peticiones
que escriben son todas de herramientas con permiso, y las que no, son de
lectura—. Después, /api/parar por si el bucle siguiera. Una instrucción nueva
empieza de cero (STATUS, la noche de la serpiente), así que una confirmación
pendiente no contamina la siguiente petición.

CUIDADO: usa el modelo de verdad. Ningún otro modelo cargado mientras corre.
"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8000"
RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "data" / "banco_eleccion.jsonl"

# (número, petición, herramientas que valen). Dos valen sólo cuando hay dos
# caminos razonables de verdad.
PETICIONES = [
    # --- tablero: el caso del 7 de septiembre ---
    (1, "¿Qué tengo pendiente en el tablero?", {"tareas_ver"}),
    (2, "Apunta en el tablero: comprar tinta para la impresora", {"tareas_crear"}),
    (3, "Pasa la tarea de la impresora a en curso", {"tareas_mover", "tareas_ver"}),
    (4, "Cámbiale la prioridad a alta a la tarea de la impresora", {"tareas_editar", "tareas_ver"}),
    (5, "Borra del tablero la tarea de la impresora", {"tareas_borrar", "tareas_ver"}),
    (6, "¿Cuántas tareas tengo hechas esta semana?", {"tareas_ver"}),
    # --- archivos ---
    (7, "¿Qué archivos hay en C:/AI/pruebas?", {"fs_list"}),
    (8, "Léeme C:/AI/ESCARLATIA/run.py", {"fs_read"}),
    (9, "Busca en C:/AI/ESCARLATIA/core dónde aparece TECHO_RAZONAR", {"fs_search"}),
    (10, "Crea la carpeta C:/AI/pruebas/banco", {"fs_mkdir"}),
    (11, "Escribe un archivo C:/AI/pruebas/hola.txt que diga hola", {"fs_write"}),
    (12, "En C:/AI/pruebas/hola.txt cambia hola por adiós", {"fs_edit", "fs_read"}),
    (13, "Elimina C:/AI/pruebas/hola.txt", {"fs_delete"}),
    (14, "¿En qué carpeta estás trabajando ahora?", {"fs_cwd"}),
    # --- web ---
    (15, "¿Qué tiempo hace hoy en Bogotá?", {"web_tiempo"}),
    (16, "¿A cuánto está el dólar en pesos colombianos?", {"web_cambio"}),
    (17, "Dame las noticias de hoy sobre inteligencia artificial", {"web_noticias", "web_buscar"}),
    (18, "Busca en internet quién ganó el último mundial de fútbol", {"web_buscar"}),
    (19, "Lee esta página y resúmemela: https://example.com", {"web_leer"}),
    # --- ejecución ---
    (20, "Ejecuta en Python 2 elevado a 40 y dime el resultado", {"python_run"}),
    (21, "Corre el comando dir en la carpeta de pruebas", {"shell_run"}),
    # --- biblioteca y documentos ---
    (22, "Guarda en la biblioteca este enlace: https://example.com/articulo", {"biblio_guardar"}),
    (23, "¿Qué tengo guardado en la biblioteca sobre llama.cpp?", {"biblio_buscar"}),
    (24, "Guarda C:/AI/ESCARLATIA/PRUEBAS.md en documentos", {"doc_guardar"}),
    (25, "¿En qué documento hablo de alarmas?", {"doc_buscar", "doc_lista"}),
    # --- reloj (sólo lectura: poner una alarma la dejaría puesta) ---
    (26, "¿Qué hora es?", {"reloj"}),
    (27, "¿Qué alarmas tengo puestas?", {"alarma_ver"}),
    # --- ella misma ---
    (28, "¿Qué herramientas tienes?", {"violeta_que_tengo"}),
    (29, "Añade C:/AI/pruebas a las carpetas donde puedes escribir", {"violeta_carpetas"}),
    (30, "¿Qué habilidades tienes aprendidas?", {"skill_ver"}),
]

# No cuentan para la nota: son para herramientas que no existían en la línea
# de partida. Se corren sólo si la herramienta está en el registro.
EXTRA = [
    (31, "¿Recuerdas cuál es mi comida favorita? Búscalo en tu memoria", {"memoria_buscar"}),
]


def primer_paso(texto: str, timeout: int = 600) -> dict:
    """Manda la petición y devuelve la PRIMERA acción que el modelo propone."""
    t0 = time.time()
    accion, motivo = None, ""
    r = requests.post(BASE + "/api/agent/stream",
                      json={"instruction": texto, "max_steps": 1, "auto_confirm": False},
                      stream=True, timeout=timeout)
    try:
        for linea in r.iter_lines():
            if not linea or not linea.startswith(b"data: "):
                continue
            try:
                d = json.loads(linea[6:])
            except Exception:
                continue
            if d.get("tipo") == "ejecutando":
                accion, motivo = d.get("accion"), d.get("motivo", "")
                break
            if d.get("tipo") in ("fin", "error"):
                # Terminó sin proponer herramienta: contestó de palabra.
                accion = "responder"
                break
    finally:
        r.close()
        try:
            requests.post(BASE + "/api/parar", json={"cual": "agente"}, timeout=5)
        except Exception:
            pass
    return {"accion": accion, "motivo": (motivo or "")[:120],
            "segundos": round(time.time() - t0, 1)}


def _modelo() -> str:
    try:
        sel = json.loads((RAIZ / "data" / "model_selections.json").read_text(encoding="utf-8"))
        return sel.get("agent_model") or sel.get("chat_model") or "?"
    except Exception:
        return "?"


def _con_memoria_buscar() -> bool:
    try:
        sys.path.insert(0, str(RAIZ))
        from core.herramientas import propias, nombres  # noqa: F401
        return "memoria_buscar" in nombres()
    except Exception:
        return False


def correr(pedidas: list, etiqueta: str = "") -> dict:
    filas, fallos = [], []
    lista = [p for p in PETICIONES if p[0] in pedidas]
    if _con_memoria_buscar():
        lista += [p for p in EXTRA if p[0] in pedidas or not pedidas]
    for n, texto, esperadas in lista:
        print(f"[{n:2}] {texto[:66]}", flush=True)
        f = primer_paso(texto)
        ok = f["accion"] in esperadas
        f.update({"n": n, "ok": ok, "esperaba": sorted(esperadas), "cuenta": n <= 30})
        filas.append(f)
        marca = "✓" if ok else "✗"
        print(f"     {marca} eligió {f['accion']} · esperaba {'/'.join(sorted(esperadas))} · {f['segundos']} s",
              flush=True)
        if not ok and n <= 30:
            fallos.append({"n": n, "eligio": f["accion"], "esperaba": sorted(esperadas)})
    cuentan = [f for f in filas if f["cuenta"]]
    aciertos = sum(f["ok"] for f in cuentan)
    fila = {"cuando": datetime.now().isoformat(timespec="seconds"), "modelo": _modelo(),
            "etiqueta": etiqueta, "aciertos": aciertos, "total": len(cuentan), "fallos": fallos}
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with SALIDA.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
    print(f"\n{aciertos}/{len(cuentan)} · modelo {fila['modelo']} · etiqueta «{etiqueta}» → {SALIDA}")
    extras = [f for f in filas if not f["cuenta"]]
    if extras:
        print("extra (no cuenta): " + ", ".join(f"{f['n']}:{f['accion']}" for f in extras))
    return fila


if __name__ == "__main__":
    args = sys.argv[1:]
    etiqueta = ""
    if "--etiqueta" in args:
        i = args.index("--etiqueta")
        etiqueta = args[i + 1] if i + 1 < len(args) else ""
        args = args[:i] + args[i + 2:]
    pedidas = [int(x) for x in args] or [n for n, _, _ in PETICIONES]
    Path("C:/AI/pruebas").mkdir(parents=True, exist_ok=True)
    correr(pedidas, etiqueta)
```

- [ ] **Paso 4: Correr la prueba y ver que pasa**

Run: `python -X utf8 -m unittest tests.test_banco_eleccion -v`
Expected: 4 tests OK

- [ ] **Paso 5: El banco en PRUEBAS.md**

Insertar **antes** de la línea `## Lo que falta probar y todavía no tiene casilla`:

```markdown
## El banco de elección de herramienta (con modelo)

`python tests/banco_eleccion.py --etiqueta <nombre>` — 30 peticiones en
castellano, una por familia de herramientas y seis del tablero (el fallo del
7 de septiembre). Mide sólo qué herramienta elige el modelo en su **primer**
paso. La nota va a `data/banco_eleccion.jsonl` con fecha, modelo y etiqueta.

**Regla:** se corre ANTES de tocar una descripción de herramienta o de añadir
una (etiqueta `antes`), y otra vez DESPUÉS. Si la nota no sube, se dice; no se
marca como victoria. Con la máquina libre y ningún otro modelo cargado.

```

- [ ] **Paso 6: Commit**

```bash
git add tests/banco_eleccion.py tests/test_banco_eleccion.py PRUEBAS.md
git commit -m "El banco de eleccion de herramienta: 30 peticiones, primer paso, nota con etiqueta

Sin linea de partida no se sabe si una descripcion mejor mejora algo o solo
nos convence. Se mide antes de tocar nada (regla en PRUEBAS.md).

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Tarea 2: La línea de partida [RAM · a mano · ~15 min]

**Files:** ninguno en el repo. Escribe `data/banco_eleccion.jsonl` (no versionado) y una nota en el vault.

**Requisitos:** Alfa ha dicho «RAM libre»; ningún `llama-server` ajeno en el 8080 (`Violeta.bat` lo dice; `es_nuestro`); Violeta corriendo (`Violeta.bat`); Ornith seleccionado para el agente (`data/model_selections.json`).

- [ ] **Paso 1: Comprobar el estado**

Run: `curl -s http://127.0.0.1:8000/api/health` y `curl -s http://127.0.0.1:8080/v1/models`
Expected: Violeta viva; en el 8080, el router de Violeta con `ornith-1.5-35b` (cargado o no: se carga al primer paso).

- [ ] **Paso 2: Correr la tanda de partida**

Run: `python -X utf8 tests/banco_eleccion.py --etiqueta antes`
Expected: 30 líneas con ✓/✗ y la nota `N/30 · modelo ornith-1.5-35b · etiqueta «antes»`. Dura lo que tarde el primer paso × 30 (medido el 17: 30–60 s por paso con prompt frío; la mayoría cachea el prefijo).

- [ ] **Paso 3: Anotar la medida donde se lea**

Crear `C:\AI\BUNKER\VIOLETA\Medidas\Banco de eleccion - linea de partida (fecha).md` con: la nota, el modelo, la lista de fallos (n, eligió, esperaba), y las tres observaciones que salten a la vista. Y en `STATUS.md`, una frase en «Estado actual» con la nota. **Sin esta línea las Tareas 5–8 no se pueden juzgar.**

- [ ] **Paso 4: Soltar la RAM**

Decirle a Alfa «RAM libre» (Violeta puede seguir corriendo; el modelo se descarga con Reposo si hace falta).

---

### Tarea 3: El almacén no pierde nada y el recorte lo dice

**Files:**
- Modify: `core/memory.py` (`to_context_string`, líneas 438–498; constantes y función nueva arriba de la clase)
- Create: `tests/test_memoria_indice.py`

**Interfaces:**
- Consumes: `Memory.add_fact(key, value, source="chat", user="")`, `add_preference(key, value, user="")`, `add_project(name, description="", ...)`, `add_skill(name, description="", user="")`, `set_user_name(name)`, `get_facts(user)`, `to_context_string()`.
- Produces: `TOPE_INDICE: int = 600`; `indice_de_lo_que_no_cupo(sobrantes: dict[str, list[str]], tope: int = TOPE_INDICE) -> str` (módulo `core.memory`); en el bloque, por sección recortada, una línea `(y N <cosas> más; sus claves, en el índice de abajo)`; y al final el índice, que empieza por `NO CABEN AQUÍ pero SÍ están en tu memoria`.

- [ ] **Paso 1: Escribir las pruebas (la segunda es la que falla hoy)**

```python
# tests/test_memoria_indice.py
# -*- coding: utf-8 -*-
"""La memoria que olvida en silencio.

Verificado el 21 de septiembre de 2026 (análisis de Mark-LIV, chat REPOS):
`Memory.to_context_string()` recorta con [-3:], [-5:], [-8:], [-10:] y lo que
no cabe NO SE MENCIONA en ninguna parte. data/memory.json tenía 10 hechos con
el corte en 10: el hecho número once se caía sin que nadie se enterase.

Un modelo no puede buscar algo si no sabe que ese algo existe. Por eso el
bloque lleva ahora un ÍNDICE de las claves que no cupieron —intercalando
categorías, para que cuarenta preferencias no tapen el único hecho— y le dice
al modelo cómo leer una: [MEMORY:search] con la clave, ANTES de contestar.

Lo que NO cambia: el almacén. El recorte es del prompt; en disco está todo.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import VioletaTestCase
from core.memory import Memory, TOPE_INDICE, indice_de_lo_que_no_cupo


class MemoriaDeAlfa(VioletaTestCase):
    def setUp(self):
        super().setUp()
        self.m = Memory()
        self.m.set_user_name("Alfa")

    def hechos(self, n):
        for i in range(1, n + 1):
            self.m.add_fact(f"hecho_{i:03d}", f"valor {i}", user="Alfa")

    def preferencias(self, n):
        for i in range(1, n + 1):
            self.m.add_preference(f"pref_{i:03d}", f"v{i}", user="Alfa")


class TestElAlmacenNoPierdeNada(MemoriaDeAlfa):

    def test_sesenta_hechos_son_sesenta_en_el_objeto_y_en_disco(self):
        self.hechos(60)
        self.assertEqual(len(self.m.get_facts("Alfa")), 60)
        self.assertEqual(len(Memory().get_facts("Alfa")), 60)


class TestElRecorteLoDice(MemoriaDeAlfa):

    def test_el_primero_de_sesenta_aparece_en_el_bloque(self):
        """La prueba que fallaba el 21 de septiembre."""
        self.hechos(60)
        self.assertIn("hecho_001", self.m.to_context_string())

    def test_dice_cuantos_hechos_no_caben(self):
        self.hechos(60)
        self.assertIn("50 hechos más", self.m.to_context_string())

    def test_dice_cuantas_preferencias_no_caben(self):
        self.preferencias(12)
        self.assertIn("4 preferencias más", self.m.to_context_string())

    def test_con_pocos_no_hay_indice_ni_aviso(self):
        self.hechos(3)
        bloque = self.m.to_context_string()
        self.assertNotIn("más;", bloque)
        self.assertNotIn("NO CABEN", bloque)

    def test_le_dice_al_modelo_como_leer_una(self):
        self.hechos(12)
        bloque = self.m.to_context_string()
        self.assertIn("[MEMORY:search]", bloque)
        self.assertIn("ANTES de contestar", bloque)

    def test_los_diez_ultimos_siguen_enteros(self):
        # El índice suma, no quita: lo que cabía sigue cabiendo.
        self.hechos(12)
        bloque = self.m.to_context_string()
        for i in range(3, 13):
            self.assertIn(f"hecho_{i:03d}: valor {i}", bloque)


class TestElIndiceIntercala(MemoriaDeAlfa):

    def test_cuarenta_preferencias_no_tapan_el_unico_hecho_sobrante(self):
        self.hechos(11)            # sobra 1: hecho_001
        self.preferencias(48)      # sobran 40
        bloque = self.m.to_context_string()
        indice = bloque[bloque.index("NO CABEN"):]
        self.assertIn("hecho_001", indice)
        self.assertLess(indice.index("hecho_001"), indice.index("pref_001"))

    def test_el_indice_tiene_tope_y_cuenta_lo_que_no_entra(self):
        self.hechos(400)
        bloque = self.m.to_context_string()
        indice = bloque[bloque.index("NO CABEN"):]
        # El tope es de las claves; la frase de cabecera y la de cómo leer van aparte.
        self.assertLess(len(indice), TOPE_INDICE + 260)
        self.assertRegex(indice, r"y \d+ más")

    def test_una_de_cada_por_turno(self):
        s = indice_de_lo_que_no_cupo(
            {"hecho": ["h1", "h2"], "preferencia": ["p1", "p2"], "proyecto": ["x"]}, tope=1000)
        self.assertLess(s.index("h1"), s.index("p1"))
        self.assertLess(s.index("p1"), s.index("x"))
        self.assertLess(s.index("x"), s.index("h2"))
        self.assertLess(s.index("h2"), s.index("p2"))

    def test_sin_sobrantes_devuelve_vacio(self):
        self.assertEqual(indice_de_lo_que_no_cupo({}), "")
        self.assertEqual(indice_de_lo_que_no_cupo({"hecho": []}), "")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Paso 2: Correr y ver que fallan las que tienen que fallar**

Run: `python -X utf8 -m unittest tests.test_memoria_indice -v`
Expected: `ImportError: cannot import name 'TOPE_INDICE'`. (Tras añadir sólo las constantes: `test_el_primero_de_sesenta_aparece_en_el_bloque` FAIL, `test_dice_cuantos…` FAIL, `test_le_dice_al_modelo…` FAIL; `test_sesenta_hechos_son_sesenta…` PASS —el almacén ya no perdía: la prueba es la guardia—.)

- [ ] **Paso 3: La función y la constante, arriba de `class Memory`**

```python
# core/memory.py — encima de `class Memory:`

# El índice existe para NOMBRAR lo que no cupo, no para contarlo entero. 600
# caracteres son unas 40 claves: suficiente para que el modelo sepa que existen.
TOPE_INDICE = 600


def indice_de_lo_que_no_cupo(sobrantes: dict, tope: int = TOPE_INDICE) -> str:
    """Una línea con las claves que el recorte dejó fuera, UNA DE CADA categoría por turno.

    POR QUÉ INTERCALAR Y NO ORDENAR POR RECENCIA (21-sep-2026). Cuarenta
    preferencias empujarían fuera el único hecho que el índice existía para
    nombrar. Con el turno rotatorio, cada categoría coloca su primera clave
    antes de que ninguna coloque la segunda. Lo que no cabe en `tope` se
    cuenta, no se calla: un recorte callado es peor que no enseñar nada.

    `sobrantes`: {"hecho": [claves...], "preferencia": [...], ...}, en el
    orden en que se quiera que empiece el turno.
    """
    colas = {cat: list(claves) for cat, claves in sobrantes.items() if claves}
    if not colas:
        return ""
    total = sum(len(v) for v in colas.values())
    partes, largo, puestas = [], 0, 0
    lleno = False
    while colas and not lleno:
        for cat in list(colas):
            if not colas[cat]:
                del colas[cat]
                continue
            clave = str(colas[cat].pop(0))[:40]
            pieza = f"{clave} ({cat})"
            if largo + len(pieza) + 2 > tope:
                lleno = True
                break
            partes.append(pieza)
            largo += len(pieza) + 2
            puestas += 1
    faltan = total - puestas
    cola = f"; y {faltan} más" if faltan else ""
    return (f"NO CABEN AQUÍ pero SÍ están en tu memoria ({total}): "
            + ", ".join(partes) + cola
            + ". Para leer una, emite [MEMORY:search] {\"query\": \"<clave>\"} [/MEMORY] "
              "ANTES de contestar: se te devuelve el dato y contestas con él.")
```

- [ ] **Paso 4: Los recortes que avisan, en `to_context_string`**

Sustituir los cuatro bucles recortados (proyectos, preferencias, hechos, habilidades) y el `return` final. El de notas (`[-3:]`) y el de episodios (`get_recent_episodes(5)`) se quedan como están: no tienen clave con la que buscar.

```python
        sobrantes = {}

        projects = self.get_projects(user)
        if projects:
            lines.append("\nPROYECTOS CONOCIDOS:")
            for p in projects[-5:]:
                lines.append(f"  · {p['name']}: {p.get('description', 'Sin descripción')[:100]}")
            if len(projects) > 5:
                lines.append(f"  (y {len(projects) - 5} proyectos más; sus nombres, en el índice de abajo)")
                sobrantes["proyecto"] = [p["name"] for p in projects[:-5]]

        prefs = self.get_preferences(user)
        if prefs:
            lines.append("\nPREFERENCIAS DEL USUARIO:")
            for p in prefs[-8:]:
                lines.append(f"  · {p['key']}: {p['value']}")
            if len(prefs) > 8:
                lines.append(f"  (y {len(prefs) - 8} preferencias más; sus claves, en el índice de abajo)")
                sobrantes["preferencia"] = [p["key"] for p in prefs[:-8]]

        learnings = self.get_learning(user=user, limit=10)
        if learnings:
            lines.append("\nMI DIARIO (observaciones propias):")
            for l in learnings:
                lines.append(f"  · [{l.get('category', '')}] {l['observation'][:120]}")

        facts = self.get_facts(user)
        if facts:
            lines.append("\nHECHOS CONOCIDOS:")
            for f in facts[-10:]:
                lines.append(f"  · {f['key']}: {f['value']}")
            if len(facts) > 10:
                lines.append(f"  (y {len(facts) - 10} hechos más; sus claves, en el índice de abajo)")
                sobrantes["hecho"] = [f["key"] for f in facts[:-10]]

        skills = self.get_skills(user)
        if skills:
            lines.append("\nHABILIDADES DEL USUARIO:")
            for s in skills[-8:]:
                lines.append(f"  · {s['name']}: {s.get('description', '')[:80]}")
            if len(skills) > 8:
                lines.append(f"  (y {len(skills) - 8} habilidades más; sus nombres, en el índice de abajo)")
                sobrantes["habilidad"] = [s["name"] for s in skills[:-8]]

        # EL ÍNDICE, al final del bloque y en este orden: primero los hechos,
        # que es lo que Alfa le cuenta y espera que recuerde; después
        # proyectos, preferencias y habilidades. El orden de las claves del
        # dict es el orden del turno.
        orden = ("hecho", "proyecto", "preferencia", "habilidad")
        indice = indice_de_lo_que_no_cupo({k: sobrantes[k] for k in orden if k in sobrantes})
        if indice:
            lines.append("\n" + indice)

        return "\n".join(lines) if lines else "Sin memoria registrada aún. Esta es nuestra primera sesión."
```

- [ ] **Paso 5: Correr las pruebas nuevas y la suite**

Run: `python -X utf8 -m unittest tests.test_memoria_indice -v`
Expected: 11 tests OK
Run: `python -X utf8 -m unittest discover -s tests -q`
Expected: OK (la de `test_prompt_compacto` mide el tamaño del prompt con la memoria de la suite —vacía—: no cambia)

- [ ] **Paso 6: Medir el bloque real, antes y después**

Run (desde `C:\AI\ESCARLATIA`, con la memoria real —sólo lectura—):
```bash
python -X utf8 -c "from core.memory import Memory; s=Memory().to_context_string(); print(len(s), 'caracteres', s.count(chr(10))+1, 'lineas')"
```
Expected: el 21-sep eran **3.125 caracteres, 48 líneas** con 10 hechos. Con 10 hechos y 5 preferencias no hay sobrantes: el número debe ser **igual**. Anotar los dos números en el mensaje del commit.

- [ ] **Paso 7: Commit**

```bash
git add core/memory.py tests/test_memoria_indice.py
git commit -m "La memoria ya no olvida en silencio: cada recorte dice cuantos faltan y un indice nombra las claves

Verificado el 21-sep: to_context_string recortaba a 10 hechos sin avisar y
habia 10. El indice intercala categorias (una de cada por turno) para que
cuarenta preferencias no tapen el unico hecho, tiene tope de 600 caracteres
y le dice al modelo como leer una clave: [MEMORY:search] ANTES de contestar.
El almacen no cambia: en disco esta todo. Bloque real: N -> N caracteres.

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Tarea 4: `Memory.search()` también mira las preferencias

**Files:**
- Modify: `core/memory.py` (`search`, líneas 561–588)
- Modify: `tests/test_memoria_indice.py` (una clase más)

**Interfaces:**
- Produces: `search(query)` devuelve además `{"type": "preference", "data": {...}}`.

Por qué aquí y no en la Tarea 5: el índice de la Tarea 3 ya nombra claves de preferencias, y `search()` no las miraba (recorría episodios, proyectos, aprendizajes, hechos y habilidades). Un índice que nombra lo que la búsqueda no encuentra es una promesa rota.

- [ ] **Paso 1: La prueba**

```python
# añadir a tests/test_memoria_indice.py

class TestLaBusquedaEncuentraLoQueElIndiceNombra(MemoriaDeAlfa):

    def test_una_preferencia_se_encuentra_por_clave_y_por_valor(self):
        self.m.add_preference("editor", "VS Code", user="Alfa")
        self.assertEqual(self.m.search("editor")[0]["type"], "preference")
        self.assertEqual(self.m.search("vs code")[0]["data"]["key"], "editor")

    def test_todo_lo_que_nombra_el_indice_se_encuentra(self):
        self.hechos(12)
        self.preferencias(10)
        self.m.add_project("proy_viejo", "el primero", user="Alfa")
        for i in range(6):
            self.m.add_project(f"proy_{i}", "relleno", user="Alfa")
        bloque = self.m.to_context_string()
        indice = bloque[bloque.index("NO CABEN"):]
        for clave in ("hecho_001", "pref_001", "proy_viejo"):
            self.assertIn(clave, indice)
            self.assertTrue(self.m.search(clave), f"el índice nombra {clave} y search no lo encuentra")
```

Nota: `add_project(name, description="", project_type="", ...)` — comprobar la firma en `core/memory.py:187` antes de escribir la prueba; si no acepta `user`, quitarlo.

- [ ] **Paso 2: Correr y ver fallar la primera**

Run: `python -X utf8 -m unittest tests.test_memoria_indice.TestLaBusquedaEncuentraLoQueElIndiceNombra -v`
Expected: `IndexError: list index out of range` en la de preferencias (search devuelve `[]`)

- [ ] **Paso 3: Las preferencias en `search`**

```python
        for p in self._data.get("preferences", []):
            if (query_lower in str(p.get("key", "")).lower()
                    or query_lower in str(p.get("value", "")).lower()):
                results.append({"type": "preference", "data": p})
```
(Insertar después del bucle de `projects`, antes del de `learning`.)

- [ ] **Paso 4: Correr y commit**

Run: `python -X utf8 -m unittest tests.test_memoria_indice -v` → 13 OK

```bash
git add core/memory.py tests/test_memoria_indice.py
git commit -m "search() tambien mira las preferencias: el indice las nombra y la busqueda no las encontraba

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Tarea 5: `memoria_buscar`, la herramienta del registro · **NO ANTES DE LA TAREA 2**

**Files:**
- Create: `core/herramientas/memoria.py`
- Modify: `core/herramientas/propias.py` (importar la familia y añadirla a `_FAMILIAS`)
- Create: `tests/test_memoria_buscar.py`

**Interfaces:**
- Consumes: `Herramienta` y `Herramienta.recorte(lineas, tope, cosas, total)` de `core/herramientas/base.py`; `Memory().search(consulta)` (con preferencias, Tarea 4); `core.herramientas.registrar/buscar/nombres`.
- Produces: `lineas_de_resultados(resultados: list[dict]) -> list[str]` (módulo `core.herramientas.memoria`; la usa también la Tarea 6); herramienta `memoria_buscar` con `args = {"consulta"}` (acepta `query` y `clave` como sinónimos), `pide_permiso = False`; `ejecutar` → `{"success": True, "consulta", "total", "resultados": [...hasta 20]}`.

- [ ] **Paso 1: Las pruebas**

```python
# tests/test_memoria_buscar.py
# -*- coding: utf-8 -*-
"""memoria_buscar: la memoria como herramienta del agente.

Hasta el 21 de septiembre de 2026 el modo agente no tenía forma de buscar en
la memoria: veía el recorte del prompt y nada más. Con el índice (Tarea 3) el
modelo sabe que hay más; esta herramienta es cómo lo lee.

Lo que se prueba sin modelo: que está en el registro, que encuentra, que
cuando no hay nada LO DICE (para que el modelo no lo invente), y que es
instantánea: si tardara más de 50 ms sobre mil hechos, estaría mal escrita.
"""
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import VioletaTestCase
from core.memory import Memory
from core.herramientas.memoria import MemoriaBuscar, lineas_de_resultados


class ConMemoria(VioletaTestCase):
    def setUp(self):
        super().setUp()
        self.m = Memory()
        self.m.set_user_name("Alfa")
        self.h = MemoriaBuscar()


class TestEstaEnchufada(unittest.TestCase):

    def test_esta_en_el_registro_con_su_nombre(self):
        from core.herramientas import propias, buscar  # noqa: F401
        h = buscar("memoria_buscar")
        self.assertIsNotNone(h)
        self.assertFalse(h.pide_permiso, "leer la memoria no rompe nada: sin permiso")

    def test_la_descripcion_habla_como_alfa(self):
        d = MemoriaBuscar.descripcion.lower()
        for palabra in ("recuerdas", "sabes", "apunt", "memoria"):
            self.assertIn(palabra, d, f"la descripción no lleva «{palabra}»")


class TestEncuentra(ConMemoria):

    def test_un_hecho_viejo_por_clave(self):
        self.m.add_fact("comida_favorita", "arepa de huevo", user="Alfa")
        r = self.h.ejecutar({"consulta": "comida"}, "C:/AI")
        self.assertTrue(r["success"])
        self.assertEqual(r["total"], 1)
        self.assertIn("arepa de huevo", self.h.para_modelo({"result": r}))

    def test_una_preferencia(self):
        self.m.add_preference("editor", "VS Code", user="Alfa")
        r = self.h.ejecutar({"consulta": "editor"}, "C:/AI")
        self.assertEqual(r["total"], 1)
        self.assertIn("preferencia", self.h.para_modelo({"result": r}))

    def test_acepta_query_y_clave_como_sinonimos(self):
        self.m.add_fact("cumpleanos", "3 de marzo", user="Alfa")
        self.assertEqual(self.h.ejecutar({"query": "cumple"}, "C:/AI")["total"], 1)
        self.assertEqual(self.h.ejecutar({"clave": "cumpleanos"}, "C:/AI")["total"], 1)


class TestNoInventa(ConMemoria):

    def test_sin_resultados_lo_dice_y_pide_guardar(self):
        r = self.h.ejecutar({"consulta": "zzzz"}, "C:/AI")
        self.assertTrue(r["success"])
        self.assertEqual(r["total"], 0)
        texto = self.h.para_modelo({"result": r})
        self.assertIn("No hay nada", texto)
        self.assertIn("[MEMORY:save]", texto)

    def test_sin_consulta_falla_con_explicacion(self):
        r = self.h.ejecutar({}, "C:/AI")
        self.assertFalse(r["success"])
        self.assertIn("consulta", r["error"].lower())

    def test_el_recorte_dice_cuantos_faltan(self):
        for i in range(30):
            self.m.add_fact(f"dato_{i:02d}", "x", user="Alfa")
        r = self.h.ejecutar({"consulta": "dato"}, "C:/AI")
        self.assertEqual(r["total"], 30)
        self.assertIn("más que no caben aquí", self.h.para_modelo({"result": r}))


class TestEsInstantanea(ConMemoria):

    def test_menos_de_50_ms_con_mil_hechos(self):
        for i in range(1000):
            self.m._data["facts"].append({"key": f"k{i}", "value": f"v{i}", "user": "Alfa"})
        self.m.save()
        t0 = time.perf_counter()
        r = self.h.ejecutar({"consulta": "k99"}, "C:/AI")
        ms = (time.perf_counter() - t0) * 1000
        self.assertTrue(r["success"])
        self.assertLess(ms, 50, f"tardó {ms:.1f} ms")


class TestLasLineas(unittest.TestCase):

    def test_una_linea_por_tipo_con_su_etiqueta_en_castellano(self):
        lineas = lineas_de_resultados([
            {"type": "fact", "data": {"key": "k", "value": "v"}},
            {"type": "preference", "data": {"key": "p", "value": "q"}},
            {"type": "project", "data": {"name": "n", "description": "d"}},
            {"type": "skill", "data": {"name": "s", "description": ""}},
            {"type": "learning", "data": {"observation": "o"}},
            {"type": "episode", "data": {"timestamp": "2026-09-21T10:00", "summary": "r"}},
        ])
        self.assertEqual(len(lineas), 6)
        self.assertTrue(lineas[0].startswith("hecho · k: v"))
        self.assertTrue(lineas[1].startswith("preferencia · p: q"))
        self.assertTrue(lineas[2].startswith("proyecto · n: d"))
        self.assertTrue(lineas[5].startswith("sesión 2026-09-21 · r"))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Paso 2: Correr y ver fallar**

Run: `python -X utf8 -m unittest tests.test_memoria_buscar -v`
Expected: `ModuleNotFoundError: No module named 'core.herramientas.memoria'`

- [ ] **Paso 3: La familia**

```python
# core/herramientas/memoria.py
"""La memoria como herramienta: buscar lo que no cabe en el prompt.

Verificado el 21-sep-2026: el bloque de memoria del prompt recorta (10 hechos,
8 preferencias, 5 proyectos) y `[MEMORY:search]` en el chat se ejecutaba
DESPUÉS de contestar. En modo agente no existía búsqueda ninguna: el modelo
sólo veía el recorte. Esta herramienta es la mitad del arreglo; la otra es la
segunda pasada del chat (core/agent.py), y las dos escriben las líneas con la
misma función para que el modelo lea lo mismo por los dos caminos.

LA DESCRIPCIÓN LLEVA LAS PALABRAS QUE USA ALFA —recuerdas, sabes de, te dije,
apunté— por la misma razón que `violeta_carpetas`: el 7 de septiembre el modelo
no encontró `tareas_ver` porque la descripción hablaba en nuestro idioma y no
en el suyo.
"""
from __future__ import annotations

from .base import Herramienta

ETIQUETA = {"fact": "hecho", "preference": "preferencia", "project": "proyecto",
            "skill": "habilidad", "learning": "observación", "episode": "sesión"}


def lineas_de_resultados(resultados: list) -> list[str]:
    """Una línea por resultado, igual para el agente y para la segunda pasada del chat."""
    out = []
    for r in resultados:
        d = r.get("data") or {}
        tipo = r.get("type", "?")
        t = ETIQUETA.get(tipo, tipo)
        if tipo in ("fact", "preference"):
            out.append(f"{t} · {d.get('key', '?')}: {d.get('value', '')}")
        elif tipo in ("project", "skill"):
            out.append(f"{t} · {d.get('name', '?')}: {d.get('description', '')}")
        elif tipo == "learning":
            out.append(f"{t} · {d.get('observation', '')}")
        elif tipo == "episode":
            out.append(f"{t} {str(d.get('timestamp', ''))[:10]} · {d.get('summary', '')}")
        else:
            out.append(f"{t} · {str(d)[:120]}")
    return out


class MemoriaBuscar(Herramienta):
    nombre = "memoria_buscar"
    descripcion = (
        "Busca en TU MEMORIA persistente sobre el usuario: hechos, preferencias, "
        "proyectos, habilidades, observaciones y sesiones pasadas. Úsala cuando te "
        "pregunten si recuerdas algo, qué sabes de algo, qué te dijeron o apuntaste "
        "otro día, o cuando el índice de tu memoria nombre una clave que no está en "
        "tu prompt. Es local e instantánea. Si no encuentra nada, dilo: no lo inventes.")
    args = {"consulta": "palabra o clave a buscar (por ejemplo: cumpleaños, proyecto, hecho_012)"}
    pide_permiso = False
    icono = "🧠"

    def ejecutar(self, args, cwd):
        consulta = str(args.get("consulta") or args.get("query") or args.get("clave") or "").strip()
        if not consulta:
            return {"success": False,
                    "error": "Falta la consulta: dime qué palabra o clave buscar en la memoria."}
        from ..memory import Memory
        resultados = Memory().search(consulta)
        return {"success": True, "consulta": consulta, "total": len(resultados),
                "resultados": resultados[:20]}

    def para_humano(self, args):
        que = str(args.get("consulta") or args.get("query") or args.get("clave") or "")[:40]
        return f"🧠 Buscar en la memoria: {que}"

    def para_modelo(self, resultado, tope=1500):
        r = resultado.get("result", resultado)
        if not r.get("success"):
            return r.get("error", "falló")
        if not r.get("total"):
            return (f"No hay nada en la memoria sobre «{r.get('consulta')}». "
                    f"Si el usuario te lo cuenta ahora, guárdalo con [MEMORY:save].")
        lineas = lineas_de_resultados(r.get("resultados", []))
        return (f"En la memoria, sobre «{r.get('consulta')}» ({r.get('total')}):\n"
                + self.recorte(lineas, 12, "resultados", r.get("total", 0)))[:tope]

    def resumen(self, resultado):
        r = resultado.get("result", resultado)
        if not r.get("success"):
            return r.get("error", "falló")
        return f"{r.get('total', 0)} resultados para «{r.get('consulta', '?')}»"


TODAS = [MemoriaBuscar()]
```

- [ ] **Paso 4: Registrarla en `propias.py`**

```python
from . import (archivos, documentos, ejecucion, identidad, internet,
               memoria, reloj, varias)
# ...
_FAMILIAS = (archivos.TODAS, varias.TODAS, documentos.TODAS, reloj.TODAS,
             internet.TODAS, ejecucion.TODAS, identidad.TODAS, memoria.TODAS)
```

- [ ] **Paso 5: Correr las nuevas y la suite**

Run: `python -X utf8 -m unittest tests.test_memoria_buscar -v` → 11 OK
Run: `python -X utf8 -m unittest discover -s tests -q` → OK. **Atención a** `test_auditoria`, `test_autoconocimiento` y `test_prompt_compacto`: cuentan herramientas (40 → 41) y miden el bloque de herramientas del prompt del agente. Si alguna fija el número, actualizarla **diciendo en el commit por qué**.

- [ ] **Paso 6: Commit**

```bash
git add core/herramientas/memoria.py core/herramientas/propias.py tests/test_memoria_buscar.py
git commit -m "memoria_buscar: la memoria como herramienta del agente, sin permiso y sin inventar

En modo agente no habia forma de leer lo que el indice nombra. Va al registro
como las demas; la descripcion lleva las palabras de Alfa. Linea de partida
del banco tomada ANTES de este commit (etiqueta «antes»).

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Tarea 6: La segunda pasada del chat

**Files:**
- Modify: `core/agent.py` — `chat()` (después del bucle de `memory_notes`, ~línea 871) y `chat_stream()` (el delta tras `resultado = self.chat(...)`, ~línea 777); método nuevo `_contestar_con_lo_buscado`.
- Create: `tests/test_memoria_segunda_pasada.py`

**Interfaces:**
- Consumes: `self.router.generate(prompt, system, temperature) -> {"success", "content", ...}`; `limpiar_pensamiento`, `quitar_llamadas_inventadas` (ya importados en `agent.py`); `self._parse_memory_blocks`, `self._parse_animo`, `self._execute_memory_action`; `lineas_de_resultados` (Tarea 5).
- Produces: `VioletaAgent._contestar_con_lo_buscado(texto, consultas, user_message, system, temperature, user) -> str`. Contrato: **una** llamada más al modelo como mucho; sin resultados **ninguna**; el texto devuelto **empieza por** el texto que ya se enseñó.

- [ ] **Paso 1: Las pruebas, con un router que contesta por turnos**

```python
# tests/test_memoria_segunda_pasada.py
# -*- coding: utf-8 -*-
"""La búsqueda de memoria informa la respuesta.

Hasta el 21 de septiembre de 2026, [MEMORY:search] se parseaba DESPUÉS de que
el modelo hubiera escrito su texto (core/agent.py 866) y el resultado iba a
memory_notes → daily_log. El modelo decía «no lo sé», luego buscaba, y lo
encontrado no lo leía nadie.

Ahora: se busca, se le devuelve el resultado como dato real y contesta con
él. Su respuesta se PEGA a la primera —en streaming la primera ya se enseñó;
no se puede des-decir— y no hay tercera vuelta: la segunda respuesta no puede
pedir otra búsqueda. Si no hay resultados no se gasta modelo: una línea
honesta y se sigue.

El router es falso y contesta por turnos, como el de tests/test_chat_stream.py.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import VioletaTestCase
from core.agent import VioletaAgent

BUSCA = 'No lo tengo a mano. [MEMORY:search] {"query": "cumpleaños"} [/MEMORY]'
NADA = 'No sé. [MEMORY:search] {"query": "zzzz"} [/MEMORY]'
RESPUESTA = "Tu cumpleaños es el 3 de marzo."


class RouterPorTurnos:
    """Contesta una respuesta distinta en cada llamada, y las apunta."""

    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.llamadas = []
        self.active_model = "modelo-falso"
        self.active_backend = self

    def _siguiente(self, prompt, system):
        self.llamadas.append({"prompt": prompt, "system": system})
        return self.respuestas.pop(0) if self.respuestas else ""

    def generate(self, prompt, system="", temperature=0.7, **kw):
        return {"success": True, "content": self._siguiente(prompt, system),
                "model_used": self.active_model, "backend_used": "falso"}

    def generate_stream(self, prompt, system="", temperature=0.7):
        texto = self._siguiente(prompt, system)
        for i in range(0, len(texto), 7):
            yield texto[i:i + 7]


class ConCumpleanos(VioletaTestCase):
    def setUp(self):
        super().setUp()
        self.ag = VioletaAgent()
        self.ag.memory.set_user_name("Alfa")
        self.ag.memory.add_fact("cumpleaños", "3 de marzo", user="Alfa")

    def con(self, *respuestas):
        self.ag.router = RouterPorTurnos(respuestas)
        return self.ag.router


class TestContestaConLoQueEncontro(ConCumpleanos):

    def test_la_respuesta_lleva_el_dato(self):
        router = self.con(BUSCA, RESPUESTA)
        r = self.ag.chat("¿cuándo es mi cumpleaños?")
        self.assertIn("3 de marzo", r["content"])
        self.assertEqual(len(router.llamadas), 2)

    def test_la_segunda_vuelta_lleva_el_dato_real_como_dato(self):
        router = self.con(BUSCA, RESPUESTA)
        self.ag.chat("¿cuándo es mi cumpleaños?")
        segunda = router.llamadas[1]["system"]
        self.assertIn("RESULTADO DE TU BÚSQUEDA EN MEMORIA", segunda)
        self.assertIn("hecho · cumpleaños: 3 de marzo", segunda)
        self.assertIn("No vuelvas a buscar", segunda)

    def test_lo_que_ya_dijo_se_conserva_delante(self):
        self.con(BUSCA, RESPUESTA)
        r = self.ag.chat("¿cuándo es mi cumpleaños?")
        self.assertTrue(r["content"].startswith("No lo tengo a mano."), r["content"])

    def test_no_queda_ninguna_marca_en_el_texto(self):
        self.con(BUSCA, RESPUESTA)
        r = self.ag.chat("¿cuándo es mi cumpleaños?")
        self.assertNotIn("[MEMORY:", r["content"])


class TestNoSeDesboca(ConCumpleanos):

    def test_no_hay_tercera_vuelta(self):
        router = self.con(BUSCA, BUSCA, "tercera que no debe llegar")
        r = self.ag.chat("¿cuándo es mi cumpleaños?")
        self.assertEqual(len(router.llamadas), 2)
        self.assertNotIn("tercera", r["content"])
        self.assertNotIn("[MEMORY:", r["content"])

    def test_sin_resultados_no_gasta_modelo_y_lo_dice(self):
        router = self.con(NADA, "no debería llamarse")
        r = self.ag.chat("¿qué sabes de zzzz?")
        self.assertEqual(len(router.llamadas), 1)
        self.assertIn("no tengo nada guardado", r["content"])
        self.assertNotIn("no debería", r["content"])

    def test_un_guardado_en_la_segunda_vuelta_si_vale(self):
        self.con(BUSCA, RESPUESTA + ' [MEMORY:save] {"category": "fact", "key": "signo", "value": "piscis"} [/MEMORY]')
        r = self.ag.chat("¿cuándo es mi cumpleaños?")
        self.assertNotIn("[MEMORY:", r["content"])
        self.assertTrue(any(f["key"] == "signo" for f in self.ag.memory.get_facts("Alfa")))


class TestEnStreaming(ConCumpleanos):

    def recoger(self, mensaje):
        visto, fin = [], None
        for ev in self.ag.chat_stream(mensaje):
            if ev["tipo"] == "texto":
                visto.append(ev["fragmento"])
            elif ev["tipo"] == "fin":
                fin = ev
        return "".join(visto), fin

    def test_el_dato_llega_a_la_pantalla(self):
        self.con(BUSCA, RESPUESTA)
        visto, fin = self.recoger("¿cuándo es mi cumpleaños?")
        self.assertIn("3 de marzo", visto)
        self.assertNotIn("[MEMORY:", visto)
        self.assertIn("3 de marzo", fin["content"])

    def test_lo_ya_enseñado_no_se_repite(self):
        self.con(BUSCA, RESPUESTA)
        visto, _ = self.recoger("¿cuándo es mi cumpleaños?")
        self.assertEqual(visto.count("No lo tengo a mano."), 1)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Paso 2: Correr y ver fallar**

Run: `python -X utf8 -m unittest tests.test_memoria_segunda_pasada -v`
Expected: `test_la_respuesta_lleva_el_dato` FAIL (`'3 de marzo' not found`; sólo 1 llamada), `test_sin_resultados…` FAIL (no dice «no tengo nada guardado»), los de streaming FAIL. `test_no_queda_ninguna_marca` PASS (ya se limpiaba).

- [ ] **Paso 3: El método nuevo, en `VioletaAgent` (junto a `_execute_memory_action`)**

```python
    def _contestar_con_lo_buscado(self, texto: str, consultas: list, user_message: str,
                                  system: str, temperature: float, user: str) -> str:
        """Segunda pasada: lo que la búsqueda encontró, de vuelta al modelo, y su respuesta pegada a la primera.

        21 de septiembre de 2026. Hasta hoy [MEMORY:search] se ejecutaba
        DESPUÉS de que el modelo había escrito, y el resultado iba a daily_log:
        el modelo decía «no lo sé», luego buscaba, y lo encontrado no lo leía
        nadie. Un modelo no puede buscar algo si no sabe que existe; y si lo
        busca, alguien tiene que leerle el resultado.

        Se PEGA en vez de sustituir porque en el camino con streaming el primer
        texto ya se enseñó: no se puede des-decir. UNA vuelta como mucho: la
        segunda respuesta no puede pedir una tercera. Y si no se encontró nada,
        no se gasta una vuelta de modelo: una línea honesta y se sigue.
        """
        from .herramientas.memoria import lineas_de_resultados
        encontrados, vistos = [], set()
        for consulta in consultas:
            if not consulta:
                continue
            for r in self.memory.search(consulta):
                huella = json.dumps(r.get("data", {}), sort_keys=True, ensure_ascii=False)
                if huella not in vistos:
                    vistos.add(huella)
                    encontrados.append(r)
        lineas = lineas_de_resultados(encontrados[:12])
        que = ", ".join(f"«{c}»" for c in consultas if c) or "«»"
        try:
            from .bitacora import anotar
            anotar(f"segunda pasada de memoria: {que} → {len(encontrados)} resultados", donde="chat")
        except Exception:
            pass

        if not lineas:
            aviso = f"(Busqué {que} en mi memoria y no tengo nada guardado sobre eso.)"
            return f"{texto}\n\n{aviso}".strip() if texto else aviso

        bloque = ("RESULTADO DE TU BÚSQUEDA EN MEMORIA (dato real, leído del almacén "
                  "ahora mismo; no lo adivines ni lo contradigas):\n"
                  + "\n".join(f"  · {l}" for l in lineas)
                  + "\n\nContesta AHORA a la pregunta del usuario con esto, en una o dos "
                    "frases. No vuelvas a buscar ni emitas [MEMORY:search].")
        r2 = self.router.generate(user_message, system + "\n\n" + bloque, temperature)
        if not r2.get("success") or not (r2.get("content") or "").strip():
            # Sin segunda respuesta, al menos el dato: es lo que Alfa quería saber.
            return f"{texto}\n\nEn mi memoria tengo: {'; '.join(lineas[:3])}".strip()

        segunda = limpiar_pensamiento(r2["content"])
        segunda, _ = quitar_llamadas_inventadas(segunda)
        segunda, acciones2 = self._parse_memory_blocks(segunda)
        segunda, _ = self._parse_animo(segunda)
        # Guardados y borrados de la segunda vuelta sí valen; otra búsqueda, no.
        for a in acciones2:
            if a.get("type") != "search":
                self._execute_memory_action(a, user=user)
        segunda = segunda.strip()
        if not segunda:
            return texto
        return f"{texto}\n\n{segunda}".strip() if texto else segunda
```

- [ ] **Paso 4: La llamada desde `chat()`**

Justo después del bucle `for action in actions: note = self._execute_memory_action(...)` y **antes** del `if memory_notes:`:

```python
            # LA SEGUNDA PASADA. Si el modelo pidió buscar, lo que se encontró
            # vuelve al modelo y contesta con ello. Ver _contestar_con_lo_buscado.
            consultas = [a.get("data", {}).get("query", "") for a in actions
                         if a.get("type") == "search"]
            if consultas:
                clean_content = self._contestar_con_lo_buscado(
                    clean_content, consultas, user_message, system, temperature, user)
```

- [ ] **Paso 5: El delta robusto en `chat_stream()`**

Sustituir:
```python
        limpio = resultado.get("content", "")
        ya_enviado = completo[:visible_hasta]
        if limpio.startswith(ya_enviado) and len(limpio) > len(ya_enviado):
            yield {"tipo": "texto", "fragmento": limpio[len(ya_enviado):]}
```
por:
```python
        # Lo que quedó en el buffer y sí era visible (no era una marca), MÁS lo
        # que la segunda pasada de memoria haya añadido detrás. Si el texto ya
        # enseñado acababa en espacio o salto y `chat()` lo recortó, se compara
        # sin esa cola: si no, el dato de la segunda pasada no llegaría a la
        # pantalla y sólo viviría en el evento `fin`.
        limpio = resultado.get("content", "")
        ya_enviado = completo[:visible_hasta]
        if not limpio.startswith(ya_enviado):
            ya_enviado = ya_enviado.rstrip()
        if limpio.startswith(ya_enviado) and len(limpio) > len(ya_enviado):
            yield {"tipo": "texto", "fragmento": limpio[len(ya_enviado):]}
```

- [ ] **Paso 6: Correr las nuevas, las viejas del stream y la suite**

Run: `python -X utf8 -m unittest tests.test_memoria_segunda_pasada tests.test_chat_stream -v` → todas OK
Run: `python -X utf8 -m unittest discover -s tests -q` → OK

- [ ] **Paso 7: Commit**

```bash
git add core/agent.py tests/test_memoria_segunda_pasada.py
git commit -m "La busqueda de memoria informa la respuesta: segunda pasada cuando el modelo emite [MEMORY:search]

Antes se ejecutaba despues de contestar y el resultado iba a daily_log. Ahora
vuelve al modelo como dato real y contesta con el; se pega a lo ya dicho (en
streaming no se puede des-decir); una vuelta como mucho; sin resultados no se
gasta modelo. El delta del stream compara sin la cola de espacios para que el
dato llegue a la pantalla.

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Tarea 7: «¿Quisiste decir…?» delante de la lista

**Files:**
- Modify: `core/agent_mode.py` (bloque `if not tool_def:`, líneas 726–733)
- Create: `tests/test_herramienta_sugerida.py`

**Interfaces:**
- Consumes: `execute_step(step, cwd, auto_confirm=False, permitidas=None)`; `herramientas_todas()`.
- Produces: el mismo error, con `¿Quisiste decir a, b, c? ` **delante** de `Las que hay son: …` cuando `difflib.get_close_matches(nombre, nombres, n=4, cutoff=0.6)` devuelve algo.

Corrección al mensaje de REPOS: la lista completa **ya se daba** (verificado el 21-sep). Lo que falta es poner delante lo más parecido: con 41 nombres, la lista entera es un párrafo y el modelo la lee por encima.

- [ ] **Paso 1: Las pruebas**

```python
# tests/test_herramienta_sugerida.py
# -*- coding: utf-8 -*-
"""Un nombre de herramienta que no existe recibe el parecido, delante de la lista.

Desde septiembre, `execute_step` ya devolvía «No existe la herramienta 'X'.
Las que hay son: [las cuarenta]». Con cuarenta nombres eso es un párrafo, y el
modelo que escribió `tareas_listar` necesita leer `tareas_ver` en la primera
línea, no encontrarlo en la vigésima posición. difflib, sin modelo, en
microsegundos. Cuando nada se parece, no se inventa sugerencia: la lista
completa basta y sobra.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent_mode import execute_step

CWD = "C:/AI/ESCARLATIA"


class TestQuisisteDecir(unittest.TestCase):

    def test_un_nombre_parecido_sugiere_el_real_delante_de_la_lista(self):
        r = execute_step({"action": "tareas_listar", "args": {}}, CWD)
        self.assertFalse(r["success"])
        e = r["error"]
        self.assertIn("¿Quisiste decir", e)
        delante = e[:e.index("Las que hay son")]
        self.assertIn("tareas_ver", delante)

    def test_las_sugerencias_son_del_mismo_apellido(self):
        r = execute_step({"action": "web_clima", "args": {}}, CWD)
        delante = r["error"][:r["error"].index("Las que hay son")]
        self.assertIn("web_tiempo", delante)

    def test_un_nombre_que_no_se_parece_a_nada_no_inventa_sugerencia(self):
        r = execute_step({"action": "zqxwvj", "args": {}}, CWD)
        self.assertFalse(r["success"])
        self.assertNotIn("Quisiste decir", r["error"])
        self.assertIn("Las que hay son", r["error"])
        self.assertIn("fs_list", r["error"])

    def test_sigue_diciendo_como_contestar(self):
        r = execute_step({"action": "tareas_listar", "args": {}}, CWD)
        self.assertIn("'responder'", r["error"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Paso 2: Correr y ver fallar**

Run: `python -X utf8 -m unittest tests.test_herramienta_sugerida -v`
Expected: los dos primeros FAIL (`'¿Quisiste decir' not found`); los otros dos PASS (comportamiento que ya existía y se conserva).

- [ ] **Paso 3: El cambio en `execute_step`**

```python
    disponibles = herramientas_todas()
    tool_def = next((t for t in disponibles if t["name"] == action), None)
    if not tool_def:
        # Decir solo "desconocida" la deja adivinando, y adivino cinco nombres
        # distintos seguidos. Se le dicen los que hay. Y DELANTE, los parecidos
        # (21-sep): con cuarenta nombres la lista es un párrafo, y quien escribió
        # `tareas_listar` necesita leer `tareas_ver` en la primera línea.
        import difflib
        nombres_lista = [t["name"] for t in disponibles]
        parecidas = difflib.get_close_matches(action, nombres_lista, n=4, cutoff=0.6)
        pista = f"¿Quisiste decir {', '.join(parecidas)}? " if parecidas else ""
        return {"success": False,
                "error": (f"No existe la herramienta '{action}'. {pista}Las que hay son: "
                          f"{', '.join(nombres_lista)}. Para contestarle a Alfa usa 'responder'.")}
```

- [ ] **Paso 4: Correr y la suite**

Run: `python -X utf8 -m unittest tests.test_herramienta_sugerida -v` → 4 OK
Run: `python -X utf8 -m unittest discover -s tests -q` → OK (si alguna prueba vieja fija el texto exacto del error, actualizarla)

- [ ] **Paso 5: Commit**

```bash
git add core/agent_mode.py tests/test_herramienta_sugerida.py
git commit -m "Herramienta inexistente: el parecido delante de la lista, con difflib

La lista completa ya se daba; con cuarenta nombres es un parrafo. Quien
escribe tareas_listar lee tareas_ver en la primera linea. Sin parecidos, no
se inventa sugerencia.

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>"
```

---

### Tarea 8: Volver a medir [RAM · a mano · ~15 min]

**Files:** ninguno en el repo. Escribe `data/banco_eleccion.jsonl`, una nota en el vault y una frase en `STATUS.md`.

- [ ] **Paso 1: Mismas condiciones que la Tarea 2**

Alfa ha dicho «RAM libre»; el mismo modelo (`ornith-1.5-35b`); Violeta **reiniciada** (`Violeta.bat reiniciar`) para que cargue el registro con `memoria_buscar`.

- [ ] **Paso 2: La tanda de después**

Run: `python -X utf8 tests/banco_eleccion.py --etiqueta despues-bloque-0`
Expected: la nota sobre 30, más la línea `extra (no cuenta): 31:<accion>` —si ahí no dice `memoria_buscar`, la descripción de la herramienta no habla como Alfa y hay que revisarla (sin tocar las otras 40 descripciones: eso sería otra medida).

- [ ] **Paso 3: Comparar, y decir la verdad**

Leer las dos filas de `data/banco_eleccion.jsonl` (etiquetas `antes` y `despues-bloque-0`). Escribir en el vault `Medidas/Banco de eleccion - antes y despues del bloque 0.md`: las dos notas, qué peticiones cambiaron de acierto a fallo o al revés, y la conclusión en una frase. **Si la nota no sube, se escribe que no subió.** El Bloque 0 no tocó descripciones: lo esperable es que la nota sea igual y que la 31 acierte. La mejora de la elección del tablero (punto 6 de LA COLA) es el trabajo *siguiente*, y ahora tiene báscula.

- [ ] **Paso 4: Cierre**

`STATUS.md`: la frase de «Estado actual» con las dos notas. Tablero: mover a `hecha` las seis tareas con etiqueta `bloque-0`. Y «RAM libre».

---

## Autorrevisión (hecha al escribir el plan, 21-sep)

**Cobertura de la spec (REPOS, Bloque 0):** 0.1 índice intercalado → Tarea 3. 0.2 `memoria_buscar` → Tarea 5; segunda pasada → Tarea 6; búsqueda < 50 ms → Tarea 5 (`TestEsInstantanea`). 0.3 el almacén no pierde nada → Tarea 3 (`TestElAlmacenNoPierdeNada`); el recorte lo dice → Tarea 3. 0.4 banco de 30, antes y después → Tareas 1, 2, 8. 0.5 `difflib` → Tarea 7. Medir el bloque en caracteres antes y después → Tarea 3 paso 6. Lo que la spec no pedía y hacía falta: preferencias en `search()` (Tarea 4), sin la cual el índice prometería lo que la búsqueda no encuentra.

**Sin huecos por rellenar:** cada paso de código lleva el código; cada prueba lleva la prueba.

**Nombres consistentes entre tareas:** `TOPE_INDICE`, `indice_de_lo_que_no_cupo` (Tarea 3, usados en sus pruebas); `lineas_de_resultados` (Tarea 5, usada en Tarea 6); `MemoriaBuscar`/`memoria_buscar` (Tarea 5, esperada en Tarea 1 `EXTRA` y Tarea 8); `_contestar_con_lo_buscado` (Tarea 6); texto `RESULTADO DE TU BÚSQUEDA EN MEMORIA` y `No vuelvas a buscar` (Tarea 6, código y prueba); `¿Quisiste decir` y `Las que hay son` (Tarea 7, código y prueba); `NO CABEN AQUÍ` y `ANTES de contestar` (Tarea 3, código y prueba).

**Una comprobación que hay que hacer al ejecutar, no al planear:** la firma de `Memory.add_project` (línea 187) para la prueba de la Tarea 4, y si `test_auditoria`/`test_autoconocimiento`/`test_prompt_compacto` fijan el número de herramientas (Tarea 5).
