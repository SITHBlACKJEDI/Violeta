"""Que lo que Violeta dice de sí misma sea lo que hay en el repo. Siempre.

La noche del 6 de septiembre de 2026, Violeta recomendó nueve dependencias
nuevas cuando la regla es cinco, dibujó una estructura de carpetas que no es la
suya y propuso trece botones que ya tenía. No mentía a propósito: nada le decía
qué es.

`core/autoconocimiento.py` se lo dice, leyéndolo del código. Estas pruebas
existen para que **ficha y realidad no se puedan separar**: cada una compara lo
que la ficha afirma con la fuente de la que debería salir. Si alguien añade un
botón y la ficha no lo cuenta, esto falla. Si alguien mete una dependencia y la
ficha sigue diciendo cinco, esto falla.

Y una prueba de presupuesto: la ficha corta va en cada prompt del chat, y un
prompt no puede engordar en silencio.
"""
import re
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import autoconocimiento as auto  # noqa: E402


class TestLaFichaEsLaRealidad(unittest.TestCase):

    def test_las_dependencias_son_las_de_requirements(self):
        lineas = [l.split("#")[0].strip() for l in
                  (RAIZ / "requirements.txt").read_text(encoding="utf-8").splitlines()]
        esperadas = [re.split(r"[<>=!~\[; ]", l, 1)[0].lower() for l in lineas if l]
        self.assertEqual(auto.dependencias(), esperadas)

    # LAS DEPENDENCIAS, UNA POR UNA Y NO CONTADAS.
    #
    # Esto comprobaba `len(...) == 5`, y el 16 de septiembre de 2026 se rompió
    # al entrar `firecrawl-anydoc` — que estaba decidida, medida y justificada
    # en SPEC §2.7. La prueba hizo su trabajo: avisó.
    #
    # Pero al arreglarla salió que el número era la guardia equivocada. Con un
    # `len()`, quitar `aiohttp` y meter `pandas` pasa desapercibido, y eso es
    # exactamente lo que la regla existe para impedir. La lista nombrada caza
    # las dos cosas: que entre una nueva Y que se cambie una por otra.
    #
    # Si mañana entra una séptima, esta prueba falla, y falla bien: obliga a
    # escribir su motivo aquí y en el SPEC antes de seguir.
    # 17 DE OCTUBRE DE 2026: fuera `aiohttp`, al preparar la copia para Marc.
    # Estaba en `requirements.txt` y NO LA IMPORTABA NI UN SOLO `.py` —ni la
    # pedía nadie como dependencia transitiva—: una descarga que le exigíamos
    # al usuario a cambio de nada. La caza una prueba nueva, en
    # `tests/test_se_puede_clonar.py`, que exige que cada línea de
    # requirements se importe en alguna parte.
    PERMITIDAS = ["fastapi", "uvicorn", "requests", "pydantic",
                  "firecrawl-anydoc"]

    def test_LAS_DEPENDENCIAS_SON_EXACTAMENTE_ESTAS(self):
        """La regla 7 del SPEC, y el fallo exacto de aquella noche."""
        self.assertEqual(auto.dependencias(), self.PERMITIDAS)

    def test_y_la_ficha_dice_cuantas_son_sin_que_nadie_las_cuente(self):
        # El número sale de `requirements.txt`, no de una constante: una ficha
        # escrita a mano envejece el día que cambia el archivo, que es justo
        # contra lo que existe este módulo entero.
        self.assertIn(f"{len(self.PERMITIDAS)} dependencias y ni una más",
                      auto.ficha_corta())

    def test_las_vistas_son_las_del_html(self):
        html = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")
        en_html = sorted(set(re.findall(r'data-vista="([a-z]+)"', html)))
        self.assertEqual(auto.vistas(), en_html)
        self.assertIn("chat", en_html)

    def test_los_botones_se_cuentan_todos(self):
        html = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(len(auto.botones()), html.count("<button"))

    def test_los_botones_llevan_rotulo_legible(self):
        """Un botón que solo tiene un icono tampoco lo entiende el usuario.
        Que aquí salga como «(sin rótulo)» es la mitad de arreglarlo; pero
        hoy no debería haber ninguno."""
        sin = [b for b in auto.botones() if b["rotulo"] == "(sin rótulo)"]
        self.assertEqual(sin, [], f"botones sin título ni texto: {[b['id'] for b in sin]}")

    def test_el_contador_no_forma_parte_del_nombre(self):
        """'Biblioteca 0' no es un botón: es Biblioteca con su contador al lado."""
        rotulos = {b["id"]: b["rotulo"] for b in auto.botones()}
        self.assertEqual(rotulos.get("btn-biblioteca"), "Biblioteca")
        self.assertEqual(rotulos.get("btn-tablero"), "Tablero")

    def test_los_endpoints_son_los_de_server(self):
        src = (RAIZ / "server.py").read_text(encoding="utf-8")
        decorados = len(re.findall(r'^@app\.(get|post|put|delete|patch)\(', src, re.M))
        self.assertEqual(len(auto.endpoints()), decorados)
        rutas = {e["ruta"] for e in auto.endpoints()}
        self.assertIn("/api/health", rutas)
        self.assertIn("/api/laboratorio", rutas)

    def test_las_herramientas_son_las_del_bloque_del_modelo(self):
        from core.agent_mode import build_tools_block
        en_bloque = re.findall(r"^  - ([a-z_]+)\(", build_tools_block(str(RAIZ)), re.M)
        self.assertEqual(auto.herramientas(), en_bloque)

    def test_LA_HERRAMIENTA_DE_MIRARSE_ESTA_ENTRE_LAS_HERRAMIENTAS(self):
        """Si no llega al bloque que lee el modelo, no existe."""
        self.assertIn("violeta_que_tengo", auto.herramientas())

    def test_las_reglas_son_las_nueve_del_spec(self):
        r = auto.reglas()
        self.assertEqual(len(r), 9)
        self.assertEqual(r[0], "Local primero")
        # La regla 7 se renombro el 16-sep al entrar la sexta dependencia.
        # Se comprueba que SIGUE SIENDO la de las dependencias, no su texto
        # exacto: atar una prueba a la redaccion de una regla la rompe en cada
        # mejora de redaccion sin que nada funcione peor.
        self.assertIn("dependencias", r[6].lower())
        for x in r:
            self.assertFalse(x.endswith("."), f"punto final de más: {x!r}")

    def test_la_estructura_es_la_real_y_no_la_inventada(self):
        e = auto.estructura()
        for carpeta in ("core/", "backends/", "ui/", "tests/"):
            self.assertIn(carpeta, e)
        # Lo que se inventó aquella noche. Si algún día existe de verdad, se
        # cambia la prueba; hoy es la señal de que describe otra aplicación.
        for inventada in ("models/", "tools/", "planner/", "safety/"):
            self.assertNotIn(inventada, e)


class TestElPresupuesto(unittest.TestCase):
    """La ficha corta va en CADA prompt del chat."""

    def test_la_ficha_corta_cabe_en_el_prompt(self):
        f = auto.ficha_corta()
        self.assertLess(len(f), 1600, f"~{len(f)//4} tokens: se está comiendo el prompt")
        self.assertGreater(len(f), 400, "demasiado corta para decir algo")

    def test_la_ficha_corta_se_cachea(self):
        import time
        auto.refrescar()
        auto.ficha_corta()
        t = time.perf_counter()
        for _ in range(50):
            auto.ficha_corta()
        self.assertLess(time.perf_counter() - t, 0.05,
                        "cincuenta lecturas cacheadas no pueden costar más de 50 ms")

    def test_la_ficha_nombra_la_herramienta_de_detalle(self):
        self.assertIn("violeta_que_tengo", auto.ficha_corta())


class TestConsultar(unittest.TestCase):

    def test_cada_tema_devuelve_algo(self):
        for tema in auto.TEMAS:
            self.assertTrue(auto.consultar(tema).strip(), tema)

    def test_un_tema_que_no_existe_lo_dice_y_lista_los_que_hay(self):
        r = auto.consultar("marcianos")
        self.assertIn("No conozco", r)
        for tema in auto.TEMAS:
            self.assertIn(tema, r)

    def test_todo_incluye_las_reglas_y_las_dependencias(self):
        t = auto.consultar("todo")
        # El numero sale del archivo: si entra una septima, cambia solo.
        self.assertRegex(t, r"DEPENDENCIAS \(\d+\):")
        self.assertIn("dependencias", t.lower())
        self.assertIn("violeta_que_tengo", t)   # aparece en HERRAMIENTAS


class TestLaHerramienta(unittest.TestCase):

    def test_esta_registrada(self):
        from core.herramientas import buscar, propias  # noqa: F401
        h = buscar("violeta_que_tengo")
        self.assertIsNotNone(h)
        self.assertFalse(h.pide_permiso, "mirarse no rompe nada")

    def test_ejecuta_y_devuelve_el_detalle(self):
        from core.herramientas import buscar
        h = buscar("violeta_que_tengo")
        r = h.ejecutar({"tema": "reglas"}, str(RAIZ))
        self.assertTrue(r["success"])
        self.assertIn("dependencias", r["detalle"].lower())

    def test_un_tema_malo_falla_sin_lanzar(self):
        from core.herramientas import buscar
        r = buscar("violeta_que_tengo").ejecutar({"tema": "x"}, str(RAIZ))
        self.assertFalse(r["success"])
        self.assertIn("Tema desconocido", r["error"])

    def test_el_prompt_del_chat_lleva_la_ficha(self):
        from core.prompts import build_system_prompt
        p = build_system_prompt(include_tools=False, include_agent=False)
        self.assertIn("QUÉ ERES", p)
        self.assertRegex(p, r"\d+ dependencias y ni una m")

    def test_la_ficha_va_ANTES_de_la_personalidad(self):
        """Lo estático delante de lo variable, para que llama.cpp lo cachee."""
        from core.prompts import build_system_prompt
        p = build_system_prompt(personality_context="[[PERSONALIDAD]]",
                                include_tools=False, include_agent=False)
        self.assertLess(p.index("QUÉ ERES"), p.index("[[PERSONALIDAD]]"))


if __name__ == "__main__":
    unittest.main(verbosity=2)


class PiezasDeLaInterfaz(unittest.TestCase):
    """La mitad de lo que Violeta hace hoy lo dibuja JavaScript.

    El parser de `index.html` no ve nada de eso: el tablero por columnas, las
    pestañas de la biblioteca y el explorador de archivos no ponen ni un
    `<button>` en el HTML. Violeta contestaba «tengo 4 vistas y 68 botones» sin
    saber que tiene un explorador de disco. La regla 4 del SPEC es «no
    inventa», y no saber lo que uno tiene es la manera más fácil de romperla.
    """

    def test_estan_todos_los_modulos_que_hay_en_disco(self):
        from core import autoconocimiento as a
        en_disco = sorted(p.name for p in (a.RAIZ / "ui" / "js").glob("*.js"))
        nombrados = sorted(x["archivo"] for x in a.piezas())
        self.assertEqual(en_disco, nombrados,
                         "la lista de piezas no sale del disco")

    def test_cada_pieza_trae_su_titulo_de_su_propia_cabecera(self):
        from core import autoconocimiento as a
        for pieza in a.piezas():
            with self.subTest(pieza["archivo"]):
                self.assertNotEqual(pieza["titulo"], "(sin cabecera)",
                                    "un módulo sin cabecera no se sabe qué hace")
                # Ni barras de adorno ni restos de comentario.
                self.assertNotRegex(pieza["titulo"], r"^[=\-_*/]+$")
                self.assertFalse(pieza["titulo"].startswith("//"))

    def test_violeta_sabe_que_tiene_un_explorador_de_archivos(self):
        # Lo pidió Alfa el 7 de septiembre y es justo lo que el parser de HTML
        # no puede ver. Si esto se cae, Violeta volvió a no saber que lo tiene.
        from core import autoconocimiento as a
        texto = a.consultar("piezas")
        self.assertIn("archivos.js", texto)
        self.assertIn("DISCO", texto.upper())

    def test_la_ficha_corta_las_menciona_sin_listarlas(self):
        # En la ficha va el número, no los quince títulos: la ficha viaja en
        # CADA mensaje y son ~260 tokens los que puede costar.
        from core import autoconocimiento as a
        ficha = a.ficha_corta()
        self.assertIn("piezas de interfaz", ficha)
        self.assertNotIn("promptiador.js", ficha)
