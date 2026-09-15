# -*- coding: utf-8 -*-
"""Lo que Violeta puede leer, y lo que dice que puede leer: que coincidan.

EL DÍA — 15 de septiembre de 2026. Alfa le preguntó qué formatos podía leer,
pidiéndole explícitamente que fuera sincera «para saber qué debo programarte».
Contestó con una lista larga, ordenada y con palomitas verdes… sacada de
conocimiento general sobre Python, no de su propio código. Citó librerías
—`PyPDF2`, `Pillow`, `PyMuPDF`, `python-docx`— que no aparecen en ninguna parte
de este proyecto.

Y dijo DOS cosas mal, en direcciones opuestas:

  1. «No puedo leer .docx» — **era optimista**. Sí lo leía: un .docx es un ZIP,
     `is_binary` miraba sólo una lista de extensiones donde no estaba, y el
     modelo recibía 18.512 caracteres que empiezan por `PK\\x03\\x04` con
     `success: True` y ni un aviso. Eso es peor que no poder leerlo: un modelo
     al que le dan basura sin decírselo la resume como si significara algo.

  2. «No puedo ver imágenes» — **la aplicación SÍ las manda** (core/adjuntos.py,
     base64 al campo `images`). Quien no las ve es el modelo que lleva puesto.
     Es otro límite y se arregla de otra forma: cargando un modelo con visión,
     no añadiendo una librería.

Estas pruebas fijan las dos mitades: que el lector no devuelva basura, y que la
respuesta que da sobre sí misma salga del código y no de la memoria del modelo.
"""
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class ElLectorNoDevuelveBasura(unittest.TestCase):

    def setUp(self):
        # Dentro de la raíz del proyecto, que sí está en el sandbox.
        self.dir = Path(tempfile.mkdtemp(dir=str(RAIZ), prefix="_fmt_"))
        self.addCleanup(self._limpiar)

    def _limpiar(self):
        import shutil
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_un_docx_se_rechaza_en_vez_de_soltar_el_ZIP(self):
        from core.filesystem import read_file
        d = self.dir / "cosa.docx"
        with zipfile.ZipFile(d, "w") as z:
            z.writestr("word/document.xml", "<w:document/>")

        r = read_file(str(d))

        self.assertTrue(r["binary"],
                        "lee el .docx como texto y le da el ZIP al modelo")
        self.assertNotIn("PK", r.get("content", "")[:4],
                         "el contenido empieza por la firma del ZIP")
        self.assertIn("BINARIO", r.get("content", ""))

    def test_lo_mismo_para_xlsx_pptx_y_odt(self):
        from core.filesystem import is_binary
        for ext in (".xlsx", ".pptx", ".odt", ".ods", ".epub", ".doc", ".xls"):
            self.assertTrue(is_binary(Path("x" + ext)),
                            f"{ext} se colaría como texto")

    def test_un_binario_SIN_extension_conocida_tambien_se_caza(self):
        # Lo importante de verdad: una lista de extensiones SIEMPRE se queda
        # corta. El día que alguien suelte un .blend o un .heic, la lista no
        # ayuda; el byte cero sí.
        from core.filesystem import read_file
        raro = self.dir / "cosa.chisme"
        raro.write_bytes(b"MZ\x90\x00\x03\x00\x00\x00" + b"\xff" * 200)

        r = read_file(str(raro))

        self.assertTrue(r["binary"],
                        "un binario con extensión inventada pasa como texto")

    def test_y_el_texto_de_siempre_sigue_leyendose(self):
        # La otra mitad: si esto falla, hemos roto la aplicación por arreglar
        # un caso raro.
        from core.filesystem import read_file
        for ext in (".py", ".md", ".json", ".csv", ".yaml", ".sql", ".log"):
            f = self.dir / ("t" + ext)
            f.write_text("hola\nqué tal\n", encoding="utf-8")
            r = read_file(str(f))
            self.assertFalse(r.get("binary"), f"{ext} se rechaza siendo texto")
            self.assertIn("hola", r.get("content", ""))

    def test_un_texto_con_acentos_no_se_confunde_con_un_binario(self):
        from core.filesystem import read_file
        f = self.dir / "acentos.txt"
        f.write_text("año, corrección, ñandú, «comillas»", encoding="utf-8")
        r = read_file(str(f))
        self.assertFalse(r.get("binary"))
        self.assertIn("ñandú", r["content"])


class LoQueDICEQuePuedeLeer(unittest.TestCase):
    """La respuesta sale del código, no de lo que el modelo recuerde."""

    def test_formatos_es_un_tema_que_sabe_contestar(self):
        from core.autoconocimiento import TEMAS
        self.assertIn("formatos", TEMAS,
                      "le decimos «no lo supongas» y no le damos dónde mirarlo")

    def test_la_respuesta_sale_de_BINARY_EXTS_y_no_de_una_lista_a_mano(self):
        from core.autoconocimiento import consultar
        from core.filesystem import BINARY_EXTS
        texto = consultar("formatos")
        # Si alguien añade una extensión a BINARY_EXTS, tiene que aparecer aquí
        # sola. Una lista copiada a mano se queda vieja el primer día.
        for ext in (".docx", ".xlsx", ".pdf", ".zip"):
            self.assertIn(ext, texto)
        self.assertIn(".epub" if ".epub" in BINARY_EXTS else ".pdf", texto)

    def test_no_se_inventa_librerias_que_no_estan_instaladas(self):
        from core.autoconocimiento import consultar
        texto = consultar("formatos").lower()
        for inventada in ("pypdf2", "pymupdf", "python-docx", "pillow"):
            self.assertNotIn(inventada, texto,
                             f"cita {inventada}, que no está en el proyecto")

    def test_dice_que_las_imagenes_las_limita_el_MODELO_no_la_app(self):
        from core.autoconocimiento import consultar
        texto = consultar("formatos").lower()
        self.assertIn("imágenes", texto)
        self.assertIn("modelo", texto,
                      "echa la culpa a la aplicación cuando el límite es el "
                      "modelo: se arregla cargando uno con visión, no con una "
                      "librería")

    def test_el_tema_formatos_entra_en_todo(self):
        from core.autoconocimiento import consultar
        self.assertIn("FORMATOS", consultar("todo"))


if __name__ == "__main__":
    unittest.main()
