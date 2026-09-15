# -*- coding: utf-8 -*-
"""Soltar archivos en la ventana del modo agente, como en el chat.

Alfa, 15 de septiembre de 2026: «deberíamos poder arrastrar un archivo desde mi
explorador o de mi escritorio a la ventana del modo agente, tal como sucede con
el chat de Violeta».

POR QUÉ NO FUNCIONABA, medido ese día: el `drop` de `barra.js` **sí** es de
documento —el arrastre llegaba— pero su `anadir()` mete los archivos en
`#user-input` / `.input-wrapper`, que es la caja del **chat**. El terminal tiene
la suya y no recibía nada. No faltaba escuchar: lo escuchado iba al sitio
equivocado.

Y en el servidor faltaba la otra mitad: `AgentRunRequest` no tenía campo para
adjuntos, así que aunque el navegador los hubiera mandado se habrían caído por
el camino sin decir nada.

DOS DECISIONES QUE SE PRUEBAN AQUÍ

  · **Lista aparte de la del chat.** Son dos conversaciones que pueden estar a
    medias a la vez: un PDF preparado en el chat y un log en el terminal. Con
    una lista compartida, mandar en un sitio vaciaría el otro.
  · **Se recorta a la ventana del AGENTE, no a la del chat.** Son distintas —el
    agente necesita sitio para su system MÁS un archivo entero— y usar la del
    chat dejaría fuera medio archivo sin motivo.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

HTML = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")
APP = (RAIZ / "ui" / "js" / "app.js").read_text(encoding="utf-8")
JS = (RAIZ / "ui" / "js" / "adjuntos_agente.js").read_text(encoding="utf-8")
CSS = (RAIZ / "ui" / "css" / "style.css").read_text(encoding="utf-8")
SERVER = (RAIZ / "server.py").read_text(encoding="utf-8")


class ElServidorLosRecibe(unittest.TestCase):

    def test_la_peticion_del_agente_tiene_campo_para_adjuntos(self):
        from server import AgentRunRequest
        self.assertIn("adjuntos", AgentRunRequest.model_fields,
                      "el navegador los manda y se caen por el camino")

    def test_y_son_opcionales_para_no_romper_lo_de_antes(self):
        from server import AgentRunRequest
        r = AgentRunRequest(instruction="hola")
        self.assertIsNone(r.adjuntos)

    def test_se_meten_DENTRO_de_la_instruccion(self):
        # Lo que se guarda y lo que ve el modelo tienen que ser lo mismo, o el
        # historial de la próxima vuelta cuenta una tanda que no ocurrió.
        i = SERVER.index("instruccion = req.instruction")
        bloque = SERVER[i:i + 900]
        self.assertIn("preparar(req.adjuntos", bloque)
        self.assertIn("instruccion", bloque)

    def test_se_recorta_a_la_ventana_del_AGENTE(self):
        i = SERVER.index("instruccion = req.instruction")
        self.assertIn("agente=True", SERVER[i:i + 900],
                      "usa la ventana del chat y deja fuera medio archivo")

    def test_el_loop_recibe_la_instruccion_CON_los_adjuntos(self):
        # Si aquí pusiera `req.instruction`, todo lo anterior no serviría de
        # nada: se prepararía el bloque y se tiraría.
        self.assertIn("instruction=instruccion", SERVER)

    def test_los_avisos_del_recorte_salen_ANTES_de_la_tanda(self):
        i = SERVER.index('{"tipo": "adjuntos"')
        j = SERVER.index("def trabajar():", i - 900 if i > 900 else 0)
        self.assertLess(i, j, "avisa del recorte después de trabajar, cuando "
                              "Alfa ya se ha creído lo que leyó")


class LaVentanaLosAcepta(unittest.TestCase):

    def test_el_script_se_carga(self):
        self.assertIn("/js/adjuntos_agente.js", HTML)

    def test_escucha_el_drop_en_el_panel_del_agente(self):
        self.assertIn("panel.addEventListener('drop'", JS)

    def test_cancela_dragover_o_el_drop_no_llega_nunca(self):
        i = JS.index("panel.addEventListener('dragover'")
        self.assertIn("preventDefault", JS[i:i + 500])

    def test_para_la_propagacion_para_no_acabar_TAMBIEN_en_el_chat(self):
        # `barra.js` escucha `drop` en documento. Sin `stopPropagation`, el
        # mismo archivo acabaría en las dos cajas.
        i = JS.index("panel.addEventListener('drop'")
        self.assertIn("stopPropagation", JS[i:i + 700])

    def test_cuenta_los_dragenter_en_vez_de_usar_un_booleano(self):
        # `dragleave` salta también al pasar por encima de un hijo: con un
        # booleano el marco parpadea al mover el ratón por dentro.
        self.assertIn("dentro++", JS)
        self.assertIn("Math.max(0, dentro - 1)", JS)


class NoSeMezclanConLosDelChat(unittest.TestCase):

    def test_tiene_su_propia_funcion_de_lectura(self):
        self.assertIn("window.leerAdjuntosAgente", JS)
        self.assertIn("window.limpiarAdjuntosAgente", JS)

    def test_el_chat_conserva_las_suyas(self):
        barra = (RAIZ / "ui" / "js" / "barra.js").read_text(encoding="utf-8")
        self.assertIn("window.leerAdjuntos =", barra)

    def test_se_leen_ANTES_de_armar_la_peticion(self):
        # `leerAdjuntosAgente` es asíncrona —abre los archivos—: metida en el
        # objeto dejaría una promesa donde tiene que ir una lista.
        i = APP.index("async function callAgentStream")
        j = APP.index("adjuntos: adjuntosAgente")
        self.assertLess(i, j)
        self.assertIn("await window.leerAdjuntosAgente()", APP[i:j])

    def test_se_vacian_DESPUES_de_la_tanda(self):
        # Si se vaciaran antes y la petición falla, Alfa vuelve a arrastrarlos.
        i = APP.index("limpiarAdjuntosAgente()")
        anterior = APP[max(0, i - 500):i]
        self.assertIn("finally", anterior)


class SeVe(unittest.TestCase):

    def test_hay_marco_mientras_se_arrastra(self):
        self.assertIn(".cli-panel.cli-arrastrando", CSS)

    def test_la_tira_se_esconde_cuando_no_hay_nada(self):
        # `display:flex` le gana a `hidden` salvo que se diga lo contrario, y
        # entonces queda una franja vacía para siempre. Mismo despiste que nos
        # costó seis reglas muertas con `.nav-memoria`.
        self.assertIn(".cli-adjuntos[hidden]", CSS)
        i = CSS.index(".cli-adjuntos[hidden]")
        self.assertIn("display: none", CSS[i:i + 120])


if __name__ == "__main__":
    unittest.main()
