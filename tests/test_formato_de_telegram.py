"""Lo que Violeta escribe se LEE en el movil, no sale en crudo.

ALFA, 16 de octubre de 2026: «revisa como esta formateando en telegram si lo
esta haciendo de la forma indicada... creo que por contexto o por alguna cosa
no es capaz de poner el .md completo creo que lo corta».

Lo mire con su captura delante. No lo cortaba: lo mandaba SIN FORMATO.
`sendMessage` iba sin `parse_mode`, asi que en su telefono salia esto:

    **INDICE.md - 67 lineas**
    | **Orientarte en 30 segundos** | [LEEME_PRIMERO.md](LEEME_PRIMERO.md) |

Asteriscos a la vista, enlaces con los corchetes a cuestas y tablas
desarmadas en lineas sueltas. Parece cortado porque es ilegible, no porque
falte texto.

POR QUE HTML Y NO MARKDOWN. Telegram tiene los dos. El de Markdown se rompe
con un solo `*` o `_` suelto en el texto --y el modelo escribe rutas con
guiones bajos todo el rato--, y cuando se rompe Telegram devuelve 400 y el
mensaje NO LLEGA. En HTML se escapa primero todo y luego se meten las
etiquetas: el escape lo controlamos nosotros, no el modelo.

Y AUN ASI, SI TELEGRAM LO RECHAZA SE MANDA EN CRUDO. Un mensaje feo se lee;
uno que no llega, no. Esa es la regla de la casa.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.canales.formato import para_telegram, partir  # noqa: E402


class LO_QUE_TELEGRAM_SI_ENTIENDE(unittest.TestCase):

    def test_la_negrita_se_convierte(self):
        self.assertIn("<b>INDICE.md</b>", para_telegram("**INDICE.md**"))

    def test_los_titulos_tambien_son_negrita(self):
        """Telegram no tiene encabezados. Sin esto sale «# Indice»."""
        self.assertIn("<b>Índice</b>", para_telegram("# Índice"))

    def test_el_codigo_corto(self):
        self.assertIn("<code>run.py</code>", para_telegram("`run.py`"))

    def test_el_bloque_de_codigo(self):
        r = para_telegram("```python\nprint(1)\n```")

        self.assertIn("<pre>", r)
        self.assertIn("print(1)", r)
        self.assertNotIn("```", r)


class LO_QUE_TELEGRAM_NO_TIENE(unittest.TestCase):

    def test_las_tablas_se_deshacen_en_lineas(self):
        """Esto es lo que le salia ilegible: una tabla de markdown en un
        movil son barras verticales y nada mas."""
        tabla = ("| Léelo para | Documento |\n"
                 "|---|---|\n"
                 "| Orientarte | LEEME.md |")
        r = para_telegram(tabla)

        self.assertNotIn("|---|", r)
        self.assertIn("Orientarte", r)
        self.assertIn("LEEME.md", r)

    def test_el_enlace_no_arrastra_los_corchetes(self):
        r = para_telegram("[LEEME_PRIMERO.md](LEEME_PRIMERO.md)")

        self.assertNotIn("](", r)
        self.assertIn("LEEME_PRIMERO.md", r)

    def test_un_enlace_de_VERDAD_se_puede_pinchar(self):
        r = para_telegram("[la guia](https://ejemplo.com/x)")

        self.assertIn('href="https://ejemplo.com/x"', r)

    def test_pero_uno_que_no_es_http_NO_se_vuelve_enlace(self):
        """`javascript:` y compañia no entran en un href. Y un nombre de
        archivo tampoco es una direccion."""
        r = para_telegram("[pincha](javascript:alert(1))")

        self.assertNotIn("href", r)


class NADA_DE_LO_QUE_ESCRIBE_EL_MODELO_ROMPE_EL_HTML(unittest.TestCase):
    """El escape va PRIMERO y lo controlamos nosotros. Si no, un `<` en el
    texto se lleva por delante el mensaje entero."""

    def test_los_signos_de_html_se_escapan(self):
        r = para_telegram("si a < b && b > c")

        self.assertNotIn("< b", r)
        self.assertIn("&lt;", r)
        self.assertIn("&gt;", r)
        self.assertIn("&amp;", r)

    def test_una_etiqueta_escrita_por_el_modelo_no_se_ejecuta(self):
        r = para_telegram("mira esto: <b>no soy negrita</b>")

        self.assertIn("&lt;b&gt;", r)

    def test_y_dentro_de_un_bloque_de_codigo_tambien(self):
        r = para_telegram("```\n<script>x</script>\n```")

        self.assertNotIn("<script>", r)


class PARTIR_SIN_ROMPER_EL_CODIGO(unittest.TestCase):
    """Telegram corta en 4096. Partir un bloque de codigo por la mitad deja
    la segunda parte sin su marca, y entonces si parece que falta texto."""

    def test_lo_corto_no_se_parte(self):
        self.assertEqual(partir("hola", tope=100), ["hola"])

    def test_lo_largo_se_parte_en_trozos_que_caben(self):
        trozos = partir("linea\n" * 400, tope=500)

        self.assertGreater(len(trozos), 1)
        for t in trozos:
            self.assertLessEqual(len(t), 500)

    def test_un_bloque_PRE_partido_se_cierra_y_se_vuelve_a_abrir(self):
        dentro = "x" * 900
        trozos = partir(f"<pre>{dentro}</pre>", tope=400)

        for t in trozos:
            self.assertEqual(t.count("<pre>"), t.count("</pre>"),
                             "un trozo se queda con el <pre> sin cerrar y "
                             "Telegram devuelve 400: el mensaje no llega")

    def test_no_se_pierde_ni_un_caracter(self):
        texto = "\n".join(f"linea numero {i}" for i in range(200))
        junto = "".join(partir(texto, tope=300)).replace("\n", "")

        self.assertEqual(junto.replace(" ", ""), texto.replace("\n", "").replace(" ", ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)


class EL_CANAL_LO_USA(unittest.TestCase):
    """Van dieciseis veces la pieza construida y sin enchufar."""

    def setUp(self):
        import os, shutil, tempfile
        from core.canales import telegram
        self.telegram = telegram
        self.tmp = Path(tempfile.mkdtemp(prefix="violeta_fmt_"))
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = str(self.tmp)
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.addCleanup(lambda: os.environ.__setitem__("VIOLETA_DATA_DIR", self._antes)
                        if self._antes else os.environ.pop("VIOLETA_DATA_DIR", None))
        telegram.guardar({"token": "x", "permitidos": [7]})
        self.canal = telegram.Telegram()

    def enviar(self, texto, rechaza_html=False):
        from unittest.mock import patch
        self.mandados = []

        def post(url, **kw):
            cuerpo = kw.get("json") or {}
            self.mandados.append(cuerpo)
            malo = rechaza_html and cuerpo.get("parse_mode")
            return type("R", (), {"status_code": 400 if malo else 200,
                                  "json": lambda s: {}})()

        with patch.object(self.telegram.requests, "post", side_effect=post):
            self.canal.responder(7, texto)
        return self.mandados

    def test_sale_con_formato(self):
        m = self.enviar("**hola**")[0]

        self.assertEqual(m.get("parse_mode"), "HTML")
        self.assertIn("<b>hola</b>", m["text"])

    def test_y_si_telegram_lo_RECHAZA_se_manda_en_crudo(self):
        """Un mensaje feo se lee; uno que no llega, no."""
        m = self.enviar("**hola**", rechaza_html=True)

        self.assertEqual(len(m), 2, "lo rechazo y no reintento: Alfa se quedo "
                                    "sin el mensaje")
        self.assertIsNone(m[1].get("parse_mode"))
        self.assertIn("hola", m[1]["text"])
        self.assertNotIn("<b>", m[1]["text"])
