"""La biblioteca de Violeta: que sepa siempre dónde está todo.

Alfa guarda links, rutas de modelos, fragmentos de código y notas por diez
sitios distintos. La idea viene de su propia Celestia bibliotecaria; aquí vive
dentro de Violeta, para que además pueda consultarla ella misma.

POR QUÉ EN SU PROPIO ARCHIVO Y NO EN memory.json
------------------------------------------------
memory.json se inyecta entero en cada prompt. Una biblioteca de doscientos
recursos ahí dentro se comería el contexto de un modelo de 32K sin dar nada a
cambio: Violeta no necesita recordar de memoria todos los links, necesita
saber buscarlos.
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import biblioteca as bib


class BaseBiblioteca(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viobib_"))
        p = patch.object(bib, "ARCHIVO", self.dir / "biblioteca.json")
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)

    def guardar(self, titulo="MCP Servers", tipo="link",
                contenido="https://github.com/modelcontextprotocol/servers",
                etiquetas=("mcp", "servers")):
        return bib.guardar(titulo=titulo, tipo=tipo, contenido=contenido,
                           etiquetas=list(etiquetas))


class TestGuardar(BaseBiblioteca):

    def test_guardar_devuelve_el_recurso_con_su_id(self):
        r = self.guardar()

        self.assertTrue(r["success"])
        self.assertTrue(r["recurso"]["id"])
        self.assertEqual(r["recurso"]["titulo"], "MCP Servers")

    def test_lo_guardado_sobrevive_a_releer_el_archivo(self):
        self.guardar()

        self.assertEqual(len(bib.listar()["recursos"]), 1)

    def test_un_recurso_sin_titulo_se_rechaza(self):
        r = bib.guardar(titulo="  ", tipo="nota", contenido="algo")

        self.assertFalse(r["success"])
        self.assertIn("título", r["error"].lower())

    def test_un_recurso_sin_contenido_se_rechaza(self):
        r = bib.guardar(titulo="Algo", tipo="nota", contenido="")

        self.assertFalse(r["success"])

    def test_las_etiquetas_se_normalizan_a_minusculas_y_sin_repetir(self):
        r = self.guardar(etiquetas=["MCP", "mcp", "  Servers  "])

        self.assertEqual(sorted(r["recurso"]["etiquetas"]), ["mcp", "servers"])

    def test_un_tipo_desconocido_cae_a_nota_en_vez_de_fallar(self):
        """Que Violeta invente un tipo raro no debe perder el recurso."""
        r = bib.guardar(titulo="X", tipo="chorrada", contenido="y")

        self.assertTrue(r["success"])
        self.assertEqual(r["recurso"]["tipo"], "nota")


class TestBuscar(BaseBiblioteca):

    def setUp(self):
        super().setUp()
        self.guardar("MCP Servers", "link", "https://github.com/modelcontextprotocol/servers", ["mcp"])
        self.guardar("Ruta del Qwen3.6", "ruta",
                     "C:/DISCOPLUTON/EXPELABS/models/Qwen3.6-35B-A3B.gguf", ["modelo", "llamacpp"])
        self.guardar("Lanzar llama.cpp", "codigo",
                     "llama-server.exe -m modelo.gguf --jinja", ["llamacpp", "comando"])

    def test_busca_en_el_titulo(self):
        r = bib.buscar("qwen")

        self.assertEqual(len(r["recursos"]), 1)
        self.assertIn("Qwen", r["recursos"][0]["titulo"])

    def test_busca_tambien_dentro_del_contenido(self):
        r = bib.buscar("modelcontextprotocol")

        self.assertEqual(len(r["recursos"]), 1)

    def test_busca_por_etiqueta(self):
        r = bib.buscar("llamacpp")

        self.assertEqual(len(r["recursos"]), 2)

    def test_la_busqueda_no_distingue_mayusculas_ni_acentos(self):
        self.guardar("Guía de gramáticas GBNF", "guia", "root ::= objeto", ["gbnf"])

        self.assertEqual(len(bib.buscar("guia de gramaticas")["recursos"]), 1)

    def test_sin_consulta_devuelve_todo(self):
        self.assertEqual(len(bib.buscar("")["recursos"]), 3)

    def test_filtrar_por_etiqueta_exacta(self):
        r = bib.listar(etiqueta="modelo")

        self.assertEqual(len(r["recursos"]), 1)

    def test_las_etiquetas_vienen_con_su_cuenta(self):
        etiquetas = dict(bib.etiquetas())

        self.assertEqual(etiquetas["llamacpp"], 2)
        self.assertEqual(etiquetas["mcp"], 1)


class TestEditarYBorrar(BaseBiblioteca):

    def test_renombrar_un_recurso(self):
        rid = self.guardar()["recurso"]["id"]

        r = bib.editar(rid, titulo="Servidores MCP")

        self.assertTrue(r["success"])
        self.assertEqual(bib.obtener(rid)["titulo"], "Servidores MCP")

    def test_editar_solo_cambia_lo_que_le_pasas(self):
        rid = self.guardar()["recurso"]["id"]

        bib.editar(rid, titulo="Otro nombre")

        self.assertIn("modelcontextprotocol", bib.obtener(rid)["contenido"])

    def test_editar_deja_constancia_de_cuando(self):
        rid = self.guardar()["recurso"]["id"]
        antes = bib.obtener(rid)["modificado"]

        bib.editar(rid, notas="revisado")

        self.assertNotEqual(bib.obtener(rid)["modificado"], antes)

    def test_editar_algo_que_no_existe_lo_dice(self):
        r = bib.editar("no-existe", titulo="X")

        self.assertFalse(r["success"])

    def test_borrar_lo_quita(self):
        rid = self.guardar()["recurso"]["id"]

        self.assertTrue(bib.borrar(rid)["success"])
        self.assertEqual(len(bib.listar()["recursos"]), 0)

    def test_borrar_dos_veces_no_revienta(self):
        rid = self.guardar()["recurso"]["id"]
        bib.borrar(rid)

        self.assertFalse(bib.borrar(rid)["success"])


class TestOrden(BaseBiblioteca):

    def test_lo_ultimo_tocado_va_primero(self):
        a = self.guardar("Primero", "nota", "a", [])["recurso"]["id"]
        self.guardar("Segundo", "nota", "b", [])
        bib.editar(a, notas="lo toco ahora")

        self.assertEqual(bib.listar()["recursos"][0]["titulo"], "Primero")


if __name__ == "__main__":
    unittest.main()
