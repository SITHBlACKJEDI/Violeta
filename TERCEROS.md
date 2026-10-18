# Componentes de terceros

La LICENCIA de Violeta se aplica **sólo al código propio**. Lo que viene de
fuera conserva su licencia, y está todo aquí.

Comprobado el 17 de octubre de 2026 leyendo los metadatos de los paquetes
instalados, no los README.

## Lo que Violeta necesita para funcionar

| Paquete | Versión probada | Licencia | Para qué |
|---|---|---|---|
| [fastapi](https://github.com/fastapi/fastapi) | 0.135.2 | MIT | El servidor web que sirve la interfaz y la API |
| [uvicorn](https://github.com/encode/uvicorn) | 0.42.0 | BSD-3-Clause | Quien ejecuta ese servidor |
| [requests](https://github.com/psf/requests) | 2.32.5 | Apache-2.0 | Hablar con llama.cpp, Ollama, Telegram y la web |
| [pydantic](https://github.com/pydantic/pydantic) | 2.12.5 | MIT | Validar lo que entra por la API |
| [firecrawl-anydoc](https://pypi.org/project/firecrawl-anydoc/) | 0.2.4 | MIT | Leer .docx, .xlsx y .pdf sin salir a internet |

Arrastradas por las anteriores, no pedidas por nosotros: `starlette`
(BSD-3-Clause), `pydantic-core` (MIT), `anyio` (MIT), y sus dependencias.

**Todas son permisivas.** Ninguna es GPL, AGPL ni copyleft: nada de lo que hay
aquí obliga a publicar el código de Violeta ni limita venderla.

## Lo que NO es nuestro aunque Violeta lo use

Estos no se distribuyen con Violeta: se instalan aparte y tienen sus propios
términos. Violeta les habla por HTTP en la máquina de quien la use.

| | Licencia | Nota |
|---|---|---|
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | MIT | El motor local. Lo instala el usuario |
| [Ollama](https://github.com/ollama/ollama) | MIT | Motor alternativo. Lo instala el usuario |
| **Los modelos** (Qwen, Ornith, los `:cloud`…) | cada uno el suyo | No son nuestros ni se distribuyen con Violeta |
| API de Anthropic, Ollama Cloud | servicio de pago | Sólo si el usuario pone su propia cuenta |
| Bot API de Telegram | servicio gratuito | Sólo si el usuario crea su propio bot |

Sobre los modelos, la LICENCIA ya lo dice y se repite aquí porque importa: lo
que generen no está cubierto por ninguna garantía del titular de Violeta.

## Tipografías

La interfaz pide **IBM Plex Sans/Mono** y **Chakra Petch** (ambas SIL Open Font
License 1.1) a `fonts.googleapis.com`. Es la única petición que la interfaz
hace fuera de la máquina.

Hay una tarea abierta para servirlas desde `ui/fonts/` y que Violeta funcione
sin red del todo. Hasta entonces, **si no hay internet la interfaz se ve con
las tipografías del sistema** y todo lo demás sigue igual.

## Lo que NO hay aquí

No se ha copiado código de nadie dentro de este repositorio: ni librerías
embebidas, ni fragmentos de otros proyectos, ni código de ningún cliente.
Todo lo que hay en `core/`, `backends/`, `ui/` y `tests/` está escrito para
Violeta.
