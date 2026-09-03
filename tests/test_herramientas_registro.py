"""El registro de herramientas: una herramienta, un objeto, un sitio.

Hasta hoy una herramienta vivía en cinco cadenas de `if` de agent_mode.py.
Estas pruebas fijan el contrato del registro que las reemplaza, para que la
migración —que va familia a familia— no cambie el comportamiento por el
camino.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import herramientas as reg
from core.herramientas import Herramienta, desde_declaracion


class Eco(Herramienta):
    nombre = "eco_prueba"
    descripcion = "Repite lo que le des."
    args = {"texto": "string"}
    pide_permiso = False
    icono = "🔁"

    def ejecutar(self, args, cwd):
        if not args.get("texto"):
            return {"success": False, "error": "falta texto"}
        return {"success": True, "texto": args["texto"], "cwd": cwd}

    def resumen(self, resultado):
        return f"eco: {resultado.get('result', resultado).get('texto', '?')}"


class TestRegistro(unittest.TestCase):

    def setUp(self):
        self._antes = {h.nombre: h for h in reg.todas()}
        reg.vaciar()

    def tearDown(self):
        reg.vaciar()
        for h in self._antes.values():
            reg.registrar(h, reemplazar=True)

    def test_registrar_y_buscar(self):
        reg.registrar(Eco())
        self.assertIsNotNone(reg.buscar("eco_prueba"))
        self.assertIsNone(reg.buscar("no_existe"))

    def test_sin_nombre_no_entra(self):
        class SinNombre(Herramienta):
            pass
        with self.assertRaises(ValueError):
            reg.registrar(SinNombre())

    def test_todas_en_orden_de_registro(self):
        class A(Eco): nombre = "a_prueba"
        class B(Eco): nombre = "b_prueba"
        reg.registrar(B()); reg.registrar(A())
        self.assertEqual(reg.nombres(), ["b_prueba", "a_prueba"])

    def test_registrar_dos_veces_reemplaza(self):
        reg.registrar(Eco())
        class Eco2(Eco):
            descripcion = "otra"
        reg.registrar(Eco2())
        self.assertEqual(reg.buscar("eco_prueba").descripcion, "otra")
        self.assertEqual(len(reg.todas()), 1)

    def test_desregistrar(self):
        reg.registrar(Eco())
        reg.desregistrar("eco_prueba")
        self.assertIsNone(reg.buscar("eco_prueba"))
        reg.desregistrar("eco_prueba")   # dos veces no revienta

    def test_declaraciones_tienen_la_forma_de_agent_tools(self):
        """Todo lo que hoy lee AGENT_TOOLS tiene que poder leer esto."""
        reg.registrar(Eco())
        d = reg.declaraciones()[0]
        self.assertEqual(set(d), {"name", "description", "args", "requires_confirm"})
        self.assertEqual(d["name"], "eco_prueba")
        self.assertFalse(d["requires_confirm"])


class TestHerramientaBase(unittest.TestCase):

    def test_ejecutar_es_obligatorio(self):
        class Vacia(Herramienta):
            nombre = "vacia"
        with self.assertRaises(NotImplementedError):
            Vacia().ejecutar({}, ".")

    def test_para_humano_por_defecto_corta_los_args(self):
        h = Eco()
        texto = h.para_humano({"texto": "x" * 100, "otro": 1, "mas": 2, "cuatro": 3})
        self.assertIn("🔁 eco_prueba", texto)
        self.assertNotIn("cuatro", texto, "solo enseña tres argumentos")
        self.assertLess(len(texto), 140)

    def test_para_modelo_por_defecto_aplana(self):
        h = Eco()
        r = h.ejecutar({"texto": "hola"}, "C:/x")
        texto = h.para_modelo({"success": True, "result": r})
        self.assertIn("texto: hola", texto)
        self.assertNotIn("success", texto, "success no aporta al modelo")

    def test_para_modelo_respeta_el_tope(self):
        h = Eco()
        r = {"success": True, "result": {"texto": "y" * 5000}}
        self.assertLess(len(h.para_modelo(r, tope=300)), 320)

    def test_resumen_propio(self):
        h = Eco()
        self.assertEqual(h.resumen({"result": {"texto": "hola"}}), "eco: hola")


class TestAdaptador(unittest.TestCase):
    """`desde_declaracion` envuelve lo que aún vive en las cadenas viejas."""

    def test_envuelve_una_declaracion(self):
        decl = {"name": "vieja", "description": "d", "args": {"a": "s"},
                "requires_confirm": True}
        h = desde_declaracion(decl, lambda args, cwd: {"success": True, "a": args["a"]})
        self.assertEqual(h.nombre, "vieja")
        self.assertTrue(h.pide_permiso)
        self.assertEqual(h.ejecutar({"a": 1}, ".")["a"], 1)
        self.assertEqual(h.declaracion(), decl)

    def test_usa_las_funciones_que_le_den(self):
        h = desde_declaracion(
            {"name": "v", "description": "", "args": {}, "requires_confirm": False},
            lambda a, c: {"success": True},
            para_humano_fn=lambda a: "HUMANO",
            para_modelo_fn=lambda r, t: "MODELO",
            resumen_fn=lambda r: "RESUMEN")
        self.assertEqual(h.para_humano({}), "HUMANO")
        self.assertEqual(h.para_modelo({}), "MODELO")
        self.assertEqual(h.resumen({}), "RESUMEN")


if __name__ == "__main__":
    unittest.main(verbosity=2)
