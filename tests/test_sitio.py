# -*- coding: utf-8 -*-
"""Soltar el cerebro que no se usa, sin soltar el que sí.

El 15 de septiembre Alfa esperó nueve minutos por cuatro líneas con los dos
modelos cargados: llama-server con 12,88 GB de RAM mientras él usaba el chat,
la tarjeta al 98 % con 56 W de 160 —esperando memoria, no calculando— y 9,4
tok/s en un 9B que da 40-60.

Estas pruebas no comprueban que se libere memoria: eso depende de la máquina y
no se puede afirmar en un test. Comprueban **las decisiones**, que es donde
vive la diferencia entre ayudar y estorbar:

  · soltar cuando de verdad no caben
  · NO soltar lo que está contestando          ← el que convierte esto en cuelgue
  · NO soltar lo que se acaba de usar          ← el que lo hace más lento que no hacer nada
  · y decir siempre por qué, hasta cuando no hace nada
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import parar, sitio  # noqa: E402

CABEN = {"caben": True, "libre_gb": 20.0}
NO_CABEN = {"caben": False, "libre_gb": 1.5, "hace_falta_gb": 5.3}

# Chat por Ollama y agente por llama.cpp: la pareja real de Alfa ese día.
PAREJA = {"chat_backend": "ollama_local", "chat_model": "omnicoder-9b",
          "agent_backend": "llamacpp", "agent_model": "ornith-1.5-35b"}


class Base(unittest.TestCase):
    def setUp(self):
        parar.olvidar()
        self.addCleanup(parar.olvidar)
        for destino, valor in (
                ("core.sitio.ajustes", {"activo": True, "gracia_s": 180.0}),
                ("core.reposo.dormida", False),
                ("core.cerebro.seleccion_guardada", PAREJA),
                ("core.reposo.memoria", {"libre_gb": 9.9}),
        ):
            p = patch(destino, return_value=valor)
            p.start()
            self.addCleanup(p.stop)


class CuandoNoHayQueTocarNada(Base):

    def test_si_caben_los_dos_no_suelta(self):
        with patch("core.cerebro.diagnostico", return_value=CABEN):
            r = sitio.hacer_sitio("chat")
        self.assertFalse(r["solto"])
        self.assertIn("caben", r["por_que"])

    def test_dormida_no_suelta_nada(self):
        with patch("core.reposo.dormida", return_value=True):
            r = sitio.hacer_sitio("chat")
        self.assertFalse(r["solto"])

    def test_apagado_en_los_ajustes_no_suelta(self):
        # Hay días de probar dos modelos a la vez a propósito.
        with patch("core.sitio.ajustes",
                   return_value={"activo": False, "gracia_s": 180.0}):
            r = sitio.hacer_sitio("chat")
        self.assertFalse(r["solto"])
        self.assertIn("apagado", r["por_que"])


class LoQueNuncaDebeHacer(Base):

    def test_NO_le_quita_la_memoria_a_algo_que_esta_contestando(self):
        # Si esto falla, la «optimización» corta respuestas por la mitad.
        parar.empezar("agente")
        with patch("core.cerebro.diagnostico", return_value=NO_CABEN), \
                patch("core.motores.parar") as matar:
            r = sitio.hacer_sitio("chat")
        self.assertFalse(r["solto"])
        self.assertIn("contestando", r["por_que"])
        matar.assert_not_called()

    def test_NO_suelta_lo_que_se_acaba_de_usar(self):
        # Soltar un 35B cuesta una recarga entera. Trabajando en alterno,
        # soltar en cada cambio sería PEOR que no hacer nada.
        parar.empezar("agente")
        parar.terminar("agente")          # hace un instante
        with patch("core.cerebro.diagnostico", return_value=NO_CABEN), \
                patch("core.motores.parar") as matar:
            r = sitio.hacer_sitio("chat")
        self.assertFalse(r["solto"])
        self.assertIn("recarga", r["por_que"])
        matar.assert_not_called()

    def test_si_los_dos_van_por_el_mismo_servidor_no_hay_sitio_que_hacer(self):
        ambos = dict(PAREJA, chat_backend="llamacpp", chat_model="ornith-1.5-35b")
        with patch("core.cerebro.diagnostico", return_value=NO_CABEN), \
                patch("core.cerebro.seleccion_guardada", return_value=ambos), \
                patch("core.motores.parar") as matar:
            r = sitio.hacer_sitio("chat")
        self.assertFalse(r["solto"])
        matar.assert_not_called()


class CuandoSiHayQueSoltar(Base):

    def test_suelta_el_motor_del_agente_para_que_quepa_el_chat(self):
        parar.empezar("agente")
        parar.terminar("agente")
        with patch("core.cerebro.diagnostico", return_value=NO_CABEN), \
                patch("core.parar.quieto_desde", return_value=600.0), \
                patch("core.motores.parar", return_value={"success": True}) as matar, \
                patch("time.sleep"):
            r = sitio.hacer_sitio("chat")
        self.assertTrue(r["solto"])
        self.assertEqual(r["carril"], "agente")
        matar.assert_called_once_with("llamacpp")

    def test_al_reves_suelta_el_modelo_del_chat_en_ollama(self):
        with patch("core.cerebro.diagnostico", return_value=NO_CABEN), \
                patch("core.reposo._soltar", return_value=True) as soltar, \
                patch("time.sleep"):
            r = sitio.hacer_sitio("agente")
        self.assertTrue(r["solto"])
        self.assertEqual(r["carril"], "chat")
        soltar.assert_called_once_with("omnicoder-9b")

    def test_nunca_nunca_lo_hace_a_escondidas(self):
        # Cambiar el estado de la maquina por debajo sin decirlo es lo que hace
        # que un programa parezca embrujado.
        with patch("core.cerebro.diagnostico", return_value=NO_CABEN), \
                patch("core.parar.quieto_desde", return_value=600.0), \
                patch("core.motores.parar", return_value={"success": True}), \
                patch("time.sleep"):
            r = sitio.hacer_sitio("chat")
        self.assertTrue(r["aviso"])
        self.assertIn("ornith", r["aviso"])
        self.assertIn("volverá a cargarse", r["aviso"].lower())

    def test_sin_haberse_usado_nunca_se_puede_soltar(self):
        # quieto_desde() devuelve None: nadie lo ha tocado en esta sesion.
        self.assertIsNone(parar.quieto_desde("agente"))
        with patch("core.cerebro.diagnostico", return_value=NO_CABEN), \
                patch("core.motores.parar", return_value={"success": True}), \
                patch("time.sleep"):
            r = sitio.hacer_sitio("chat")
        self.assertTrue(r["solto"])


class ElRegistroDeCarriles(unittest.TestCase):
    """Lo que `sitio` necesita saber, y que hasta hoy no se apuntaba."""

    def setUp(self):
        parar.olvidar()
        self.addCleanup(parar.olvidar)

    def test_mientras_corre_esta_ocupado_y_quieto_desde_es_cero(self):
        parar.empezar("chat")
        self.assertTrue(parar.ocupado("chat"))
        self.assertEqual(parar.quieto_desde("chat"), 0.0)

    def test_al_terminar_deja_de_estar_ocupado_y_empieza_a_contar(self):
        parar.empezar("chat")
        parar.terminar("chat")
        self.assertFalse(parar.ocupado("chat"))
        self.assertIsNotNone(parar.quieto_desde("chat"))
        self.assertLess(parar.quieto_desde("chat"), 5)

    def test_sin_usar_nunca_no_miente_diciendo_cero(self):
        # Devolver 0.0 aqui haria que pareciera recien usado y no se soltaria
        # nunca. `None` es «no lo se», que es distinto de «hace nada».
        self.assertIsNone(parar.quieto_desde("agente"))


if __name__ == "__main__":
    unittest.main()


class RecolocarElQueEntra(Base):
    """La mitad que faltaba: soltar memoria no recoloca lo que ya estaba mal.

    Medido el 15-sep, mismo modelo y mismo contexto de 32.768: cargado con la
    RAM a 1,5 GB libres daba 15,4 tok/s; cargado con 14,4 GB libres, 35,1.
    Ollama reparte las capas AL CARGAR, asi que si no se descarga el que entra,
    se queda a menos de la mitad de velocidad y parece que soltar no sirvio.
    """

    def test_al_soltar_el_agente_tambien_descarga_el_modelo_del_chat(self):
        with patch("core.cerebro.diagnostico", return_value=NO_CABEN), \
                patch("core.parar.quieto_desde", return_value=600.0), \
                patch("core.motores.parar", return_value={"success": True}), \
                patch("core.reposo._soltar", return_value=True) as recolocar, \
                patch("time.sleep"):
            r = sitio.hacer_sitio("chat")
        self.assertTrue(r["solto"])
        recolocar.assert_called_once_with("omnicoder-9b")

    def test_si_el_que_entra_va_por_llamacpp_no_hay_nada_que_recolocar(self):
        # llama.cpp se coloca al arrancar; no tiene sentido descargarlo.
        alreves = dict(PAREJA, chat_backend="llamacpp", chat_model="ornith-1.5-35b",
                       agent_backend="ollama_local", agent_model="omnicoder-9b")
        with patch("core.cerebro.diagnostico", return_value=NO_CABEN), \
                patch("core.cerebro.seleccion_guardada", return_value=alreves), \
                patch("core.parar.quieto_desde", return_value=600.0), \
                patch("core.reposo._soltar", return_value=True) as soltar, \
                patch("time.sleep"):
            r = sitio.hacer_sitio("chat")
        self.assertTrue(r["solto"])
        # Solo la llamada que suelta el agente en Ollama; ninguna de recolocar.
        self.assertEqual(soltar.call_count, 1)
        soltar.assert_called_once_with("omnicoder-9b")
