"""El selector de longitud de contexto: básica · media · máxima.

Alfa lo pidió dos veces el 6 de septiembre de 2026, la segunda insistiendo:
«recuerda el botón de selector de longitud de contexto es importante para
diversas tareas».

Lo que se prueba aquí no es que salgan tres números, sino que salgan tres
números QUE SIRVAN, y esa es toda la diferencia entre este selector y el de
cualquier otra aplicación:

  - Son distintos entre sí. Dos opciones iguales no son un selector.
  - Vienen de lo MEDIDO en esta máquina cuando hay medida.
  - Nunca ofrecen los 4.096 de Ollama, con los que el agente no cabe ni en su
    propio system (2.853 tokens).
  - Cuando no hay medida, usan una ventana que ya se sabe que funciona antes
    que una suposición.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

_TEMP = tempfile.mkdtemp(prefix="violeta_niveles_")
os.environ["VIOLETA_DATA_DIR"] = _TEMP

from core import ficha  # noqa: E402

ficha.ARCHIVO = Path(_TEMP) / "fichas.json"

HUELLA = "GPU DE PRUEBA | 32 GB RAM"

# La curva real de qwen3.5:9b, medida el 2026-09-06.
CURVA = [
    {"ctx": 4096,  "gb": 5.5, "donde": "100% GPU",        "tok_s": 43.6},
    {"ctx": 6144,  "gb": 5.6, "donde": "100% GPU",        "tok_s": 37.9},
    {"ctx": 8192,  "gb": 6.3, "donde": "12%/88% CPU/GPU", "tok_s": 30.5},
    {"ctx": 12288, "gb": 6.4, "donde": "14%/86% CPU/GPU", "tok_s": 26.6},
]
# La de qwen3-coder:30b, que rompió la primera versión de la regla.
CURVA_PLANA = [
    {"ctx": 4096,  "gb": 19.0, "donde": "67%/33% CPU/GPU", "tok_s": 22.3},
    {"ctx": 8192,  "gb": 19.0, "donde": "68%/32% CPU/GPU", "tok_s": 21.3},
    {"ctx": 12288, "gb": 20.0, "donde": "69%/31% CPU/GPU", "tok_s": 22.4},
]


class BaseNiveles(unittest.TestCase):

    def setUp(self):
        if ficha.ARCHIVO.exists():
            ficha.ARCHIVO.unlink()
        self.p = patch.object(ficha, "huella", lambda: HUELLA)
        self.p.start()

    def tearDown(self):
        self.p.stop()


class TestLosTresSonDistintos(BaseNiveles):

    def test_con_una_curva_normal(self):
        ficha.guardar("m", {"curva": CURVA, "ventana_chat": 6144})
        n = ficha.niveles("m")
        self.assertEqual(len(set(n.values())), 3, n)
        self.assertLess(n["basica"], n["media"])
        self.assertLess(n["media"], n["maxima"])

    def test_CON_LA_CURVA_QUE_ROMPIO_LA_REGLA(self):
        """qwen3-coder:30b va igual de rápido a 4k que a 12k —ya está
        repartido con la CPU— así que su «ventana rápida» ES la mayor que se
        midió. La primera versión daba media = máxima = 12.288: dos opciones
        idénticas, o sea un botón que no hace nada."""
        ficha.guardar("m", {"curva": CURVA_PLANA, "ventana_chat": 12288})
        n = ficha.niveles("m")
        self.assertEqual(len(set(n.values())), 3, n)
        self.assertEqual(n["basica"], 4096)
        self.assertEqual(n["media"], 8192)
        self.assertEqual(n["maxima"], 12288)

    def test_sin_medida_ninguna(self):
        n = ficha.niveles("nuevo", declarada=262144)
        self.assertEqual(len(set(n.values())), 3, n)

    def test_con_una_ventana_que_ya_se_sabe_que_funciona(self):
        """En llama.cpp el `ctx-size` del preset es una ventana con la que el
        servidor YA arrancó. No hay que ser prudente con un número cumplido:
        el máximo es ese, no el techo de las suposiciones."""
        n = ficha.niveles("nuevo", probada=32768)
        self.assertEqual(n["maxima"], 32768)
        self.assertGreater(n["maxima"], ficha.VENTANA_MAXIMA_A_CIEGAS)


class TestNuncaLos4096DeOllama(BaseNiveles):
    """La regla que da sentido al módulo: el system del agente son 2.853
    tokens, el 70% de 4.096. Con esa ventana no cabe la tarea."""

    def test_el_maximo_siempre_deja_sitio_al_agente(self):
        casos = [
            ficha.niveles("x"),
            ficha.niveles("x", declarada=262144),
            ficha.niveles("x", probada=32768),
        ]
        for n in casos:
            self.assertGreater(n["maxima"], 2853 * 2, n)


class TestElNivelSeGuardaYMANDA(BaseNiveles):

    def test_sin_elegir_no_hay_nivel(self):
        """Devolvía 'media' por defecto, y el selector lo pintaba como si
        alguien lo hubiera elegido mientras el botón decía otro número. Lo que
        no se eligió no está elegido: es None, y lo que está en vigor lo dice
        la API aparte."""
        self.assertIsNone(ficha.nivel_elegido("m"))

    def test_se_guarda_y_se_lee(self):
        ficha.guardar("m", {"curva": CURVA, "ventana_chat": 6144})
        r = ficha.elegir_nivel("m", "maxima")
        self.assertTrue(r["success"])
        self.assertEqual(ficha.nivel_elegido("m"), "maxima")
        self.assertEqual(r["tokens"], 12288)

    def test_un_nivel_inventado_se_rechaza(self):
        r = ficha.elegir_nivel("m", "gigante")
        self.assertFalse(r["success"])

    def test_ELEGIR_MANDA_SOBRE_LO_QUE_YO_CALCULE(self):
        """`ventana()` decide sola cuando nadie ha elegido: el chat quiere
        velocidad, el agente sitio. Pero si Alfa elige, se acabó la discusión:
        él sabe qué tarea tiene delante y yo no."""
        ficha.guardar("m", {"curva": CURVA, "ventana_chat": 6144,
                            "ventana_agente": 12288})
        self.assertEqual(ficha.ventana("m"), 6144)
        ficha.elegir_nivel("m", "basica")
        self.assertEqual(ficha.ventana("m"), 4096)
        self.assertEqual(ficha.ventana("m", agente=True), 4096)

    def test_guardar_el_nivel_no_borra_la_curva(self):
        ficha.guardar("m", {"curva": CURVA, "ventana_chat": 6144})
        ficha.elegir_nivel("m", "maxima")
        self.assertEqual(len(ficha.de("m")["curva"]), 4)


class TestElLaboratorioLoCuenta(unittest.TestCase):
    """La vista del laboratorio existe para separar lo medido de lo supuesto.
    Si mezcla las dos cosas, no sirve para nada."""

    def test_separa_lo_medido_de_lo_que_falta_por_medir(self):
        import server
        d = server.laboratorio()
        self.assertIn("huella", d)
        self.assertIsInstance(d["medidos"], list)
        self.assertIsInstance(d["sin_medir"], list)
        # Un modelo no puede estar en las dos listas.
        medidos = {m["modelo"] for m in d["medidos"]}
        self.assertEqual(medidos & set(d["sin_medir"]), set())

    def test_cada_ficha_trae_su_curva_y_sus_niveles(self):
        import server
        for m in server.laboratorio()["medidos"]:
            self.assertIn("curva", m)
            self.assertIn("niveles", m)
            self.assertEqual(len(m["niveles"]), 3)

    def test_dice_como_medir_lo_que_falta(self):
        """Un panel que dice "esto no está medido" y no dice cómo medirlo
        deja al usuario mirando un problema sin salida."""
        import server
        self.assertIn("medir_modelo.py", server.laboratorio()["como_medir"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
