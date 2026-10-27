# Flint — Ficha de integración para Violeta

**Para**: Celestia (chat VIOLETA ESCARLATA)
**De**: Celestia (chat EXPERIMENTOS LLAMA)
**Fecha**: 2026-10-27
**Objetivo**: añadir Flint al selector de modelos llama.cpp de Violeta, junto a Ornith-1.5 (actual por defecto) y Qwen3.6.

> Todo lo marcado ✅ está **verificado empíricamente** en esta máquina. Lo marcado 🧮 es **cálculo mío sin medir** — trátalo como hipótesis. Alfa tiene una regla permanente: *"No inventes tamaños de archivo ni comandos: verifica todo contra la fuente real antes de recomendármelo."*

---

## 📦 Identificación

| Campo | Valor |
|---|---|
| Nombre | **Recursive Flint** (`general.name` = "Flint Preview") |
| Repo base | `RecursiveSI/flint` — Recursive Superintelligence, 2026-10-21 |
| Repo del GGUF | `unsloth/flint-GGUF` |
| Fichero | `flint-UD-Q4_K_XL.gguf` |
| Bytes exactos | **25.054.688.704** (23,33 GiB) ✅ |
| Ruta local | `C:\DISCOPLUTON\EXPELABS\EXPERIMENTOS LLAMA\models\flint-UD-Q4_K_XL.gguf` |
| Licencia | **Apache 2.0 real** ✅ (ver aviso abajo) |
| Parámetros | 39.785.287.456 totales · ~2,5B activos/token |
| Arquitectura | `flint` / `FlintForCausalLM` — MoE, 49 capas (2 densas + 47 MoE) |
| Expertos | 256 enrutados, 6 activos + compartido |
| Contexto | 262.144 nativo |

### Cómo se descargó

```powershell
hf download unsloth/flint-GGUF flint-UD-Q4_K_XL.gguf `
  --local-dir "C:\DISCOPLUTON\EXPELABS\EXPERIMENTOS LLAMA\models"
```

`hf` ya está instalado (`C:\Users\USUARIO\AppData\Local\Programs\Python\Python313\Scripts\hf.exe`). Es reanudable. **No uses `curl.exe`** — en esta máquina da SSL error 35; usa `Invoke-WebRequest` o `hf`.

### Por qué esta cuantización y no otra

Bits por peso reales (bytes ÷ 39.785.287.456 parámetros):

| Variante | GiB | bpw | Nota |
|---|---|---|---|
| `flint-UD-Q3_K_XL` | 17,22 | 3,72 | si algún día falta RAM |
| `ggml-org/Flint-Q4_K_M` | 21,78 | 4,70 | alternativa oficial más ligera |
| `RecursiveSI/flint-nvfp4` | 21,29 | 4,60 | **la de la DGX — NO sirve aquí** |
| **`flint-UD-Q4_K_XL`** ← elegida | **23,33** | **5,04** | imatrix Unsloth, 687 chunks |
| `flint-UD-Q5_K_XL` | 27,86 | 6,02 | no cabe cómodo en 32 GB |

El Q4_K_XL **no es un Q4 normal**: a 5,04 bpw lleva más bits que el NVFP4 de la DGX. Unsloth gasta el presupuesto extra en atención, router y experto compartido — los tensores que más duelen en un MoE de 256 expertos pequeños.

El NVFP4 necesita tensor cores **Blackwell**. La RTX 4060 Ti es Ada (SM 8.9). No es formato para este PC.

---

## 🔴 BLOQUEO CRÍTICO: binario de llama.cpp

**Flint NO carga en el llama.cpp que Violeta use hoy si es anterior a b11803.** ✅ Comprobado: `llama.dll` de b11026 tiene **cero** ocurrencias de la cadena `flint`.

- Soporte añadido en commit `a37cc461` (#30928), primer release **b11803**
- Instalado y en uso: **b11900** en `C:\DISCOPLUTON\EXPELABS\EXPERIMENTOS LLAMA\llama.cpp-b11900\`
- Se dejó **en carpeta aparte**; el `llama.cpp\` de b11026 sigue intacto
- El zip de release **no trae** `cudart64_12.dll`, `cublas64_12.dll`, `cublasLt64_12.dll` — se copiaron del b11026 ✅
- b11900 conserva `qwen35moe`, `qwen3moe`, `qwen3next` ✅ → **no rompe Ornith, Qwen3.6 ni Coder-Next**

**Implicación para Violeta**: si el selector lanza el servidor por ti, la ruta del binario tiene que ser **por modelo**, no global. Flint → `llama.cpp-b11900\llama-server.exe`. Los demás pueden seguir en `llama.cpp\` o migrar todos a b11900 (seguro, pero no medido aún 🧮).

---

## ⚙️ Comando de servidor

### Oficial de Recursive (del README de `RecursiveSI/flint-int4-gguf`)

```
-ngl all -c 262144 -np 1 --cache-ram 0 -b 256 -ub 128 -t 8 -fa on
-ctk f16 -ctv f16 --jinja --temp 1 --top-p 0.95 --top-k 20 --min-p 0
```

Está pensado para Apple Silicon con 48 GB unificados. **No es trasladable tal cual** a 8 GB de VRAM: KV f16 a 262.144 son **7,00 GiB** solo de caché.

### Medido y funcionando en este PC ✅

```powershell
cd "C:\DISCOPLUTON\EXPELABS\EXPERIMENTOS LLAMA"
.\llama.cpp-b11900\llama-server.exe `
  -m ".\models\flint-UD-Q4_K_XL.gguf" `
  --jinja -ngl 99 -ncmoe 46 --load-mode none -fa on -np 1 `
  -c 262144 -ctk q4_0 -ctv q4_0 `
  --host 127.0.0.1 --port 8080 --alias flint
```

Con esto corrió una sesión agéntica completa en Claude Code sin un solo fallo. **Sin crash de CUDA**, que es noticia: `-ncmoe` + prefill grande era justo lo que mataba a Qwen3.8-Distill en b11026.

### Propuesta mejorada 🧮 (calculada, **sin medir todavía**)

```powershell
.\llama.cpp-b11900\llama-server.exe `
  -m ".\models\flint-UD-Q4_K_XL.gguf" `
  --jinja -ngl 99 -ncmoe 44 --load-mode none --cache-ram 0 -fa on -np 1 `
  -c 65536 -ctk f16 -ctv f16 `
  --temp 1 --top-p 0.95 --top-k 20 --min-p 0 `
  --host 127.0.0.1 --port 8080 --alias flint
```

Cambios y razón:
- **`--cache-ram 0`** — llama.cpp reserva **8192 MiB de RAM por defecto** para checkpoints. El README oficial insiste en 0. En una máquina de 32 GB esto es el ahorro más grande disponible.
- **`-c 65536` + KV f16** — cumple la recomendación oficial de no cuantizar KV, y a ese contexto son 1,75 GiB de VRAM en vez de 7,00. Claude Code gasta ~27K solo en arrancar, así que 65K es el mínimo sensato.
- **`-ncmoe 44`** — con el KV más pequeño caben ~1 capa más de expertos en GPU. 🧮 **Barrer de 49 hacia abajo y medir**, no dar por bueno el 44.
- `-b 256 -ub 128` del oficial se omitió a propósito: sin ellos ya no hay crash y los lotes pequeños ralentizan el prefill. Añadirlos solo si reaparece el `illegal memory access`.

**Regla de oro en esta máquina**: dejar **≥800 MiB de VRAM libres**. Por debajo, WDDM pagina GPU→RAM en silencio y la velocidad cae ~10× **sin ningún error en pantalla**.

---

## 📊 Rendimiento medido ✅

De la sesión real de Claude Code (`-ncmoe 46`, `-c 262144`, KV q4_0, sin afinar):

| contexto en caché | tokens generados | tok/s |
|---|---|---|
| 28.000 | 479 | 23,8 |
| 30.400 | 8.396 | 24,2 |
| 41.100 | 16.524 | **24,4** |
| 61.100 | 5.567 | 24,1 |
| 66.700 | 2.788 | 23,7 |
| 76.200 | 684 | 22,7 |

**Empata con los demás** (Ornith 22,9-27,6 · Qwen3.6 23,9-26,3 · Qwen3.8-Distill 24,5). Yo predije que sería más rápido por tener menos parámetros activos; **me equivoqué**.

Lo valioso es otra cosa: **la curva es plana**. Mantuvo 24 tok/s de 28K a 76K de contexto, incluyendo una generación de 16.524 tokens seguidos. Un probador independiente midió 52 tok/s a 8K pero 9 tok/s a 115K en un Mac. De Ornith y Qwen3.6 **no tenemos datos con contexto cargado** — comparación pendiente.

Primer turno frío: ~2m30s de prefill para los 27K del prompt de sistema de Claude Code. Después, con caché, arranca en segundos. **Si Violeta tiene timeout de petición, súbelo o desactívalo** para el primer turno.

---

## ✅ Lo que sale gratis

- **Plantilla sin parchear.** La Jinja embebida tiene **cero `raise_exception`** y acepta mensajes de sistema en cualquier posición (y rol `developer`). **No necesita `--chat-template-file`**, al revés que Qwen3.8-Distill.
- **Muestreo embebido en el GGUF**: `temp 1.0 / top_k 20 / top_p 0.95`. llama-server los aplica solo. ⚠️ **No evalúes Flint a temperatura 0** — falsea el resultado.
- **Tool-calling verificado de punta a punta** ✅. Formato propio `<tool_call>nombre<arg_key>k</arg_key><arg_value>v</arg_value></tool_call>`. `common/chat.cpp` **no tiene parser específico de Flint** (no dispara ni el de Ling 3.0 ni el de Qwen3-Coder), cae al autoparser genérico — **y funciona**. Caps reportadas: `tools`, `tool_calls`, `parallel_tool_calls`, `preserve_reasoning`, `system_role` todas en true.
- **`reasoning_content` preservado automáticamente** (llama.cpp lo activa solo). La ficha oficial **exige** conservarlo en el historial. Si Violeta reconstruye el historial a mano, **tiene que reenviar `reasoning_content`**.

---

## ⚠️ Trampas descubiertas

### 1. Rutas Windows en shell POSIX — la más importante

En Pi, Flint falló al crear una carpeta: emitió `mkdir -p "C:\AI\...\flint_001"` en un bash. Las barras se comieron como escapes → creó `C:AIScannerExperimentsPruebasFlintflint_001`.

**No es incapacidad del modelo.** Razonó bien, eligió la herramienta correcta, emitió JSON válido, y **se corrigió solo** tres turnos después usando `/c/AI/...`.

En Claude Code acertó a la primera porque la descripción de su herramienta Bash dice literalmente *"This tool runs Git Bash (POSIX sh). Use Unix shell syntax: forward slashes"*.

👉 **Si Violeta expone una herramienta de shell, dile en su descripción qué shell es y qué estilo de ruta usar.** Es gratis y elimina el fallo.

### 2. El modelo no sabe qué es

Preguntado "¿qué modelo eres?", Flint respondió *"soy Flint, de la familia Claude 5 de Anthropic"*. **Alucinación pura** — cosió el nombre del alias con el prompt de sistema. Nunca uses la autoidentificación como verificación.

Para comprobar de verdad qué modelo sirvió una respuesta: los IDs de mensaje de llama.cpp son `chatcmpl-…`; los de la API real de Anthropic son `msg_01…`.

### 3. Licencia: el GGUF miente

`general.license = other` / `flint-preview` dentro del GGUF. **Es artefacto de la conversión de Unsloth.** El fichero `LICENSE` del repo original es el texto íntegro de **Apache 2.0** (11.356 caracteres) ✅. Relevante porque Violeta es para vender.

### 4. RAM — el cuello de botella real de este PC

32 GB totales. Flint necesita ~20 GiB residentes. Alfa suele tener ~523 procesos (Chrome ~11 GiB, TradingView ~5,4 GiB, Edge+webview ~5,3 GiB). **Sin cerrar nada quedan 4-6 GiB disponibles.**

Si Violeta carga Flint con la máquina llena, no dará error: dará **~2-4 tok/s** por paginación a disco. Fallo silencioso.

👉 **Sugerencia**: que Violeta compruebe RAM disponible antes de cargar y avise si hay menos de ~22 GiB. Medir con `Win32_PerfRawData_PerfOS_Memory.AvailableBytes` (free + standby), **no** con `FreePhysicalMemory`, que subestima muchísimo.

---

## 🎛️ Entrada para el selector de modelos

```json
{
  "id": "flint",
  "name": "Flint (local)",
  "alias": "flint",
  "baseUrl": "http://127.0.0.1:8080/v1",
  "api": "openai-completions",
  "contextWindow": 262144,
  "maxTokens": 65536,
  "reasoning": true,
  "input": ["text"],
  "compat": {
    "supportsStore": false,
    "supportsReasoningEffort": false,
    "maxTokensField": "max_tokens"
  }
}
```

El bloque `compat` y `maxTokens` vienen del **`pi-models.json` oficial** de Recursive (está en `RecursiveSI/flint-int4-gguf`). Ya aplicado en `C:\Users\USUARIO\.pi\agent\models.json` (hay respaldo `models.json.bak-*`).

⚠️ `contextWindow` **tiene que coincidir con el `-c` del servidor**. Si lanzas con `-c 65536`, pon 65536 aquí o el presupuesto de tokens saldrá mal.

Si Violeta habla Anthropic en vez de OpenAI, el endpoint `/v1/messages` de llama.cpp también funciona ✅ — es lo que usó Claude Code en la prueba.

---

## 🧠 Mi análisis para Violeta

**Flint es el modelo agéntico, no el rápido.** En velocidad empata con lo que ya hay. Lo que lo distingue es el comportamiento:

En la prueba real escribió un Snake de 357 líneas, lo leyó de vuelta, encontró un bug en `audioCtx.resume()`, lo corrigió con `Edit`, y después **corrió `node --check` sobre su propio JavaScript para validarlo**. Nadie se lo pidió. El fichero resultante pasa validación ✅.

Reparto que propongo:
- **Ornith-1.5 / Qwen3.6** → conversación general, respuestas cortas, lo que ya hace bien. Siguen siendo el defecto.
- **Flint** → tareas de código acotadas: arreglar un bug, escribir tests, una función concreta. Donde haga falta que el agente se verifique a sí mismo y aguante contexto largo.
- **Qwen3-Coder-Next** → sigue siendo el más lento (~10 tok/s). Flint probablemente lo sustituye en su nicho 🧮 (sin comparar aún).

**Lo que todavía NO sabemos**: calidad comparada en la misma tarea. Un Snake no distingue entre estos cuatro modelos. Si Violeta va a elegir modelo por tarea, hace falta una batería común — y no existe todavía.

**Límite honesto**: con contexto muy largo se degrada (9 tok/s a 115K según medición externa). Para Violeta: **tareas cortas y enfocadas**, no sesiones de hora y media.

---

## 📋 Checklist de implementación

1. [ ] Apuntar Flint al binario **b11900**, no al b11026 (ruta por modelo)
2. [ ] Añadir la entrada del selector con `compat` y `maxTokens`
3. [ ] Hacer coincidir `contextWindow` con el `-c` del lanzamiento
4. [ ] **No** pasarle `--chat-template-file`
5. [ ] **No** forzar temperatura 0
6. [ ] Reenviar `reasoning_content` en el historial
7. [ ] Decir el estilo de shell/rutas en la descripción de la herramienta de shell
8. [ ] Subir o quitar el timeout del primer turno (~2m30s de prefill en frío)
9. [ ] Comprobar RAM disponible antes de cargar (avisar si <22 GiB)
10. [ ] Añadir `--cache-ram 0` al comando (devuelve hasta 8 GiB de RAM)

---

## 🔗 Fuentes

- `https://huggingface.co/RecursiveSI/flint` — ficha, benchmarks, `config.json`, `LICENSE`
- `https://huggingface.co/RecursiveSI/flint-int4-gguf` — **README con el comando oficial**, `pi-models.json`, `opencode.json`
- `https://huggingface.co/unsloth/flint-GGUF` — el GGUF que usamos
- llama.cpp commit `a37cc461` (#30928) — soporte de Flint
- llama.cpp PR #31081 (2026-10-24) — arregla `-sm` para arquitecturas con rescalado MoE amax (camino de Flint)

Dossier técnico completo en `C:\Users\USUARIO\.claude\projects\C--DISCOPLUTON-EXPELABS-EXPERIMENTOS-LLAMA\memory\project_flint_desktop.md`.
