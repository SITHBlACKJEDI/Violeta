"""Pone (y PRUEBA) el buscador de Violeta.

    python configurar_buscador.py                          ver que hay
    python configurar_buscador.py tavily tvly-xxxxxxxx     poner una clave
    python configurar_buscador.py searxng http://localhost:8888
    python configurar_buscador.py quitar tavily

La clave se guarda y se prueba EN EL ACTO. Si no funciona, se dice ahi mismo:
guardar una clave mala y descubrirlo tres dias despues, cuando Violeta no
encuentra algo, es la peor forma de enterarse.

Estado de los planes a 2026-09-02 (esto cambia, ojo):

    tavily    1000/mes, renovable, SIN tarjeta   <- la mejor opcion
    brave     quito el plan gratuito en feb/2026: tarjeta y pago por uso
    searxng   ilimitado y gratis, pero lo hospedas tu
    wikipedia siempre, sin nada, y sin datos de hoy
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core import web

CAMPOS = {
    "tavily": "tavily_api_key",
    "brave": "brave_api_key",
    "searxng": "searxng_url",
}
ARCHIVO = Path(__file__).parent / "data" / "web.json"


def leer() -> dict:
    try:
        return json.loads(ARCHIVO.read_text(encoding="utf-8"))
    except Exception:
        return {}


def guardar(cfg: dict) -> None:
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    ARCHIVO.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def estado() -> None:
    print("\n  BUSCADORES DE VIOLETA")
    print("  " + "-" * 68)
    for b in web.buscadores():
        marca = "[ACTIVO]" if b["activo"] else "[  --  ]"
        print(f"  {marca} {b['nombre']}")
        if b["como"]:
            for linea in _partir(b["como"], 66):
                print(f"           {linea}")
    print()
    print("  Para poner uno:  python configurar_buscador.py tavily TU_CLAVE")
    print()


def _partir(texto: str, ancho: int) -> list:
    palabras, linea, salida = texto.split(), "", []
    for p in palabras:
        if len(linea) + len(p) + 1 > ancho:
            salida.append(linea)
            linea = p
        else:
            linea = f"{linea} {p}".strip()
    if linea:
        salida.append(linea)
    return salida


def probar(nombre: str) -> bool:
    """Una busqueda de verdad, para no guardar una clave que no sirve."""
    print(f"  Probando {nombre}...", end=" ", flush=True)
    r = web.buscar("quien fue Ada Lovelace", 3)
    if not r.get("success"):
        print(f"FALLO\n     {r.get('error', '')[:200]}")
        return False
    if r.get("fuente") != nombre:
        print(f"la busqueda salio por '{r.get('fuente')}', no por {nombre}.")
        print(f"     Revisa la clave: si estuviera bien, {nombre} habria contestado.")
        return False
    print("OK")
    print(f"     {r['resultados'][0]['titulo']}")
    print(f"     {r['resultados'][0]['url']}")
    if r.get("respuesta"):
        print(f"     y ademas redacta: {r['respuesta'][:90]}")
    return True


def main() -> int:
    args = sys.argv[1:]
    if not args:
        estado()
        return 0

    if args[0] == "quitar":
        if len(args) < 2 or args[1] not in CAMPOS:
            print(f"  Cual quito? {', '.join(CAMPOS)}")
            return 1
        cfg = leer()
        cfg.pop(CAMPOS[args[1]], None)
        guardar(cfg)
        print(f"  Quitado {args[1]}.")
        estado()
        return 0

    nombre = args[0]
    if nombre not in CAMPOS:
        print(f"  No conozco '{nombre}'. Los que hay: {', '.join(CAMPOS)}")
        return 1
    if len(args) < 2:
        print(f"  Falta el valor. Ejemplo:\n"
              f"    python configurar_buscador.py {nombre} TU_CLAVE")
        return 1

    valor = args[1].strip()
    cfg = leer()
    anterior = cfg.get(CAMPOS[nombre])
    cfg[CAMPOS[nombre]] = valor
    guardar(cfg)
    print(f"\n  Guardado en {ARCHIVO}")

    # La cache podria devolver un resultado viejo y hacer creer que funciona.
    try:
        web._cache_ruta().unlink(missing_ok=True)
    except Exception:
        pass

    if probar(nombre):
        print(f"\n  Listo. Violeta ya busca con {nombre}.\n")
        return 0

    # No sirve: se deja como estaba, para no dejarla peor que antes.
    if anterior:
        cfg[CAMPOS[nombre]] = anterior
    else:
        cfg.pop(CAMPOS[nombre], None)
    guardar(cfg)
    print(f"\n  No lo guardo: la configuracion se queda como estaba.\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())
