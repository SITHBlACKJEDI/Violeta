"""«Muéstrame el archivo» enseña EL ARCHIVO. No una idea de lo que contiene.

LO QUE PIDIÓ ALFA — 13 de octubre de 2026, y tenía razón entera:

    «si le pido un archivo no me está mostrando el archivo, me está mostrando
     miles de otras posibilidades y tablas comparativas... si le digo muéstrame
     el archivo .md debería mostrarme el contenido exacto y literal, no dar
     interpretaciones. El humano abriría el explorador de Windows, ubica el
     archivo, le da abrir con Visual Studio Code y lo observa. La idea es que
     Violeta le dé una linda salida para todo ese trabajo rápidamente.»

LA CAUSA NO ERA EL FORMATO: era que el contenido pasaba por la BOCA del
modelo. `fs_read` se lo entrega al modelo y el modelo lo reescribe token a
token para enseñárselo. Y un modelo que reescribe, resume — no por
desobediencia, sino porque es lo que hace un modelo. Pedirle «sé literal»
ayuda un poco y falla siempre que el fichero sea grande.

Además cuesta una fortuna: 26 KB reescritos a 28 tok/s son minutos, para algo
que el disco ya tiene listo.

LA IDEA QUE LO RESUELVE: **que el modelo decida QUÉ enseñar y Violeta lo pegue
sin tocarlo.** El modelo recibe un acuse de recibo --«enseñado, 464 líneas»--
y nunca el contenido. **No puede parafrasear lo que no ha visto.** Es una
garantía estructural, no una instrucción que se obedece a ratos.

Son DOS herramientas porque son dos trabajos:

    fs_read      para que el modelo TRABAJE con el fichero  -> va al modelo
    fs_mostrar   para que Alfa lo VEA                       -> va a la pantalla
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.herramientas.archivos import FsMostrar

CUERPO = "# Titulo\n\nUn parrafo.\n\n- uno\n- dos\n"


class BaseMostrar(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="violeta_mostrar_"))
        self.md = self.dir / "NOTAS.md"
        self.md.write_text(CUERPO, encoding="utf-8")
        # El sandbox no deja leer fuera de las carpetas de Alfa, y hace bien:
        # tiene sus propias pruebas. Aqui estorba, porque lo que se mide es
        # como se ENSEÑA un fichero, no si se puede abrir.
        self._sandbox = patch("core.filesystem.is_path_allowed", return_value=True)
        self._sandbox.start()
        self.addCleanup(self._sandbox.stop)

    def mostrar(self, ruta=None):
        return {"result": FsMostrar().ejecutar(
            {"path": str(ruta or self.md)}, str(self.dir))}


class EL_MODELO_NO_VE_EL_CONTENIDO(BaseMostrar):
    """La garantía estructural. Todo lo demás cuelga de esto."""

    def test_lo_que_recibe_el_modelo_NO_lleva_el_fichero(self):
        visto = FsMostrar().para_modelo(self.mostrar())

        self.assertNotIn("Un parrafo", visto,
                         "el contenido llega al modelo: podra parafrasearlo")
        self.assertNotIn("# Titulo", visto)

    def test_pero_sabe_QUE_se_enseño_y_cuanto(self):
        """Un acuse mudo le haria pensar que fallo y volver a intentarlo, que
        es el bucle que acabamos de quitar de `fs_read`."""
        visto = FsMostrar().para_modelo(self.mostrar()).lower()

        self.assertIn("notas.md", visto)
        self.assertIn("6", visto)        # las lineas que tiene

    def test_y_se_le_dice_que_NO_lo_repita(self):
        """Sin esto, el modelo «ayuda» reescribiendo de memoria lo que ya esta
        en pantalla, que es justo lo que veniamos a quitar."""
        visto = FsMostrar().para_modelo(self.mostrar()).lower()

        self.assertTrue("no " in visto and ("repit" in visto or "copies" in visto
                                            or "reescrib" in visto),
                        f"no se le dice que no lo repita: {visto}")


class LA_PANTALLA_SI_LO_RECIBE(BaseMostrar):

    def bloque(self):
        return self.mostrar()["result"].get("mostrar") or {}

    def test_el_resultado_trae_el_fichero_ENTERO_y_sin_tocar(self):
        self.assertEqual(self.bloque().get("contenido"), CUERPO)

    def test_con_su_nombre_para_la_cabecera(self):
        self.assertEqual(self.bloque().get("nombre"), "NOTAS.md")

    def test_y_su_ruta_completa(self):
        self.assertIn("NOTAS.md", self.bloque().get("ruta", ""))

    def test_dice_el_lenguaje_para_el_resaltado(self):
        self.assertEqual(self.bloque().get("lenguaje"), "markdown")

    def test_y_sabe_que_un_py_es_python(self):
        p = self.dir / "x.py"
        p.write_text("print(1)\n", encoding="utf-8")

        self.assertEqual(
            FsMostrar().ejecutar({"path": str(p)}, str(self.dir))["mostrar"]["lenguaje"],
            "python")

    def test_trae_las_cuentas_que_van_en_la_cabecera(self):
        b = self.bloque()

        self.assertEqual(b.get("lineas"), 6)
        self.assertGreater(b.get("bytes", 0), 0)


class LO_QUE_NO_SE_PUEDE_ENSEÑAR(BaseMostrar):

    def test_un_binario_no_se_vuelca_en_la_pantalla(self):
        p = self.dir / "x.png"
        p.write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(300))

        r = FsMostrar().ejecutar({"path": str(p)}, str(self.dir))

        self.assertFalse(r.get("mostrar"), "volcaria bytes crudos en el chat")
        self.assertIn("binario", FsMostrar().para_modelo({"result": r}).lower())

    def test_uno_que_no_existe_lo_dice(self):
        r = FsMostrar().ejecutar({"path": str(self.dir / "nada.md")}, str(self.dir))

        self.assertFalse(r.get("success"))

    def test_uno_ENORME_se_corta_y_se_DICE(self):
        """Un recorte callado es peor que no enseñar nada. Aqui ademas haria
        que Alfa se llevara media verdad creyendo que es entera."""
        p = self.dir / "gordo.md"
        p.write_text("linea de relleno\n" * 60000, encoding="utf-8")

        b = FsMostrar().ejecutar({"path": str(p)}, str(self.dir))["mostrar"]

        self.assertTrue(b.get("cortado"))
        self.assertEqual(b.get("lineas"), 60000, "tiene que decir el total REAL")
        self.assertLess(len(b.get("contenido", "")), 60000 * 17)


class EL_MODELO_SABE_CUANDO_USARLA(unittest.TestCase):
    """Se elige por el VERBO, y lo decide el modelo leyendo la frase de Alfa.
    La descripcion lleva SUS palabras, como ya hicimos con `fs_grep`."""

    def test_la_descripcion_usa_las_palabras_de_alfa(self):
        d = FsMostrar.descripcion.lower()

        for verbo in ("muestra", "enseña", "ver"):
            with self.subTest(verbo=verbo):
                self.assertIn(verbo, d)

    def test_y_dice_en_que_se_diferencia_de_fs_read(self):
        """Sin esto el modelo elige a cara o cruz entre dos herramientas que
        hacen lo mismo de nombre."""
        self.assertIn("fs_read", FsMostrar.descripcion)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class LLEGA_A_LA_PANTALLA_POR_LOS_DOS_CAMINOS(unittest.TestCase):
    """Que el contenido salga del bucle. Sin esto la herramienta funciona
    sola y no se ve nada, que es la pieza construida y no enchufada: van doce.

    Se reutiliza lo que YA funciona --el bloque con vallas, que el renderizador
    resalta y al que `copiar.js` le pone su boton-- en vez de inventar un
    camino nuevo para lo mismo.
    """

    def correr(self):
        from core.agent_mode import run_agent_loop
        import tempfile as _t
        d = Path(_t.mkdtemp(prefix="violeta_ver_"))
        (d / "NOTAS.md").write_text(CUERPO, encoding="utf-8")

        class Router:
            active_model = "falso"
            def __init__(self): self.active_backend = self
            def generate(self, prompt, system="", temperature=0.7, **kw):
                return {"success": True, "content": (
                    '{"thinking":"se lo enseño","plan":"mostrar","steps":'
                    '[{"action":"fs_mostrar","args":{"path":"%s"},'
                    '"reason":"quiere verlo"}]}' % str(d / "NOTAS.md").replace("\\", "/"))}

        with patch("core.filesystem.is_path_allowed", return_value=True):
            return run_agent_loop(instruction="muestrame NOTAS.md", router=Router(),
                                  cwd=str(d), max_steps=2, auto_confirm=True)

    def test_el_bucle_saca_lo_que_hay_que_enseñar(self):
        r = self.correr()

        self.assertTrue(r.get("mostrados"),
                        "la herramienta lo prepara y el bucle no lo saca: no se ve")

    def test_y_va_entero_y_sin_tocar(self):
        self.assertEqual(self.correr()["mostrados"][0]["contenido"], CUERPO)

    def test_el_chat_lo_pone_en_un_bloque_con_vallas(self):
        """Asi lo resalta el renderizador que ya existe y `copiar.js` le pone
        el boton de copiar sin tocar nada mas."""
        s = (Path(__file__).parent.parent / "core" / "agent.py").read_text(encoding="utf-8")

        self.assertIn("mostrados", s,
                      "el chat no recoge lo mostrado: en el chat no se vera")

    def test_y_el_terminal_del_agente_tambien(self):
        js = (Path(__file__).parent.parent / "ui" / "js" / "app.js").read_text(encoding="utf-8")

        self.assertIn("mostrar", js.lower())
        s = (Path(__file__).parent.parent / "core" / "agent_mode.py").read_text(encoding="utf-8")
        i = s.find('emitir("resultado"')
        self.assertIn("mostrar", s[i:i + 500],
                      "el evento no lleva el contenido: el terminal no puede pintarlo")
