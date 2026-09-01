"""Tablero de tareas — el Google Keep de Violeta.

Comparte forma con la biblioteca (cosas con etiquetas, que se crean, editan,
buscan y borran), pero se diferencia en lo único que importa: aquí hay ESTADO.
Una tarea está hecha o pendiente, puede estar fijada arriba, y tiene prioridad.
Una nota de biblioteca no cambia; una tarea es lo que cambia.

Y se conecta con algo que llevaba semanas existiendo vacío: `open_tasks` en la
memoria del agente. Violeta puede consultar qué tiene pendiente Alfa y
recordárselo al saludar.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import tareas


class BaseTareas(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viotar_"))
        p = patch.object(tareas, "ARCHIVO", self.dir / "tareas.json")
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)

    def crear(self, texto="Arreglar el loop guard", **kw):
        return tareas.crear(texto=texto, **kw)


class TestCrear(BaseTareas):

    def test_una_tarea_nace_pendiente(self):
        r = self.crear()

        self.assertTrue(r["success"])
        self.assertFalse(r["tarea"]["hecha"])
        self.assertFalse(r["tarea"]["fijada"])

    def test_una_tarea_sin_texto_se_rechaza(self):
        r = tareas.crear(texto="   ")

        self.assertFalse(r["success"])

    def test_admite_etiquetas_y_prioridad(self):
        r = self.crear(etiquetas=["Violeta", "violeta", " urgente "], prioridad="alta")

        self.assertEqual(sorted(r["tarea"]["etiquetas"]), ["urgente", "violeta"])
        self.assertEqual(r["tarea"]["prioridad"], "alta")

    def test_una_prioridad_inventada_cae_a_normal(self):
        """Que Violeta se invente una prioridad no puede costarnos la tarea."""
        r = self.crear(prioridad="urgentisima")

        self.assertTrue(r["success"])
        self.assertEqual(r["tarea"]["prioridad"], "normal")


class TestMarcar(BaseTareas):

    def test_marcar_hecha_y_deshacerlo(self):
        tid = self.crear()["tarea"]["id"]

        tareas.marcar(tid, True)
        self.assertTrue(tareas.obtener(tid)["hecha"])

        tareas.marcar(tid, False)
        self.assertFalse(tareas.obtener(tid)["hecha"])

    def test_al_marcarla_hecha_queda_la_fecha(self):
        """Sirve para "¿qué hice ayer?", que es media gracia de un tablero."""
        tid = self.crear()["tarea"]["id"]

        tareas.marcar(tid, True)

        self.assertTrue(tareas.obtener(tid)["completada"])

    def test_al_desmarcarla_se_borra_la_fecha(self):
        tid = self.crear()["tarea"]["id"]
        tareas.marcar(tid, True)

        tareas.marcar(tid, False)

        self.assertIsNone(tareas.obtener(tid)["completada"])

    def test_fijar_una_tarea_arriba(self):
        tid = self.crear()["tarea"]["id"]

        tareas.editar(tid, fijada=True)

        self.assertTrue(tareas.obtener(tid)["fijada"])


class TestOrden(BaseTareas):

    def test_las_fijadas_van_primero(self):
        self.crear("Normal")
        segunda = self.crear("Importante")["tarea"]["id"]
        tareas.editar(segunda, fijada=True)

        self.assertEqual(tareas.listar()["tareas"][0]["texto"], "Importante")

    def test_las_hechas_van_al_final(self):
        primera = self.crear("Ya está")["tarea"]["id"]
        self.crear("Pendiente")
        tareas.marcar(primera, True)

        lista = tareas.listar()["tareas"]

        self.assertEqual(lista[-1]["texto"], "Ya está")

    def test_entre_pendientes_manda_la_prioridad(self):
        self.crear("Normalita", prioridad="normal")
        self.crear("Corre prisa", prioridad="alta")

        self.assertEqual(tareas.listar()["tareas"][0]["texto"], "Corre prisa")


class TestFiltrarYBuscar(BaseTareas):

    def setUp(self):
        super().setUp()
        self.crear("Arreglar el loop guard", etiquetas=["violeta", "bug"])
        self.crear("Comprar café", etiquetas=["casa"])
        hecha = self.crear("Escribir el diario", etiquetas=["violeta"])["tarea"]["id"]
        tareas.marcar(hecha, True)

    def test_solo_las_pendientes(self):
        r = tareas.listar(solo="pendientes")

        self.assertEqual(len(r["tareas"]), 2)

    def test_solo_las_hechas(self):
        r = tareas.listar(solo="hechas")

        self.assertEqual(len(r["tareas"]), 1)

    def test_filtrar_por_etiqueta(self):
        self.assertEqual(len(tareas.listar(etiqueta="violeta")["tareas"]), 2)

    def test_buscar_sin_acentos_ni_mayusculas(self):
        self.assertEqual(len(tareas.buscar("CAFE")["tareas"]), 1)

    def test_el_resumen_dice_cuantas_quedan(self):
        r = tareas.resumen()

        self.assertEqual(r["pendientes"], 2)
        self.assertEqual(r["hechas"], 1)


class TestBorrar(BaseTareas):

    def test_borrar_una_tarea(self):
        tid = self.crear()["tarea"]["id"]

        self.assertTrue(tareas.borrar(tid)["success"])
        self.assertEqual(len(tareas.listar()["tareas"]), 0)

    def test_limpiar_las_hechas_de_una_vez(self):
        a = self.crear("Hecha 1")["tarea"]["id"]
        b = self.crear("Hecha 2")["tarea"]["id"]
        self.crear("Pendiente")
        tareas.marcar(a, True); tareas.marcar(b, True)

        r = tareas.limpiar_hechas()

        self.assertEqual(r["borradas"], 2)
        self.assertEqual(len(tareas.listar()["tareas"]), 1)


class TestSaludoConLoPendiente(BaseTareas):
    """Violeta saluda con lo que quedo a medias. Es la mitad de la gracia de
    tener un tablero: que alguien te lo recuerde sin que preguntes."""

    def test_sin_nada_pendiente_no_dice_nada(self):
        """Anunciar "no tienes tareas" todos los dias es ruido."""
        self.assertEqual(tareas.linea_pendientes(), "")

    def test_con_una_tarea_la_nombra(self):
        self.crear("Arreglar el loop guard")

        linea = tareas.linea_pendientes()

        self.assertIn("Arreglar el loop guard", linea)

    def test_con_varias_dice_cuantas(self):
        self.crear("Una"); self.crear("Otra"); self.crear("Y otra")

        linea = tareas.linea_pendientes()

        self.assertIn("3", linea)

    def test_manda_lo_urgente_no_lo_primero_que_apunto(self):
        self.crear("Normalita")
        self.crear("Corre prisa", prioridad="alta")

        self.assertIn("Corre prisa", tareas.linea_pendientes())

    def test_las_hechas_no_cuentan(self):
        hecha = self.crear("Ya esta")["tarea"]["id"]
        tareas.marcar(hecha, True)

        self.assertEqual(tareas.linea_pendientes(), "")


if __name__ == "__main__":
    unittest.main()
