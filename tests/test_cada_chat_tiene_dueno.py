"""Cada chat sabe de quien es, y nadie ve los del otro.

ALFA, 3 de diciembre de 2026, desde su escritorio mientras su hija entraba
desde el ASUS: «los chats que ella crea no me salen a mi, no se si es mejor
asi o seria bueno que ambos podamos compartir chats».

LO QUE MEDI ESE DIA, y es lo contrario de lo que parecia:

    /api/sessions  ->  sessions.list_all()  ->  TODAS, sin filtro ninguno
    loadSessions() ->  se llama UNA sola vez, al abrir la pagina

O sea que no habia separacion de ninguna clase: no veia los de ella porque
su pagina llevaba horas abierta. Un F5 y se los habria encontrado todos --y
ella los de el--. La privacidad que parecia haber era una pagina vieja.

LA DECISION (Alfa, el mismo dia): chats y memoria separados; tablero,
biblioteca y documentos compartidos. Un chat es el contexto de trabajo de
una persona: mezclados se envenenan, porque Violeta arrastraria el hilo de
uno al contestarle al otro.

ESTO NO ES SEGURIDAD Y NO SE PUEDE PRESENTAR COMO TAL. No hay contrasenas:
quien se identifique como otro, lo es. Es una separacion de puestos de
trabajo para que dos personas no se pisen, en la red de una casa. Para que
fuera una frontera de verdad harian falta cuentas, y eso es otro trabajo.

Y LOS VEINTE CHATS VIEJOS no tienen dueno escrito. Son de Alfa --son de
antes de que hubiera nadie mas-- asi que se le asignan a el. Si se dejaran
sin dueno y visibles para todos, el primer dia Michelle abriria la lista y
se encontraria dos meses de trabajo ajeno.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from tests.base import VioletaTestCase  # noqa: E402


class CADA_CHAT_SABE_DE_QUIEN_ES(VioletaTestCase):

    def sesiones(self):
        from core.sessions import SessionManager
        return SessionManager()

    def test_al_crear_un_chat_queda_de_quien_lo_abrio(self):
        s = self.sesiones().create("Informe del lunes", quien="Michelle")

        self.assertEqual(s["quien"], "Michelle")

    def test_cada_uno_ve_los_suyos_y_no_los_del_otro(self):
        ss = self.sesiones()
        ss.create("Cotizacion", quien="Michelle")
        ss.create("Presupuesto", quien="Michelle")
        ss.create("Flint", quien="Alfa")

        suyos = [x["name"] for x in ss.list_all(quien="Michelle")]

        self.assertEqual(sorted(suyos), ["Cotizacion", "Presupuesto"])

    def test_los_chats_viejos_SIN_dueno_son_de_Alfa(self):
        """Los veinte de antes del 3-dic. Ni se pierden ni se le ensenan a
        quien no los escribio."""
        ss = self.sesiones()
        ss.create("Nueva de ella", quien="Michelle")
        # Un chat de los de antes: se le quita el dueno a mano.
        viejo = ss.create("De agosto")
        del viejo["quien"]
        ss._save_index()

        de_alfa = [x["name"] for x in ss.list_all(quien="Alfa")]
        de_ella = [x["name"] for x in ss.list_all(quien="Michelle")]

        self.assertIn("De agosto", de_alfa)
        self.assertNotIn("De agosto", de_ella)

    def test_sin_preguntar_por_nadie_siguen_saliendo_todos(self):
        """`list_all()` sin argumento tiene que seguir devolviendolo todo: hay
        codigo que ya la llama asi y no se le cambia el contrato por esto."""
        ss = self.sesiones()
        ss.create("de ella", quien="Michelle")
        ss.create("de el", quien="Alfa")

        self.assertEqual(len(ss.list_all()), 2)

    def test_crear_sin_decir_quien_no_revienta(self):
        """Hay llamadas antiguas que no pasan `quien`. Una secretaria sin su
        chat porque falto un argumento seria peor que el problema original."""
        s = self.sesiones().create("sin dueno declarado")

        self.assertTrue(s["id"])


if __name__ == "__main__":
    unittest.main(verbosity=2)


class Y_EL_SERVIDOR_SABE_QUIEN_PREGUNTA(VioletaTestCase):
    """De nada sirve que el chat tenga dueno si el endpoint los devuelve
    todos igual. Esta es la otra mitad: la cabecera que manda el navegador.

    Se llama `X-Violeta-Quien`. Y de nuevo: no es una credencial, es una
    etiqueta. Quien la escriba a mano es quien diga que es.
    """

    def cliente(self):
        from fastapi.testclient import TestClient
        import server
        from core.sessions import SessionManager
        # `server` se importa UNA vez en todo el proceso, asi que su
        # `agent.sessions` se quedo mirando al directorio temporal de la
        # PRIMERA prueba --que ya esta borrado--. Se le da uno que lea el
        # VIOLETA_DATA_DIR de esta. Es cosa del aislamiento de los tests, no
        # del servidor.
        server.agent.sessions = SessionManager()
        return TestClient(server.app), server

    def test_devuelve_solo_los_de_quien_pregunta(self):
        c, server = self.cliente()
        server.agent.sessions.create("de ella", quien="Michelle")
        server.agent.sessions.create("de el", quien="Alfa")

        r = c.get("/api/sessions", headers={"X-Violeta-Quien": "Michelle"})

        self.assertEqual([x["name"] for x in r.json()], ["de ella"])

    def test_y_al_crear_lo_apunta_a_su_nombre(self):
        c, _ = self.cliente()

        r = c.post("/api/sessions", json={"name": "Cotizacion"},
                   headers={"X-Violeta-Quien": "Michelle"})

        self.assertEqual(r.json()["quien"], "Michelle")

    def test_sin_cabecera_no_se_rompe_y_los_da_todos(self):
        """Una pestana vieja, abierta desde antes del cambio, no puede
        quedarse sin sus chats de golpe."""
        c, server = self.cliente()
        server.agent.sessions.create("uno", quien="Michelle")
        server.agent.sessions.create("dos", quien="Alfa")

        r = c.get("/api/sessions")

        self.assertEqual(len(r.json()), 2)


class Y_EL_NAVEGADOR_LA_MANDA_DE_VERDAD(VioletaTestCase):
    """La mitad que mas veces se ha quedado suelta en este proyecto.

    El servidor puede filtrar perfectamente y no servir de nada si la pagina
    no manda la cabecera. Son pruebas de texto, no de comportamiento --aqui no
    hay forma de ejecutar el JS-- pero cazan lo unico que de verdad pasa: que
    alguien quite el `<script>` o renombre la cabecera en un lado y no en el
    otro, y los chats vuelvan a salir mezclados sin que nadie sepa por que.
    """

    def js(self):
        return (RAIZ / "ui" / "js" / "quien.js").read_text(encoding="utf-8")

    def html(self):
        return (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")

    def test_quien_js_se_carga_en_la_pagina(self):
        self.assertIn("quien.js", self.html())

    def test_y_ANTES_que_los_demas(self):
        """Envuelve `fetch`. Si carga despues de un archivo que ya lo uso,
        esa llamada sale sin cabecera."""
        html = self.html()
        primero = html.index("quien.js")
        for otro in ("app.js", "markdown.js", "telegram.js"):
            if otro in html:
                self.assertLess(primero, html.index(otro),
                                f"quien.js carga despues de {otro}")

    def test_la_cabecera_se_llama_igual_en_los_dos_lados(self):
        """El servidor la recibe como `x_violeta_quien` (FastAPI convierte los
        guiones en guiones bajos). Si una parte cambia, la otra se calla."""
        servidor = (RAIZ / "server.py").read_text(encoding="utf-8")

        self.assertIn("X-Violeta-Quien", self.js())
        self.assertIn("x_violeta_quien", servidor)

    def test_el_nombre_se_guarda_ANTES_de_la_primera_peticion(self):
        """Si se guardara despues del fetch, la sesion que se crea con esa
        primera peticion se quedaria sin dueno."""
        app = (RAIZ / "ui" / "js" / "app.js").read_text(encoding="utf-8")
        i_guardar = app.index("VioletaQuien.meLlamo(name)")
        i_fetch = app.index("'/api/user/setup', {")

        self.assertLess(i_guardar, i_fetch)

    def test_sin_localStorage_no_deja_a_nadie_sin_Violeta(self):
        """Ventana privada o almacenamiento bloqueado: se sigue pudiendo
        trabajar, sin filtro, como antes de que esto existiera."""
        self.assertIn("try", self.js())
        self.assertIn("catch", self.js())
