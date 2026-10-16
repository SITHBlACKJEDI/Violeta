"""Cuánto espera Violeta a que el modelo empiece a hablar.

EL FALLO — 16 de octubre de 2026, el primer mensaje largo que Alfa le mandó
por Telegram. Violeta no contestó nunca. Medido contra el motor en marcha,
mientras pasaba:

    11:48:39  llega el mensaje
    11:53:22  llama.cpp sigue LEYENDO el prompt: 3.360 de 5.684 tokens
    11:53:3x  empieza a generar  (~295 s despues de llegar el mensaje)
    11:54:50  termina de generar
    -- y en la sesion no hay ni una linea de respuesta --

El plazo de la peticion en streaming eran **300 segundos**, escritos a mano.
Leer el prompt tardo 295. Por cinco segundos.

Y es importante entender QUE mide ese plazo: `requests` lo cuenta como tiempo
sin recibir UN SOLO BYTE, y mientras llama.cpp lee el prompt no manda nada.
O sea que el plazo no limita lo que tarda la respuesta: limita lo que tarda
en EMPEZAR. En esta maquina, con el modelo repartido entre CPU y GPU y un
prompt de 6.500 tokens, empezar son cinco minutos.

Lo peor no es la espera: es que el modelo TERMINO la respuesta --se midio, el
contexto crecio hasta 7.710 tokens-- y se tiro a la basura porque ya nadie
estaba escuchando al otro lado del socket.

El backend ya declaraba `timeout=900` en su constructor. Las dos llamadas en
streaming lo ignoraban y usaban un 300 escrito dentro. No es que el plazo
fuera corto: es que habia DOS plazos y mandaba el que nadie habia elegido.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from backends.llamacpp_backend import LlamacppBackend  # noqa: E402


def _respuesta_falsa():
    r = MagicMock()
    r.raise_for_status.return_value = None
    r.iter_lines.return_value = iter([])
    return r


class EL_PLAZO_ES_EL_QUE_DECLARA_EL_BACKEND(unittest.TestCase):
    """Un numero escrito dentro de una llamada no se puede cambiar desde
    fuera, y nadie se entera de que esta ahi hasta que muerde."""

    def plazos_usados(self, **kw):
        b = LlamacppBackend(model_path="ornith-1.5-35b", timeout=777)
        with patch.object(b, "_asegurar_motor", return_value={"success": True}), \
             patch.object(b, "_supports_chat_endpoint", return_value=True), \
             patch("backends.llamacpp_backend.requests.post",
                   return_value=_respuesta_falsa()) as post:
            list(b.generate_stream("hola", **kw))
        return [c.kwargs.get("timeout") for c in post.call_args_list]

    def test_el_stream_del_chat_usa_el_plazo_declarado(self):
        self.assertEqual(self.plazos_usados(), [777])

    def test_y_no_queda_ningun_300_escrito_a_mano(self):
        """El otro estaba en el reintento del techo de razonar, que es por
        donde pasa CADA turno largo: justo los que mas tardan en empezar."""
        fuente = (Path(__file__).parent.parent / "backends"
                  / "llamacpp_backend.py").read_text(encoding="utf-8")
        codigo = "\n".join(l for l in fuente.splitlines()
                           if not l.strip().startswith("#"))

        lineas = [l.strip() for l in codigo.splitlines() if "timeout=300" in l]

        self.assertEqual(lineas, [],
                         "vuelve a haber un plazo que no es el del backend")


class Y_NO_SE_QUEDA_CORTO_PARA_ESTA_MAQUINA(unittest.TestCase):
    """295 segundos medidos para EMPEZAR a hablar. El plazo tiene que caber
    eso con holgura o Violeta vuelve a tirar respuestas terminadas."""

    def test_el_plazo_por_defecto_cabe_lo_medido(self):
        b = LlamacppBackend()

        self.assertGreaterEqual(b.timeout, 600,
                                "menos de 10 minutos no cubre lo que tarda "
                                "esta maquina en leer un prompt largo")


if __name__ == "__main__":
    unittest.main(verbosity=2)
