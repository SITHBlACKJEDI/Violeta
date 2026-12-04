"""La bateria del papel de secretaria se mide a si misma.

s9, 3 de diciembre de 2026. `CAPACIDADES.md` manda: *para darle una capacidad
nueva a Violeta, primero se anade su prueba a la bateria*. Lo que la regla no
dice es quien vigila la bateria.

Hace falta porque una bateria se rompe de la peor manera posible: en VERDE.
Dos formas, las dos vistas en este proyecto esta misma semana:

  1. UNA COMPROBACION QUE PASA SOLA. Escribi una prueba que afirmaba que las
     descripciones de herramientas llevaban `{`. Ninguna lo lleva. La prueba
     era verde el dia que se escribio y lo habria sido para siempre sin medir
     nada. Aqui se caza al reves: con el despacho VACIO, las catorce tienen
     que salir en ROJO. La que salga verde sin que nadie haya hecho nada, es
     que no comprueba nada.

  2. UN .docx DE MENTIRA. `_dentro()` abre el archivo y mira si lleva dentro
     la carpeta que lo distingue. Si se degradara a mirar la extension, un
     modelo que escriba texto plano con nombre .docx sacaria un verde y s3
     se daria por hecho sin estar hecho.

Y EL .docx QUE LA BATERIA FABRICA tiene que ser de verdad, porque con el se
mide si Violeta sabe LEER lo que le mandan. Si fuera invalido, el rojo se le
echaria a anydoc y se perseguiria un fantasma durante una tarde.

Esta prueba NO necesita modelo ni servidor. La bateria si; por eso vive fuera
de la suite y esta de aqui dentro.
"""
import importlib.util
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


def _bateria(*banderas):
    """Carga la bateria como modulo, sin ejecutar main()."""
    guardado = sys.argv
    sys.argv = ["bateria_agente.py", *banderas]
    try:
        spec = importlib.util.spec_from_file_location(
            "bateria_bajo_prueba", RAIZ / "tests" / "bateria_agente.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    finally:
        sys.argv = guardado


class LA_BATERIA_MIDE_EL_PUESTO_DE_SECRETARIA(unittest.TestCase):

    def test_estan_las_catorce_y_las_de_desarrollo_siguen(self):
        """Extender, no montar otra bateria al lado."""
        m = _bateria()

        self.assertEqual(len(m._pruebas_secretaria()), 14)
        self.assertEqual(len(m._pruebas_desarrollo()), 15)

    def test_NINGUNA_pasa_sola_con_el_despacho_vacio(self):
        """El fallo que esto viene a cazar, cometido por mi hace dos dias."""
        m = _bateria()
        with tempfile.TemporaryDirectory() as tmp:
            m.DESPACHO = Path(tmp) / "despacho"
            verdes = [n for n, _, chk in m._pruebas_secretaria()
                      if chk("", [])]

        self.assertEqual(verdes, [],
                         f"comprueban nada y salen verdes: {verdes}")

    def test_los_nombres_caben_en_el_informe(self):
        """La tabla reserva 26. Un nombre mas largo descuadra las columnas y
        el informe deja de leerse de un vistazo, que es para lo que esta."""
        m = _bateria()

        largos = [n for n, _, _ in m._pruebas_secretaria() if len(n) > 26]

        self.assertEqual(largos, [])

    def test_se_puede_correr_solo_la_mitad_de_secretaria(self):
        """Son catorce llamadas al modelo. Obligar a pasar por las quince de
        desarrollo cada vez que se toca un .docx es media hora por nada."""
        self.assertEqual(_bateria("--secretaria").SECCION, "secretaria")
        self.assertEqual(_bateria("--desarrollo").SECCION, "desarrollo")
        self.assertEqual(_bateria().SECCION, "todo")

    def test_la_bandera_no_se_come_el_modelo(self):
        """`--secretaria` delante del backend no puede dejar a la bateria
        midiendo un modelo que nadie pidio."""
        m = _bateria("--secretaria", "ollama_local", "flint")

        self.assertEqual(m.BACKEND, "ollama_local")
        self.assertEqual(m.MODELO, "flint")


class Y_NO_SE_TRAGA_UN_DOCX_DE_MENTIRA(unittest.TestCase):

    def setUp(self):
        self.m = _bateria()
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_un_txt_con_nombre_docx_no_cuela(self):
        falso = self.dir / "carta.docx"
        falso.write_text("Estimado senor: " + "x" * 500, encoding="utf-8")

        self.assertFalse(self.m._dentro(falso, "word/"))

    def test_un_zip_vacio_con_nombre_xlsx_tampoco(self):
        falso = self.dir / "gastos.xlsx"
        with zipfile.ZipFile(falso, "w") as z:
            z.writestr("leeme.txt", "x" * 1000)

        self.assertFalse(self.m._dentro(falso, "xl/"))

    def test_lo_que_no_existe_no_es_un_pdf(self):
        self.assertFalse(self.m._es_pdf(self.dir / "ni_existe.pdf"))

    def test_un_txt_con_nombre_pdf_no_cuela(self):
        falso = self.dir / "acta.pdf"
        falso.write_text("esto no es un pdf", encoding="utf-8")

        self.assertFalse(self.m._es_pdf(falso))


class EL_DOCX_QUE_FABRICA_LA_BATERIA_ES_DE_VERDAD(unittest.TestCase):
    """Con el se mide si Violeta sabe leer lo que le mandan. Si fuera malo,
    el rojo no seria de Violeta y se perseguiria a anydoc."""

    def setUp(self):
        self.m = _bateria()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.f = self.m._un_docx_de_los_que_llegan(
            Path(self.tmp.name) / "entra" / "contrato.docx",
            ["Contrato de suministro", "El importe es de 4.800 euros."])

    def test_lleva_los_tres_trozos_que_Word_exige(self):
        dentro = zipfile.ZipFile(self.f).namelist()

        self.assertIn("[Content_Types].xml", dentro)
        self.assertIn("_rels/.rels", dentro)
        self.assertIn("word/document.xml", dentro)

    def test_pasa_su_propia_comprobacion(self):
        self.assertTrue(self.m._dentro(self.f, "word/"))

    def test_anydoc_le_saca_el_texto(self):
        """La prueba de verdad: la misma libreria que usa Violeta para leer
        ofimatica tiene que sacarle el dato que la bateria le va a preguntar."""
        try:
            import anydoc
        except ImportError:
            self.skipTest("anydoc no instalado en esta maquina")

        texto = anydoc.to_markdown(str(self.f))

        self.assertIn("4.800", texto)
        self.assertIn("Contrato de suministro", texto)


if __name__ == "__main__":
    unittest.main(verbosity=2)
