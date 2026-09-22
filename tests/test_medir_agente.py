# -*- coding: utf-8 -*-
"""M0 no puede dar por buena una tarea que no corrió.

EL CASO — 21 de septiembre de 2026, 21:38. Alfa liberó la RAM y pulsó el botón
de reposo, que es exactamente lo que hay que hacer. Se lanzaron las nueve
tareas que faltaban de M0 y esto fue lo que escribió el guion:

    [ 4] Crea C:/AI/pruebas/nota.txt con la fecha de hoy.
         0 s · 0 pasos · done · Estoy en reposo: he soltado los modelos...

**Nueve veces `done`, en cero segundos, sin ejecutar un solo paso.** Violeta
contestó bien —dijo que estaba dormida, que es la verdad— y el guion leyó esa
respuesta como una tarea resuelta, porque esa misma mañana yo había cambiado
la regla a «un `fin` con respuesta es `done`» para arreglar el caso contrario.

UNA MEDIDA QUE INVENTA NUEVE ÉXITOS ES PEOR QUE UNA QUE FALLA. Un error se ve
y se arregla; un `9/9 terminaron` con medianas de cero segundos se archiva, se
cita, y decide `max_pasos_por_intento` con datos que no existen. Es la misma
familia que las trazas falsas del chat: parece registro real.

DOS CIERRES, porque uno solo no basta:
  · antes de empezar se pregunta si está dormida y no se arranca si lo está;
  · y aunque estuviera despierta, una tarea que termina con CERO pasos no es
    `done`: es `sin pasos`, y se cuenta aparte.
El segundo es el que importa: el primero se puede saltar por cien caminos
—dormirse a mitad de tanda, por ejemplo— y el segundo los caza todos.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from tests.medir_agente import estado_de


class TestLoQueNoCorrioNoEsUnExito(unittest.TestCase):

    def test_cero_pasos_NO_es_done(self):
        fin = {"tipo": "fin", "respuesta": "Estoy en reposo: he soltado los modelos."}

        self.assertEqual(estado_de(fin, 0), "sin pasos")

    def test_aunque_traiga_status_done(self):
        # El bucle manda `status` en algunas salidas. Si dice `done` con cero
        # pasos, manda lo que se puede contar: los pasos.
        self.assertEqual(estado_de({"tipo": "fin", "status": "done"}, 0), "sin pasos")

    def test_un_paso_y_respuesta_SI_es_done(self):
        fin = {"tipo": "fin", "respuesta": "En core hay 48 archivos .py."}

        self.assertEqual(estado_de(fin, 1), "done")

    def test_sin_evento_final_se_dice(self):
        self.assertEqual(estado_de(None, 3), "sin fin")

    def test_un_error_se_dice_aunque_hubiera_pasos(self):
        self.assertEqual(estado_de({"tipo": "error", "error": "boom"}, 2), "error")

    def test_el_status_del_bucle_manda_cuando_hubo_pasos(self):
        # `needs_confirm` es un final legítimo y distinto de `done`: la tanda
        # se paró a pedir permiso y eso hay que poder contarlo.
        fin = {"tipo": "fin", "status": "needs_confirm"}

        self.assertEqual(estado_de(fin, 2), "needs_confirm")


class TestNoArrancaDormida(unittest.TestCase):
    """El primer cierre: preguntar antes de gastar una hora de máquina."""

    def test_el_guion_comprueba_el_reposo_antes_de_empezar(self):
        src = (RAIZ / "tests" / "medir_agente.py").read_text(encoding="utf-8")
        self.assertIn("/api/reposo", src)
        self.assertIn("def dormida", src)

    def test_y_lo_dice_en_castellano_con_que_hacer(self):
        src = (RAIZ / "tests" / "medir_agente.py").read_text(encoding="utf-8")
        i = src.index("def dormida")
        # El mensaje vive en `main`, no en la funcion: se busca en todo el
        # archivo, pero tiene que estar y tiene que decir el remedio.
        self.assertIn("botón de reposo", src[i:] + src[:i])


if __name__ == "__main__":
    unittest.main()
