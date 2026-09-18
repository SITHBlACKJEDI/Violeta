# -*- coding: utf-8 -*-
"""El bucle de agente, acotado para una corrida: raíz por hilo y lista blanca.

POR HILO Y NO GLOBAL. La corrida corre en un hilo aparte mientras Alfa puede
seguir usando el chat o el agente normal en otro. Si la raíz de la corrida
fuera global, el agente de Alfa se quedaría encerrado en el workspace del
Gauntlet —o peor, el Gauntlet vería las carpetas de Alfa.
"""
import inspect
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class RaizPorHilo(unittest.TestCase):
    def tearDown(self):
        from core import filesystem
        filesystem.soltar_corrida()

    def test_fijada_manda_sobre_las_globales(self):
        from core import filesystem
        filesystem.fijar_corrida("C:/AI/GAUNTLETS/G000")
        self.assertEqual([str(r).replace("\\", "/") for r in filesystem.raices()],
                         ["C:/AI/GAUNTLETS/G000"])
        self.assertTrue(filesystem.is_path_allowed("C:/AI/GAUNTLETS/G000/app/x.py"))
        self.assertFalse(filesystem.is_path_allowed(str(RAIZ / "server.py")))

    def test_soltar_devuelve_las_globales(self):
        from core import filesystem
        filesystem.fijar_corrida("C:/AI/GAUNTLETS/G000")
        filesystem.soltar_corrida()
        self.assertNotEqual([str(r) for r in filesystem.raices()], ["C:\\AI\\GAUNTLETS\\G000"])

    def test_OTRO_hilo_no_la_ve(self):
        from core import filesystem
        filesystem.fijar_corrida("C:/AI/GAUNTLETS/G000")
        visto = {}

        def mirar():
            visto["raices"] = [str(r).replace("\\", "/") for r in filesystem.raices()]
        h = threading.Thread(target=mirar)
        h.start()
        h.join()
        self.assertNotEqual(visto["raices"], ["C:/AI/GAUNTLETS/G000"])


class ListaBlancaEnElBucle(unittest.TestCase):
    def test_el_bloque_de_herramientas_solo_lista_las_permitidas(self):
        from core.agent_mode import build_tools_block
        b = build_tools_block("C:/x", native_tools=True, herramientas=["fs_read", "responder"])
        self.assertIn("fs_read(", b)
        self.assertNotIn("web_buscar(", b)
        self.assertNotIn("fs_write(", b)

    def test_ejecutar_una_no_permitida_se_niega_SIN_ejecutar(self):
        from core.agent_mode import execute_step
        with mock.patch("core.agent_mode._registro_buscar") as reg:
            r = execute_step({"action": "fs_delete", "args": {"path": "C:/x"}}, "C:/x",
                             auto_confirm=True, permitidas=["fs_read"])
        self.assertFalse(r["success"])
        self.assertIn("permitida", r["error"])
        reg.assert_not_called()

    def test_sin_lista_todo_sigue_como_antes(self):
        from core.agent_mode import build_tools_block
        b = build_tools_block("C:/x", native_tools=True)
        self.assertIn("fs_write(", b)

    def test_run_agent_loop_acepta_los_dos_parametros(self):
        from core.agent_mode import run_agent_loop
        p = inspect.signature(run_agent_loop).parameters
        self.assertIn("herramientas_permitidas", p)
        self.assertIn("sistema_extra", p)


class MemoriaPorCorrida(unittest.TestCase):
    """«La identidad de un agente se sostiene con un directorio propio.»

    Operiva, 17-sep-2026: dos agentes compartiendo directorio compartieron
    memoria, y uno acabó creyéndose el otro. Aquí el bucle guardaba SIEMPRE su
    memoria (archivos leídos, decisiones) en el data/ de Alfa: una corrida de
    Gauntlet habría escrito en la memoria de la Violeta de día, y viceversa.
    """

    def tearDown(self):
        from core import agent_mode
        agent_mode.soltar_estado_corrida()

    def test_fijado_el_estado_vive_en_la_carpeta_de_la_corrida(self):
        from core import agent_mode
        agent_mode.fijar_estado_corrida("C:/AI/GAUNTLETS/G000/agent_state.json")
        self.assertEqual(str(agent_mode._state_file()).replace("\\", "/"),
                         "C:/AI/GAUNTLETS/G000/agent_state.json")

    def test_soltado_vuelve_al_de_siempre(self):
        from core import agent_mode
        agent_mode.fijar_estado_corrida("C:/AI/GAUNTLETS/G000/agent_state.json")
        agent_mode.soltar_estado_corrida()
        self.assertNotIn("GAUNTLETS", str(agent_mode._state_file()))

    def test_OTRO_hilo_no_lo_ve(self):
        from core import agent_mode
        agent_mode.fijar_estado_corrida("C:/AI/GAUNTLETS/G000/agent_state.json")
        visto = {}

        def mirar():
            visto["ruta"] = str(agent_mode._state_file())
        h = threading.Thread(target=mirar)
        h.start()
        h.join()
        self.assertNotIn("GAUNTLETS", visto["ruta"])


if __name__ == "__main__":
    unittest.main()
