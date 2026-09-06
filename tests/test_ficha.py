"""La ficha de un modelo: cuánta ventana le cabe AQUÍ y qué cuesta.

El fallo de fondo que motiva todo esto, medido el 2026-09-05: Ollama sirve
4.096 tokens por defecto, el system del agente son 2.853, y lo que sobra se
tira POR EL PRINCIPIO sin avisar. El agente se olvidaba de sus herramientas a
mitad de tarea.

Aquí no se prueba que mida bien —eso necesita una GPU y minutos— sino las
DECISIONES que se toman con lo medido, que es donde están los errores caros:
usar la ficha de otra máquina, quedarse corto para el agente, o volver al
4.096 por descuido.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

# El módulo lee VIOLETA_DATA_DIR al importarse: hay que ponerlo ANTES.
_TEMP = tempfile.mkdtemp(prefix="violeta_ficha_")
os.environ["VIOLETA_DATA_DIR"] = _TEMP

from core import ficha  # noqa: E402

ficha.ARCHIVO = Path(_TEMP) / "fichas.json"

HUELLA = "GPU DE PRUEBA, 8188 MiB | 32 GB RAM"

CURVA = [
    {"ctx": 4096,  "gb": 5.5, "donde": "100% GPU",        "tok_s": 43.6},
    {"ctx": 6144,  "gb": 5.6, "donde": "100% GPU",        "tok_s": 37.9},
    {"ctx": 8192,  "gb": 6.3, "donde": "12%/88% CPU/GPU", "tok_s": 30.5},
    {"ctx": 12288, "gb": 6.4, "donde": "14%/86% CPU/GPU", "tok_s": 26.6},
]


class BaseFicha(unittest.TestCase):

    def setUp(self):
        if ficha.ARCHIVO.exists():
            ficha.ARCHIVO.unlink()
        self.p = patch.object(ficha, "huella", lambda: HUELLA)
        self.p.start()

    def tearDown(self):
        self.p.stop()


class TestLaFichaEsDeUNAMAQUINA(BaseFicha):
    """El error de diseño que había que evitar antes de escribir nada.

    6.144 es la respuesta correcta para qwen3.5:9b en una 4060 Ti de 8 GB. En
    un portátil de 4 GB es una respuesta equivocada. Guardar esto por nombre
    de modelo sería mandarle a cada cliente los números de la máquina de Alfa.
    """

    def test_guarda_la_huella_con_lo_medido(self):
        ficha.guardar("m", {"ventana_chat": 6144})
        d = json.loads(ficha.ARCHIVO.read_text(encoding="utf-8"))
        self.assertEqual(d["huella"], HUELLA)

    def test_SI_LA_MAQUINA_CAMBIA_LO_MEDIDO_NO_VALE(self):
        ficha.guardar("m", {"ventana_chat": 6144})
        with patch.object(ficha, "huella", lambda: "otra tarjeta | 4 GB RAM"):
            self.assertEqual(ficha.fichas(), {})
            self.assertIsNone(ficha.de("m"))

    def test_al_medir_en_otra_maquina_no_se_mezclan(self):
        ficha.guardar("m", {"ventana_chat": 6144})
        with patch.object(ficha, "huella", lambda: "otra tarjeta | 4 GB RAM"):
            ficha.guardar("m", {"ventana_chat": 2048})
            self.assertEqual(ficha.de("m")["ventana_chat"], 2048)
        # y la de antes ya no está: la ficha vieja era de otra máquina
        self.assertEqual(ficha.fichas(), {})

    def test_un_archivo_ilegible_no_tumba_nada(self):
        ficha.ARCHIVO.write_text("{ esto no es json", encoding="utf-8")
        self.assertEqual(ficha.fichas(), {})
        self.assertEqual(ficha.ventana("m"), ficha.VENTANA_POR_DEFECTO)


class TestQueVentanaSePide(BaseFicha):

    def test_NUNCA_LOS_4096_DE_OLLAMA(self):
        """La regla que da sentido al módulo entero.

        Con 4.096, el system del agente (2.853 tokens) se come el 70% y deja
        1.243 para la memoria, la tarea, cada resultado de herramienta y la
        respuesta. Ningún camino puede acabar devolviendo ese número.
        """
        casos = [ficha.ventana("desconocido"),
                 ficha.ventana("desconocido", declarada=262144),
                 ficha.ventana("desconocido", declarada=262144, agente=True)]
        for v in casos:
            self.assertGreater(v, 4096, "4.096 no le cabe ni al system")

    def test_lo_que_declara_el_modelo_no_es_lo_que_cabe(self):
        """qwen3.5 declara 262.144. El KV cache de eso no entra en ninguna
        tarjeta de consumo: la cifra es de la arquitectura, no de la máquina."""
        self.assertLessEqual(ficha.ventana("x", declarada=262144),
                             ficha.VENTANA_MAXIMA_A_CIEGAS)

    def test_un_modelo_pequeño_no_se_infla(self):
        self.assertEqual(ficha.ventana("x", declarada=2048), 2048)

    def test_lo_medido_manda_sobre_lo_declarado(self):
        ficha.guardar("m", {"ventana_chat": 6144, "ventana_agente": 12288})
        self.assertEqual(ficha.ventana("m", declarada=262144), 6144)

    def test_EL_CHAT_Y_EL_AGENTE_NO_QUIEREN_LO_MISMO(self):
        """El chat quiere velocidad; el agente, sitio.

        Un solo número no puede servir a los dos: 6.144 va a 37,9 tok/s pero
        no le cabe un archivo, y 12.288 le cabe pero va a 26,6.
        """
        ficha.guardar("m", {"ventana_chat": 6144, "ventana_agente": 12288})
        self.assertEqual(ficha.ventana("m"), 6144)
        self.assertEqual(ficha.ventana("m", agente=True), 12288)


# La curva de un modelo que NO CABE ENTERO NUNCA: qwen3-coder:30b son 19 GB
# en una tarjeta de 8. Medido el 2026-09-06 en la maquina de Alfa: subirle la
# ventana no le cuesta NADA, porque ya esta repartido con la CPU.
CURVA_GRANDE = [
    {"ctx": 4096,  "gb": 19.0, "donde": "67%/33% CPU/GPU", "tok_s": 22.3},
    {"ctx": 8192,  "gb": 19.0, "donde": "68%/32% CPU/GPU", "tok_s": 21.3},
    {"ctx": 12288, "gb": 20.0, "donde": "69%/31% CPU/GPU", "tok_s": 22.4},
]


class TestLaVentanaDelChat(unittest.TestCase):
    """La regla mira lo que CUESTA, no donde corre.

    La primera version decia «la mayor que quepa entera en la GPU» y se rompio
    con el primer modelo grande: a uno que nunca cabe entero le asignaba 4.096,
    justo el numero roto que este modulo existe para evitar.
    """

    def test_paga_un_poco_de_velocidad_por_bastante_ventana(self):
        """37,9 de 43,6 tok/s es un 87%: no se nota, y son 2.048 tokens mas."""
        self.assertEqual(ficha._ventana_para_chat(CURVA), 6144)

    def test_no_paga_MUCHA_velocidad_por_ventana(self):
        """8.192 baja a 30,5 tok/s (70%). Eso ya se nota escribiendo."""
        self.assertLess(ficha._ventana_para_chat(CURVA), 8192)

    def test_UN_MODELO_QUE_NUNCA_CABE_NO_SE_QUEDA_EN_4096(self):
        """El caso que rompio la regla anterior.

        qwen3-coder:30b corre al 67% en CPU con cualquier ventana y va igual
        de rapido en las tres. Cobrarle 4.096 por no caber en la GPU era
        castigarlo por algo que no le cuesta nada.
        """
        self.assertEqual(ficha._ventana_para_chat(CURVA_GRANDE), 12288)

    def test_sin_medidas_utiles_devuelve_el_valor_seguro(self):
        self.assertEqual(ficha._ventana_para_chat([]), ficha.VENTANA_POR_DEFECTO)
        self.assertEqual(ficha._ventana_para_chat([{"ctx": 4096, "error": "x"}]),
                         ficha.VENTANA_POR_DEFECTO)


class TestLaVentanaDelAgente(unittest.TestCase):
    """Al agente le tiene que caber su system MÁS un archivo entero."""

    def test_elige_el_escalon_donde_cabe_un_archivo(self):
        """Aunque para eso haya que repartir con la CPU.

        En la curva medida, 12.288 va a 26,6 tok/s frente a los 43,6 de 4.096.
        Es la mitad de rápido y es la única de las dos que termina la tarea.
        """
        self.assertEqual(ficha._ventana_para_agente(CURVA, 6144), 12288)

    def test_no_se_queda_en_el_ultimo_que_iba_entero_en_gpu(self):
        v = ficha._ventana_para_agente(CURVA, 6144)
        self.assertGreater(v, 6144)
        self.assertGreaterEqual(v, ficha.TOKENS_DE_UN_ARCHIVO * 2,
                                "num_predict se recorta a la mitad de la ventana")

    def test_si_la_maquina_no_da_para_tanto_coge_el_mayor_que_aguanto(self):
        """Una tarjeta pequeña no puede con 12.288. Se le da lo máximo que se
        comprobó que aguanta, no un número inventado."""
        corta = CURVA[:2]
        self.assertEqual(ficha._ventana_para_agente(corta, 6144), 6144)

    def test_los_escalones_que_fallaron_no_cuentan(self):
        rota = CURVA[:2] + [{"ctx": 8192, "error": "OutOfMemory"}]
        self.assertEqual(ficha._ventana_para_agente(rota, 6144), 6144)


class TestElBackendLaUsa(unittest.TestCase):
    """De nada sirve medir si luego no se manda."""

    def test_la_peticion_lleva_num_ctx(self):
        from backends.ollama_backend import _cuerpo
        o = _cuerpo("m", "p", "s", 0.7, stream=False)["options"]
        self.assertIn("num_ctx", o)
        self.assertGreater(o["num_ctx"], 4096)

    def test_NUNCA_SE_PIDE_MAS_SALIDA_QUE_VENTANA(self):
        """El fallo del Snake, en una línea de aritmética.

        El techo del agente se subió a 8.192 el 2026-09-02 para que cupiera un
        archivo. La ventana eran 4.096. Se le estaba pidiendo al modelo que
        escribiera el doble de lo que le cabía.
        """
        from backends.ollama_backend import opciones
        for agente in (False, True):
            o = opciones(0.5, agente=agente, modelo="cualquiera")
            self.assertLessEqual(o["num_predict"], o["num_ctx"])

    def test_sin_modelo_no_se_inventa_una_ventana(self):
        """`opciones()` se llama desde sitios que no saben el modelo. Ahí es
        mejor no mandar `num_ctx` que mandar el de otro."""
        from backends.ollama_backend import opciones
        self.assertNotIn("num_ctx", opciones(0.5))


if __name__ == "__main__":
    unittest.main(verbosity=2)
