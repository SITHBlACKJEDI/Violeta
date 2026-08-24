# Modelos Borrados — Inventario ESCARLATIA

**Propósito**: Llevar registro de todos los modelos Ollama que Oscar ha eliminado, junto con el motivo. Sirve como referencia futura (por ejemplo, si más adelante quiere recuperar uno, o para liberar/recuperar espacio en disco).

**Última actualización**: 2026-08-13

---

## 📋 Tabla de modelos eliminados

| Fecha | Modelo | Tamaño liberado | Motivo | Quién lo borró |
|-------|--------|-----------------|--------|----------------|
| 2026-08-13 | `qwen3.5:9b` | 6.6 GB | Duplicado exacto de `qwen3.5:latest` (mismo ID `6488c96fa5fa`). Mantenemos `qwen3.5:latest` como voz diaria. | Oscar (vía instrucción a Claude) |

---

## 🗑️ Pendientes por borrar (cuando se liberen 300 GB del dual boot Linux/Ubuntu)

_Lista de modelos que Oscar planea eliminar próximamente una vez que desinstale el sistema dual Linux:_

_(vacío por ahora — Oscar irá agregando)_

---

## 📊 Resumen de espacio liberado

- **Total liberado hasta ahora**: 6.6 GB
- **Modelos eliminados**: 1

---

## 🔍 Contexto de los modelos

**¿Por qué `qwen3.5:9b` era duplicado?**
- Tanto `qwen3.5:latest` como `qwen3.5:9b` apuntan al mismo blob con ID `6488c96fa5fa`
- Es el mismo modelo Q4_K_M de 9.7B parámetros
- Probablemente quedó de una descarga manual con tag explícito antes de la versión "latest"

---

## 📝 Notas

- Este archivo se actualiza cada vez que Oscar elimina un modelo
- Si Oscar decide recuperar un modelo borrado, se anota aquí con `status: recuperado`
- El espacio del dual boot Linux/Ubuntu (300 GB) se liberará "dentro de unos días" según Oscar
