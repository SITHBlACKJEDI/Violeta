"""Un modelo que se repite agota un presupuesto y Violeta corta la tanda.

EL CASO — 12 de octubre de 2026, probando qué modelos de nube sirven para modo
agente. `nemotron-3-super:cloud` gastó **26 pasos y 5 minutos 28** releyendo el
mismo fichero una y otra vez:

    📄 Leer: .../index.html  ✓ 193 líneas
    🧠 Read the entire index.html file, then based on its content decide...
    📄 Leer: .../index.html — ya lo hice con los mismos datos, no lo repito
    🧠 Read the entire index.html file, then based on its content decide...
    📄 Leer: .../index.html — ya lo hice con los mismos datos, no lo repito
    ... ocho veces

LO QUE DUELE: **Violeta lo vio.** La detección existe desde el 1 de septiembre
y disparó ocho veces. Lo vio, le metió un aviso al modelo en el historial, y le
dejó seguir. Un aviso que el modelo ignora no es una guarda: es un comentario.

Y aquí cuesta dinero: Alfa prueba modelos de nube con créditos gratuitos
limitados, así que cada vuelta inútil es una llamada pagada y un minuto suyo.

EL PRESUPUESTO ES TRES, no uno. A la primera repetición un modelo decente se
corrige solo, y cortar ahí castigaría a los buenos. A la tercera ya no se
corrige.

POR QUÉ ESTAS PRUEBAS CORREN EL BUCLE DE VERDAD. La primera versión leía
`agent_mode.py` buscando `TOPE_REPETIDOS` cerca del mensaje. Pasaba con la
comprobación QUITADA, porque encontraba la palabra en un comentario que decía
«Ver TOPE_REPETIDOS». Una prueba que pasa con el código desenchufado no es una
prueba; es la décima vez que este proyecto se engaña con la pieza construida y
no conectada, y esta vez la pieza era la propia guarda.

LO QUE NO ARREGLA ESTO, Y CONVIENE SABERLO: la huella es (acción, argumentos
exactos), así que un modelo que varía un argumento se escapa de la cuenta. En
el registro de Alfa se ven relecturas del mismo fichero que SÍ se ejecutaron.
El tope recorta de 26 pasos a unos 10; no lleva el problema a cero. Ensanchar
la huella es otro cambio, con sus propios falsos positivos --releer un fichero
después de escribirlo es legítimo-- y no se mezcla con éste.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import core.agent_mode as am
from core.agent_mode import run_agent_loop

# El plan que devolvía nemotron una y otra vez, reducido a lo esencial.
ATASCADO = ('{"thinking":"leo el fichero otra vez","plan":"releer",'
            '"steps":[{"action":"fs_read","args":{"path":"README.md"},'
            '"reason":"ver que hay"}]}')


class RouterAtascado:
    """Un modelo que propone SIEMPRE el mismo paso. Como el del registro."""

    def __init__(self):
        self.active_model = "atascado:cloud"
        self.active_backend = self
        self.llamadas = 0

    def generate(self, prompt, system="", temperature=0.7, **kw):
        self.llamadas += 1
        return {"success": True, "content": ATASCADO}


def correr(max_steps=12):
    r = RouterAtascado()
    return r, run_agent_loop(instruction="lee el README",
                             router=r, cwd=".", max_steps=max_steps,
                             auto_confirm=True)


class ElPresupuesto(unittest.TestCase):

    def test_existe_y_es_pequeño(self):
        self.assertGreaterEqual(am.TOPE_REPETIDOS, 2,
                                "con 1 se castiga a un modelo que se corrige solo")
        self.assertLessEqual(am.TOPE_REPETIDOS, 5,
                             "con más de 5 ya se le ha gastado la tarde y los créditos")


class LaTandaSE_CORTA(unittest.TestCase):

    def test_no_llega_al_tope_de_pasos(self):
        """Lo que pasaba: corría hasta `max_steps` quemando una llamada al
        modelo por vuelta. Con 26 pasos fueron 5 minutos 28."""
        r, _ = correr(max_steps=12)

        self.assertLess(r.llamadas, 12,
                        "sigue dando vueltas hasta agotar max_steps")

    def test_corta_en_cuanto_agota_el_presupuesto(self):
        r, _ = correr(max_steps=12)

        self.assertLessEqual(r.llamadas, am.TOPE_REPETIDOS + 2,
                             "detecta la repetición pero tarda en cortar")

    def test_y_lo_dice_con_su_propio_estado(self):
        """No es un error: es una parada con motivo. `error` lo pintaría en
        rojo como si Violeta hubiera fallado, y la que falla es otra."""
        _, res = correr()

        self.assertEqual(res["status"], "repitiendose")

    def test_la_tanda_no_se_da_por_fallida(self):
        _, res = correr()

        self.assertTrue(res["success"],
                        "cortar a tiempo es hacer el trabajo, no fallarlo")


class LO_QUE_SE_LE_DICE_A_ALFA(unittest.TestCase):
    """El mensaje tiene que servir para DECIDIR, no sólo para informar: Alfa
    está probando modelos precisamente para descartar los que no valen."""

    def mensaje(self):
        _, res = correr()
        return res.get("final_answer") or ""

    def test_dice_que_se_estaba_repitiendo(self):
        self.assertIn("repit", self.mensaje().lower())

    def test_nombra_lo_que_repetia(self):
        """«Se repitió» no le dice qué mirar; «pidió leer README.md tres
        veces» sí."""
        self.assertIn("README.md", self.mensaje())

    def test_dice_que_no_se_ha_deshecho_nada(self):
        """Cortar a mitad deja ficheros escritos. Sin esto, Alfa no sabe si
        tiene medio trabajo hecho o ninguno."""
        self.assertIn("deshecho", self.mensaje().lower())

    def test_y_le_sugiere_que_hacer(self):
        """Un «no puedo» sin salida le deja atascado: misma regla que el aviso
        del reposo y que los errores de nube."""
        self.assertIn("modelo", self.mensaje().lower())


class LaPantallaDICE_POR_QUE_PARO(unittest.TestCase):
    """Sin esto la tanda se para igual, pero parece que terminó sola.

    Es la misma regla que ya se aplicó el 21 de septiembre al paso saltado:
    «una rama que cumple su trabajo y no deja huella». El `switch` de eventos
    no tiene `default`, así que un evento sin su `case` se ignora en silencio.
    """

    def test_el_evento_tiene_su_caso_en_la_interfaz(self):
        js = (Path(__file__).parent.parent / "ui" / "js" / "app.js").read_text(
            encoding="utf-8")

        self.assertIn("case 'repitiendose':", js,
                      "el evento se emite y la pantalla lo tira a la basura")


class UN_MODELO_QUE_SE_CORRIGE_NO_SE_CASTIGA(unittest.TestCase):
    """La guarda no puede apretar tanto que corte a los que sí sirven."""

    class RouterQueRectifica:
        def __init__(self):
            self.active_model = "decente"
            self.active_backend = self
            self.llamadas = 0

        def generate(self, prompt, system="", temperature=0.7, **kw):
            self.llamadas += 1
            if self.llamadas <= 2:        # se repite UNA vez y rectifica
                return {"success": True, "content": ATASCADO}
            return {"success": True,
                    "content": '{"thinking":"ya lo tengo","plan":"contestar",'
                               '"steps":[{"action":"responder",'
                               '"args":{"mensaje":"Listo, lo he leido."},'
                               '"reason":"terminar"}]}'}

    def test_una_repeticion_suelta_no_corta_la_tanda(self):
        r = self.RouterQueRectifica()
        res = run_agent_loop(instruction="lee el README", router=r, cwd=".",
                             max_steps=12, auto_confirm=True)

        self.assertNotEqual(res["status"], "repitiendose")
        self.assertIn("lo he leido", (res.get("final_answer") or "").lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
