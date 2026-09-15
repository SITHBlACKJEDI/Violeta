# -*- coding: utf-8 -*-
"""Un solo modelo cargado: descargar ANTES de cargar, y comprobarlo.

EL DÍA QUE SE PAGÓ — 15 de septiembre de 2026. Alfa **congeló el ordenador** al
elegir Ornith-1.5-35B para el chat teniendo ya otro modelo cargado. Medido
reproduciendo el escenario:

    RAM ocupada    11,18 GB + 8,40 GB
    RAM libre      1,67 de 32 GB
    velocidad      **2,29 tok/s**  (contra 24 normales)

Un colapso de diez veces por paginación a disco. Y la aritmética no deja
margen: un MoE de 35B en Q4_K_M son unos 20 GB de RAM más unos 7 de VRAM. Dos
no caben en 32 GB. **No es un fallo, es un límite físico** — por eso la
respuesta no puede ser avisar, tiene que ser impedirlo.

POR QUÉ NO BASTABA `core/sitio.py`, escrito esa misma mañana: suelta el cerebro
que no se usa **al ir a responder**, y el congelamiento ocurre antes, **al
elegir**. Entre una cosa y la otra la máquina ya está de rodillas.

LO QUE MÁS SE PRUEBA AQUÍ SON LAS TRES ESPERAS. Ninguna es opcional y las tres
se aprendieron rompiéndolas:

  1. que el proceso MUERA — `taskkill` vuelve antes de que el sistema acabe
  2. que la RAM VUELVA — que el proceso desaparezca no es que haya memoria
  3. que el nuevo CONTESTE — cargar un 35B tarda de 15 a 45 segundos
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import exclusivo  # noqa: E402


class LosDeLaNubeSonLaExcepcion(unittest.TestCase):
    """No ocupan memoria local: no hay nada que soltar ni por qué esperar."""

    def test_reconoce_los_cloud(self):
        for m in ("glm-5:cloud", "qwen3-coder:480b-cloud", "kimi-k2:1t-cloud"):
            self.assertTrue(exclusivo.es_nube(m), m)

    def test_y_no_confunde_los_locales(self):
        for m in ("ornith-1.5-35b", "qwen3.5:9b", "qwen3.6-35b-a3b"):
            self.assertFalse(exclusivo.es_nube(m), m)

    def test_cambiar_a_uno_de_nube_NO_suelta_nada(self):
        with patch("core.exclusivo.soltar_todo") as soltar:
            r = exclusivo.cambiar_a("ollama_local", "glm-5:cloud")
        self.assertTrue(r["success"])
        self.assertTrue(r["nube"])
        soltar.assert_not_called()


class SueltaTodoAntesDeCargar(unittest.TestCase):

    def test_suelta_los_de_ollama_y_para_llamacpp(self):
        with patch("core.reposo.cargados",
                   return_value=[{"nombre": "qwen3.5:9b"}]), \
                patch("core.reposo._soltar", return_value=True) as soltar, \
                patch("core.motores.estado", return_value={"vivo": True}), \
                patch("core.motores.parar",
                      return_value={"success": True}) as parar, \
                patch("core.exclusivo._esperar_ram",
                      return_value={"antes_gb": 2, "despues_gb": 20}):
            r = exclusivo.soltar_todo()
        self.assertTrue(r["success"])
        soltar.assert_called_once_with("qwen3.5:9b")
        parar.assert_called_once_with("llamacpp")

    def test_puede_salvar_el_destino_si_ya_esta_cargado(self):
        # Recargar el que ya está es pagar la carga dos veces para nada.
        with patch("core.reposo.cargados",
                   return_value=[{"nombre": "qwen3.5:9b"}]), \
                patch("core.reposo._soltar", return_value=True) as soltar, \
                patch("core.motores.estado", return_value={"vivo": False}), \
                patch("core.exclusivo._esperar_ram",
                      return_value={"antes_gb": 2, "despues_gb": 2}):
            exclusivo.soltar_todo(menos="qwen3.5:9b")
        soltar.assert_not_called()

    def test_un_fallo_al_soltar_se_DICE_no_se_traga(self):
        with patch("core.reposo.cargados", return_value=[]), \
                patch("core.motores.estado", return_value={"vivo": True}), \
                patch("core.motores.parar",
                      return_value={"success": False, "error": "sigue vivo"}), \
                patch("core.exclusivo._esperar_ram",
                      return_value={"antes_gb": 2, "despues_gb": 2}):
            r = exclusivo.soltar_todo()
        self.assertFalse(r["success"])
        self.assertTrue(any("sigue vivo" in str(p.get("error", ""))
                            for p in r["pasos"]))


class LasTresEsperas(unittest.TestCase):

    def test_espera_a_que_la_RAM_vuelva_y_no_solo_a_que_el_proceso_muera(self):
        # Windows tarda en devolver 20 GB. Sin esta espera se lanza el
        # siguiente sobre una máquina que todavía está limpiando, que es
        # exactamente como se llega a 1,67 GB libres.
        libres = iter([2.0, 5.0, 12.0, 19.0, 19.0, 19.0])
        with patch("core.exclusivo._libre_gb", lambda: next(libres, 19.0)), \
                patch("time.sleep"):
            r = exclusivo._esperar_ram(2.0, segundos=30)
        self.assertGreater(r["despues_gb"], r["antes_gb"])

    def test_no_espera_eternamente_si_la_RAM_no_vuelve(self):
        # Si el sistema ya no devuelve nada más, seguir esperando sólo pierde
        # tiempo delante de Alfa.
        with patch("core.exclusivo._libre_gb", return_value=2.0), \
                patch("time.sleep") as dormir:
            exclusivo._esperar_ram(2.0, segundos=30)
        self.assertLessEqual(dormir.call_count, 5,
                             "se queda esperando una memoria que no vuelve")

    def test_no_da_por_listo_llamacpp_hasta_que_CONTESTA(self):
        # Habilitar la interfaz antes es garantizar que las primeras peticiones
        # fallen, y que Alfa lo lea como «Violeta está rota».
        with patch("core.exclusivo.soltar_todo",
                   return_value={"success": True, "pasos": []}), \
                patch("core.motores.arrancar",
                      return_value={"success": True, "salud": "http://x/health"}), \
                patch("core.motores.estado",
                      return_value={"salud": "http://x/health"}), \
                patch("core.exclusivo._esperar_salud",
                      return_value=False) as salud:
            r = exclusivo.cambiar_a("llamacpp", "qwen3.6-35b-a3b")
        salud.assert_called_once()
        self.assertFalse(r["success"])
        self.assertIn("no contestó", r["error"])

    def test_si_contesta_si_da_por_listo(self):
        with patch("core.exclusivo.soltar_todo",
                   return_value={"success": True, "pasos": []}), \
                patch("core.motores.arrancar",
                      return_value={"success": True, "salud": "http://x/health"}), \
                patch("core.motores.estado",
                      return_value={"salud": "http://x/health"}), \
                patch("core.exclusivo._esperar_salud", return_value=True):
            r = exclusivo.cambiar_a("llamacpp", "qwen3.6-35b-a3b")
        self.assertTrue(r["success"])


class LaPacienciaDeMatar(unittest.TestCase):
    """`taskkill` vuelve antes de que el sistema haya terminado."""

    def test_espera_bastante_mas_que_cuatro_segundos(self):
        # Eran 10 × 0,4 = 4 s, y un 35B tarda más en irse. Quien llama arranca
        # el siguiente en cuanto le decimos que sí.
        src = (RAIZ / "core" / "motores.py").read_text(encoding="utf-8")
        i = src.index("Soltar 16 GB no es instantáneo")
        bloque = src[i:i + 1400]
        import re
        m = re.search(r"for _ in range\((\d+)\)", bloque)
        self.assertTrue(m)
        self.assertGreaterEqual(int(m.group(1)) * 0.4, 25,
                                "no da tiempo a soltar un 35B")


class EstaEnchufadoAlElegirModelo(unittest.TestCase):
    """El único momento útil es al elegir, no al responder."""

    def test_guardar_la_seleccion_llama_a_cambiar_a(self):
        src = (RAIZ / "server.py").read_text(encoding="utf-8")
        i = src.index("async def save_model_selections")
        cuerpo = src[i:i + 3000]
        self.assertIn("cambiar_a", cuerpo,
                      "se elige el modelo y no se suelta el anterior: así se "
                      "congeló la máquina")

    def test_y_guardar_funciona_aunque_el_cambio_falle(self):
        # Si no, un motor que no arranca dejaría a Alfa sin poder ni elegir.
        src = (RAIZ / "server.py").read_text(encoding="utf-8")
        i = src.index("from core.exclusivo import cambiar_a")
        self.assertIn("except Exception", src[i:i + 700])


if __name__ == "__main__":
    unittest.main()


class ElSuccessDeSoltarNoPisaElDeCambiar(unittest.TestCase):
    """Un fallo que encontró su propia prueba.

    Estaba `{"success": False, **suelta}` — y `suelta` trae su propio
    `success: True`, que lo pisaba. O sea que `cambiar_a` decía que había ido
    bien justo cuando acababa de fallar la espera de salud. En un diccionario
    literal, lo que va después gana.
    """

    def test_soltar_bien_no_convierte_un_fallo_en_exito(self):
        with patch("core.exclusivo.soltar_todo",
                   return_value={"success": True, "pasos": [],
                                 "antes_gb": 2, "despues_gb": 20}), \
                patch("core.motores.arrancar",
                      return_value={"success": False, "error": "no arranca"}):
            r = exclusivo.cambiar_a("llamacpp", "qwen3.6-35b-a3b")
        self.assertFalse(r["success"])
        self.assertIn("no arranca", r["error"])

    def test_y_el_detalle_de_lo_soltado_sigue_llegando(self):
        # Quitarlo del resultado para arreglar el pisado habría perdido la
        # información de cuánta memoria se liberó, que es lo que Alfa quiere
        # ver.
        with patch("core.exclusivo.soltar_todo",
                   return_value={"success": True, "pasos": [],
                                 "antes_gb": 2, "despues_gb": 20}), \
                patch("core.motores.arrancar", return_value={"success": True}), \
                patch("core.motores.estado", return_value={"salud": ""}), \
                patch("core.exclusivo._esperar_salud", return_value=True):
            r = exclusivo.cambiar_a("llamacpp", "qwen3.6-35b-a3b")
        self.assertTrue(r["success"])
        self.assertEqual(r["solto"]["despues_gb"], 20)
        self.assertTrue(r["solto_ok"])
