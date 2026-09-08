"""Escribir la ventana de contexto a mano, y que el motor se entere.

Alfa, 7 de septiembre de 2026: «recuerda implementar lo de poder escoger la
longitud de contexto... tanto poderlo ingresar en numero manualmente como tres
botones... informame con cuanto contexto esta funcionando cada modelo que cargo
digamos de ollama o de llama .cpp... como hago para configurarlo?».

Lo que se prueba aquí es lo que puede salir mal de verdad:

  - Que manden los dos a la vez. Un nivel guardado y un número guardado darían
    un panel que marca «Media» mientras el motor sirve otra cosa. Es el fallo
    que el crítico ya encontró una vez y no se repite: guardar uno borra el
    otro.
  - Que se recorte en silencio. Un campo que acepta 500 y guarda 2.048 sin
    decir nada es peor que uno que se niega: el usuario cree que tiene 500.
  - Que el número se guarde y el motor arranque con el viejo. En llama.cpp la
    ventana vive en el `ctx-size` del preset. Sin escribir ahí, el campo
    parece funcionar y no hace nada.
  - Que al escribir el preset se pierdan sus comentarios. Ese archivo lleva
    cuarenta líneas explicando por qué la caché va a q8_0 y qué pasó el día
    que hubo `no-mmap`. `configparser` las borra todas al volcar, así que aquí
    se edita la línea y punto.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

_TEMP = tempfile.mkdtemp(prefix="violeta_ctxmano_")
os.environ["VIOLETA_DATA_DIR"] = _TEMP

from core import ficha  # noqa: E402

ficha.ARCHIVO = Path(_TEMP) / "fichas.json"

MODELO = "modelo-de-prueba"


class VentanaAMano(unittest.TestCase):

    def setUp(self):
        ficha.guardar(MODELO, {})

    def test_el_numero_escrito_manda_sobre_los_tres_niveles(self):
        ficha.elegir_nivel(MODELO, "basica")
        ficha.elegir_tokens(MODELO, 24576)
        self.assertEqual(ficha.ventana(MODELO), 24576,
                         "un nivel viejo se comió el número escrito")

    def test_guardar_un_nivel_borra_el_numero(self):
        ficha.elegir_tokens(MODELO, 24576)
        ficha.elegir_nivel(MODELO, "basica")
        self.assertEqual(ficha.manual(MODELO), 0,
                         "quedaron los dos guardados: el panel dirá una cosa "
                         "y el motor servirá otra")
        self.assertEqual(ficha.nivel_elegido(MODELO), "basica")

    def test_guardar_un_numero_borra_el_nivel(self):
        ficha.elegir_nivel(MODELO, "maxima")
        ficha.elegir_tokens(MODELO, 12288)
        self.assertIsNone(ficha.nivel_elegido(MODELO))
        self.assertEqual(ficha.manual(MODELO), 12288)

    def test_muy_poco_se_rechaza_Y_SE_DICE_POR_QUE(self):
        r = ficha.elegir_tokens(MODELO, 512)
        self.assertFalse(r["success"])
        # El motivo tiene que hablar del agente, que es la razón real del tope.
        self.assertIn("agente", r["error"].lower())
        self.assertEqual(ficha.manual(MODELO), 0, "se guardó un valor inválido")

    def test_un_numero_absurdo_se_rechaza(self):
        self.assertFalse(ficha.elegir_tokens(MODELO, 99_000_000)["success"])

    def test_lo_que_no_es_numero_no_revienta(self):
        r = ficha.elegir_tokens(MODELO, "muchos")
        self.assertFalse(r["success"])
        self.assertIn("muchos", r["error"])

    def test_pasarse_del_tope_declarado_avisa_pero_deja(self):
        # No es un error de Violeta: lo rechaza el motor al arrancar. Avisar
        # antes sale más barato que ver el servidor caerse dos minutos después.
        r = ficha.elegir_tokens(MODELO, 65536, tope=32768)
        self.assertTrue(r["success"])
        self.assertIn("32.768", r["aviso"])
        self.assertEqual(ficha.manual(MODELO), 65536)

    def test_hay_camino_de_vuelta(self):
        ficha.elegir_tokens(MODELO, 24576)
        ficha.soltar_eleccion(MODELO)
        self.assertEqual(ficha.manual(MODELO), 0)
        self.assertIsNone(ficha.nivel_elegido(MODELO))


class ElPresetDeLlamacpp(unittest.TestCase):
    """`fijar_contexto` escribe en el INI de verdad, así que aquí se usa una
    copia: una prueba no toca la configuración de Alfa."""

    def setUp(self):
        from core import motores
        self.motores = motores
        self.ini = Path(_TEMP) / "preset_de_prueba.ini"
        self.ini.write_text(
            "; UNA CABECERA QUE EXPLICA COSAS IMPORTANTES\n"
            "; y una segunda línea de comentario.\n"
            "\n"
            "[alfa-35b]\n"
            "; 20,2 GB. Este comentario tiene que sobrevivir.\n"
            "model = C:/algo/alfa.gguf\n"
            "ctx-size = 32768\n"
            "n-cpu-moe = 36\n"
            "\n"
            "[beta-9b]\n"
            "model = C:/algo/beta.gguf\n"
            "ctx-size = 8192\n",
            encoding="utf-8")
        self._config_real = motores._config
        motores._config = lambda: {
            "llamacpp": {"args": ["--models-preset", str(self.ini)]}}

    def tearDown(self):
        self.motores._config = self._config_real

    def test_cambia_su_linea_y_solo_su_linea(self):
        antes = self.ini.read_text(encoding="utf-8").splitlines()
        r = self.motores.fijar_contexto("alfa-35b", 16384)
        self.assertTrue(r["success"], r.get("error"))
        self.assertEqual(r["antes"], 32768)
        self.assertEqual(r["ahora"], 16384)
        despues = self.ini.read_text(encoding="utf-8").splitlines()
        distintas = [(a, b) for a, b in zip(antes, despues) if a != b]
        self.assertEqual(len(distintas), 1, f"cambió más de una línea: {distintas}")
        self.assertEqual(len(antes), len(despues))

    def test_los_comentarios_sobreviven(self):
        self.motores.fijar_contexto("alfa-35b", 16384)
        texto = self.ini.read_text(encoding="utf-8")
        self.assertIn("UNA CABECERA QUE EXPLICA COSAS IMPORTANTES", texto)
        self.assertIn("Este comentario tiene que sobrevivir", texto)

    def test_no_toca_la_seccion_de_al_lado(self):
        self.motores.fijar_contexto("alfa-35b", 16384)
        self.assertEqual(self.motores.contexto_declarado("beta-9b"), 8192)

    def test_un_modelo_que_no_esta_no_escribe_nada(self):
        antes = self.ini.read_text(encoding="utf-8")
        r = self.motores.fijar_contexto("no-existe", 4096)
        self.assertFalse(r["success"])
        self.assertEqual(self.ini.read_text(encoding="utf-8"), antes)

    def test_lo_escrito_es_lo_que_se_lee_luego(self):
        # El bucle completo: se escribe y `contexto_declarado` lo ve. Sin esto,
        # el número podría quedar en un formato que el lector no entiende.
        self.motores.fijar_contexto("alfa-35b", 20480)
        self.assertEqual(self.motores.contexto_declarado("alfa-35b"), 20480)


if __name__ == "__main__":
    unittest.main()
