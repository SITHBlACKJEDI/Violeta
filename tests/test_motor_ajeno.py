# -*- coding: utf-8 -*-
"""Un llama-server AJENO en el 8080 no es nuestro router.

17 de septiembre de 2026, 21:37. Al despertar a Violeta, `arrancar("llamacpp")`
dijo «ya estaba en marcha». Era mentira: en el 8080 había un llama-server que
Alfa había lanzado a mano para probar `qwen3.8-distill` (PID 42772, 18 GB).
Violeta le habría pedido `ornith-1.5-35b` a un servidor que sólo tiene otro
modelo — y un servidor de un solo modelo IGNORA el campo `model` y contesta
con el suyo. El ensayo de campo habría atribuido a Ornith lo que dijo Qwen.

Operiva, regla 4: verificar antes de afirmar. Que algo conteste en el puerto
no es que sea nuestro. Lo nuestro se reconoce porque `/v1/models` lista alguno
de los alias del preset.
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


def _resp(cuerpo, status=200):
    r = mock.MagicMock()
    r.status_code = status
    r.json.return_value = cuerpo
    return r


NUESTRO = {"data": [{"id": "ornith-1.5-35b"}, {"id": "qwen3.6-35b-a3b"}]}
AJENO = {"data": [{"id": "qwen3.8-distill"}]}
DECLARADOS = {"ornith-1.5-35b": "llamacpp", "qwen3.6-35b-a3b": "llamacpp", "qwen3-coder-next": "llamacpp"}


class EsNuestro(unittest.TestCase):
    def test_reconoce_el_nuestro_por_los_alias(self):
        from core import motores
        with mock.patch("core.motores.requests.get", return_value=_resp(NUESTRO)), \
             mock.patch("core.motores.modelos_declarados", return_value=DECLARADOS):
            self.assertTrue(motores.es_nuestro("http://127.0.0.1:8080/v1/models"))

    def test_uno_con_OTRO_modelo_no_es_nuestro(self):
        from core import motores
        with mock.patch("core.motores.requests.get", return_value=_resp(AJENO)), \
             mock.patch("core.motores.modelos_declarados", return_value=DECLARADOS):
            self.assertFalse(motores.es_nuestro("http://127.0.0.1:8080/v1/models"))

    def test_si_no_contesta_no_es_nuestro(self):
        from core import motores
        with mock.patch("core.motores.requests.get", side_effect=OSError("nadie")):
            self.assertFalse(motores.es_nuestro("http://127.0.0.1:8080/v1/models"))


# COMO SI ALFA LO TUVIERA DECLARADO, pero sin leer su disco.
#
# ENCONTRADO EL 17 DE OCTUBRE DE 2026 clonando el repo en limpio, como lo hará
# Marc: estas dos pruebas llamaban a `arrancar("llamacpp")` y en un clon no
# existe `data/motores.json` —no se versiona— así que el motor no está
# declarado y devolvía «Motor desconocido». Fallaban en la máquina de
# cualquiera que no fuera Alfa.
#
# Lo que prueban es la lógica del puerto ocupado, no la configuración de Alfa.
# Mismo patrón que `test_modelo_declarado.py` usa desde septiembre.
DECLARADO = {
    "llamacpp": {
        "nombre": "llama.cpp",
        "ejecutable": "C:/falso/llama-server.exe",
        "args": ["--alias", "qwen3.6-35b-a3b"],
        "salud": "http://127.0.0.1:8080/v1/models",
        "puerto": 8080,
    },
}


class ArrancarConElPuertoOcupado(unittest.TestCase):

    def setUp(self):
        from core import motores
        p = mock.patch.object(motores, "_config", lambda: DECLARADO)
        p.start()
        self.addCleanup(p.stop)

    def test_NO_dice_ya_estaba_y_explica_quien_esta(self):
        from core import motores
        with mock.patch("core.motores._responde", return_value=True), \
             mock.patch("core.motores.es_nuestro", return_value=False), \
             mock.patch("core.motores._pid_en_puerto", return_value=42772), \
             mock.patch("core.motores._lanzar") as lanzar:
            r = motores.arrancar("llamacpp")
        self.assertFalse(r["success"])
        self.assertIn("42772", r["error"])
        self.assertIn("otro", r["error"].lower())
        lanzar.assert_not_called()

    def test_el_nuestro_sigue_siendo_ya_estaba(self):
        from core import motores
        with mock.patch("core.motores._responde", return_value=True), \
             mock.patch("core.motores.es_nuestro", return_value=True):
            r = motores.arrancar("llamacpp")
        self.assertTrue(r["success"])
        self.assertTrue(r.get("ya_estaba"))


class AsegurarTampocoSeFia(unittest.TestCase):
    def test_con_un_ajeno_devuelve_error_en_vez_de_hablarle(self):
        from core import exclusivo
        with mock.patch("core.motores._responde", return_value=True), \
             mock.patch("core.motores.es_nuestro", return_value=False), \
             mock.patch("core.motores.arrancar",
                        return_value={"success": False, "error": "En el 8080 hay otro llama-server (PID 42772)."}):
            r = exclusivo.asegurar("llamacpp")
        self.assertFalse(r["success"])
        self.assertIn("otro", r["error"].lower())


if __name__ == "__main__":
    unittest.main()
