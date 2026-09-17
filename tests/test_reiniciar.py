# -*- coding: utf-8 -*-
"""Poder reiniciar Violeta, y saber desde cuándo lleva encendida.

Alfa, 16 de septiembre de 2026, 23:33: «ya la he intentado correr hoy dos veces
y ha fallado». Y el error en pantalla era el MISMO que se había corregido a las
15:27.

LO QUE PASÓ, medido: el servidor que contestaba era el PID 6436, arrancado a
las 10:22 de la mañana. `Violeta.bat` hace `curl /api/health` y, si alguien
contesta, dice «[OK] Violeta ya estaba en marcha» y abre el navegador. Las dos
veces contestó el proceso de la mañana, y las dos veces el .bat abrió el
navegador contra el código viejo. **No había ninguna forma de reiniciar
Violeta tras un cambio de código**: ni el .bat ni la interfaz.

Que el .bat no lance dos servidores está BIEN. Lo que faltaba son dos cosas:

  · que `/api/health` diga DESDE CUÁNDO lleva encendida y con qué PID, para
    que se vea que es de hace trece horas;
  · una forma de reiniciar: `Violeta.bat reiniciar`.

Sin esto, cada arreglo que se sube se queda en disco sin correr hasta que Alfa
apague el ordenador — y mientras, el error que ya está corregido sigue
saliendo, que es lo peor que le puede pasar a un arreglo.
"""
import os
import sys
import unittest
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class LaSaludDiceDesdeCuando(unittest.TestCase):

    def setUp(self):
        from fastapi.testclient import TestClient
        import server
        self.r = TestClient(server.app).get("/api/health").json()

    def test_trae_la_hora_de_arranque(self):
        self.assertIn("arrancado", self.r)
        cuando = datetime.fromisoformat(self.r["arrancado"])
        self.assertLess((datetime.now() - cuando).total_seconds(), 3600,
                        "la hora de arranque no es de este proceso")

    def test_y_el_pid(self):
        self.assertEqual(self.r.get("pid"), os.getpid())

    def test_sin_perder_lo_que_ya_daba(self):
        self.assertEqual(self.r.get("status"), "ok")
        self.assertIn("version", self.r)


class ElBatSabeReiniciar(unittest.TestCase):

    def setUp(self):
        self.bat = (RAIZ / "Violeta.bat").read_text(encoding="utf-8", errors="replace")

    def test_acepta_reiniciar(self):
        self.assertIn("reiniciar", self.bat.lower())

    def test_y_para_el_proceso_del_puerto_ANTES_de_arrancar(self):
        # Matar por puerto y no por nombre: `taskkill /im pythonw.exe` se
        # llevaría cualquier otro pythonw de Alfa.
        self.assertIn("taskkill", self.bat.lower())
        self.assertIn(":8000", self.bat)
        self.assertIn("netstat", self.bat.lower())

    def test_cuando_ya_estaba_en_marcha_ENSEÑA_desde_cuando(self):
        # Lo que habría ahorrado el día: ver «arrancado 10:22» a las 23:33.
        # La linea del echo, no el comentario de arriba que cuenta la historia
        # y tambien dice «ya estaba en marcha».
        i = self.bat.find("[OK] Violeta ya estaba en marcha")
        self.assertGreater(i, 0)
        despues = self.bat[i:i + 900].lower()
        self.assertIn("arrancado", despues)
        self.assertIn("reiniciar", despues, "no dice cómo reiniciar justo ahí")


if __name__ == "__main__":
    unittest.main()
