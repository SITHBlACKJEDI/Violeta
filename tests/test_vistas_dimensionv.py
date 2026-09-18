# -*- coding: utf-8 -*-
"""Los dos botones de Alfa bajo Memoria —DIMENSION V y CEREBRO— como vistas del centro.

Alfa, 17 de septiembre de 2026, con un dibujo encima de la interfaz: dos
botones nuevos debajo de Memoria y una flecha al centro: «área de
visualización para ver paneles enteros al presionar los botones». Directiva de
Korian §3-§5: Dimensión V debe abrirse como panel completo en el área
principal, con CERRAR ×, y volver al chat.

ENTRAN POR EL MECANISMO QUE YA HAY. `ui/js/vistas.js` conmuta las vistas del
centro (chat, biblioteca, tablero, laboratorio, memoria) con botones
`.btn-vista[data-vista]` y una × que vuelve al chat. Dimensión V y Cerebro son
dos entradas más en ese mapa, no otra aplicación: mismo lenguaje visual, misma
tecla Escape, mismo recuerdo de la última vista.
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

HTML = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")
VISTAS = (RAIZ / "ui" / "js" / "vistas.js").read_text(encoding="utf-8")


class LosBotones(unittest.TestCase):
    def test_estan_debajo_de_memoria_y_son_vistas(self):
        for boton, vista in (("btn-dimensionv", "dimensionv"), ("btn-cerebro", "cerebro")):
            i = HTML.find(f'id="{boton}"')
            self.assertGreater(i, 0, boton)
            trozo = HTML[i - 120:i + 200]
            self.assertIn("btn-vista", trozo, boton)
            self.assertIn(f'data-vista="{vista}"', trozo, boton)
            self.assertGreater(i, HTML.index('id="memory-list"'), f"{boton} no va debajo de Memoria")

    def test_los_fondos_existen_con_su_x(self):
        for fondo, x in (("dv-fondo", "dv-cerrar"), ("cw-fondo", "cw-cerrar")):
            self.assertIn(f'id="{fondo}"', HTML)
            self.assertIn(f'id="{x}"', HTML)

    def test_dimension_v_pide_lo_que_pide_la_spec(self):
        # Objetivo, listón, límites y modelo: el manifiesto, no un prompt gigante.
        for i in ("dv-objetivo", "dv-liston", "dv-minutos", "dv-max-tareas", "dv-modelo",
                  "dv-iniciar", "dv-parar", "dv-live", "dv-lista"):
            self.assertIn(f'id="{i}"', HTML, i)

    def test_los_scripts_se_cargan(self):
        self.assertIn("/js/dimensionv.js", HTML)
        self.assertIn("/js/cerebro_vista.js", HTML)


class ElConmutadorDeVistas(unittest.TestCase):
    def test_conoce_las_dos_vistas(self):
        self.assertIn("dimensionv:", VISTAS)
        self.assertIn("cerebro:", VISTAS)

    def test_sus_x_vuelven_al_chat(self):
        self.assertIn("'dv-cerrar'", VISTAS)
        self.assertIn("'cw-cerrar'", VISTAS)

    def test_se_pintan_al_ENTRAR_y_no_al_cargar(self):
        # Como el laboratorio: si nadie mira, no hace falta preguntar al servidor.
        self.assertIn("DimensionV.pintar", VISTAS)
        self.assertIn("CerebroVista.pintar", VISTAS)


class ElScriptDeDimensionV(unittest.TestCase):
    def setUp(self):
        self.js = (RAIZ / "ui" / "js" / "dimensionv.js").read_text(encoding="utf-8")

    def test_habla_con_la_api_del_gauntlet(self):
        self.assertIn("/api/gauntlet", self.js)
        self.assertIn("/parar", self.js)

    def test_INICIAR_pide_confirmacion(self):
        # Directiva §6: el nivel gauntlet requiere confirmación explícita.
        self.assertIn("confirm(", self.js)

    def test_sigue_la_corrida_mientras_corre(self):
        self.assertTrue("setTimeout" in self.js or "setInterval" in self.js)


class ElScriptDelCerebro(unittest.TestCase):
    def test_lee_del_cerebro_y_no_inventa(self):
        js = (RAIZ / "ui" / "js" / "cerebro_vista.js").read_text(encoding="utf-8")
        self.assertIn("/api/cerebro_wiki", js)


class LaApiDelCerebro(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viocwapi_")
        self._antes = os.environ.get("VIOLETA_CEREBROS")
        os.environ["VIOLETA_CEREBROS"] = self.dir
        self.addCleanup(self._restaurar)
        from fastapi.testclient import TestClient
        import server
        self.c = TestClient(server.app)

    def _restaurar(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_CEREBROS", None)
        else:
            os.environ["VIOLETA_CEREBROS"] = self._antes
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_la_lista_vacia_no_es_un_error(self):
        r = self.c.get("/api/cerebro_wiki")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["cerebros"], [])

    def test_un_cerebro_con_su_estado_indice_y_pendientes(self):
        from core import cerebro_wiki as cw
        cw.crear("PRUEBA", sobre="de prueba")
        r = self.c.get("/api/cerebro_wiki").json()
        self.assertEqual([c["cerebro"] for c in r["cerebros"]], ["PRUEBA"])
        d = self.c.get("/api/cerebro_wiki/PRUEBA").json()
        self.assertTrue(d["success"])
        self.assertIn("indice", d)
        self.assertIn("pendientes", d)
        self.assertEqual(d["paginas"], 0)

    def test_uno_que_no_existe_es_404(self):
        self.assertEqual(self.c.get("/api/cerebro_wiki/NADIE").status_code, 404)


if __name__ == "__main__":
    unittest.main()
