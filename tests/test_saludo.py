"""El saludo es lo primero que Alfa lee cada día. Hoy se contradice.

Tal cual sale el 2026-09-01:

    "Hola Alfa, soy Violeta. Es la primera vez que trabajamos juntos. La última
    vez (2026-08-26): Tema: Alfa. 22 mensajes Tus proyectos activos:
    DemoMemoria, VioletaApp Notas recientes: Acciones de memoria: [memoria]
    guardado en preference Tienes 2 tareas pendientes..."

Tres cosas mal en una frase:

  - "Es la primera vez que trabajamos juntos" y acto seguido "la última vez
    (2026-08-26)". El contador de sesiones dice 1; los episodios dicen que no.
  - "Acciones de memoria: [memoria] guardado en preference" es una línea de
    auditoría interna. No es una nota para Alfa.
  - Todo pegado en un párrafo, sin puntos que separen.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import VioletaAgent


class BaseSaludo(unittest.TestCase):
    def saludar(self, episodios=(), sesiones=1, diario=(), proyectos=()):
        ag = VioletaAgent()
        with patch.object(ag.memory, "needs_user_name", return_value=False), \
             patch.object(ag.memory, "get_user_name", return_value="Alfa"), \
             patch.object(ag.memory, "get_user_profile",
                          return_value={"session_count": sesiones}), \
             patch.object(ag.memory, "get_recent_episodes", return_value=list(episodios)), \
             patch.object(ag.memory, "get_projects", return_value=list(proyectos)), \
             patch.object(ag.memory, "get_daily_log", return_value=list(diario)):
            return ag.get_greeting()["content"]


class TestNoSeContradice(BaseSaludo):

    def test_si_hay_historia_no_dice_que_es_la_primera_vez(self):
        """El caso real: contador a 1 pero con una sesión del 26 de agosto."""
        texto = self.saludar(
            episodios=[{"timestamp": "2026-08-26T10:00:00", "summary": "Tema: Alfa"}],
            sesiones=1)

        self.assertNotIn("primera vez", texto.lower())

    def test_sin_historia_si_puede_decirlo(self):
        texto = self.saludar(episodios=[], sesiones=1)

        self.assertIn("primera vez", texto.lower())


class TestNoEnseñaSusTripas(BaseSaludo):

    def test_no_saca_las_lineas_de_auditoria_de_memoria(self):
        """`Acciones de memoria: [memoria] guardado en preference` es un log
        interno. Enseñárselo a Alfa no le dice nada y ocupa el saludo."""
        texto = self.saludar(
            episodios=[{"timestamp": "2026-08-26T10:00:00", "summary": "Tema: Alfa"}],
            diario=[{"entry": "Acciones de memoria: [memoria] guardado en preference",
                     "category": "memory_ops"}])

        self.assertNotIn("[memoria]", texto)
        self.assertNotIn("Acciones de memoria", texto)

    def test_una_nota_de_verdad_si_sale(self):
        texto = self.saludar(
            diario=[{"entry": "Dejamos a medias el parser de agentes",
                     "category": "nota"}])

        self.assertIn("parser", texto)


class TestSeLeeBien(BaseSaludo):

    def test_va_en_lineas_y_no_en_un_parrafo_pegado(self):
        texto = self.saludar(
            episodios=[{"timestamp": "2026-08-26T10:00:00", "summary": "Tema: Alfa"}],
            proyectos=[{"name": "VioletaApp", "status": "activo"}])

        self.assertIn("\n", texto)

    def test_cada_dato_termina_en_punto(self):
        """Sin puntos, "22 mensajes Tus proyectos activos" se lee como una sola
        frase sin sentido."""
        texto = self.saludar(proyectos=[{"name": "VioletaApp", "status": "activo"}])

        for linea in [l for l in texto.split("\n") if l.strip()]:
            self.assertTrue(linea.rstrip().endswith((".", ":", "?", "!")),
                            f"línea sin cerrar: {linea!r}")


if __name__ == "__main__":
    unittest.main()
