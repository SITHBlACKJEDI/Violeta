# CHECKPOINT 2026-08-11 (pre-siesta)

**Momento**: Mañana, antes de descansar
**Estado**: SPEC generado, estructura de carpetas creada

## Resumen ejecutivo

Proyecto nuevo: **ESCARLATIA** — agente de escritorio autoprogramable con 3-modelos Ollama.

## Archivos

- `C:\AI\ESCARLATIA\SPEC.md` — especificación completa (15 secciones)
- `C:\AI\ESCARLATIA\docs\CHECKPOINT.md` — checkpoint principal
- Este archivo — backup del checkpoint

## Decisiones clave

1. Stack: Python + FastAPI + HTML/JS vanilla + SQLite
2. 3 modelos: qwen3.5 (voz) + omnicoder (cirujano) + qwen3.6 (arquitecto)
3. Nombre tentativo: ESCARLATIA (revisable)
4. Personalidad: femenina, científica, cálida pero precisa
5. Memoria: 5 capas (working, episodic, semantic, procedural, self-model)
6. Autoprogramación: con confirmación + git commit + tests + rollback

## Tareas para retomar

- [ ] Revisar SPEC y dar feedback
- [ ] Decidir nombre final
- [ ] `ollama rm qwen3.5:9b` (liberar 6.6 GB)
- [ ] Empezar Semana 1: skeleton FastAPI + chat con qwen3.5
