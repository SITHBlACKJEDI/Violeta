"""El tablero dice QUE esta contando, o los numeros parecen contradecirse.

EL CASO — 16 de octubre de 2026. Violeta miro el tablero dos veces y aviso a
Alfa, con razon y en negrita:

    «Las dos corridas no coinciden en el total.
     Primera: 175 tareas. Segunda: 147. No es un error de render: el tablero
     devuelve dos numeros distintos segun la vez. Conviene que mires por que.»

Esta bien que lo dijera --callarlo habria sido peor-- pero no habia nada roto:
175 son TODAS y 147 las PENDIENTES. La diferencia son las 28 hechas, exacta.

Lo que fallaba es que `tareas_ver` devuelve `{tareas, total}` y NO DICE de que
vista es ese total. Las vistas «hoy», «semana» y «vencidas» si lo dicen; la de
por defecto no. Asi que el modelo no podia distinguir dos respuestas legitimas
de una contradiccion, y le paso a Alfa una alarma falsa que le hizo dudar de
sus propios datos.

Un numero sin su etiqueta no es un dato: es la mitad de un dato.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.herramientas.varias import TareasVer  # noqa: E402


class CADA_RESPUESTA_DICE_DE_QUE_VISTA_ES(unittest.TestCase):

    def ver(self, **args):
        return TareasVer().ejecutar(args, cwd="C:/AI/ESCARLATIA")

    def test_la_vista_por_defecto_se_nombra(self):
        self.assertIn("vista", self.ver())

    def test_pendientes_se_nombra_distinto_de_todas(self):
        self.assertNotEqual(self.ver()["vista"], self.ver(solo="pendientes")["vista"])

    def test_las_vistas_de_fecha_siguen_diciendolo(self):
        """Lo que ya funcionaba no se toca."""
        self.assertIn("vista", self.ver(solo="hoy"))


class Y_TRAE_EL_DESGLOSE_PARA_NO_TENER_QUE_PREGUNTAR_DOS_VECES(unittest.TestCase):
    """Asi se contesta «cuantas me quedan» sin una segunda vuelta del modelo,
    y sobre todo sin que dos respuestas buenas parezcan contradecirse."""

    def test_vienen_los_tres_numeros(self):
        r = TareasVer().ejecutar({}, cwd="C:/AI/ESCARLATIA")

        for k in ("todas", "pendientes", "hechas"):
            self.assertIn(k, r.get("cuentas", {}), f"falta {k}")

    def test_y_cuadran_entre_si(self):
        c = TareasVer().ejecutar({}, cwd="C:/AI/ESCARLATIA")["cuentas"]

        self.assertEqual(c["todas"], c["pendientes"] + c["hechas"],
                         "los numeros del tablero no suman")


if __name__ == "__main__":
    unittest.main(verbosity=2)
