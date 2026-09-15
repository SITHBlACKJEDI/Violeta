# -*- coding: utf-8 -*-
"""Violeta no guarda en memoria un mapa de sus propias capacidades.

EL CASO — 15 de septiembre de 2026. Alfa le preguntó si podía crear, editar y
borrar tareas. Contestó a medias bien y a medias inventado —dijo que editaba
tareas con `fs_edit` y las borraba con `fs_delete`, que son herramientas de
ARCHIVOS, no del tablero— y acto seguido lo guardó en memoria:

    capacidad_tareas_alfa = «tareas_ver SIN permiso,
                             tareas_crear/EDIT/DELETE con permiso»

Eso es peor que contestar mal una vez, por dos motivos:

  · **La memoria se le reinyecta como contexto en cada mensaje.** Una capacidad
    mal apuntada se repite para siempre, y encima con la autoridad de venir de
    su propia memoria.
  · **Envejece sola.** Ese mismo día se añadieron `tareas_mover`,
    `tareas_editar` y `tareas_borrar`: el apunte ya era falso antes de que
    nadie lo leyera.

El guardián de auto-limitaciones no lo cazaba, y hace bien: aquél es para «no
puedo hacer X», y esto no es una limitación sino un mapa equivocado.

LA REGLA: sus capacidades **no se guardan, se consultan**. Están en el código y
`violeta_que_tengo` las lee de ahí. Es el mismo motivo por el que existe
`core/autoconocimiento.py` entero: «un manual escrito a mano envejece en una
semana, y una Violeta que se describe con un manual viejo miente igual que una
que se inventa la descripción».

Y la mitad importante de estas pruebas es la de abajo: **lo que SÍ se guarda**.
Una regla que rechaza preferencias legítimas de Alfa sería peor que el problema.
"""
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
        self.dir = tempfile.mkdtemp(prefix="viomem_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir
        self.addCleanup(self._restaurar)
        from core.agent import VioletaAgent
        self.a = VioletaAgent()

    def _restaurar(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        shutil.rmtree(self.dir, ignore_errors=True)

    def guardar(self, clave, valor, categoria="fact"):
        return self.a._execute_memory_action(
            {"type": "save",
             "data": {"category": categoria, "key": clave, "value": valor}})


class LoQueSeRECHAZA(Base):

    def test_el_apunte_exacto_que_guardo_ese_dia(self):
        r = self.guardar("capacidad_tareas_alfa",
                         "tareas_ver SIN permiso, tareas_crear/EDIT/DELETE "
                         "con permiso")
        self.assertIn("RECHAZADO", r)
        self.assertIn("violeta_que_tengo", r,
                      "rechaza y no dice dónde está la verdad")

    def test_un_inventario_de_lo_que_puede_hacer(self):
        self.assertIn("RECHAZADO",
                      self.guardar("herramientas_disponibles",
                                   "puedo usar fs_read y fs_write sin pedir "
                                   "permiso"))

    def test_que_herramientas_requieren_confirmacion(self):
        self.assertIn("RECHAZADO",
                      self.guardar("permisos",
                                   "shell_run y python_run requieren "
                                   "confirmación de Alfa"))

    def test_y_las_auto_limitaciones_de_siempre_siguen_fuera(self):
        for frase in ("no tengo acceso a internet",
                      "no puedo ejecutar código"):
            self.assertIn("RECHAZADO", self.guardar("x", frase), frase)

    def test_los_verbos_que_faltaban_en_la_lista_vieja(self):
        # Tenía «acceder» y «ejecutar» y ninguno de los cuatro que Violeta usa
        # todos los días. «no puedo leer archivos PDF» pasaba entero.
        for frase in ("no puedo leer archivos PDF",
                      "no puedo escribir en esa carpeta",
                      "no puedo crear archivos nuevos",
                      "no soy capaz de abrir imágenes"):
            self.assertIn("RECHAZADO", self.guardar("x", frase), frase)


class LoQueSIseGuarda(Base):
    """Una regla que se come lo legítimo sería peor que el problema."""

    def test_una_preferencia_que_NOMBRA_una_herramienta(self):
        # «Alfa quiere que use tareas_crear para la compra» es suya y es
        # legítima: nombra una herramienta pero no es un inventario.
        r = self.guardar("lista_compra",
                         "Alfa quiere que use tareas_crear para la lista de "
                         "la compra")
        self.assertNotIn("RECHAZADO", r)

    def test_un_hecho_normal_de_alfa(self):
        self.assertNotIn("RECHAZADO", self.guardar("ciudad", "Floridablanca"))

    def test_un_hecho_del_proyecto(self):
        self.assertNotIn("RECHAZADO",
                         self.guardar("venta", "Violeta se vende el 2 de "
                                               "diciembre de 2026"))

    def test_una_frase_honesta_que_empieza_por_no_puedo(self):
        # «no puedo confirmar la fecha» es honestidad, no una auto-limitación.
        # Por eso los patrones son verbos concretos y no un «no puedo» a secas.
        self.assertNotIn("RECHAZADO",
                         self.guardar("pendiente",
                                      "no puedo confirmar la fecha de la "
                                      "reunión hasta que Alfa la diga"))

    def test_un_aprendizaje_sobre_como_trabaja_alfa(self):
        self.assertNotIn("RECHAZADO",
                         self.guardar("estilo", "Alfa prefiere que le diga lo "
                                                "que no funciona antes que lo "
                                                "que sí", "learning"))


class QuedaConstancia(Base):
    """Un rechazo silencioso no se puede medir ni entender después."""

    def test_el_rechazo_se_apunta_en_el_diario(self):
        self.guardar("capacidad_x", "puedo usar fs_delete con permiso")
        reg = self.a.memory.get_daily_log()
        self.assertTrue(
            any("capacidades" in str(e).lower() for e in reg),
            "rechaza y no queda rastro de que pasó")


if __name__ == "__main__":
    unittest.main()
