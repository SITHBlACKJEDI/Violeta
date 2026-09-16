# -*- coding: utf-8 -*-
"""Leer documentos, trocearlos y encontrar el trozo: la pieza clave.

POR QUÉ LAS TRES COSAS VAN JUNTAS. Convertir un PDF está resuelto por `anydoc`.
El problema es el tamaño: medido el 15 de septiembre con un PDF de Alfa de
9,2 MB, salieron **9,2 millones de caracteres**. La ventana del modelo son
32.768 tokens, o sea unos 130.000 caracteres. El documento entero es **setenta
veces** lo que cabe.

Un botón de «leer PDF» sin trocear no es media función: es una función que
cuelga Violeta con el primer archivo de verdad.

LO QUE MÁS SE PRUEBA AQUÍ

  · que un trozo lleve **su ruta de títulos** — «el plazo es de 30 días» no
    significa nada; «Contrato › Rescisión › Plazos» delante, sí
  · que **no se corte a mitad de frase** — los dos trozos mentirían: el primero
    acaba en una idea incompleta y el segundo empieza sin sujeto
  · que el OCR de pago **no se active nunca**
  · que la búsqueda encuentre lo que hay y no lo que suena parecido
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viodoc_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir
        from core import documentos
        documentos._CACHE["mtime"] = 0.0
        self.addCleanup(self._restaurar)

    def _restaurar(self):
        from core import documentos
        documentos._CACHE["mtime"] = 0.0
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        shutil.rmtree(self.dir, ignore_errors=True)

    def escribir(self, nombre, texto):
        p = Path(self.dir) / nombre
        p.write_text(texto, encoding="utf-8")
        return str(p)


DOC = """# Contrato de servicios

Texto de apertura que no dice gran cosa.

## Rescisión

### Plazos

El plazo de preaviso es de 30 días naturales.

### Penalizaciones

La penalización es del 15% del importe pendiente.

## Pagos

Los pagos se hacen a 60 días fecha factura.
"""


class TrocearPorTitulos(Base):

    def test_cada_trozo_lleva_su_RUTA_de_titulos(self):
        from core.documentos import trocear
        trozos = trocear(DOC, "contrato.md")
        rutas = [t["titulo"] for t in trozos]
        self.assertIn("Contrato de servicios › Rescisión › Plazos", rutas)

    def test_la_ruta_se_CIERRA_al_subir_de_nivel(self):
        # «Pagos» es hermano de «Rescisión», no hijo de «Penalizaciones».
        from core.documentos import trocear
        rutas = [t["titulo"] for t in trocear(DOC, "x.md")]
        self.assertIn("Contrato de servicios › Pagos", rutas)
        self.assertFalse(any("Penalizaciones › Pagos" in r for r in rutas))

    def test_el_trozo_del_plazo_TIENE_el_plazo(self):
        from core.documentos import trocear
        t = [x for x in trocear(DOC, "x.md") if "Plazos" in x["titulo"]][0]
        self.assertIn("30 días", t["texto"])

    def test_un_texto_sin_titulos_tambien_se_trocea(self):
        from core.documentos import trocear
        self.assertTrue(trocear("Solo un párrafo suelto.", "x.txt"))

    def test_un_texto_vacio_no_da_trozos_vacios(self):
        from core.documentos import trocear
        self.assertEqual(trocear("", "x.txt"), [])
        self.assertEqual(trocear("\n\n   \n", "x.txt"), [])


class NoCortaAMitadDeFrase(Base):

    def test_una_seccion_enorme_se_parte_por_parrafos(self):
        from core.documentos import TROZO_MAX, trocear
        parrafos = "\n\n".join(f"Parrafo numero {i} con bastante texto dentro "
                               f"para que ocupe lo suyo." for i in range(60))
        trozos = trocear("# Titulo\n\n" + parrafos, "x.md")
        self.assertGreater(len(trozos), 1)
        for t in trozos:
            self.assertLessEqual(len(t["texto"]), TROZO_MAX + 300)

    def test_ningun_trozo_acaba_a_media_palabra(self):
        from core.documentos import trocear
        parrafos = "\n\n".join(f"Frase numero {i} de prueba." for i in range(200))
        for t in trocear(parrafos, "x.md"):
            self.assertFalse(t["texto"].endswith("Fras"), "corta a media palabra")

    def test_todo_el_texto_sobrevive_al_troceo(self):
        # Lo que se pierde al trocear no se recupera buscando.
        from core.documentos import trocear
        trozos = trocear(DOC, "x.md")
        junto = " ".join(t["texto"] for t in trozos)
        for frase in ("30 días naturales", "15% del importe", "60 días fecha"):
            self.assertIn(frase, junto, frase)


class ElAlmacen(Base):

    def test_guardar_y_listar(self):
        from core.documentos import documentos, guardar
        r = guardar(self.escribir("contrato.md", DOC))
        self.assertTrue(r["success"])
        self.assertGreater(r["trozos"], 1)
        self.assertEqual(len(documentos()), 1)

    def test_guardar_DOS_VECES_el_mismo_da_UNA_copia(self):
        # Es lo que pasa cuando alguien corrige un documento y lo vuelve a
        # soltar. Dos copias harían que la búsqueda devuelva lo viejo.
        from core.documentos import documentos, guardar
        ruta = self.escribir("contrato.md", DOC)
        guardar(ruta)
        primera = documentos()[0]["trozos"]
        guardar(ruta)
        self.assertEqual(len(documentos()), 1)
        self.assertEqual(documentos()[0]["trozos"], primera)

    def test_olvidar_uno_deja_los_demas(self):
        from core.documentos import documentos, guardar, olvidar
        a = self.escribir("a.md", DOC)
        b = self.escribir("b.md", "# Otro\n\nOtra cosa distinta.")
        guardar(a)
        guardar(b)
        olvidar(a)
        self.assertEqual([d["nombre"] for d in documentos()], ["b.md"])

    def test_un_archivo_que_no_existe_lo_dice_sin_reventar(self):
        from core.documentos import guardar
        r = guardar("C:/no/existe/jamas.pdf")
        self.assertFalse(r["success"])
        self.assertIn("No existe", r["error"])


class Buscar(Base):

    def _cargar(self):
        from core.documentos import guardar
        guardar(self.escribir("contrato.md", DOC))
        guardar(self.escribir("recetas.md",
                              "# Recetas\n\n## Tortilla\n\nSe baten los huevos "
                              "y se cuaja a fuego lento durante 30 minutos."))

    def test_encuentra_el_trozo_del_plazo_y_no_el_de_la_tortilla(self):
        self._cargar()
        from core.documentos import buscar
        r = buscar("plazo de preaviso", 3)
        self.assertTrue(r["resultados"])
        self.assertEqual(r["resultados"][0]["nombre"], "contrato.md")
        self.assertIn("30 días", r["resultados"][0]["texto"])

    def test_los_30_no_confunden_receta_con_contrato(self):
        # Los dos documentos dicen «30». Lo que decide es la otra palabra.
        self._cargar()
        from core.documentos import buscar
        r = buscar("huevos", 2)
        self.assertEqual(r["resultados"][0]["nombre"], "recetas.md")

    def test_busca_sin_acentos_igual_que_con_ellos(self):
        self._cargar()
        from core.documentos import buscar
        con = buscar("rescisión", 3)["resultados"]
        sin = buscar("rescision", 3)["resultados"]
        self.assertTrue(con)
        self.assertEqual([x["texto"] for x in con], [x["texto"] for x in sin])

    def test_se_puede_buscar_DENTRO_de_un_solo_documento(self):
        self._cargar()
        from core.documentos import buscar
        ruta = str(Path(self.dir) / "recetas.md")
        r = buscar("30", 5, fuente=ruta)
        self.assertTrue(r["resultados"])
        for x in r["resultados"]:
            self.assertEqual(x["nombre"], "recetas.md")

    def test_lo_que_no_esta_se_dice_que_no_esta(self):
        self._cargar()
        from core.documentos import buscar
        self.assertEqual(buscar("hipopótamos en bicicleta")["resultados"], [])

    def test_el_texto_para_el_modelo_lleva_la_PROCEDENCIA(self):
        # Sin ella el modelo mezcla lo que dice un documento con lo que dice
        # otro y contesta una media que no está en ninguno. Y Alfa no puede
        # comprobar nada.
        self._cargar()
        from core.documentos import para_el_modelo
        t = para_el_modelo("plazo de preaviso", 2)
        self.assertIn("contrato.md", t)
        self.assertIn("Plazos", t)


class LaReglaDelOcr(unittest.TestCase):
    """El OCR de `anydoc` es de pago. No se activa nunca."""

    def test_no_se_le_pide_OCR_a_anydoc_en_ninguna_parte(self):
        src = (RAIZ / "core" / "documentos.py").read_text(encoding="utf-8")
        self.assertNotIn("ocr=", src.lower())
        self.assertNotIn("Ocr(", src)

    def test_un_pdf_escaneado_se_AVISA_no_se_paga(self):
        from core.documentos import SinTexto, convertir
        import unittest.mock as m

        class NeedsOcrError(Exception):
            pass

        falso = m.MagicMock()
        falso.to_markdown.side_effect = NeedsOcrError("necesita ocr")
        with m.patch.dict(sys.modules, {"anydoc": falso}), \
                m.patch("pathlib.Path.is_file", return_value=True):
            with self.assertRaises(SinTexto) as e:
                convertir("C:/algo/escaneado.pdf")
        self.assertIn("pago", str(e.exception).lower())

    def test_y_la_regla_esta_escrita_en_el_codigo_no_solo_en_un_readme(self):
        src = (RAIZ / "core" / "documentos.py").read_text(encoding="utf-8")
        self.assertIn("OCR", src)
        self.assertIn("pago", src)


class LasHerramientas(unittest.TestCase):

    def test_las_tres_estan_registradas(self):
        from core.agent_mode import herramientas_todas
        hay = {t["name"] for t in herramientas_todas()}
        for n in ("doc_guardar", "doc_buscar", "doc_lista"):
            self.assertIn(n, hay, n)

    def test_guardar_pide_permiso_y_buscar_no(self):
        from core.agent_mode import herramientas_todas
        por = {t["name"]: t for t in herramientas_todas()}
        self.assertTrue(por["doc_guardar"]["requires_confirm"])
        self.assertFalse(por["doc_buscar"]["requires_confirm"],
                         "buscar no rompe nada y se hace muchas veces")


if __name__ == "__main__":
    unittest.main()
