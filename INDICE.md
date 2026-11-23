# Índice

**Empieza aquí.** Once documentos decían cosas parecidas en sitios distintos.
Ahora cada uno tiene un trabajo, y si algo no encaja en ninguno, no se crea
uno nuevo: se pregunta dónde va.

---

## Los seis que mandan

| Léelo para | Documento | Cambia |
|---|---|---|
| **Orientarte en 30 segundos** | [LEEME_PRIMERO.md](LEEME_PRIMERO.md) | Casi nunca |
| **Saber qué funciona HOY y qué está a medias** | [STATUS.md](STATUS.md) | Al cerrar cada sesión |
| **Saber qué ES Violeta y cómo está hecha** | [SPEC.md](SPEC.md) | Cuando cambia una decisión de fondo |
| **Saber qué se está haciendo ahora, en orden** | [ROADMAP_20.md](ROADMAP_20.md) | Cada vez que se tacha algo |
| **Saber cómo se arranca, prueba y publica** | [MANUAL.md](MANUAL.md) | Cuando cambia un procedimiento |
| **Encontrar una idea que alguien dijo** | [IDEAS.md](IDEAS.md) | Cada vez que Alfa tiene una |
| **Ver TODO lo que queda, en una lista** | [CHECKLIST.md](CHECKLIST.md) | Cuando se tacha o se añade algo |

## Los que los acompañan

| Documento | Qué es |
|---|---|
| [PLAN_PUBLICACION.md](PLAN_PUBLICACION.md) | Cómo se abre al público conservando la autoría: licencia, CLA, marca, y qué hacer antes de abrir el repo |
| [PLAN_PRODUCTO.md](PLAN_PRODUCTO.md) | Las trece semanas hasta la venta. Estrategia; el detalle táctico va en ROADMAP_20 |
| [REINGENIERIA.md](REINGENIERIA.md) | Los cinco movimientos que arreglan la estructura, con su orden |
| [PRUEBAS.md](PRUEBAS.md) | Diez prompts para probar el agente a mano, con lo que tiene que pasar |
| [CAPACIDADES.md](CAPACIDADES.md) | Qué significa que Violeta esté terminada. El marcador |

## Los que ya no mandan

En `docs/archive/`. Se pueden leer para entender cómo se llegó aquí; **nada de
ahí es estado actual**.

- `ROADMAP.md` (agosto) → lo vivo está en ROADMAP_20 y PLAN_PRODUCTO
- `CHECKLIST.md` (2 sept, mañana) → sus cinco puntos están en ROADMAP_20
- `JENNIA.md` → identidad de una sesión anterior con otro modelo
- Todos los `CHECKPOINT_*.md`

---

## Las reglas del cuaderno

**Una cosa, un sitio.** Si es estado → STATUS. Si es qué hacer → ROADMAP_20.
Si es por qué → SPEC. Si es cómo → MANUAL. Si es una idea → IDEAS.

**No se crea un documento nuevo por sesión.** Ni `CHECKPOINT_<fecha>`, ni
`CHECKLIST_<algo>`, ni `PLAN_<cosa>`. Si de verdad hace falta uno, se añade
aquí primero, con su trabajo escrito.

**STATUS se actualiza al cerrar.** Es la única forma de que la siguiente
sesión no empiece de cero. Un STATUS de hace cinco días es un STATUS que
miente.

**Los números se miden, no se recuerdan.** Líneas, tests, tiempos. Si un
documento dice "~400 tests" y son 419, se corrige el documento.

---

## Para una sesión nueva

1. [LEEME_PRIMERO.md](LEEME_PRIMERO.md) — treinta segundos.
2. [STATUS.md](STATUS.md) — qué hay y qué está a medias.
3. [ROADMAP_20.md](ROADMAP_20.md) — qué toca.
4. `python -m unittest discover -s tests` — que todo esté verde antes de tocar nada.
5. Trabajar.
6. STATUS, commit, push.
