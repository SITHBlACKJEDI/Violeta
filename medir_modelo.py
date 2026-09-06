"""Mide cuánta ventana le cabe a un modelo en ESTA máquina, y guarda la ficha.

    python medir_modelo.py qwen3.5:9b
    python medir_modelo.py                 (lista lo ya medido)
    python medir_modelo.py --todos         (mide todos los locales; tarda)

Tarda minutos por modelo porque lo carga varias veces de verdad. Se hace UNA
VEZ por par (modelo, máquina): a partir de ahí Violeta lee la ficha del disco.

Lo que sale de aquí no es una nota ni una opinión sobre el modelo. Son dos
números que la aplicación necesita para no mentir:

    ventana_chat     la mayor que no cuesta velocidad notable
    ventana_agente   la menor donde le cabe su system MÁS un archivo entero

Si no se mide, Ollama sirve 4.096 tokens y tira lo que sobra por el principio,
sin avisar. Ver core/ficha.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

# La consola de Windows viene en cp1252 y se come los acentos. Esto no cambia
# nada del programa: solo hace que "dónde" se lea "dónde".
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from core import ficha


def pintar(modelo: str, f: dict) -> None:
    print(f"\n  {modelo}")
    print(f"  {'num_ctx':>8}  {'ocupa':>8}  {'dónde':<22} {'tok/s':>7}")
    print("  " + "-" * 50)
    for p in f.get("curva", []):
        if p.get("error"):
            print(f"  {p['ctx']:>8}  {p['error']}")
            continue
        print(f"  {p['ctx']:>8}  {p['gb']:>6.1f} GB  {p['donde']:<22} {p['tok_s']:>7.1f}")
    print(f"\n  chat   -> {f.get('ventana_chat', 0):>7,} tokens")
    print(f"  agente -> {f.get('ventana_agente', 0):>7,} tokens")
    if f.get("medido"):
        print(f"  medido el {f['medido']}")


def locales() -> list:
    import requests
    d = requests.get("http://localhost:11434/api/tags", timeout=10).json()
    # Los ':cloud' no corren aquí: no hay nada que medir.
    return [m["name"] for m in d.get("models", []) if not m["name"].endswith("-cloud")]


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--todos"]
    todos = "--todos" in sys.argv

    print(f"Máquina: {ficha.huella()}")

    if not args and not todos:
        guardadas = ficha.fichas()
        if not guardadas:
            print("\nNo hay nada medido para esta máquina.")
            print("Usa:  python medir_modelo.py <modelo>")
            return 0
        for modelo, f in guardadas.items():
            pintar(modelo, f)
        return 0

    try:
        objetivos = locales() if todos else args
    except Exception as e:
        print(f"\nNo pude hablar con Ollama: {e}")
        return 1

    for modelo in objetivos:
        print(f"\nMidiendo {modelo}… (lo carga varias veces, tarda)")
        try:
            pintar(modelo, ficha.medir(modelo))
        except Exception as e:
            print(f"  falló: {type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
