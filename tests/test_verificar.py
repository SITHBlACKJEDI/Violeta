"""El crítico de Violeta: que «hecho» signifique hecho.

SPEC §6 pedía «verificación que EJECUTA, no que lee», y explicaba por qué: el
CustomTkinter que Violeta declaró «100% funcional» y que no abría, porque solo
comprobó que compilara. El 2 de septiembre de 2026 volvió a pasar con el Snake:
carpeta vacía y un «¡ya está!» encima.

Esto es el Gauntlet Loop de Matt Shumer metido dentro del bucle del agente, con
una pieza y una ronda porque hay un solo GPU: dos capas que no dependen de lo
que el constructor opine de su trabajo.

  1. Mecánica, sin modelo: ¿existe el archivo que dijo escribir? ¿compila el
     .py? ¿parsea el .json? ¿el .html está bien formado y su JS pasa
     `node --check`?
  2. Un crítico con CONTEXTO LIMPIO: otra llamada al modelo que recibe la
     instrucción, los archivos y los veredictos mecánicos, y NUNCA el
     historial del constructor. Lo que más se prueba aquí es eso: que el
     crítico no vea las razones de quien construyó.

Nada de esto puede tumbar una tarea. Un crítico que se cae y deja al agente
mudo es peor que no tener crítico: se prueba que siempre devuelve algo.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import verificar  # noqa: E402

HAY_NODE = shutil.which("node") is not None


class Sandbox(unittest.TestCase):
    """Un directorio dentro del sandbox real (C:/AI) para escribir artefactos."""

    def setUp(self):
        base = Path("C:/AI") if Path("C:/AI").is_dir() else Path(tempfile.gettempdir())
        self.dir = Path(tempfile.mkdtemp(prefix="violeta_verif_", dir=str(base)))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def escribir(self, nombre, contenido):
        p = self.dir / nombre
        p.write_text(contenido, encoding="utf-8")
        return str(p)


class TestArtefactosEscritos(unittest.TestCase):

    def test_saca_los_paths_de_fs_write_y_fs_edit_sin_repetir(self):
        h = [
            {"action": "fs_list", "args": {"path": "C:/AI"}},
            {"action": "fs_write", "args": {"path": "C:/AI/x/a.py", "content": "1"}},
            {"action": "fs_edit", "args": {"path": "C:/AI/x/a.py"}},
            {"action": "fs_write", "args": {"path": "C:/AI/x/b.html"}},
            {"action": "responder", "args": {"mensaje": "listo"}},
        ]
        self.assertEqual(verificar.artefactos_escritos(h, "C:/AI"),
                         ["C:/AI/x/a.py", "C:/AI/x/b.html"])

    def test_un_path_relativo_se_resuelve_contra_el_cwd(self):
        h = [{"action": "fs_write", "args": {"path": "juego.html"}}]
        self.assertEqual(verificar.artefactos_escritos(h, "C:/AI/proyecto"),
                         ["C:/AI/proyecto/juego.html"])

    def test_sin_escrituras_no_hay_nada_que_verificar(self):
        h = [{"action": "fs_read", "args": {"path": "C:/AI/x"}}]
        self.assertEqual(verificar.artefactos_escritos(h, "C:/AI"), [])
        self.assertEqual(verificar.artefactos_escritos([], "C:/AI"), [])
        self.assertEqual(verificar.artefactos_escritos(None, "C:/AI"), [])


class TestComprobacionMecanica(Sandbox):

    def test_python_que_compila(self):
        r = verificar.comprobar([self.escribir("ok.py", "x = 1\nprint(x)\n")], str(self.dir))
        self.assertTrue(r[0]["ok"], r[0])
        self.assertEqual(r[0]["tipo"], "python")

    def test_python_roto_dice_la_linea(self):
        """Un «no compila» sin línea obliga a abrir el archivo a buscarla.

        La primera versión de esta prueba asumía que `def f(:` fallaba en la
        línea 2 y lo comprobaba con un truco. Python lo reporta en la 1, donde
        está el paréntesis, y tiene razón. Lo que hay que exigir no es UNA
        línea concreta que yo adivine: es que haya línea.
        """
        r = verificar.comprobar([self.escribir("mal.py", "def f(:\n    pass\n")], str(self.dir))
        self.assertFalse(r[0]["ok"])
        self.assertRegex(r[0]["detalle"], r"línea \d+")
        self.assertIn("no compila", r[0]["detalle"])

    def test_json_bueno_y_json_roto(self):
        bueno = self.escribir("a.json", '{"a": 1}')
        roto = self.escribir("b.json", '{"a": 1,}')
        r = verificar.comprobar([bueno, roto], str(self.dir))
        self.assertTrue(r[0]["ok"])
        self.assertFalse(r[1]["ok"])

    def test_html_bien_formado(self):
        html = "<!DOCTYPE html><html><head><title>x</title></head><body><p>hola</p></body></html>"
        r = verificar.comprobar([self.escribir("ok.html", html)], str(self.dir))
        self.assertTrue(r[0]["ok"], r[0])

    def test_html_sin_cerrar_el_body_no_pasa(self):
        html = "<html><body><div>hola</div>"
        r = verificar.comprobar([self.escribir("mal.html", html)], str(self.dir))
        self.assertFalse(r[0]["ok"])
        self.assertIn("body", r[0]["detalle"].lower())

    @unittest.skipUnless(HAY_NODE, "sin node no se comprueba el JS")
    def test_html_con_javascript_roto_no_pasa(self):
        """El Snake que no abre suele ser un JS con un paréntesis de menos.
        Compilar el HTML no lo pilla; `node --check` sí."""
        html = "<html><body><script>function f( { }</script></body></html>"
        r = verificar.comprobar([self.escribir("js_mal.html", html)], str(self.dir))
        self.assertFalse(r[0]["ok"], r[0])
        self.assertIn("javascript", r[0]["detalle"].lower())

    @unittest.skipUnless(HAY_NODE, "sin node no se comprueba el JS")
    def test_html_con_javascript_bueno_pasa(self):
        html = "<html><body><canvas></canvas><script>const x = 1; function f(){ return x; }</script></body></html>"
        r = verificar.comprobar([self.escribir("js_ok.html", html)], str(self.dir))
        self.assertTrue(r[0]["ok"], r[0])

    def test_un_archivo_que_no_existe_ES_UN_FALLO(self):
        """El más importante. El 2 de septiembre el modelo dijo que escribió
        el Snake y la carpeta estaba vacía. "No existe" no es "sin
        comprobación": es la mentira exacta que hay que cazar."""
        r = verificar.comprobar([str(self.dir / "fantasma.py")], str(self.dir))
        self.assertIs(r[0]["ok"], False)
        self.assertIn("no existe", r[0]["detalle"].lower())

    def test_un_md_no_tiene_comprobacion_y_lo_dice(self):
        r = verificar.comprobar([self.escribir("notas.md", "# hola")], str(self.dir))
        self.assertIsNone(r[0]["ok"])
        self.assertIn("sin comprobaci", r[0]["detalle"].lower())

    def test_fuera_del_sandbox_no_se_abre(self):
        """El verificador lee archivos. Leer fuera del sandbox es tan
        prohibido como escribir fuera."""
        r = verificar.comprobar(["C:/Windows/System32/drivers/etc/hosts"], str(self.dir))
        self.assertIsNone(r[0]["ok"])
        self.assertIn("sandbox", r[0]["detalle"].lower())

    def test_nunca_lanza(self):
        r = verificar.comprobar([None, "", 123, str(self.dir / "x" / "y.py")], str(self.dir))
        self.assertEqual(len(r), 4)


class RouterFalso:
    """Un router que devuelve lo que se le diga y guarda lo que se le pidió."""

    def __init__(self, respuesta):
        self.respuesta = respuesta
        self.prompts = []
        self.active_model = "falso"

    def generate(self, prompt, system="", temperature=0.7, grammar=None):
        self.prompts.append((prompt, system))
        if isinstance(self.respuesta, Exception):
            raise self.respuesta
        return {"success": True, "content": self.respuesta}


class TestElCritico(Sandbox):

    def comprobaciones(self):
        return verificar.comprobar([self.escribir("a.py", "print(1)\n")], str(self.dir))

    def test_parsea_un_veredicto_bien_formado(self):
        r = RouterFalso('{"cumple": false, "hueco": "falta el canvas", "motivo": "no hay <canvas>"}')
        v = verificar.criticar("haz un juego", self.comprobaciones(), r)
        self.assertIs(v["cumple"], False)
        self.assertEqual(v["hueco"], "falta el canvas")

    def test_parsea_aunque_venga_envuelto_en_texto(self):
        r = RouterFalso('Claro. ```json\n{"cumple": true, "hueco": "", "motivo": "ok"}\n```')
        v = verificar.criticar("x", self.comprobaciones(), r)
        self.assertIs(v["cumple"], True)

    def test_si_no_contesta_en_formato_no_inventa(self):
        r = RouterFalso("Pues yo creo que está bastante bien.")
        v = verificar.criticar("x", self.comprobaciones(), r)
        self.assertIsNone(v["cumple"])
        self.assertTrue(v["hueco"])

    def test_si_el_modelo_falla_no_lanza(self):
        v = verificar.criticar("x", self.comprobaciones(), RouterFalso(RuntimeError("boom")))
        self.assertIsNone(v["cumple"])
        self.assertIn("boom", v["hueco"])

    def test_EL_CRITICO_NO_VE_LAS_RAZONES_DEL_CONSTRUCTOR(self):
        """La regla entera del Gauntlet Loop en una prueba.

        `criticar()` recibe la instrucción y las comprobaciones. NO recibe el
        historial, y su firma no tiene por dónde pasárselo. Aquí se comprueba
        que lo que le llega al modelo son los archivos y los veredictos, y
        nada que suene a "el constructor decidió que...".
        """
        r = RouterFalso('{"cumple": true, "hueco": "", "motivo": ""}')
        verificar.criticar("haz a.py que imprima 1", self.comprobaciones(), r)
        prompt, system = r.prompts[0]
        self.assertIn("a.py", prompt)
        self.assertIn("haz a.py que imprima 1", prompt)
        for prohibido in ("Paso 1", "PASOS EJECUTADOS", "thinking", "plan"):
            self.assertNotIn(prohibido, prompt)
            self.assertNotIn(prohibido, system)

    def test_le_enseña_el_contenido_real_no_un_resumen(self):
        """Inspecciona la cosa, no un resumen: el crítico tiene que ver el
        código de verdad, recortado pero de verdad."""
        r = RouterFalso('{"cumple": true, "hueco": "", "motivo": ""}')
        verificar.criticar("x", self.comprobaciones(), r)
        self.assertIn("print(1)", r.prompts[0][0])

    def test_un_fallo_mecanico_se_le_dice_al_critico(self):
        roto = verificar.comprobar([self.escribir("mal.py", "def (:\n")], str(self.dir))
        r = RouterFalso('{"cumple": false, "hueco": "no compila", "motivo": ""}')
        verificar.criticar("x", roto, r)
        self.assertIn("NO", r.prompts[0][0])   # el veredicto mecánico, en mayúsculas

    def test_sin_comprobaciones_no_llama_al_modelo(self):
        r = RouterFalso('{"cumple": true}')
        v = verificar.criticar("x", [], r)
        self.assertEqual(r.prompts, [])
        self.assertIsNone(v["cumple"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
