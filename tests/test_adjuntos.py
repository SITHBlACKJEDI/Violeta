"""Que lo adjuntado llegue al modelo, y que lo que no quepa se DIGA.

Hasta el 10 de septiembre de 2026 el botón de adjuntar era decoración:
`window.violetaAdjuntos` se escribía en `ui/js/barra.js` y no lo leía nadie.
Adjuntabas un CSV, preguntabas por él, y Violeta contestaba con toda la
confianza del mundo sobre un archivo que nunca vio. La regla 4 del SPEC —«no
inventa»— rota por un botón.

Lo que se prueba aquí NO es que el texto viaje. Eso es una línea. Se prueba lo
que de verdad puede romper:

  - Que un recorte nunca se reporte como completo. Es el mismo fallo otra vez,
    cometido dentro del módulo que vino a arreglarlo, y me pilló mi propia
    prueba a mano antes de escribir esta.
  - Que una imagen a un modelo sin visión se DIGA, en vez de tirarse.
  - Que el presupuesto se reparta: con tres archivos, el tercero no puede
    quedarse fuera sin que nadie lo mencione.
  - Que nada de esto pueda tumbar el mensaje de Alfa.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core.adjuntos import (  # noqa: E402
    PARTE_DE_LA_VENTANA, TOKENS_MINIMOS, con_adjuntos, es_imagen,
    limpia_base64, preparar, presupuesto,
)

PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="


def _uno(nombre, texto, tamano=None):
    return {"nombre": nombre, "tamano": tamano if tamano is not None else len(texto),
            "texto": texto}


class ElTextoLlega(unittest.TestCase):

    def test_el_contenido_va_dentro_del_bloque(self):
        p = preparar([_uno("datos.csv", "a,b\n1,2\n3,4")], ventana=16384)
        self.assertIn("1,2", p["bloque"])
        self.assertIn("datos.csv", p["bloque"])

    def test_el_mensaje_va_DESPUES_del_material(self):
        # La pregunta es lo último que lee el modelo antes de escribir. Al
        # revés queda enterrada bajo dos mil líneas de CSV.
        p = preparar([_uno("x.txt", "contenido")], ventana=16384)
        final = con_adjuntos("¿qué dice?", p)
        self.assertLess(final.index("contenido"), final.index("¿qué dice?"))

    def test_sin_adjuntos_el_mensaje_no_se_toca(self):
        p = preparar([], ventana=16384)
        self.assertEqual(con_adjuntos("hola", p), "hola")
        self.assertEqual(p["bloque"], "")

    def test_las_vallas_del_bloque_no_se_cierran_antes_de_tiempo(self):
        # Un .md con ``` dentro cerraba el bloque a mitad y el modelo leía el
        # resto del archivo como texto suyo.
        p = preparar([_uno("guia.md", "texto\n```\ncodigo\n```\nmas texto")],
                     ventana=16384)
        self.assertIn("````", p["bloque"])
        self.assertIn("mas texto", p["bloque"])


class ElRecorteSeDice(unittest.TestCase):
    """Lo importante de todo el módulo. Si esto se rompe, Violeta vuelve a
    contestar sobre archivos que solo vio a medias."""

    def _grande(self, lineas=3000):
        return "\n".join(f"linea {i} con bastante texto para gastar tokens"
                         for i in range(lineas))

    def test_lo_que_no_cabe_se_recorta(self):
        p = preparar([_uno("g.log", self._grande())], ventana=8192)
        r = p["resumen"][0]
        self.assertEqual(r["estado"], "recortado")
        self.assertLess(r["lineas"], r["de"])

    def test_el_MODELO_se_entera_del_recorte(self):
        # No basta con avisar a Alfa: si el modelo no lo sabe, contesta como
        # si lo hubiera visto entero.
        p = preparar([_uno("g.log", self._grande())], ventana=8192)
        self.assertIn("SOLO VES", p["bloque"].upper())

    def test_ALFA_se_entera_del_recorte(self):
        p = preparar([_uno("g.log", self._grande())], ventana=8192)
        self.assertTrue(p["avisos"])
        self.assertIn("g.log", p["avisos"][0])

    def test_UNA_LINEA_LARGUISIMA_no_se_reporta_como_entera(self):
        # EL FALLO QUE ME PILLÓ MI PROPIA PRUEBA. Contando solo líneas, un
        # archivo de una sola línea de 40.000 caracteres se recortaba a 3.800
        # y salía «entero, 1 de 1». Un JSON o un JS minificado son justo eso.
        p = preparar([_uno("min.js", "x" * 40000)], ventana=8192)
        r = p["resumen"][0]
        self.assertEqual(r["estado"], "recortado",
                         "recorte silencioso reportado como completo")
        self.assertLess(r["caracteres"], r["de_caracteres"])
        self.assertIn("CARACTERES", p["bloque"].upper())
        self.assertTrue(p["avisos"])

    def test_lo_que_cabe_NO_se_marca_recortado(self):
        # El lado contrario: avisar de un recorte que no hubo enseña a ignorar
        # los avisos.
        p = preparar([_uno("corto.txt", "una\ndos\ntres")], ventana=16384)
        self.assertEqual(p["resumen"][0]["estado"], "entero")
        self.assertEqual(p["avisos"], [])

    def test_el_presupuesto_se_reparte_entre_todos(self):
        # Con el presupuesto entero para el primero, el tercero se quedaba
        # fuera y el modelo ni se enteraba de que existía.
        tres = [_uno(f"a{i}.txt", self._grande(500)) for i in range(3)]
        p = preparar(tres, ventana=8192)
        self.assertEqual(len(p["resumen"]), 3)
        for r in p["resumen"]:
            with self.subTest(r["nombre"]):
                self.assertIn(r["nombre"], p["bloque"])

    def test_el_presupuesto_sale_de_la_ventana(self):
        self.assertGreater(presupuesto(32768), presupuesto(8192))
        self.assertEqual(presupuesto(32768), int(32768 * PARTE_DE_LA_VENTANA))

    def test_una_ventana_desconocida_no_deja_el_presupuesto_en_cero(self):
        self.assertGreaterEqual(presupuesto(0), TOKENS_MINIMOS)
        self.assertGreaterEqual(presupuesto(None), TOKENS_MINIMOS)


class LasImagenes(unittest.TestCase):

    def _img(self):
        return {"nombre": "captura.png", "tipo": "image/png",
                "tamano": 4096, "datos": PNG}

    def test_sin_vision_SE_DICE_y_no_se_manda(self):
        p = preparar([self._img()], ventana=16384, ve_imagenes=False)
        self.assertEqual(p["imagenes"], [], "se mandó a un modelo que no ve")
        self.assertEqual(p["resumen"][0]["estado"], "sin_vision")
        self.assertTrue(p["avisos"])
        # Y el modelo tiene que saberlo, o contesta sobre una imagen que no vio.
        self.assertIn("no puedes verla", p["bloque"].lower())

    def test_con_vision_se_manda_sin_la_cabecera_data(self):
        p = preparar([self._img()], ventana=16384, ve_imagenes=True)
        self.assertEqual(len(p["imagenes"]), 1)
        self.assertFalse(p["imagenes"][0].startswith("data:"),
                         "Ollama quiere el base64 pelado")
        self.assertEqual(p["resumen"][0]["estado"], "imagen")

    def test_se_reconocen_por_extension_y_por_tipo(self):
        self.assertTrue(es_imagen("foto.JPG"))
        self.assertTrue(es_imagen("sin_extension", "image/webp"))
        self.assertFalse(es_imagen("notas.txt", "text/plain"))

    def test_limpia_base64_rechaza_lo_que_no_lo_es(self):
        self.assertTrue(limpia_base64(PNG))
        self.assertEqual(limpia_base64("esto no es base64 !!"), "")


class NadaTumbaElMensaje(unittest.TestCase):
    """Un adjunto raro no puede costarle a Alfa lo que había escrito."""

    def test_un_binario_se_menciona_pero_no_se_manda(self):
        p = preparar([{"nombre": "violeta.exe", "tamano": 4_500_000,
                       "texto": "MZ\x90\x00"}], ventana=16384)
        self.assertEqual(p["resumen"][0]["estado"], "binario")
        self.assertNotIn("MZ\x90", p["bloque"])
        self.assertIn("violeta.exe", p["bloque"])

    def test_un_binario_disfrazado_de_texto_se_detecta(self):
        # Un .docx leído con FileReader viene lleno de caracteres de
        # sustitución. Mandarlo serían miles de tokens de ruido.
        p = preparar([_uno("doc.dat", "�" * 500)], ventana=16384)
        self.assertEqual(p["resumen"][0]["estado"], "binario")

    def test_un_adjunto_sin_texto_ni_datos_no_revienta(self):
        p = preparar([{"nombre": "raro.txt"}], ventana=16384)
        self.assertEqual(p["resumen"][0]["estado"], "ilegible")
        self.assertTrue(p["avisos"])

    def test_basura_en_la_lista_se_ignora(self):
        p = preparar([None, "texto suelto", 42, _uno("ok.txt", "hola")],
                     ventana=16384)
        self.assertEqual(len(p["resumen"]), 1)
        self.assertIn("hola", p["bloque"])

    def test_none_y_lista_vacia(self):
        for caso in (None, []):
            with self.subTest(caso=caso):
                p = preparar(caso, ventana=16384)
                self.assertEqual(p["bloque"], "")
                self.assertEqual(p["imagenes"], [])


class ElAgenteLosAcepta(unittest.TestCase):
    """La costura: que `chat` y `chat_stream` los reciban de verdad."""

    def test_las_dos_firmas_tienen_adjuntos(self):
        import inspect
        from core.agent import VioletaAgent
        for metodo in ("chat", "chat_stream"):
            with self.subTest(metodo):
                firma = inspect.signature(getattr(VioletaAgent, metodo))
                self.assertIn("adjuntos", firma.parameters,
                              f"{metodo} no acepta adjuntos: el botón vuelve "
                              f"a ser decoración")

    def test_el_endpoint_del_chat_los_declara(self):
        import server
        self.assertIn("adjuntos", server.ChatRequest.model_fields)


if __name__ == "__main__":
    unittest.main()
