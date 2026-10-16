"""Con qué modelo abre Violeta cuando nadie ha elegido todavía.

ALFA, 16 de octubre de 2026, al encender Telegram: «el predeterminado inicial
con el que inicie siempre la aplicación de momento será el ornith con
llama.cpp hasta que demostremos otra cosa. El ollama cloud déjalo para cuando
yo lo seleccione en el selector, y si quiero algún modelo local de ollama yo lo
seleccionaré».

Tres reglas, y las tres son suyas:

1. El arranque es llama.cpp. No Ollama.
2. El modelo es el que él declare, no el primero que haya en la lista. Sus
   presets tienen `qwen3.6-35b-a3b` escrito arriba del todo, así que «el
   primero» le daba un modelo que no es el que quiere.
3. La nube y los modelos locales de Ollama son ELECCIÓN SUYA, nunca un
   respaldo al que Violeta se cae sola.

Y una regla vieja del proyecto que esto NO puede romper, del 6 de septiembre:
la preferencia vive en `data/motores.json`, que es de Alfa; el código no opina
qué modelo es el bueno. Por eso `arranque` es una clave declarada y no una
constante en `cerebro.py` --que es exactamente como se coló `qwen3-coder:30b`
y costó una tarde averiguar de dónde salía--.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import cerebro, motores  # noqa: E402

# Como los presets de Alfa: qwen3.6 primero, ornith despues. Si «el primero»
# bastara, esta prueba no distinguiria nada.
DECLARADOS = {"qwen3.6-35b-a3b": "llamacpp", "ornith-1.5-35b": "llamacpp",
              "qwen3.8-distill": "llamacpp"}

CONFIG = {"llamacpp": {"nombre": "llama.cpp", "arranque": "ornith-1.5-35b",
                       "puerto": 8080}}

SIN_ARCHIVO = Path("no_existe_este_archivo.json")


class Base(unittest.TestCase):

    def setUp(self):
        cerebro._ULTIMA = None          # la cache de 10 s no puede contaminar

    def tearDown(self):
        cerebro._ULTIMA = None

    def declarado(self, config=None, declarados=None):
        """Parchea lo que Alfa tiene declarado, sin tocar su disco.

        `is None` y no `or`: un diccionario VACIO es falso, asi que con `or`
        el caso «no hay nada declarado» recibia la configuracion de verdad y
        la prueba pasaba midiendo otra cosa.
        """
        c = CONFIG if config is None else config
        d = DECLARADOS if declarados is None else declarados
        return (patch.object(motores, "_config", lambda: c),
                patch.object(motores, "modelos_declarados", lambda: dict(d)))


class LO_QUE_DECLARA_ALFA_ES_LO_QUE_ARRANCA(Base):

    def test_gana_el_declarado_y_no_el_primero_de_la_lista(self):
        c, d = self.declarado()
        with c, d:
            self.assertEqual(motores.modelo_de_arranque(), "ornith-1.5-35b")

    def test_sin_declarar_nada_vale_el_primero(self):
        """Otra maquina, otro usuario: que haya un arranque razonable igual."""
        c, d = self.declarado(config={"llamacpp": {"nombre": "llama.cpp"}})
        with c, d:
            self.assertEqual(motores.modelo_de_arranque(), "qwen3.6-35b-a3b")

    def test_un_nombre_INVENTADO_no_deja_a_violeta_muda(self):
        """Un `arranque` que no sirve nadie es una errata, no una orden."""
        c, d = self.declarado(
            config={"llamacpp": {"arranque": "modelo-que-no-existe"}})
        with c, d:
            self.assertEqual(motores.modelo_de_arranque(), "qwen3.6-35b-a3b")

    def test_sin_nada_declarado_no_se_inventa_un_nombre(self):
        c, d = self.declarado(config={}, declarados={})
        with c, d:
            self.assertEqual(motores.modelo_de_arranque(), "")


class SIN_NADA_GUARDADO_ABRE_EN_EL_DECLARADO(Base):
    """`data/model_selections.json` no existe: instalacion nueva, o lo borro
    `limpiar.py`. Es el unico camino donde Violeta elige por su cuenta."""

    def activa(self, vivo=False, sirve=()):
        c, d = self.declarado()
        with c, d, \
             patch.object(cerebro, "_llamacpp_vivo", return_value=vivo), \
             patch.object(cerebro, "_modelos_vivos", return_value=list(sirve)), \
             patch.object(cerebro, "_ruta_seleccion", return_value=SIN_ARCHIVO), \
             patch.object(cerebro, "_mayor_de_ollama", return_value="algo:9b"):
            return cerebro.seleccion_activa()

    def test_el_agente_abre_en_el_declarado_con_el_motor_apagado(self):
        s = self.activa(vivo=False)

        self.assertEqual(s["agent_backend"], "llamacpp")
        self.assertEqual(s["agent_model"], "ornith-1.5-35b")

    def test_y_tambien_con_el_motor_VIVO_sirviendo_varios(self):
        """Vivo, el router lista los tres. `modelos[0]` daba qwen3.6."""
        s = self.activa(vivo=True, sirve=["qwen3.6-35b-a3b", "ornith-1.5-35b"])

        self.assertEqual(s["agent_model"], "ornith-1.5-35b")

    def test_EL_CHAT_NO_SE_CAE_A_OLLAMA(self):
        """Aqui estaba escrito a pelo `ollama_local` + `qwen3.5:9b`. Alfa abria
        Violeta recien instalada y el chat le salia en Ollama sin haberlo
        elegido, que es justo lo que pidio que no pasara."""
        s = self.activa(vivo=True, sirve=["qwen3.6-35b-a3b", "ornith-1.5-35b"])

        self.assertEqual(s["chat_backend"], "llamacpp")
        self.assertEqual(s["chat_model"], "ornith-1.5-35b")

    def test_los_dos_carriles_abren_EN_EL_MISMO(self):
        """Un runtime a la vez: 62 s contra 16 s, medido el 2 de septiembre.
        Abrir en dos modelos distintos paga esa cuenta desde el primer
        mensaje, y sin que nadie lo haya pedido."""
        s = self.activa(vivo=True, sirve=["ornith-1.5-35b"])

        self.assertEqual((s["chat_backend"], s["chat_model"]),
                         (s["agent_backend"], s["agent_model"]))

    def test_si_el_chat_SI_estaba_guardado_se_respeta(self):
        """Que el respaldo del agente no le pise una eleccion suya."""
        disco = Path(tempfile.mkdtemp(prefix="violeta_arranque_")) / "sel.json"
        disco.write_text(json.dumps(
            {"chat_backend": "ollama_local", "chat_model": "minimax-m3:cloud"}),
            encoding="utf-8")
        c, d = self.declarado()
        with c, d, \
             patch.object(cerebro, "_llamacpp_vivo", return_value=False), \
             patch.object(cerebro, "_ruta_seleccion", return_value=disco), \
             patch.object(cerebro, "par_valido",
                          side_effect=lambda b, m: b == "ollama_local"):
            s = cerebro.seleccion_activa()

        self.assertEqual(s["chat_model"], "minimax-m3:cloud")


class LA_NUBE_NO_ES_UN_RESPALDO(Base):
    """«El ollama cloud dejalo para cuando yo lo seleccione en el selector».

    Nunca se llega a la nube sin que Alfa la haya elegido: el respaldo es lo
    declarado en local, y punto.
    """

    def test_el_respaldo_del_chat_no_sale_a_internet(self):
        c, d = self.declarado()
        with c, d, \
             patch.object(cerebro, "par_valido", return_value=False), \
             patch.object(cerebro, "_mayor_de_ollama", return_value="algo:9b"):
            par = cerebro._arreglar_chat(
                {"chat_backend": "ollama_cloud",
                 "chat_model": "un-modelo-que-ya-no-existe"})

        self.assertEqual(par["chat_backend"], "llamacpp")
        self.assertEqual(par["chat_model"], "ornith-1.5-35b")
        self.assertTrue(par.get("chat_por_descarte"),
                        "le ha cambiado el modelo y no se lo ha dicho")


class LO_QUE_ALFA_TIENE_DE_VERDAD_EN_DISCO(unittest.TestCase):
    """La pieza construida y sin enchufar, catorce veces ya.

    Las de arriba parchean la configuracion. Esta mira la SUYA: de nada sirve
    que el mecanismo funcione si su `data/motores.json` no declara nada y
    Violeta sigue abriendo en qwen3.6.
    """

    def test_su_motores_json_declara_el_arranque(self):
        if not motores.ARCHIVO_MOTORES.is_file():
            self.skipTest("maquina sin data/motores.json (no se versiona)")
        config = json.loads(
            motores.ARCHIVO_MOTORES.read_text(encoding="utf-8"))
        arranques = [v.get("arranque") for v in config.values()
                     if isinstance(v, dict) and v.get("arranque")]

        self.assertTrue(arranques,
                        "ningun motor declara `arranque`: Violeta abrira en "
                        "el primer preset del INI, que no es lo que se pidio")
        declarados = motores.modelos_declarados()
        for a in arranques:
            self.assertIn(a, declarados,
                          f"declara arrancar en «{a}» y no lo sirve nadie")


if __name__ == "__main__":
    unittest.main(verbosity=2)
