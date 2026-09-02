"""Que no repita lo que ya hizo, ni siquiera después de pedir permiso.

El 2026-09-02, a "dime la media de estos números", Violeta ejecutó `python_run`
con el MISMO código dos veces: 112 segundos para algo de un paso.

La causa: cada confirmación corta el bucle y lo vuelve a llamar desde cero, y
el conjunto de "pasos ya hechos" arrancaba vacío en cada vuelta. Así que en la
vuelta nueva el modelo proponía otra vez lo mismo y no había nada que se lo
impidiera. Cada repetición es una vuelta entera al modelo: 30-50 segundos.

Se prueba sin modelo, mirando directamente qué entra en el conjunto: el bucle
completo necesita a Ollama, y una prueba que depende de que hoy el modelo esté
de buenas no sirve para vigilar una regresión.
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def huella(accion, args):
    """La misma que usa el bucle: acción + argumentos, ordenados."""
    return (accion, json.dumps(args or {}, sort_keys=True))


def hechos_al_arrancar(history, approved_step=None):
    """Reproduce cómo se siembra el conjunto al empezar una vuelta."""
    hechos = {huella(h.get("action"), h.get("args"))
              for h in (history or []) if h.get("action")}
    if approved_step:
        hechos.add(huella(approved_step.get("action"),
                          approved_step.get("args")))
    return hechos


PASO = {"action": "python_run", "args": {"codigo": "sum([1,2,3])"}}


class TestNoRepetir(unittest.TestCase):

    def test_al_reanudar_recuerda_lo_ya_hecho(self):
        """El fallo exacto: el historial venía lleno y el conjunto vacío."""
        historial = [{"action": "fs_list", "args": {"path": "C:/AI"}},
                     {"action": "python_run", "args": {"codigo": "sum([1,2,3])"}}]
        hechos = hechos_al_arrancar(historial)
        self.assertIn(huella(PASO["action"], PASO["args"]), hechos)

    def test_el_paso_aprobado_cuenta_como_hecho(self):
        """Se ejecuta al reanudar, así que tiene que quedar marcado.

        Si no, el modelo lo propone otra vez en la misma vuelta y se ejecuta
        dos veces: es literalmente lo que le pasó a Alfa.
        """
        hechos = hechos_al_arrancar([], approved_step=PASO)
        self.assertIn(huella(PASO["action"], PASO["args"]), hechos)

    def test_los_mismos_argumentos_en_otro_orden_son_el_mismo_paso(self):
        a = huella("web_cambio", {"de": "XAU", "a": "USD"})
        b = huella("web_cambio", {"a": "USD", "de": "XAU"})
        self.assertEqual(a, b, "el orden de las claves no puede cambiar la huella")

    def test_argumentos_distintos_no_son_el_mismo_paso(self):
        """Leer dos archivos distintos no es repetirse."""
        hechos = hechos_al_arrancar(
            [{"action": "fs_read", "args": {"path": "a.txt"}}])
        self.assertNotIn(huella("fs_read", {"path": "b.txt"}), hechos)

    def test_sin_historial_no_hay_nada_marcado(self):
        self.assertEqual(hechos_al_arrancar(None), set())
        self.assertEqual(hechos_al_arrancar([]), set())

    def test_una_entrada_sin_accion_no_estorba(self):
        """El historial lleva entradas de aviso que no son pasos."""
        hechos = hechos_al_arrancar([{"human": "un aviso", "result": "x"}])
        self.assertEqual(hechos, set())


class TestElBucleUsaEstaHuella(unittest.TestCase):
    """Que lo de arriba no se quede en una copia que se desincroniza."""

    def test_el_bucle_siembra_desde_el_historial(self):
        fuente = (Path(__file__).parent.parent / "core" / "agent_mode.py").read_text(
            encoding="utf-8")
        self.assertIn("hechos = {_huella(h.get(\"action\"), h.get(\"args\"))", fuente,
                      "el bucle ya no siembra `hechos` desde el historial")

    def test_el_paso_aprobado_se_marca_en_el_bucle(self):
        fuente = (Path(__file__).parent.parent / "core" / "agent_mode.py").read_text(
            encoding="utf-8")
        i_run = fuente.find("_run_step(approved_step")
        self.assertGreater(i_run, 0)
        self.assertIn("hechos.add(_huella(approved_step", fuente[i_run:i_run + 300],
                      "el paso aprobado se ejecuta pero no queda marcado")


if __name__ == "__main__":
    unittest.main(verbosity=2)
