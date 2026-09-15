# -*- coding: utf-8 -*-
"""El trabajo de campo: que los datos del ensayo se recojan solos.

Alfa, 15 de septiembre de 2026: «dejemos a qwen3.6 durante tres días… y luego
tres días usando ornith haciendo un test estándar para los dos, además de unos
prompts que yo mismo listaré».

El método es el correcto. Lo que le faltaba es que **los datos no dependan de
que alguien se acuerde**. Un ensayo de seis días donde hay que apuntar a mano
el tiempo de cada respuesta produce datos con agujeros — y los agujeros no son
al azar: faltan justo las veces que uno estaba concentrado trabajando, que son
las que mejor representan el uso real.

Violeta ya medía todo esto en cada vuelta. Sólo que lo enseñaba y lo tiraba.

DOS DECISIONES QUE SE PRUEBAN AQUÍ

  · **La MEDIANA, no la media.** El 15 de septiembre el mismo modelo tardó de
    4,9 a 66,9 segundos en empezar a hablar según la pregunta. Con ese rango,
    la media la mueve una respuesta rara; la mediana dice lo que pasa
    normalmente, que es lo que se percibe.
  · **JSONL y no JSON.** Se añade al final y no se reescribe nada. Un JSON de
    lista hay que leerlo entero, modificarlo y volver a escribirlo en cada
    respuesta, y si Violeta se cierra a media escritura se pierde el ensayo
    entero. Una línea rota se salta; las demás siguen.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viocampo_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir
        self.addCleanup(self._restaurar)

    def _restaurar(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        shutil.rmtree(self.dir, ignore_errors=True)


class SeApuntaYSeLee(Base):

    def test_una_fila_se_guarda_y_vuelve(self):
        from core.campo import apuntar, leer
        self.assertTrue(apuntar(modelo="qwen3.6", modo="chat", total_ms=1200))
        filas = leer()
        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0]["modelo"], "qwen3.6")
        self.assertIn("cuando", filas[0])

    def test_se_AÑADE_no_se_reescribe(self):
        from core.campo import apuntar, leer
        for i in range(5):
            apuntar(modelo="m", total_ms=i)
        self.assertEqual(len(leer()), 5)

    def test_una_linea_rota_no_se_lleva_las_demas(self):
        from core.campo import apuntar, leer
        apuntar(modelo="buena1")
        p = Path(self.dir) / "campo.jsonl"
        with p.open("a", encoding="utf-8") as fh:
            fh.write("{esto no es json\n")
        apuntar(modelo="buena2")
        nombres = [f.get("modelo") for f in leer()]
        self.assertEqual(nombres, ["buena1", "buena2"])

    def test_sin_archivo_todavia_no_rompe(self):
        from core.campo import leer, resumen
        self.assertEqual(leer(), [])
        self.assertEqual(resumen()["total"], 0)

    def test_apuntar_NUNCA_lanza(self):
        # Si esto pudiera fallar hacia arriba, el día que el disco se llene
        # Violeta dejaría de contestar por no poder apuntar cuánto tardó en
        # contestar.
        from core.campo import apuntar
        os.environ["VIOLETA_DATA_DIR"] = "Z:/carpeta/que/no/existe/jamas"
        self.assertFalse(apuntar(modelo="x"))


class SeFiltra(Base):

    def test_por_modelo_y_por_modo(self):
        from core.campo import apuntar, leer
        apuntar(modelo="a", modo="chat")
        apuntar(modelo="a", modo="agente")
        apuntar(modelo="b", modo="chat")
        self.assertEqual(len(leer(modelo="a")), 2)
        self.assertEqual(len(leer(modo="chat")), 2)
        self.assertEqual(len(leer(modelo="a", modo="chat")), 1)

    def test_por_fecha_para_poder_separar_los_tres_dias(self):
        # Es lo que permite comparar «los tres días de qwen» con «los tres de
        # ornith» sin borrar nada.
        from core.campo import apuntar, leer
        apuntar(modelo="a")
        self.assertEqual(len(leer(desde="2000-01-01")), 1)
        self.assertEqual(len(leer(desde="2099-01-01")), 0)


class ElResumenDiceLoQueImporta(Base):

    def _cargar(self):
        from core.campo import apuntar
        # Un modelo lento con una respuesta rarísima, para que se vea la
        # diferencia entre media y mediana.
        for ms in (10000, 11000, 12000, 13000, 200000):
            apuntar(modelo="lento", modo="chat", hasta_1a_ms=ms, total_ms=ms,
                    razonando=500, tok_s=24.0, salida_tok=100, vacia=False)
        for ms in (30000, 31000, 32000):
            apuntar(modelo="rapido", modo="agente", hasta_1a_ms=ms, total_ms=ms,
                    razonando=100, tok_s=25.0, salida_tok=200, vacia=False)

    def test_usa_la_MEDIANA_y_no_la_media(self):
        # Media de (10,11,12,13,200) = 49,2 s. Mediana = 12 s. Lo que se
        # percibe es 12.
        self._cargar()
        from core.campo import resumen
        m = {x["modelo"]: x for x in resumen()["modelos"]}
        self.assertEqual(m["lento"]["hasta_1a_s"], 12.0,
                         "una respuesta rara mueve el resumen entero")

    def test_dice_CUANTAS_muestras_hay(self):
        # Importa más que los números: con tres respuestas no se decide nada,
        # y sin verlo escrito es fácil olvidarlo. La tabla del 15 de septiembre
        # tenía n=3 por modelo y ya parecía concluyente.
        self._cargar()
        from core.campo import resumen
        m = {x["modelo"]: x for x in resumen()["modelos"]}
        self.assertEqual(m["lento"]["n"], 5)
        self.assertEqual(m["rapido"]["n"], 3)

    def test_separa_chat_de_agente(self):
        self._cargar()
        from core.campo import resumen
        m = {x["modelo"]: x for x in resumen()["modelos"]}
        self.assertEqual(m["lento"]["chat"], 5)
        self.assertEqual(m["rapido"]["agente"], 3)

    def test_cuenta_las_respuestas_VACIAS(self):
        # El número que más duele y el que menos se mira.
        from core.campo import apuntar, resumen
        for v in (False, False, True, False):
            apuntar(modelo="m", modo="chat", vacia=v, hasta_1a_ms=1000,
                    total_ms=1000)
        m = resumen()["modelos"][0]
        self.assertEqual(m["vacias"], 1)
        self.assertEqual(m["vacias_pct"], 25.0)


class EstaEnchufado(unittest.TestCase):
    """Un registro que nadie llama no recoge nada."""

    def test_el_chat_apunta_al_terminar(self):
        src = (RAIZ / "core" / "agent.py").read_text(encoding="utf-8")
        self.assertIn("from .campo import apuntar", src)
        self.assertIn('modo="chat"', src)

    def test_y_mide_el_tiempo_hasta_la_PRIMERA_palabra(self):
        # La columna que decide: lo que se percibe como «rápido» no es la
        # velocidad por token, es cuánto tarda en empezar a hablar.
        src = (RAIZ / "core" / "agent.py").read_text(encoding="utf-8")
        self.assertIn("hasta_1a_ms", src)
        self.assertIn("_primera[0] is None", src)

    def test_el_agente_tambien(self):
        # Con sólo el chat, la mitad del uso real quedaría fuera del ensayo.
        src = (RAIZ / "server.py").read_text(encoding="utf-8")
        self.assertIn('modo="agente"', src)

    def test_hay_endpoint_para_verlo(self):
        src = (RAIZ / "server.py").read_text(encoding="utf-8")
        self.assertIn('"/api/campo"', src)


if __name__ == "__main__":
    unittest.main()
