"""El cliente MCP, contra un servidor de verdad que vive aquí.

Lo que se comprueba es el protocolo entero: saludar, listar, llamar, recibir
un error del servidor, y —lo que más importa— que nada de esto pueda tumbar a
Violeta. Un servidor MCP es un programa de otro: puede no existir, colgarse o
contestar basura, y las tres cosas tienen que acabar en un mensaje, no en una
excepción.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

SERVIDOR = str(Path(__file__).parent / "servidor_mcp_prueba.py")


class BaseMCP(unittest.TestCase):
    """Cada prueba con su carpeta de datos: nada toca la de Alfa."""

    servidores_cfg: dict = {}

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="violeta_mcp_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir
        (Path(self.dir) / "mcp.json").write_text(
            json.dumps({"servidores": self.servidores_cfg}),
            encoding="utf-8")
        import core.mcp as mcp
        self.mcp = mcp
        mcp.parar_todos()

    def tearDown(self):
        self.mcp.parar_todos()
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes


class TestServidorBueno(BaseMCP):
    servidores_cfg = {"prueba": {"comando": sys.executable, "args": [SERVIDOR]}}

    def test_arranca_y_saluda(self):
        s = self.mcp.servidores()["prueba"]
        self.assertTrue(s.vivo(), f"no arrancó: {s.error}")
        self.assertEqual(s.info.get("name"), "servidor-de-prueba")

    def test_lista_sus_herramientas(self):
        nombres = {t["name"] for t in self.mcp.servidores()["prueba"].tools}
        self.assertEqual(nombres, {"eco", "sumar", "romper"})

    def test_aparecen_como_herramientas_de_violeta(self):
        hs = {h["name"]: h for h in self.mcp.herramientas()}
        self.assertIn("mcp_prueba_eco", hs)
        # El prefijo no es decorativo: sin él, un servidor con una herramienta
        # llamada `fs_read` pisaría la suya.
        self.assertTrue(all(n.startswith("mcp_") for n in hs))
        self.assertIn("via MCP", hs["mcp_prueba_eco"]["description"])

    def test_el_esquema_se_traduce_a_sus_args(self):
        h = next(x for x in self.mcp.herramientas()
                 if x["name"] == "mcp_prueba_sumar")
        self.assertEqual(set(h["args"]), {"a", "b"})
        self.assertIn("number", h["args"]["a"])

    def test_lo_opcional_se_marca(self):
        h = next(x for x in self.mcp.herramientas()
                 if x["name"] == "mcp_prueba_eco")
        self.assertNotIn("opcional", h["args"]["texto"])   # es obligatorio

    def test_llamar_devuelve_el_texto(self):
        r = self.mcp.ejecutar("mcp_prueba_eco", {"texto": "hola Alfa"})
        self.assertTrue(r["success"], r)
        self.assertEqual(r["texto"], "hola Alfa")

    def test_los_numeros_llegan_como_numeros(self):
        r = self.mcp.ejecutar("mcp_prueba_sumar", {"a": 2, "b": 40})
        self.assertTrue(r["success"], r)
        self.assertEqual(float(r["texto"]), 42.0)

    def test_un_fallo_del_servidor_es_un_fallo_aqui(self):
        r = self.mcp.ejecutar("mcp_prueba_romper", {})
        self.assertFalse(r["success"])
        self.assertIn("falle", r["error"])

    def test_una_herramienta_que_no_existe(self):
        r = self.mcp.ejecutar("mcp_prueba_inventada", {})
        self.assertFalse(r["success"])
        self.assertIn("no existe", r["error"])

    def test_varias_llamadas_seguidas_no_se_cruzan(self):
        """Cada respuesta a su pregunta: el id las empareja, no el orden."""
        for i in range(6):
            r = self.mcp.ejecutar("mcp_prueba_eco", {"texto": f"n{i}"})
            self.assertEqual(r["texto"], f"n{i}")

    def test_estado_cuenta_lo_que_hay(self):
        e = self.mcp.estado()
        self.assertEqual(e["activos"], 1)
        self.assertEqual(e["herramientas_totales"], 3)
        self.assertIn("eco", e["servidores"][0]["herramientas"])


class TestFiltro(BaseMCP):
    """Un servidor puede traer catorce herramientas y que interesen tres.

    Cada una declarada son ~440 caracteres de prompt. El server-filesystem
    solo hacía crecer el prompt un 80%, y encima duplicaba las suyas: un
    modelo de 30B eligiendo entre `fs_read` y `mcp_archivos_read_file` tantea.
    """

    servidores_cfg = {"prueba": {"comando": sys.executable, "args": [SERVIDOR],
                                 "solo": ["eco"]}}

    def test_solo_declara_las_pedidas(self):
        nombres = {t["name"] for t in self.mcp.herramientas()}
        self.assertEqual(nombres, {"mcp_prueba_eco"})

    def test_pero_el_servidor_sigue_ofreciendo_las_tres(self):
        self.assertEqual(self.mcp.estado()["servidores"][0]["ofrecidas"], 3)

    def test_una_filtrada_no_se_puede_llamar(self):
        r = self.mcp.ejecutar("mcp_prueba_sumar", {"a": 1, "b": 1})
        self.assertFalse(r["success"])


class TestExcepto(BaseMCP):
    servidores_cfg = {"prueba": {"comando": sys.executable, "args": [SERVIDOR],
                                 "excepto": ["romper"]}}

    def test_quita_solo_la_nombrada(self):
        nombres = {t["name"] for t in self.mcp.herramientas()}
        self.assertEqual(nombres, {"mcp_prueba_eco", "mcp_prueba_sumar"})


class TestServidorRoto(BaseMCP):
    """Lo que importa de verdad: que un servidor malo no tumbe a Violeta."""

    servidores_cfg = {
        "fantasma": {"comando": "esto_no_existe_en_ninguna_parte_123"},
        "bueno": {"comando": sys.executable, "args": [SERVIDOR]},
    }

    def test_el_que_no_existe_no_revienta(self):
        s = self.mcp.servidores()["fantasma"]
        self.assertFalse(s.vivo())
        self.assertTrue(s.error, "debería decir qué pasó")

    def test_y_el_bueno_sigue_funcionando(self):
        self.assertTrue(self.mcp.servidores()["bueno"].vivo())
        r = self.mcp.ejecutar("mcp_bueno_eco", {"texto": "sigo aqui"})
        self.assertTrue(r["success"], r)
        self.assertEqual(r["texto"], "sigo aqui")

    def test_el_roto_no_aporta_herramientas_pero_se_ve(self):
        e = self.mcp.estado()
        self.assertEqual(e["declarados"], 2)
        self.assertEqual(e["activos"], 1)
        roto = next(x for x in e["servidores"] if x["servidor"] == "fantasma")
        self.assertEqual(roto["cuantas"], 0)
        self.assertTrue(roto["error"])


class TestApagado(BaseMCP):
    servidores_cfg = {"prueba": {"comando": sys.executable, "args": [SERVIDOR]}}

    def test_apagado_no_arranca_nada(self):
        (Path(self.dir) / "mcp.json").write_text(json.dumps({"servidores": {
            "prueba": {"comando": sys.executable, "args": [SERVIDOR],
                       "activo": False}}}), encoding="utf-8")
        self.mcp.parar_todos()
        self.assertEqual(self.mcp.servidores(), {})
        self.assertEqual(self.mcp.herramientas(), [])

    def test_sin_config_no_pasa_nada(self):
        (Path(self.dir) / "mcp.json").unlink()
        self.mcp.parar_todos()
        self.assertEqual(self.mcp.herramientas(), [])
        self.assertEqual(self.mcp.estado()["activos"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
