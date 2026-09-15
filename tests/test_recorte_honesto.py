# -*- coding: utf-8 -*-
"""Ninguna herramienta afirma sobre una lista que ha recortado.

DE DÓNDE SALE ESTA REGLA — 15 de septiembre de 2026. Alfa preguntó qué tareas
tenía. Violeta contestó «los 15 siguen sin empezar» y eran **32**. No se lo
inventó: `TareasVer` cortaba a quince y no lo decía, así que el modelo creyó de
verdad que había quince.

**Un recorte callado es peor que no enseñar nada.** Sin la lista, el modelo dice
«no lo sé». Con media lista y sin aviso, afirma sobre el total con total
seguridad — que es la forma más cara de equivocarse, porque suena igual que
acertar.

Al revisar las demás salió lo de siempre: de seis herramientas que recortan,
cuatro lo decían —cada una con una frase distinta— y **dos se lo callaban**
(`bitacora_ver` y `web_noticias`), teniendo el total a mano.

Por eso la regla vive en `Herramienta.recorte()` y no en cada una. Una regla se
cumple; seis copias se separan en cuanto alguien toca una.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core.herramientas.base import Herramienta  # noqa: E402


class LaRegla(unittest.TestCase):

    def test_si_cabe_entero_no_dice_nada(self):
        # Un aviso cuando no se ha cortado nada es ruido, y el ruido enseña a
        # no leer los avisos.
        r = Herramienta.recorte(["a", "b", "c"], 10, "cosas")
        self.assertEqual(r, "a\nb\nc")

    def test_si_corta_dice_CUANTAS_faltan_y_el_total(self):
        r = Herramienta.recorte([str(i) for i in range(32)], 15, "tareas")
        self.assertIn("17", r, "no dice cuántas se dejó")
        self.assertIn("32", r, "no dice cuántas hay")
        self.assertIn("tareas", r)

    def test_justo_en_el_tope_no_avisa(self):
        r = Herramienta.recorte(["a"] * 10, 10)
        self.assertNotIn("más que no caben", r)

    def test_una_mas_del_tope_ya_avisa(self):
        r = Herramienta.recorte(["a"] * 11, 10)
        self.assertIn("1", r)
        self.assertIn("11 en total", r)

    def test_el_total_puede_venir_de_fuera(self):
        # Varias herramientas reciben una página y el total por separado: la
        # lista trae 10 y el servidor dice que hay 400.
        r = Herramienta.recorte([str(i) for i in range(10)], 5, "recursos", 400)
        self.assertIn("395", r)
        self.assertIn("400 en total", r)

    def test_lista_vacia_no_rompe(self):
        self.assertEqual(Herramienta.recorte([], 10), "")


class LasQueSeLoCallaban(unittest.TestCase):
    """Las dos que tenían el total a mano y no lo decían."""

    def test_la_bitacora_dice_cuantos_fallos_no_enseña(self):
        from core.herramientas.varias import BitacoraVer
        fallos = [{"donde": "agente", "que": f"fallo {i}"} for i in range(25)]
        texto = BitacoraVer().para_modelo({"fallos": fallos, "total": 25})
        self.assertIn("25", texto, "enseña 10 de 25 sin decirlo")

    def test_las_noticias_dicen_cuantas_no_enseñan(self):
        from core.herramientas.internet import WebNoticias
        ns = [{"titulo": f"titular {i}", "fecha": "2026-09-15"} for i in range(20)]
        texto = WebNoticias().para_modelo({"noticias": ns, "total": 20})
        self.assertIn("20", texto, "enseña 5 de 20 sin decirlo")


class LasQueYaLoDecian(unittest.TestCase):
    """Que no se rompan al pasarlas a la regla común."""

    def test_el_tablero(self):
        from core.herramientas.varias import TareasVer
        tareas = [{"texto": f"tarea {i}", "estado": "por_hacer"} for i in range(60)]
        texto = TareasVer().para_modelo({"tareas": tareas})
        self.assertIn("60 en total", texto)
        self.assertIn("20", texto, "no dice cuántas faltan")

    def test_la_biblioteca(self):
        from core.herramientas.varias import BiblioBuscar
        recursos = [{"tipo": "nota", "titulo": f"r{i}", "contenido": "x"}
                    for i in range(30)]
        texto = BiblioBuscar().para_modelo({"recursos": recursos, "total": 30})
        self.assertIn("30 en total", texto)

    def test_listar_una_carpeta(self):
        from core.herramientas.archivos import FsList
        entries = [{"name": f"archivo{i}.txt", "type": "file"} for i in range(90)]
        texto = FsList().para_modelo({"entries": entries, "dirs": 0, "files": 90})
        self.assertIn("90 en total", texto)

    def test_buscar_en_archivos(self):
        from core.herramientas.archivos import FsSearch
        res = [f"linea {i}" for i in range(50)]
        texto = FsSearch().para_modelo({"results": res, "count": 50})
        self.assertIn("50 en total", texto)


class NadieVuelveARecortarPorSuCuenta(unittest.TestCase):
    """La prueba que impide que esto vuelva a pasar en la séptima herramienta."""

    def test_ningun_para_modelo_corta_una_lista_a_mano(self):
        import re
        malos = []
        for py in (RAIZ / "core" / "herramientas").glob("*.py"):
            if py.name == "base.py":
                continue
            texto = py.read_text(encoding="utf-8")
            for m in re.finditer(r"def para_modelo\b", texto):
                # El cuerpo, hasta el siguiente `def` al mismo nivel.
                resto = texto[m.start():]
                fin = resto.find("\n    def ", 10)
                cuerpo = resto[:fin if fin > 0 else len(resto)]
                # `[:N]` sobre una lista. Los recortes de TEXTO —`[:120]` de un
                # contenido, `[:16]` de una fecha— son otra cosa y no mienten
                # sobre cuántos elementos hay, así que sólo se miran los que
                # cortan dentro de un `for ... in X[:N]` o un `join(X[:N])`.
                for s in re.finditer(r"(?:for \w+ in |join\()\s*\w+\[:\s*\d+\s*\]",
                                     cuerpo):
                    malos.append(f"{py.name}: {s.group(0)}")
        self.assertFalse(
            malos,
            f"recorta una lista sin pasar por Herramienta.recorte(): {malos}. "
            f"El modelo afirmará sobre el total creyendo que lo ha visto entero.")


if __name__ == "__main__":
    unittest.main()
