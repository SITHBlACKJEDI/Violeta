# Violeta — setup on Linux (DGX Spark)

Short version: it's plain Python. Clone, install 5 packages, run.
No Docker, no build step, no Node. ARM64 is fine — every package has an
`aarch64` wheel.

Works the same on Linux as on Windows. Nothing in the code is Windows-only.

---

## 1. Install

```bash
git clone git@github.com:SITHBlACKJEDI/Violeta.git
cd Violeta
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Needs **Python 3.10 or newer**. Check with `python3 --version`.

## 2. Run

```bash
python run.py
```

It listens on `http://127.0.0.1:8000`.

**The DGX has no browser**, so open a tunnel from your laptop and use your own
browser:

```bash
ssh -L 8000:localhost:8000 you@the-dgx
```

Then open `http://127.0.0.1:8000` on your laptop. Leave `run.py` running in the
SSH session (or use `tmux`).

> Don't bind it to `0.0.0.0`. Violeta's agent can run shell commands — anyone
> on that network would get a shell on the DGX. The tunnel costs nothing and
> keeps it private.

At this point chat and agent mode already work in the browser. What's left is
pointing her at your models.

---

## 3. Models

Violeta doesn't ship models. She talks to engines already on your machine.
Pick one or set up several and switch in the selector (top bar).

### llama.cpp (the main one)

Two files, both copied from the examples:

```bash
cp data/motores.example.json      data/motores.json
cp data/llamacpp_presets.example.ini data/llamacpp_presets.ini
```

**`data/llamacpp_presets.ini`** — one block per model. The name in brackets is
what you'll see in Violeta's selector:

```ini
[qwen3.6-35b-a3b]
model = /path/to/Qwen3.6-35B-A3B-Q4_K_M.gguf
ctx-size = 32768
n-gpu-layers = 99
flash-attn = on
```

**`data/motores.json`** — where your `llama-server` binary is. Use Linux paths
and drop the `.exe`:

```json
{
  "llamacpp": {
    "nombre": "llama.cpp",
    "ejecutable": "/path/to/llama.cpp/llama-server",
    "args": ["--models-preset", "/path/to/Violeta/data/llamacpp_presets.ini",
             "--models-max", "1", "--host", "127.0.0.1", "--port", "8080"],
    "salud": "http://127.0.0.1:8080/v1/models",
    "puerto": 8080,
    "arranque": "qwen3.6-35b-a3b"
  }
}
```

- `"arranque"` is the model Violeta opens with. Put your favourite there.
- Your `llama-server` needs **router mode**. Check:
  `llama-server --help | grep models-preset`. If it's missing, update llama.cpp.
- Violeta starts `llama-server` for you. You don't need to run it yourself.

### Ollama (local)

Nothing to configure. If `ollama serve` is running on port 11434, its models
appear in the selector on their own.

### Ollama Cloud

```bash
ollama signin
```

Cloud models (the ones ending in `:cloud`) then show up in the selector marked
`· nube`. They run on Ollama's servers, so they use none of your RAM — handy
while a big local model is loaded.

### Anthropic (optional, paid)

Config (gear icon, bottom left) → **ANTHROPIC** → paste your `sk-ant-…` key.
Claude models appear in the selector marked `· nube`.

Off by default and it never gets picked automatically — only if you select it.

---

## 4. Telegram

You need **your own bot**. Alfa's won't work for you — a bot belongs to one
Violeta.

**a. Create it** — message [@BotFather](https://t.me/BotFather) on Telegram:

```
/newbot
```

Give it a name, and he hands you a token like `8123456789:AAH…`.

**b. Paste the token** — Config → **TELEGRAM** → *Token del bot* → Save.

**c. Press "Escuchar"** (listen). Violeta starts listening, but she doesn't
answer anyone yet.

**d. Message your own bot** from your phone. Anything: `hola`.
She won't reply — she's learning who you are. Your chat ID appears in Config
under *desconocidos*.

**e. Authorize yourself** — click your ID to approve it. Done. Now she answers.

> A Telegram bot is public: anyone who finds it can write to it. Violeta only
> answers the chat IDs you approve, and says nothing at all to anyone else —
> not even "unauthorized", which would confirm something is there.

### What you can do from the phone

Instant, no model involved:

```
/tareas          what's on the board
/hoy             what's due today
/parar           stop whatever she's doing
/modelo          which model is loaded, and what else is available
/modelo qwen3.6  switch to that one
/modelo nube     list the cloud models
/estado          model, engine, awake or asleep
/ayuda           this list
```

Anything else is a normal conversation, and she has her tools: she reads
files, searches the web, checks the board.

**When she needs to write, delete or run something, she asks.** You reply
**`sí`** (or `yes`, `ok`, `dale`) and she does it, or **`no`** and she drops
it. The permission expires in 5 minutes and works once.

Whatever you write from the phone also shows up live in the browser window,
in the same conversation. Same Violeta, two doors.

---

## If something doesn't work

| What you see | What it is |
|---|---|
| Suite red right after cloning | Shouldn't happen. `python -m unittest discover tests` should give ~1.835 OK |
| Selector empty | No engine running. Check `data/motores.json` paths, or just start `ollama serve` |
| Chat hangs for minutes | Normal on the first message: the model is loading. A 35B takes 1–2 min |
| Telegram silent | Check you pressed "Escuchar" and that your chat ID is in *permitidos*, not *desconocidos* |

Everything she does gets logged. If something fails, `data/servidor.log` and
Violeta's own bitácora (Config → bitácora) say what happened.
