# Manual de operaciones

Cómo se arranca, se prueba, se diagnostica y se publica Violeta. Para Alfa y
para cualquier sesión que retome el trabajo. Todo lo de aquí se ha ejecutado;
nada está escrito de memoria.

---

## Arrancar

```powershell
cd C:\AI\ESCARLATIA
python run.py
```

Abre `http://127.0.0.1:8000`. Sin consola (doble clic en `Violeta.bat`), el
log va a `data/servidor.log`.

**Con Qwen3.6 en el agente** hace falta llama-server antes. Violeta lo detecta
y ofrece arrancarlo desde el terminal; a mano:

```powershell
cd "C:\DISCOPLUTON\EXPELABS\EXPERIMENTOS LLAMA"; .\llama.cpp\llama-server.exe -m ".\models\Qwen3.6-35B-A3B-UD-Q4_K_M.gguf" --jinja -ngl 99 -ncmoe 36 --no-mmap -fa on -np 1 -c 65536 -ctk q8_0 -ctv q8_0 --host 127.0.0.1 --port 8080 --alias qwen3.6-35b-a3b
```

Tarda ~155 s en cargar 22 GB. Para contexto máximo (262K), `-c 262144 -ctk
q4_0 -ctv q4_0` — **solo con ninguna otra aplicación pesada abierta**: llega
al techo de la RAM.

**Regla de un runtime:** con llama-server sirviendo, el chat va también por
llama-server. Si no, Ollama recarga su modelo del disco en cada mensaje
(62 s frente a 16 s). Violeta lo hace sola y lo avisa en la barra.

## Parar y liberar la RAM

Desde la interfaz: botón **Liberar RAM** bajo el avatar. Suelta todos los
modelos de Ollama y no carga ninguno hasta que se le dé a **Despertar**. La
aplicación sigue viva. A mano:

```powershell
curl -X POST http://127.0.0.1:8000/api/reposo -H "Content-Type: application/json" -d '{"dormir":true}'
Get-Process llama-server -ErrorAction SilentlyContinue | Stop-Process -Force
```

---

## Probar

Cuatro niveles, del más rápido al más lento. Se corren en este orden.

| | Qué mide | Cuánto tarda | Necesita |
|---|---|---|---|
| `python -m unittest discover -s tests` | Que no rompí nada. **1.930 tests** (3-dic-2026) | ~3 min | nada |
| `python tests/examen_herramientas.py` | Que cada herramienta funciona. 5 pruebas × herramienta | ~30 s | internet para las web |
| `python tests/examen_interfaz.py` | Ningún botón muerto, ninguna referencia fantasma. **También va en la suite** desde el 3-dic-2026, para que no se pudra entre una vez y la siguiente | 1 s | nada |
| `python tests/bateria_agente.py` | Que el **modelo** usa bien las herramientas. 15 pruebas | ~15 min | modelo cargado |
| `python tests/bateria_agente.py --secretaria` | El papel de secretaria. 14 pruebas, **casi todas en rojo a propósito** (se escribieron antes que las capacidades) | ~15 min | modelo cargado |

**Las pruebas no tocan tus datos.** Todas fijan `VIOLETA_DATA_DIR` a una
carpeta propia. Si una prueba nueva escribe en `data/`, está mal hecha.

**Las diez a mano** están en [PRUEBAS.md](PRUEBAS.md), cada una con lo que
tiene que pasar.

**Lo que no vale:** "el modelo dijo que lo hizo". Se mira el disco.

---

## Cuando algo falla

**Primero, la bitácora.** Violeta apunta sus fallos. En el chat: *«qué te ha
fallado hoy»*. O `data/bitacora.json`.

**El chat va lento (más de 30 s por mensaje).** Casi seguro dos modelos
peleándose la RAM. `curl http://127.0.0.1:8000/api/cerebro` dice si caben.
`ollama ps` dice qué tiene Ollama cargado; vacío con llama-server vivo es la
señal.

**"Me quedé sin tiempo esperando al modelo".** Otra petición ocupa el modelo
(van de una en una), o se está cargando por primera vez. Esperar y repetir.

**El agente repite un paso.** Ya no debería: `hechos` se siembra del
historial. Si pasa, `tests/test_no_repetir.py`.

**Dice que hizo algo y no está en disco.** Fallo de verdad, y de los graves.
Anotar el prompt exacto y meterlo en `bateria_agente.py`.

**Un servidor MCP no arranca.** `curl http://127.0.0.1:8000/api/...` no lo
lista, o en el chat *«qué servidores MCP tienes»*. La bitácora tiene el
motivo. Casi siempre: `npx` sin red la primera vez, o el comando no está en
el PATH.

**El servidor no arranca.**
```powershell
python run.py 2>&1 | Select-Object -Last 40
```

**Quiero ver qué pasa por dentro.** `data/servidor.log`.

---

## Los datos

Todo en `data/`, **nunca en git**. Cada archivo lo gestiona un módulo y solo
uno — la tabla está en [SPEC.md §3](SPEC.md).

**Copia de seguridad:** copiar `data/` entero. Es todo lo que Violeta sabe.

**Limpiar la memoria de ruido:**
```powershell
python limpiar.py          # ensaya y enseña qué haría
python limpiar.py --hazlo  # lo hace, con copia en data/respaldo_<fecha>/
```

**Resetear al agente sin tocar nada tuyo:** borrar `data/agent_state.json`.

**Reset total:** borrar `data/`. Perderás la memoria, las sesiones, la
biblioteca y el tablero. **Pregunta antes.**

---

## Git

Rama `Alfa`. Repo **privado** en `github.com/SITHBlACKJEDI/Violeta`, y es
el único al que se sube. Cuenta personal, no la de la empresa: si `git push`
pide credenciales o usa `OscarEspinosa26`, algo está mal — el `~/.gitconfig`
lo enruta solo.

`SITHBlACKJEDI/Escarlatia` fue el repo del 2 de septiembre al 23 de noviembre
de 2026. Queda como **copia**, congelada en el 17 de septiembre, y sigue
declarada como remoto `copia` por si algún día hace falta mirar atrás. **No se
sube nada ahí.** Decisión de Alfa, 23 de noviembre: un solo repo.

Commits en español, con **el porqué** en el cuerpo. Un commit por cambio con
sentido. Tag por versión: `v2.4.0-nucleo` es el último.

**El historial ya está limpio de datos personales** (`limpiar_historial.ps1`,
2 sept). Si alguna vez vuelve a aparecer algo de `data/` en git, `.gitignore`
está mal y hay que arreglarlo antes de nada.

---

## Añadir cosas

**Una herramienta** — hoy, cinco sitios en `core/agent_mode.py` (ver
[REINGENIERIA.md](REINGENIERIA.md) §A). Cuando esté el registro: un archivo
en `core/herramientas/` y una línea. En cualquier caso, **sus cinco pruebas en
`examen_herramientas.py`** o no está hecha.

**Un servidor MCP** — una entrada en `data/mcp.json`. Con `solo:` para
declarar pocas: cada herramienta declarada son ~440 caracteres de prompt.
`data/mcp.example.json` tiene tres de ejemplo.

**Una fuente web** — `core/web.py`, lista `FUENTES`, y su `web_fuentes`.

**Un backend de modelo** — hereda `RespetaReposo`, implementa el contrato de
[SPEC.md §8](SPEC.md). `test_reposo.py` lo recorre.

---

## Publicar una versión

1. Suite verde, examen 100/100, interfaz limpia.
2. `STATIC_VERSION` en `server.py` (rompe la caché del navegador).
3. `STATUS.md` actualizado: qué hay, qué se dejó a medias.
4. Commit y tag: `git tag -a vX.Y.Z-nombre -m "..."`.
5. Push.

Cuando exista el ejecutable (octubre), aquí irá el paso de PyInstaller.

---

## Al cerrar una sesión de trabajo

1. Suite verde.
2. `STATUS.md`: estado, qué queda a medias, qué le toca decidir a Alfa.
3. Commit. Siempre, aunque quede a medias: se anota que está a medias.
4. Si se dejó llama-server o el servidor corriendo y no hacen falta, pararlos.
