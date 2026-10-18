"""En que direccion escucha Violeta, para la DGX sin navegador.

ALFA, 18 de octubre de 2026: Marc la va a instalar en la DGX Spark de la
empresa, por SSH. Esa maquina no tiene navegador.

`run.py` tenia `host="127.0.0.1"` escrito dentro. Esta bien como DEFECTO
--local primero, la regla 1 del SPEC-- pero escrito a pelo obliga a editar el
codigo fuente para una instalacion normal, y eso es justo lo que no se le
pide a alguien que acaba de clonar.

SIGUE SIENDO 127.0.0.1 SALVO QUE SE PIDA OTRA COSA. Abrirlo a la red por
defecto seria regalar el agente --con shell_run y python_run detras-- a
cualquiera que este en la misma red. Quien lo abra que sea porque lo decidio.
"""
import os
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class POR_DEFECTO_SOLO_LA_PROPIA_MAQUINA(unittest.TestCase):

    def setUp(self):
        for v in ("VIOLETA_HOST", "VIOLETA_PORT"):
            os.environ.pop(v, None)

    tearDown = setUp

    def test_el_host_por_defecto_es_local(self):
        from run import donde_escuchar

        self.assertEqual(donde_escuchar()[0], "127.0.0.1")

    def test_y_el_puerto_el_de_siempre(self):
        from run import donde_escuchar

        self.assertEqual(donde_escuchar()[1], 8000)


class SE_PUEDE_CAMBIAR_SIN_TOCAR_EL_CODIGO(unittest.TestCase):

    def setUp(self):
        for v in ("VIOLETA_HOST", "VIOLETA_PORT"):
            os.environ.pop(v, None)

    tearDown = setUp

    def test_el_host(self):
        from run import donde_escuchar
        os.environ["VIOLETA_HOST"] = "0.0.0.0"

        self.assertEqual(donde_escuchar()[0], "0.0.0.0")

    def test_el_puerto(self):
        from run import donde_escuchar
        os.environ["VIOLETA_PORT"] = "9001"

        self.assertEqual(donde_escuchar()[1], 9001)

    def test_un_puerto_absurdo_no_tumba_el_arranque(self):
        """Una errata en una variable de entorno no puede dejar a nadie sin
        Violeta: se usa el de siempre."""
        from run import donde_escuchar
        os.environ["VIOLETA_PORT"] = "ocho mil"

        self.assertEqual(donde_escuchar()[1], 8000)


class EL_CODIGO_NO_LLEVA_LA_DIRECCION_ESCRITA(unittest.TestCase):

    def test_run_py_no_la_pasa_a_pelo(self):
        fuente = (RAIZ / "run.py").read_text(encoding="utf-8")
        lineas = [l.strip() for l in fuente.splitlines()
                  if not l.strip().startswith("#")
                  and ('host="127.0.0.1"' in l or "port=8000" in l)]

        self.assertEqual(lineas, [],
                         "vuelve a estar escrita dentro: para moverla hay que "
                         "editar el codigo fuente")


if __name__ == "__main__":
    unittest.main(verbosity=2)
