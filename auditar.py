"""La auditoría de Violeta: qué hay, y qué de eso funciona de verdad.

Alfa, 14 de septiembre de 2026: «hagamos una revisión a todas las funciones,
paneles y botones de Violeta; quiero verificar que todo lo que está esté
funcionando perfectamente».

POR QUÉ ESTO Y NO UNA LISTA A OJO

Una auditoría hecha leyendo es una opinión. Lo que separa «parece que está» de
«está» son tres preguntas que sí se pueden contestar sin discutir:

  1. ¿El botón EXISTE en el HTML?
  2. ¿Alguien lo ESCUCHA? — un botón sin manejador se pulsa y no pasa nada,
     que es exactamente el fallo que más veces hemos arreglado esta semana
  3. ¿El endpoint al que llama RESPONDE?

Las tres se miden. Lo que no se puede medir desde aquí —si lo que hace es lo
correcto— va aparte y se prueba en el navegador, no se supone.

LO QUE ESTE ARCHIVO **NO** COMPRUEBA, dicho para que nadie se confíe

No sabe si un botón hace lo que su rótulo promete. `btn-guardar` puede tener
manejador, llamar a un endpoint que responde 200, y guardar en el sitio
equivocado. Para eso están las 802 pruebas y el navegador.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).parent
UI = RAIZ / "ui"
BASE = "http://127.0.0.1:8000"


# ─────────────────────────────────────────────────────────── inventario

def botones_del_html() -> list[dict]:
    """Todo lo pulsable que tiene `id`, con su rótulo."""
    t = (UI / "index.html").read_text(encoding="utf-8")
    fuera = []
    for m in re.finditer(r"<(button|input|select|textarea)\b([^>]*)>", t, re.I):
        attrs = m.group(2)
        idm = re.search(r'id="([^"]+)"', attrs)
        if not idm:
            continue
        # El rótulo: title, aria-label, o el texto de dentro.
        rot = ""
        for a in ("title", "aria-label", "placeholder"):
            am = re.search(a + r'="([^"]*)"', attrs)
            if am:
                rot = am.group(1)
                break
        if not rot and m.group(1).lower() == "button":
            cierre = t.find("</button>", m.end())
            if cierre != -1:
                dentro = re.sub(r"<[^>]+>", " ", t[m.end():cierre])
                rot = " ".join(dentro.split())[:60]
        fuera.append({"id": idm.group(1), "tag": m.group(1).lower(),
                      "rotulo": rot or "—"})
    return fuera


def escuchados() -> set[str]:
    """Los ids que aparecen en algún JavaScript.

    No distingue «tiene manejador» de «se menciona», y eso es a propósito: un
    id que no aparece NUNCA en el JS es seguro que está muerto, y ese es el
    hallazgo que interesa. Los que sí aparecen se miran en el navegador.
    """
    ids = set()
    for js in sorted((UI / "js").glob("*.js")):
        t = js.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"""['"]([a-zA-Z][\w-]{2,})['"]""", t):
            ids.add(m.group(1))
    return ids


def endpoints_del_servidor() -> list[tuple[str, str]]:
    t = (RAIZ / "server.py").read_text(encoding="utf-8")
    fuera = []
    for m in re.finditer(r'@app\.(get|post|put|delete)\("([^"]+)"', t):
        fuera.append((m.group(1).upper(), m.group(2)))
    return fuera


def endpoints_que_pide_la_ui() -> set[str]:
    rutas = set()
    for js in sorted((UI / "js").glob("*.js")):
        t = js.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"""['"`](/api/[\w/{}.$-]*)""", t):
            rutas.add(m.group(1))
    return rutas


def pedir(ruta: str, metodo: str = "GET"):
    req = urllib.request.Request(BASE + ruta, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, len(r.read())
    except urllib.error.HTTPError as e:
        return e.code, 0
    except Exception as e:
        return 0, str(e)[:40]


# ───────────────────────────────────────────────────────────── informe

def main() -> int:
    print("=" * 72)
    print("AUDITORÍA DE VIOLETA")
    print("=" * 72)

    bot = botones_del_html()
    js = escuchados()
    huerfanos = [b for b in bot if b["id"] not in js]

    print(f"\n1. LO PULSABLE — {len(bot)} elementos con id en la interfaz")
    print(f"   mencionados en algún JavaScript : {len(bot) - len(huerfanos)}")
    print(f"   NO mencionados en NINGUNO       : {len(huerfanos)}")
    if huerfanos:
        print("\n   Los que nadie escucha (candidatos a botón muerto):")
        for b in huerfanos:
            print(f"     · {b['id']:28} {b['rotulo'][:44]}")

    eps = endpoints_del_servidor()
    pide = endpoints_que_pide_la_ui()
    print(f"\n2. EL SERVIDOR — {len(eps)} endpoints declarados")

    # Los de lectura se pueden llamar sin miedo: no cambian nada.
    seguros = [(m, r) for m, r in eps
               if m == "GET" and "{" not in r and r.startswith("/api/")]
    print(f"   se pueden probar sin tocar nada : {len(seguros)}")
    malos = []
    for metodo, ruta in seguros:
        cod, _ = pedir(ruta, metodo)
        if cod != 200:
            malos.append((ruta, cod))
    print(f"   responden 200                   : {len(seguros) - len(malos)}")
    if malos:
        print("\n   Los que NO:")
        for ruta, cod in malos:
            print(f"     · {ruta:38} {cod}")

    # Rutas que la interfaz pide y el servidor no tiene.
    declaradas = {r for _, r in eps}
    def existe(p):
        if p in declaradas:
            return True
        # /api/x/{id} contra /api/x/algo
        for d in declaradas:
            if "{" in d:
                pat = "^" + re.sub(r"\{[^}]+\}", r"[^/]+", d) + "$"
                if re.match(pat, p):
                    return True
        return False
    fantasma = sorted(p for p in pide
                      if p.startswith("/api/") and "$" not in p
                      and "{" not in p and not existe(p))
    print(f"\n3. LO QUE LA INTERFAZ PIDE Y EL SERVIDOR NO TIENE: {len(fantasma)}")
    for p in fantasma:
        print(f"     · {p}")

    print("\n" + "=" * 72)
    print(f"RESUMEN  ·  {len(huerfanos)} sin escuchar  ·  "
          f"{len(malos)} endpoints caídos  ·  {len(fantasma)} rutas fantasma")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    sys.exit(main())
