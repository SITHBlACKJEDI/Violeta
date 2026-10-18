"""Recien instalada, Violeta trabaja DONDE ESTA, no donde vive la de Alfa.

ENCONTRADO EL 17 DE OCTUBRE DE 2026, clonando el repo en limpio antes de
pasarselo a Marc. En el clon, Violeta se presentaba asi:

    Estas ahora en: C:/AI/ESCARLATIA

Esa carpeta es de la maquina de Alfa. En el portatil de Marc --o en la DGX de
la empresa, que ademas es Linux-- no existe. El directorio de trabajo por
defecto estaba escrito a pelo en siete sitios, y `data/agent_state.json` no
se versiona, asi que en una instalacion nueva SIEMPRE se cae a ese respaldo.

Lo que costaria: el agente intenta listar, leer o escribir en una ruta que no
existe, y lo que ve quien la estrena es una herramienta que no encuentra su
propio proyecto.

Es el mismo fallo que el respaldo `qwen3-coder:30b` de septiembre, con otra
cara: un dato de ESTA maquina escrito dentro del codigo. Ahi la regla quedo
escrita --«la preferencia vive en data/, el codigo no opina»-- y aqui no se
habia aplicado.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class RECIEN_INSTALADA(unittest.TestCase):

    def test_el_directorio_por_defecto_es_DONDE_ESTA_INSTALADA(self):
        from core.agent_mode import CWD_POR_DEFECTO

        self.assertEqual(Path(CWD_POR_DEFECTO).resolve(), RAIZ.resolve())

    def test_y_existe_de_verdad(self):
        """Lo de antes no existia en ninguna maquina salvo la de Alfa."""
        from core.agent_mode import CWD_POR_DEFECTO

        self.assertTrue(Path(CWD_POR_DEFECTO).is_dir())


class NO_QUEDA_LA_RUTA_DE_ALFA_ESCRITA_EN_EL_CODIGO(unittest.TestCase):
    """Un dato de esta maquina dentro del codigo vuelve solo. Ya paso con el
    modelo de respaldo en septiembre; esta prueba es para que no pase tres."""

    def fuentes(self):
        for carpeta in ("core", "backends"):
            for p in (RAIZ / carpeta).rglob("*.py"):
                yield p
        yield RAIZ / "server.py"

    def test_ningun_modulo_usa_la_ruta_de_alfa_como_respaldo(self):
        # ENTRE COMILLAS: la ruta usada como VALOR. Dentro de un comentario
        # vale, y a proposito: explicar de donde salio el fallo es justo lo
        # que no queremos perder.
        marcas = ('"C:/AI/ESCARLATIA', "'C:/AI/ESCARLATIA",
                  '"C:\\AI\\ESCARLATIA', "'C:\\AI\\ESCARLATIA")
        culpables = []
        for p in self.fuentes():
            for n, linea in enumerate(p.read_text(encoding="utf-8",
                                                  errors="ignore").splitlines(), 1):
                if linea.strip().startswith("#"):
                    continue
                if any(m in linea for m in marcas):
                    culpables.append(f"{p.name}:{n}")

        self.assertEqual(culpables, [],
                         "la ruta de la maquina de Alfa, escrita en el codigo: "
                         + ", ".join(culpables))


if __name__ == "__main__":
    unittest.main(verbosity=2)
