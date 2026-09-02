"""Que cuando algo falle quede escrito, con su causa.

Hoy, 2026-09-01, cada fallo se descubrió porque Alfa lo vio y lo contó: la
respuesta cortada a media palabra, el archivo que nunca se escribió, el chat
hablando con el modelo del agente. Ninguno dejó rastro. Sin rastro, el único
detector de fallos que tiene Violeta es él.

La bitácora es lo contrario de la memoria: la memoria guarda lo que Alfa quiere
recordar, la bitácora guarda lo que salió mal aunque nadie lo pida. Y es la
base de la Fase 7: para arreglarse sola primero tiene que saber qué se le rompe.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import bitacora


class BaseBitacora(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viobit_"))
        p = patch.object(bitacora, "ARCHIVO", self.dir / "bitacora.json")
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)


class TestAnotar(BaseBitacora):

    def test_un_fallo_queda_escrito_con_su_causa(self):
        bitacora.anotar("El agente no pudo ejecutarse",
                        causa="No se pudo conectar a llama.cpp en 8080",
                        donde="agente")

        entradas = bitacora.leer()
        self.assertEqual(len(entradas), 1)
        self.assertIn("llama.cpp", entradas[0]["causa"])
        self.assertEqual(entradas[0]["donde"], "agente")

    def test_lleva_la_fecha(self):
        """Sin fecha no se puede decir "esto empezó a fallar el martes"."""
        bitacora.anotar("algo")

        self.assertTrue(bitacora.leer()[0]["cuando"])

    def test_lo_mas_reciente_va_primero(self):
        bitacora.anotar("el primero")
        bitacora.anotar("el segundo")

        self.assertEqual(bitacora.leer()[0]["que"], "el segundo")

    def test_un_fallo_sin_texto_no_ensucia_la_bitacora(self):
        bitacora.anotar("   ")

        self.assertEqual(bitacora.leer(), [])


class TestNoCreceSinLimite(BaseBitacora):

    def test_se_queda_con_las_ultimas(self):
        """Un fallo en bucle podría escribir miles de líneas y llenarle el
        disco a Alfa. La bitácora tiene tope."""
        for i in range(bitacora.TOPE + 40):
            bitacora.anotar(f"fallo {i}")

        self.assertLessEqual(len(bitacora.leer(limite=10_000)), bitacora.TOPE)

    def test_no_repite_el_mismo_fallo_seguido(self):
        """Si algo falla en bucle, interesa saber que pasó y cuántas veces, no
        tener la misma línea cien veces."""
        for _ in range(5):
            bitacora.anotar("siempre el mismo", causa="misma causa")

        entradas = bitacora.leer()
        self.assertEqual(len(entradas), 1)
        self.assertEqual(entradas[0]["veces"], 5)


class TestResumen(BaseBitacora):

    def test_dice_cuantos_fallos_hay_sin_traerlos_todos(self):
        bitacora.anotar("uno")
        bitacora.anotar("dos")

        self.assertEqual(bitacora.resumen()["total"], 2)

    def test_una_bitacora_vacia_no_revienta(self):
        self.assertEqual(bitacora.resumen()["total"], 0)
        self.assertEqual(bitacora.leer(), [])


class TestVioletaPuedeMirarla(BaseBitacora):
    """Si no puede consultarla ella, la bitácora es un archivo que solo lee
    Alfa. Poder mirarse los fallos es el primer eslabón de arreglarse sola."""

    def paso(self, args=None):
        from core.agent_mode import execute_step, result_for_model
        r = execute_step({"action": "bitacora_ver", "args": args or {}},
                         str(self.dir), auto_confirm=True)
        return r, result_for_model("bitacora_ver", r)

    def test_la_herramienta_existe_y_no_pide_confirmacion(self):
        from core.agent_mode import AGENT_TOOLS
        t = {x["name"]: x for x in AGENT_TOOLS}["bitacora_ver"]

        self.assertFalse(t["requires_confirm"], "mirar lo que se rompio es inocuo")

    def test_le_llegan_los_fallos_con_su_causa(self):
        bitacora.anotar("El agente no llegó a ejecutarse",
                        causa="No se pudo conectar a llama.cpp", donde="agente")

        _, texto = self.paso()

        self.assertIn("No se pudo conectar", texto)
        self.assertIn("agente", texto)

    def test_una_bitacora_limpia_lo_dice_en_vez_de_no_decir_nada(self):
        _, texto = self.paso()

        self.assertTrue(texto.strip())

    def test_puede_filtrar_por_donde_fallo(self):
        bitacora.anotar("fallo de chat", donde="chat")
        bitacora.anotar("fallo de agente", donde="agente")

        _, texto = self.paso({"donde": "chat"})

        self.assertIn("fallo de chat", texto)
        self.assertNotIn("fallo de agente", texto)


if __name__ == "__main__":
    unittest.main()
