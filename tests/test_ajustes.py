# -*- coding: utf-8 -*-
"""Los techos son valores INICIALES del usuario, no límites del código.

Alfa, 17 de septiembre de 2026: «no quiero limitar el pensamiento y la
inteligencia del modelo, quiero que quede eso muy claro… ponemos valores
predeterminados con fines de construcción y pruebas, pero no significa que
sean valores fijos que no se puedan cambiar».

LO QUE PASÓ ANTES. El 16 de septiembre puse el techo de razonamiento del chat
en 500 tokens, escrito a fuego en `core/agent.py`, para curar un cuelgue de
nueve minutos. El ensayo de campo lo midió después: la mediana de razonamiento
era EXACTAMENTE 500 —todos los turnos tocaban el techo— y al tocarlo se le
volvía a preguntar sin pensar. Alfa lo notó antes que yo: «contesta muy
básica». Un número que nadie puede cambiar sin editar código es un límite,
aunque se llame techo.

DOS COSAS DISTINTAS, Y CONVIENE NO MEZCLARLAS:

  · El PRESUPUESTO DEL SERVIDOR (`reasoning-budget` en el preset de llama.cpp).
    Al agotarlo, el servidor inyecta un mensaje y cierra la etiqueta de
    pensar: el modelo CONTESTA con lo que ya razonó. Es la palanca buena.
    Va por modelo y entra al reiniciar el motor.
  · Los TECHOS DEL CLIENTE (chat / agente), que cortan el socket y repreguntan
    sin pensar. Se quedan como red de seguridad —por si el servidor no corta,
    o para Ollama, que no tiene la bandera— pero por encima del presupuesto,
    donde no estorban.

Todo con `0` = sin límite. Es una opción legítima del usuario, no un error.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="vioajust_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir
        self.addCleanup(self._restaurar)

    def _restaurar(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        shutil.rmtree(self.dir, ignore_errors=True)


class LosPredeterminados(Base):

    def test_son_GENEROSOS_no_los_500_de_ayer(self):
        from core import ajustes
        p = ajustes.predeterminados()
        self.assertGreaterEqual(p["techo_chat"], 4000)
        self.assertGreaterEqual(p["techo_agente"], p["techo_chat"])
        self.assertGreaterEqual(p["presupuesto"], 2048)

    def test_los_techos_del_cliente_van_POR_ENCIMA_del_presupuesto(self):
        # Si el cliente cortara antes que el servidor, el servidor no serviria
        # de nada y volveriamos a tirar el razonamiento.
        from core import ajustes
        p = ajustes.predeterminados()
        self.assertGreater(p["techo_chat"], p["presupuesto"])

    def test_sin_archivo_se_leen_los_predeterminados(self):
        from core import ajustes
        self.assertEqual(ajustes.leer(), ajustes.predeterminados())

    def test_cada_ajuste_lleva_su_EXPLICACION(self):
        # Alfa: «que tenga instrucciones las configuraciones». Un numero sin
        # explicacion en un panel de configuracion es un numero que nadie toca
        # o que alguien rompe.
        from core import ajustes
        for clave, ficha in ajustes.FICHAS.items():
            self.assertTrue(ficha.get("nombre"), clave)
            self.assertGreater(len(ficha.get("explica", "")), 60, clave)


class GuardarYLeer(Base):

    def test_guardar_uno_deja_los_demas(self):
        from core import ajustes
        r = ajustes.guardar(techo_chat=9000)
        self.assertTrue(r["success"], r)
        d = ajustes.leer()
        self.assertEqual(d["techo_chat"], 9000)
        self.assertEqual(d["techo_agente"], ajustes.predeterminados()["techo_agente"])

    def test_sobrevive_a_un_reinicio(self):
        from core import ajustes
        ajustes.guardar(presupuesto=6000)
        import importlib
        importlib.reload(ajustes)
        self.assertEqual(ajustes.leer()["presupuesto"], 6000)

    def test_CERO_es_sin_limite_y_se_acepta(self):
        # «No quiero limitar el pensamiento». Cero es una eleccion, no un fallo.
        from core import ajustes
        self.assertTrue(ajustes.guardar(techo_chat=0, presupuesto=0)["success"])
        self.assertEqual(ajustes.leer()["techo_chat"], 0)

    def test_un_negativo_o_una_letra_NO_entra(self):
        from core import ajustes
        self.assertFalse(ajustes.guardar(techo_chat=-5)["success"])
        self.assertFalse(ajustes.guardar(techo_chat="mucho")["success"])
        self.assertEqual(ajustes.leer()["techo_chat"],
                         ajustes.predeterminados()["techo_chat"])

    def test_una_clave_desconocida_NO_entra(self):
        from core import ajustes
        r = ajustes.guardar(lo_que_sea=3)
        self.assertFalse(r["success"])

    def test_restablecer_vuelve_a_los_predeterminados(self):
        from core import ajustes
        ajustes.guardar(techo_chat=1)
        ajustes.restablecer()
        self.assertEqual(ajustes.leer(), ajustes.predeterminados())

    def test_un_archivo_roto_NO_deja_a_violeta_sin_techos(self):
        from core import ajustes
        Path(self.dir, ajustes.ARCHIVO_NOMBRE).write_text("{esto no es json", encoding="utf-8")
        self.assertEqual(ajustes.leer(), ajustes.predeterminados())


class ElTechoQueUsaElChatSaleDeAqui(Base):

    def test_el_chat_lee_el_techo_de_los_ajustes(self):
        # Antes era una constante. Si sigue siendo una constante, este archivo
        # entero es decoracion.
        from core import ajustes
        ajustes.guardar(techo_chat=7777)
        from core import agent
        self.assertEqual(agent.techo_chat(), 7777)

    def test_cero_en_el_chat_significa_SIN_CORTE(self):
        from core import ajustes
        ajustes.guardar(techo_chat=0)
        from core import agent
        # Lo que se le pasa al backend con cero: un techo que no llega nunca.
        self.assertGreaterEqual(agent.techo_chat(), 10 ** 6)


INI = """; comentario de cabecera que NO se puede perder
[ornith-1.5-35b]
; el modelo bueno
model = C:/x/Ornith.gguf
ctx-size = 32768
flash-attn = on

[otro]
ctx-size = 4096
"""


class EscribirUnaBanderaEnElPreset(unittest.TestCase):
    """`fijar_contexto` sabia escribir UNA clave. Hace falta la misma cosa para
    `reasoning-budget` y su mensaje, sin perder los comentarios del INI."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="vioini_")
        self.ini = Path(self.dir) / "presets.ini"
        self.ini.write_text(INI, encoding="utf-8")
        self.addCleanup(shutil.rmtree, self.dir, True)
        from core import motores
        self.motores = motores
        self.parche = mock.patch.object(
            motores, "_config",
            lambda: {"llamacpp": {"args": ["--models-preset", str(self.ini)]}})
        self.parche.start()
        self.addCleanup(self.parche.stop)

    def test_añade_una_clave_que_no_estaba_DENTRO_de_su_seccion(self):
        r = self.motores.fijar_bandera("ornith-1.5-35b", "reasoning-budget", 4096)
        self.assertTrue(r["success"], r)
        t = self.ini.read_text(encoding="utf-8")
        i_sec = t.index("[ornith-1.5-35b]")
        i_otro = t.index("[otro]")
        i_clave = t.index("reasoning-budget = 4096")
        self.assertTrue(i_sec < i_clave < i_otro, "cayo en otra seccion")

    def test_cambia_una_que_ya_estaba(self):
        self.motores.fijar_bandera("ornith-1.5-35b", "ctx-size", 131072)
        t = self.ini.read_text(encoding="utf-8")
        self.assertIn("ctx-size = 131072", t)
        self.assertNotIn("ctx-size = 32768", t)
        self.assertIn("ctx-size = 4096", t, "toco la otra seccion")

    def test_NO_pierde_ni_un_comentario(self):
        self.motores.fijar_bandera("ornith-1.5-35b", "reasoning-budget", 4096)
        t = self.ini.read_text(encoding="utf-8")
        self.assertIn("; comentario de cabecera que NO se puede perder", t)
        self.assertIn("; el modelo bueno", t)

    def test_un_texto_con_espacios_se_escribe_tal_cual(self):
        r = self.motores.fijar_bandera("ornith-1.5-35b", "reasoning-budget-message",
                                       "Concluyo y respondo ahora.")
        self.assertTrue(r["success"], r)
        self.assertIn("reasoning-budget-message = Concluyo y respondo ahora.",
                      self.ini.read_text(encoding="utf-8"))

    def test_un_modelo_que_no_existe_lo_dice(self):
        self.assertFalse(self.motores.fijar_bandera("nadie", "ctx-size", 1)["success"])

    def test_fijar_contexto_sigue_funcionando_igual(self):
        r = self.motores.fijar_contexto("ornith-1.5-35b", 65536)
        self.assertTrue(r["success"])
        self.assertEqual(r["antes"], 32768)
        self.assertEqual(r["ahora"], 65536)
        self.assertIn("ctx-size = 65536", self.ini.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
