# -*- coding: utf-8 -*-
"""El botón de parar el modo agente: que exista y esté enchufado por completo.

Llevaba días en el tablero marcado «en curso» sin estarlo. Al mirarlo el 15 de
septiembre resultó que **el servidor sabía pararlo desde siempre**: `/api/parar`
acepta `"agente"`, `server.py` registra el carril y el bucle de `agent_mode`
mira la bandera en cada paso. Lo único que no existía era con qué pedírselo.

Es el mismo patrón que la auditoría del 14 encontró dos veces: la pieza hecha y
no enchufada. Por eso estas pruebas recorren la cadena ENTERA —botón, manejador,
endpoint, carril— y no sólo una punta: cada mitad por separado estaba bien.
"""
import re
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

HTML = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")
APP = (RAIZ / "ui" / "js" / "app.js").read_text(encoding="utf-8")
CSS = (RAIZ / "ui" / "css" / "style.css").read_text(encoding="utf-8")


class ElBotonExiste(unittest.TestCase):

    def test_esta_en_el_terminal_del_agente(self):
        self.assertIn('id="cli-parar"', HTML)

    def test_nace_escondido(self):
        # Un botón de parar visible cuando no hay nada que parar deja de
        # leerse, y entonces el día que hace falta tampoco se ve.
        bloque = HTML[HTML.index('id="cli-parar"'):]
        bloque = bloque[:bloque.index(">")]
        self.assertIn("hidden", bloque,
                      "sale en pantalla siempre, incluso sin nada corriendo")

    def test_el_hidden_puede_GANARLE_al_display_del_css(self):
        # `.cli-parar { display:flex }` le gana a `[hidden]` salvo que se diga
        # lo contrario, y entonces el botón no se esconde nunca. Seis reglas
        # muertas nos costó este mismo despiste con `.nav-memoria`.
        self.assertRegex(CSS, r"\.cli-parar\[hidden\]\s*\{\s*display:\s*none")


class EstaEnCHUFADO(unittest.TestCase):

    def test_alguien_lo_escucha(self):
        self.assertRegex(
            APP, r"getElementById\('cli-parar'\)\?\.addEventListener",
            "el id existe pero no se le engancha nada: se pulsa y no pasa nada")

    def test_pide_parar_el_carril_DEL_AGENTE_y_no_todo(self):
        # `cual: ''` para TODO lo que haya, y eso mataría también el chat. El
        # botón está en el terminal del agente: para el agente.
        i = APP.index("getElementById('cli-parar')?.addEventListener")
        bloque = APP[i:i + 1400]
        self.assertIn("/api/parar", bloque)
        self.assertIn("'agente'", bloque,
                      "para todos los carriles, no sólo el del agente")

    def test_se_enciende_al_empezar_una_tanda(self):
        i = APP.index("async function runAgentInstruction")
        self.assertIn("agenteTrabajando(true)", APP[i:i + 700])

    def test_y_se_apaga_en_un_finally(self):
        # Hay un `return` temprano cuando Alfa cancela una confirmación. Sin
        # `finally`, por ahí el botón se queda encendido para siempre, y un
        # botón de parar que no para deja de creerse.
        i = APP.index("async function runAgentInstruction")
        cuerpo = APP[i:i + 9000]
        j = cuerpo.index("agenteTrabajando(false)")
        self.assertRegex(cuerpo[max(0, j - 400):j], r"\}\s*finally\s*\{",
                         "se apaga fuera de un finally: una cancelación lo deja"
                         " encendido")

    def test_avisa_en_el_acto_sin_esperar_al_servidor(self):
        # Entre pulsar y que el bucle mire la bandera puede pasar un paso
        # entero. Sin señal inmediata parece que el botón no hizo nada, que es
        # justo lo que nos pasó con el stop del chat.
        i = APP.index("getElementById('cli-parar')?.addEventListener")
        bloque = APP[i:i + 1400]
        self.assertIn("Parando", bloque)
        self.assertLess(bloque.index("Parando"), bloque.index("/api/parar"),
                        "avisa DESPUÉS de llamar al servidor")


class ElEscapeHaceLoQuePromete(unittest.TestCase):
    """El rótulo dice «(Esc)». Si Esc sólo cierra el panel, el rótulo miente."""

    def test_el_rotulo_promete_Esc(self):
        bloque = HTML[HTML.index('id="cli-parar"'):]
        self.assertIn("Esc", bloque[:bloque.index(">")])

    def test_y_Esc_para_de_verdad_cuando_esta_trabajando(self):
        # Antes cerraba el panel, y cerrar el panel NO para nada: el modelo
        # sigue generando y el agente sigue escribiendo en el disco.
        i = APP.index("} else if (e.key === 'Escape') {")
        bloque = APP[i:i + 900]
        self.assertIn("cli-parar", bloque,
                      "Esc sigue sin mirar si hay algo que parar")
        self.assertIn("closeCli()", bloque,
                      "Esc ya no cierra el panel cuando no hay nada corriendo")


class ElServidorSabeQueHacer(unittest.TestCase):
    """La otra orilla. Estaba entera desde antes; se fija para que siga."""

    def test_el_endpoint_acepta_el_carril_agente(self):
        from core import parar
        parar.olvidar()
        parar.empezar("agente")
        self.assertIn("agente", parar.estado()["en_marcha"])
        parar.pedir("agente")
        self.assertTrue(parar.parado("agente"))
        parar.olvidar()

    def test_parar_el_agente_no_toca_el_chat(self):
        from core import parar
        parar.olvidar()
        parar.empezar("agente")
        parar.empezar("chat")
        parar.pedir("agente")
        self.assertTrue(parar.parado("agente"))
        self.assertFalse(parar.parado("chat"),
                         "parar al agente se lleva por delante la respuesta "
                         "del chat")
        parar.olvidar()

    def test_el_bucle_del_agente_mira_la_bandera(self):
        am = (RAIZ / "core" / "agent_mode.py").read_text(encoding="utf-8")
        self.assertRegex(am, r'_hay_que_parar\("agente"\)')


if __name__ == "__main__":
    unittest.main()
