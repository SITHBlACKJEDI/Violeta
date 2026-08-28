# CHECKPOINT — ESCARLATIA v0.1

**Fecha**: 2026-08-11
**Última sesión**: 2026-08-11 (mañana)
**Estado**: ESPECIFICACIÓN COMPLETADA — listo para implementar

---

## QUÉ HICIMOS HOY

1. **Análisis comparativo de 5 modelos Ollama** instalados:
   - `qwen3.6:35b-a3b` (23 GB) — MoE, thinking preservado, el más pesado
   - `qwen3.5:latest` (6.6 GB) — el más versátil, cabecera de batalla
   - `qwen3.5:9b` (6.6 GB) — **DUPLICADO de qwen3.5:latest**, a borrar
   - `ornith:latest` (5.6 GB) — coding agentic puro, no visión
   - `carstenuhlig/omnicoder-9b:latest` (5.7 GB) — cirujano de código, el mejor para el caso

2. **Decidimos arquitectura de 3 modelos**:
   - Voz diaria: qwen3.5
   - Cirujano: omnicoder
   - Arquitecto: qwen3.6 (solo para tareas pesadas)

3. **Decidimos el concepto**: ESCARLATIA — un solo agente autoprogramable (diferente a Roundtable que es multiagente).

4. **Generamos SPEC.md completo** con 15 secciones.

5. **Creamos estructura de carpetas**:
   - `C:\AI\ESCARLATIA\`
   - `C:\AI\ESCARLATIA\docs\`
   - `C:\AI\ESCARLATIA\checkpoints\`
   - `C:\AI\ESCARLATIA\memory\`

---

## QUÉ ESTÁ PENDIENTE

- [ ] **Tú**: revisar SPEC.md y decir qué cambiar/agregar
- [ ] **Tú**: decidir el nombre final (ESCARLATIA / VIOLETA / VIOLETTE)
- [ ] **Tú**: borrar `qwen3.5:9b` (duplicado) — `ollama rm qwen3.5:9b`
- [ ] **Nosotros**: cuando vuelvas, empezar Semana 1 del roadmap

---

## MODELOS CONFIRMADOS (de ollama list y ollama show)

| Modelo | Arquitectura | Parámetros | Quant | Tools | Vision |
|--------|--------------|------------|-------|-------|--------|
| qwen3.6:35b-a3b | qwen35moe | 36B (3B activos) | Q4_K_M | ✅ | ✅ |
| qwen3.5:latest | qwen35 | 9.7B | Q4_K_M | ✅ | ✅ |
| ornith:latest | qwen35 (base) | 9B | Q4_K_M | ✅ | ❌ |
| omnicoder-9b | qwen35 (base) | 9B | Q4_K_M | ✅ | ❌ |

---

## MODELO RECOMENDADO PARA EMPEZAR (solo 1)

→ **`qwen3.5:latest`** — el más equilibrado, cabe en cualquier PC, hace todo decente.

---

## ARQUITECTURA DE 3 MODELOS (cuando esté estable)

```
Router detecta intent →
  "programa/modifica" → omnicoder
  "diseña/planifica" → qwen3.6
  default → qwen3.5
```

---

## ARCHIVOS CREADOS HOY

- `C:\AI\ESCARLATIA\SPEC.md` (SPEC completo)
- `C:\AI\ESCARLATIA\docs\CHECKPOINT.md` (este checkpoint)
- `C:\AI\ESCARLATIA\checkpoints\2026-08-11-pre-siesta.md` (backup)

---

## CONTEXTO RELACIONADO (otros proyectos de ALFA)

Solo para contexto, NO afecta ESCARLATIA:

- **ROUNDTABLE / GALAXIA CODE**: aplicación multiagente (Synthia, Trinity, Celestia). Se reactivó el 2026-08-10.
- **OPERIVA**: aplicación para Curiva Inc, corre dentro de Claude Code, maneja JIRA y MOTION. Producto final para centros médicos anti-CRO.
- **WINTERMUTE**: agente Pi (ASCII del usuario) que creó 10 skills propios.
- **LLM propio**: 8M tokens, objetivo 1B → 3B → 7B → 9B.

---

## DECISIONES QUE TOMAMOS POR TI (revisables)

1. **Nombre tentativo**: ESCARLATIA (puedes cambiar)
2. **Género**: Femenino
3. **Personalidad**: Científica, curiosa, cálida pero precisa
4. **Stack**: Python + FastAPI + HTML/JS vanilla + SQLite
5. **Routing**: 3-modelos (qwen3.5 / omnicoder / qwen3.6)
6. **Memoria**: 5 capas (working, episodic, semantic, procedural, self-model)
7. **Autoprogramación**: con confirmación + git commit + tests + rollback

---

## PRÓXIMOS PASOS (cuando vuelvas)

1. Lee `C:\AI\ESCARLATIA\SPEC.md` — dime qué cambiar
2. Confirma o cambia el nombre
3. Borrar duplicado: `ollama rm qwen3.5:9b`
4. **Empezar Semana 1**: skeleton de FastAPI + chat básico con qwen3.5

---

## SI QUIERES RECORDAR TODO EN 30 SEGUNDOS

**ESCARLATIA** es un agente de escritorio autoprogramable que usa 3 modelos Ollama locales (qwen3.5 para chat, omnicoder para código, qwen3.6 para architectura). Recuerda todo entre sesiones, puede modificar su propio UI y backend. Tu primer paso es validar el SPEC. Stack: Python + FastAPI. Carpeta: `C:\AI\ESCARLATIA\`.

---

## SCRIPT PARA REANUDAR (cuando vuelvas)

```bash
# 1. Borrar duplicado
ollama rm qwen3.5:9b

# 2. Verificar modelos instalados
ollama list

# 3. Ir al proyecto
cd C:\AI\ESCARLATIA

# 4. Decirle a Claude Code:
# "Acabo de volver de la siesta. Lee C:\AI\ESCARLATIA\docs\CHECKPOINT.md
#  y C:\AI\ESCARLATIA\SPEC.md. Estamos listos para empezar Semana 1
#  del roadmap: skeleton FastAPI + chat con qwen3.5."
```
