# -*- coding: utf-8 -*-
"""Buscar TEXTO dentro de los archivos. La herramienta que no existía.

EL CASO — 21 de septiembre de 2026, probándola Alfa. Le pidió al agente:

    «Busca en C:/AI/ESCARLATIA/core dónde aparece TECHO_RAZONAR»

Y le costó **cuatro pasos y 3 minutos 45**:

  1. `fs_search` → 0 resultados. No falló: `fs_search` busca por NOMBRE DE
     ARCHIVO, y su descripción lo dice. Nunca iba a encontrar texto.
  2. `shell_run` con `findstr /S /I` → `exit 1`, sin salida. Tampoco mintió:
     `findstr` no lee UTF-8, y el repo entero está en UTF-8 con acentos.
  3. `python_run` con un `os.walk` improvisado → **lo encontró**.
  4. `fs_read` del archivo entero (65 KB) para verlo en contexto.

El modelo hizo lo razonable en los cuatro. **El hueco era nuestro:** Violeta
tenía cuarenta y una herramientas y ninguna buscaba texto en archivos, que es
lo primero que hace cualquiera que trabaje con código. Y el banco de elección
del mismo día lo apuntó mal, como un fallo de elección del modelo: no lo era.

LO QUE ESTA HERRAMIENTA ARREGLA DE VERDAD, y por eso no es «grep con otro
nombre»: lee UTF-8 (el motivo del paso 2), se salta binarios y `__pycache__`
(el motivo por el que el walk improvisado del paso 3 tardó), recorta las
líneas largas —una línea minificada de 200 KB dentro del prompt se come el
contexto— y **dice cuántas coincidencias no caben**, que es la regla de
`Herramienta.recorte` desde el 15 de septiembre.
"""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import filesystem
from core.filesystem import grep_files
from core.herramientas.archivos import FsGrep


class EnUnaCarpetaPropia(unittest.TestCase):
    """El sandbox apunta a una carpeta temporal, sólo en este hilo."""

    def setUp(self):
        self.tmp = TemporaryDirectory(prefix="viogrep_")
        self.dir = Path(self.tmp.name)
        filesystem.fijar_corrida(str(self.dir))
        self.addCleanup(filesystem.soltar_corrida)
        self.addCleanup(self.tmp.cleanup)

    def escribir(self, rel, texto):
        p = self.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(texto, encoding="utf-8")
        return p


class TestEncuentraTexto(EnUnaCarpetaPropia):

    def test_dice_archivo_y_linea(self):
        self.escribir("uno.py", "primera\nTECHO_RAZONAR = 500\ntercera\n")

        r = grep_files(str(self.dir), "TECHO_RAZONAR")

        self.assertTrue(r["success"], r)
        self.assertEqual(r["count"], 1)
        hit = r["results"][0]
        self.assertTrue(hit["archivo"].endswith("uno.py"), hit)
        self.assertEqual(hit["linea"], 2)
        self.assertIn("TECHO_RAZONAR = 500", hit["texto"])

    def test_LEE_UTF8_que_es_donde_findstr_fallo(self):
        # El caso exacto del 21-sep: el repo esta en UTF-8 con acentos y
        # `findstr` devolvio exit 1 sin encontrar nada.
        self.escribir("con_tilde.py", "# El techo del chat YA NO ES UNA CONSTANTE\n"
                                      "# razonamiento desbocado, medido en septiembre\n")

        r = grep_files(str(self.dir), "razonamiento desbocado")

        self.assertEqual(r["count"], 1, r)
        self.assertIn("desbocado", r["results"][0]["texto"])

    def test_encuentra_con_acentos_en_la_consulta(self):
        self.escribir("a.md", "La medición del día\n")

        self.assertEqual(grep_files(str(self.dir), "medición")["count"], 1)

    def test_varias_coincidencias_en_varios_archivos_y_subcarpetas(self):
        self.escribir("a.py", "hola\nAJUSTES\n")
        self.escribir("sub/b.py", "AJUSTES otra vez\n")
        self.escribir("sub/mas/c.txt", "nada\nAJUSTES\nAJUSTES\n")

        r = grep_files(str(self.dir), "AJUSTES")

        self.assertEqual(r["count"], 4)
        self.assertEqual(len({h["archivo"] for h in r["results"]}), 3)

    def test_ignora_mayusculas_por_defecto(self):
        self.escribir("a.py", "def Tope_Razonar():\n")

        self.assertEqual(grep_files(str(self.dir), "tope_razonar")["count"], 1)

    def test_pero_las_respeta_si_se_pide(self):
        self.escribir("a.py", "tope\nTOPE\n")

        r = grep_files(str(self.dir), "TOPE", ignorar_caso=False)

        self.assertEqual(r["count"], 1)
        self.assertEqual(r["results"][0]["linea"], 2)

    def test_tambien_busca_dentro_de_UN_archivo(self):
        p = self.escribir("solo.py", "uno\ndos\ntres\n")

        r = grep_files(str(p), "dos")

        self.assertEqual(r["count"], 1)
        self.assertEqual(r["results"][0]["linea"], 2)

    def test_sin_coincidencias_es_exito_con_cero(self):
        # Que no encuentre nada NO es un fallo: es una respuesta.
        self.escribir("a.py", "nada que ver\n")

        r = grep_files(str(self.dir), "zzzz")

        self.assertTrue(r["success"])
        self.assertEqual(r["count"], 0)
        self.assertEqual(r["results"], [])


class TestNoSeAtraganta(EnUnaCarpetaPropia):

    def test_se_salta_los_binarios(self):
        (self.dir / "bicho.png").write_bytes(b"\x89PNG\x00\x00hola secreto\x00")
        self.escribir("bueno.txt", "hola secreto\n")

        r = grep_files(str(self.dir), "hola secreto")

        self.assertEqual(r["count"], 1)
        self.assertTrue(r["results"][0]["archivo"].endswith("bueno.txt"))

    def test_se_salta_pycache_y_git_y_node_modules(self):
        for basura in ("__pycache__/x.py", ".git/config", "node_modules/p/i.js"):
            self.escribir(basura, "MARCA\n")
        self.escribir("mio.py", "MARCA\n")

        r = grep_files(str(self.dir), "MARCA")

        self.assertEqual(r["count"], 1, [h["archivo"] for h in r["results"]])
        self.assertTrue(r["results"][0]["archivo"].endswith("mio.py"))

    def test_una_linea_kilometrica_se_recorta(self):
        # Un .js minificado es UNA linea de 200 KB. Entera, se come el prompt.
        self.escribir("min.js", "a" * 500 + "AGUJA" + "b" * 500 + "\n")

        r = grep_files(str(self.dir), "AGUJA")

        self.assertEqual(r["count"], 1)
        texto = r["results"][0]["texto"]
        self.assertLessEqual(len(texto), 300)
        self.assertIn("AGUJA", texto, "recortó justo la parte que importaba")

    def test_el_tope_avisa_de_cuantas_faltan(self):
        self.escribir("muchas.txt", "AGUJA\n" * 50)

        r = grep_files(str(self.dir), "AGUJA", max_results=10)

        self.assertEqual(len(r["results"]), 10)
        self.assertTrue(r["truncated"])
        self.assertGreater(r["count"], 10, "count tiene que ser el total real")

    def test_un_archivo_ilegible_no_tumba_la_busqueda(self):
        self.escribir("bueno1.txt", "AGUJA\n")
        # Bytes que no son UTF-8 valido y sin byte cero: pasa por texto y
        # revienta al decodificar. Es el caso que mata un walk improvisado.
        (self.dir / "roto.txt").write_bytes(b"\xff\xfe\xfd AGUJA \xff\xfe")
        self.escribir("bueno2.txt", "AGUJA\n")

        r = grep_files(str(self.dir), "AGUJA")

        self.assertTrue(r["success"])
        self.assertGreaterEqual(r["count"], 2)


class TestFronteras(EnUnaCarpetaPropia):

    def test_fuera_del_sandbox_se_niega(self):
        r = grep_files("C:/Windows/System32", "password")

        self.assertFalse(r["success"])
        self.assertIn("sandbox", r["error"].lower())

    def test_sin_texto_explica_lo_que_falta(self):
        r = grep_files(str(self.dir), "")

        self.assertFalse(r["success"])
        self.assertIn("texto", r["error"].lower())

    def test_una_carpeta_que_no_existe_lo_dice(self):
        r = grep_files(str(self.dir / "no_existe"), "algo")

        self.assertFalse(r["success"])
        self.assertIn("no existe", r["error"].lower())


class TestLaHerramienta(EnUnaCarpetaPropia):

    def setUp(self):
        super().setUp()
        self.h = FsGrep()

    def test_esta_en_el_registro_y_NO_pide_permiso(self):
        from core.herramientas import propias, buscar  # noqa: F401
        h = buscar("fs_grep")
        self.assertIsNotNone(h, "fs_grep no está registrada")
        self.assertFalse(h.pide_permiso, "leer no rompe nada")

    def test_la_descripcion_lleva_las_palabras_que_usa_alfa(self):
        # SIN ACENTOS, como las otras cuarenta: es la convención del proyecto
        # para lo que lee el modelo, y mezclarlas haría que la suya cantara.
        d = FsGrep.descripcion.lower()
        for palabra in ("donde aparece", "donde se define", "texto"):
            self.assertIn(palabra, d, f"falta «{palabra}»")

    def test_la_descripcion_la_distingue_de_fs_search(self):
        # Las dos se llaman «buscar». Si no se distinguen en la descripcion, el
        # modelo elige a cara o cruz: es el fallo del 7 de septiembre otra vez.
        self.assertIn("fs_search", FsGrep.descripcion)
        from core.herramientas.archivos import FsSearch
        self.assertIn("fs_grep", FsSearch.descripcion)

    def test_acepta_texto_patron_y_consulta_como_sinonimos(self):
        self.escribir("a.py", "AGUJA\n")
        for clave in ("texto", "patron", "consulta", "pattern"):
            with self.subTest(clave):
                r = self.h.ejecutar({"path": str(self.dir), clave: "AGUJA"}, str(self.dir))
                self.assertEqual(r["count"], 1, r)

    def test_lo_que_lee_el_modelo_trae_archivo_y_linea(self):
        self.escribir("hondo/uno.py", "x\nAGUJA aqui\n")

        r = self.h.ejecutar({"path": str(self.dir), "texto": "AGUJA"}, str(self.dir))
        visto = self.h.para_modelo({"result": r})

        self.assertIn("uno.py", visto)
        self.assertIn(":2", visto)
        self.assertIn("AGUJA aqui", visto)

    def test_sin_resultados_le_dice_al_modelo_que_no_lo_invente(self):
        r = self.h.ejecutar({"path": str(self.dir), "texto": "zzzz"}, str(self.dir))
        visto = self.h.para_modelo({"result": r})

        self.assertIn("No aparece", visto)
        self.assertNotIn("Traceback", visto)

    def test_si_no_le_dan_carpeta_usa_la_de_trabajo(self):
        self.escribir("a.py", "AGUJA\n")

        r = self.h.ejecutar({"texto": "AGUJA"}, str(self.dir))

        self.assertEqual(r["count"], 1, r)


if __name__ == "__main__":
    unittest.main()
