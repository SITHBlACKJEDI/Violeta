"""Skills: un procedimiento escrito, no código.

Lo que más se prueba: que solo entren en el prompt las que APLICAN. Meterlas
todas ahogaría el contexto igual que lo ahogaban las catorce herramientas del
servidor MCP — el mismo error, con otra ropa.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class BaseSkills(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="violeta_skills_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir
        from core import skills
        self.sk = skills

    def tearDown(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes

    def crear(self, nombre, desc="hace algo", instr="haz esto", disp=None, activa=True):
        return self.sk.guardar(nombre, desc, instr, disp, activa)


class TestGuardarYLeer(BaseSkills):

    def test_crear_y_recuperar(self):
        r = self.crear("revisar-codigo", "Revisa un archivo", "1. Léelo entero")
        self.assertTrue(r["success"], r)
        s = self.sk.leer("revisar-codigo")
        self.assertEqual(s["descripcion"], "Revisa un archivo")
        self.assertIn("Léelo entero", s["instrucciones"])

    def test_el_nombre_se_normaliza(self):
        """Alfa escribe 'Revisar Código', el archivo es 'revisar-codigo.md'."""
        self.crear("Revisar Código")
        self.assertIsNotNone(self.sk.leer("revisar-codigo"))
        self.assertIsNotNone(self.sk.leer("Revisar Código"))

    def test_no_se_puede_escapar_de_la_carpeta(self):
        """Un nombre es también un archivo: no puede ser una ruta."""
        r = self.sk.guardar("../../fuera", "x", "y")
        # O se normaliza a algo inofensivo, o se rechaza. Nunca escribe fuera.
        if r["success"]:
            self.assertNotIn("..", r["skill"]["nombre"])
        self.assertFalse((Path(self.dir).parent / "fuera.md").exists())

    def test_sin_instrucciones_no_vale(self):
        r = self.sk.guardar("vacia", "algo", "   ")
        self.assertFalse(r["success"])
        self.assertIn("no enseña nada", r["error"])

    def test_una_skill_enorme_se_rechaza_con_consejo(self):
        r = self.sk.guardar("larga", "x", "y" * 9000)
        self.assertFalse(r["success"])
        self.assertIn("Pártela", r["error"])

    def test_guardar_dos_veces_reemplaza_y_lo_dice(self):
        self.crear("una", instr="primera")
        r = self.crear("una", instr="segunda")
        self.assertTrue(r["reemplazada"])
        self.assertEqual(self.sk.leer("una")["instrucciones"], "segunda")
        self.assertEqual(len(self.sk.listar()), 1)

    def test_borrar(self):
        self.crear("temporal")
        self.assertTrue(self.sk.borrar("temporal")["success"])
        self.assertIsNone(self.sk.leer("temporal"))

    def test_borrar_lo_que_no_hay(self):
        self.assertFalse(self.sk.borrar("fantasma")["success"])

    def test_apagar_y_encender(self):
        self.crear("apagable")
        self.sk.encender("apagable", False)
        self.assertFalse(self.sk.leer("apagable")["activa"])
        self.sk.encender("apagable", True)
        self.assertTrue(self.sk.leer("apagable")["activa"])

    def test_una_skill_sin_el_campo_activa_esta_ENCENDIDA(self):
        """Una copiada de internet tiene que funcionar al pegarla.

        Si el campo ausente significara "apagada", el usuario la pega, no
        pasa nada, y no hay forma de saber por qué.
        """
        (Path(self.dir) / "skills").mkdir(parents=True, exist_ok=True)
        (Path(self.dir) / "skills" / "de-internet.md").write_text(
            "---\ndescripcion: bajada de un foro\n---\nhaz esto\n", encoding="utf-8")
        self.assertTrue(self.sk.leer("de-internet")["activa"])

    def test_un_archivo_sin_frontmatter_tambien_se_lee(self):
        (Path(self.dir) / "skills").mkdir(parents=True, exist_ok=True)
        (Path(self.dir) / "skills" / "cruda.md").write_text(
            "solo instrucciones, sin cabecera", encoding="utf-8")
        s = self.sk.leer("cruda")
        self.assertIn("sin cabecera", s["instrucciones"])


class TestCualesEntranEnElPrompt(BaseSkills):
    """La parte que protege el contexto."""

    def poblar(self):
        self.crear("revisar-codigo", "Revisa un archivo buscando errores",
                   "léelo entero", ["revisa", "revisar"])
        self.crear("resumir-web", "Resume una página larga",
                   "quédate con lo importante", ["resume", "resumir"])
        self.crear("apagada", "No debería salir nunca",
                   "nada", ["revisa"], activa=False)

    def test_dispara_por_palabra(self):
        self.poblar()
        r = [s["nombre"] for s in self.sk.buscar_relevantes("revisa este archivo")]
        self.assertIn("revisar-codigo", r)
        self.assertNotIn("resumir-web", r)

    def test_una_apagada_no_entra_aunque_dispare(self):
        self.poblar()
        r = [s["nombre"] for s in self.sk.buscar_relevantes("revisa esto")]
        self.assertNotIn("apagada", r)

    def test_nombrarla_pesa_mas_que_una_palabra_suelta(self):
        self.poblar()
        r = self.sk.buscar_relevantes("usa la skill resumir-web con esto")
        self.assertEqual(r[0]["nombre"], "resumir-web")

    def test_sin_coincidencia_no_entra_ninguna(self):
        self.poblar()
        self.assertEqual(self.sk.buscar_relevantes("cuánto es 2 más 2"), [])

    def test_los_acentos_no_impiden_que_dispare(self):
        self.crear("codigo", "Mira el código", "x", ["código"])
        self.assertTrue(self.sk.buscar_relevantes("mirame el codigo"))

    def test_nunca_entran_mas_de_tres(self):
        """El tope es lo que impide repetir el error de MCP."""
        for i in range(8):
            self.crear(f"skill-{i}", "hace cosas con archivos", "x", ["archivo"])
        self.assertLessEqual(len(self.sk.buscar_relevantes("un archivo")), 3)

    def test_el_bloque_esta_vacio_si_ninguna_aplica(self):
        self.poblar()
        self.assertEqual(self.sk.bloque_prompt("hola qué tal"), "")

    def test_el_bloque_lleva_las_instrucciones(self):
        self.poblar()
        b = self.sk.bloque_prompt("revisa este archivo")
        self.assertIn("revisar-codigo", b)
        self.assertIn("léelo entero", b)


class TestResumen(BaseSkills):

    def test_cuenta_lo_que_hay(self):
        self.crear("a"); self.crear("b", activa=False)
        r = self.sk.resumen()
        self.assertEqual(r["total"], 2)
        self.assertEqual(r["activas"], 1)

    def test_sin_ninguna(self):
        self.assertEqual(self.sk.resumen()["total"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
