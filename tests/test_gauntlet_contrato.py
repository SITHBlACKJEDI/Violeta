# -*- coding: utf-8 -*-
"""El contrato de datos del Gauntlet: lo que conecta bucle, interfaz, informe y memoria.

Spec §5 (docs/superpowers/specs/2026-09-17-dimension-v-nucleo-agente.md).
Cuatro estructuras, campos en castellano, estado en DISCO: el modelo no tiene
que recordar la noche, la carpeta la recuerda por él.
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
        self.dir = tempfile.mkdtemp(prefix="viogaunt_")
        self._antes = os.environ.get("VIOLETA_GAUNTLETS")
        os.environ["VIOLETA_GAUNTLETS"] = self.dir
        self.addCleanup(self._restaurar)
        from core import gauntlet_contrato as gc
        self.gc = gc

    def _restaurar(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_GAUNTLETS", None)
        else:
            os.environ["VIOLETA_GAUNTLETS"] = self._antes
        shutil.rmtree(self.dir, ignore_errors=True)


class Manifiesto(Base):
    def test_el_nuevo_trae_los_limites_de_la_spec(self):
        m = self.gc.nuevo_manifiesto("Construir una app de notas", "todos los tests pasan")
        self.assertEqual(m["duracion_min"], 30)
        self.assertEqual(m["max_tareas"], 8)
        self.assertEqual(m["max_intentos_por_tarea"], 3)
        # 8 desde M0 (21-sep-2026): la mediana medida es 2 pasos por tarea y
        # el maximo observado 7, en un caso que `fs_grep` ya resuelve en uno.
        # A 42 s por paso, doce pasos por intento eran 25 minutos con los tres
        # reintentos: la corrida entera en una sola tarea atascada.
        self.assertEqual(m["max_pasos_por_intento"], 8)
        self.assertFalse(m["red"])
        self.assertFalse(m["produccion"])
        self.assertIn("fs_write", m["herramientas_permitidas"])
        self.assertNotIn("web_buscar", m["herramientas_permitidas"])
        self.assertTrue(m["workspace"].replace("\\", "/").startswith(self.dir.replace("\\", "/")))

    def test_puede_buscar_TEXTO_dentro_de_su_propio_codigo(self):
        """`fs_grep` en la lista blanca, y no es un detalle de comodidad.

        Una corrida escribe código y a los diez minutos necesita encontrar
        dónde puso una función. Medido el 21 de septiembre de 2026 en el
        propio repo: con `fs_grep` es UN paso y 35 ms; sin ella, el modelo
        improvisa con `fs_search` (que busca por nombre de archivo),
        `findstr` (que no lee UTF-8) y al final `python_run` — cuatro pasos y
        3 minutos 45. Con `max_pasos_por_intento` en 12 y treinta minutos de
        reloj, eso no es incomodidad: es la corrida entera.
        """
        m = self.gc.nuevo_manifiesto("Construir una app de notas", "todos los tests pasan")

        self.assertIn("fs_grep", m["herramientas_permitidas"])

    def test_sin_objetivo_o_sin_liston_no_vale(self):
        ok, motivo = self.gc.validar_manifiesto(self.gc.nuevo_manifiesto("", "x"))
        self.assertFalse(ok); self.assertIn("objetivo", motivo)
        ok, motivo = self.gc.validar_manifiesto(self.gc.nuevo_manifiesto("algo", ""))
        self.assertFalse(ok); self.assertIn("list", motivo.lower())

    def test_produccion_true_NUNCA_vale(self):
        m = self.gc.nuevo_manifiesto("algo", "algo", produccion=True)
        ok, motivo = self.gc.validar_manifiesto(m)
        self.assertFalse(ok); self.assertIn("producci", motivo.lower())

    def test_se_guarda_y_se_lee_igual(self):
        m = self.gc.nuevo_manifiesto("algo", "algo", gid="G007")
        self.gc.guardar_manifiesto(m)
        self.assertEqual(self.gc.leer_manifiesto("G007"), m)

    def test_los_ids_se_dan_en_orden(self):
        self.assertEqual(self.gc.siguiente_id(), "G000")
        self.gc.crear_carpeta("G000"); self.gc.crear_carpeta("G001")
        self.assertEqual(self.gc.siguiente_id(), "G002")


class Tareas(Base):
    def test_la_nueva_esta_pendiente_y_con_su_id(self):
        t = self.gc.nueva_tarea(3, "Crear las pruebas del endpoint")
        self.assertEqual(t["id"], "T003")
        self.assertEqual(t["estado"], "pendiente")
        self.assertEqual(t["intento"], 0)
        self.assertEqual(t["evidencia"], [])
        # Para que el grafo de tareas entre sin migrar datos (delta §6.3).
        self.assertEqual(t["dependencias"], [])

    def test_se_guardan_y_leen(self):
        self.gc.crear_carpeta("G000")
        ts = [self.gc.nueva_tarea(1, "a"), self.gc.nueva_tarea(2, "b")]
        self.gc.guardar_tareas("G000", ts)
        self.assertEqual([t["id"] for t in self.gc.leer_tareas("G000")], ["T001", "T002"])

    def test_los_estados_son_los_de_la_spec(self):
        self.assertEqual(self.gc.ESTADOS,
                         ("pendiente", "en_curso", "verificando", "verificada", "fallida", "abandonada"))


class RegistroYEvidencia(Base):
    def test_anotar_escribe_con_hora_y_nunca_lanza(self):
        self.gc.crear_carpeta("G000")
        self.gc.anotar("G000", "empieza la corrida")
        t = (Path(self.dir) / "G000" / "registro.md").read_text(encoding="utf-8")
        self.assertIn("empieza la corrida", t)
        self.assertIsNone(self.gc.anotar("NO-EXISTE", "nada"))

    def test_la_evidencia_va_en_su_carpeta_por_intento(self):
        self.gc.crear_carpeta("G000")
        ref = self.gc.guardar_evidencia("G000", "T003", 1, {"codigo_salida": 0, "pasados": 7})
        self.assertEqual(ref, "T003-i1")
        self.assertEqual(self.gc.leer_evidencia("G000", ref)["pasados"], 7)
        self.assertTrue((Path(self.dir) / "G000" / "evidencia" / "T003-i1" / "evidencia.json").is_file())


class Constitucion(Base):
    """Las reglas de toda corrida (spec §7.5, directiva §38). En el código, y
    escritas UNA vez en la raíz de Gauntlets: si Alfa la edita, la suya manda."""

    def test_se_escribe_una_vez_y_no_se_pisa(self):
        p = self.gc.asegurar_constitucion()
        self.assertTrue(p.is_file())
        p.write_text("la de Alfa", encoding="utf-8")
        self.gc.asegurar_constitucion()
        self.assertEqual(self.gc.leer_constitucion(), "la de Alfa")

    def test_lleva_las_reglas_que_no_se_negocian(self):
        t = self.gc.CONSTITUCION.lower()
        for palabra in ("producción", "tests", "evidencia", "workspace", "revert", "red",
                        "secretos", "disco"):
            self.assertIn(palabra, t, palabra)


if __name__ == "__main__":
    unittest.main()
