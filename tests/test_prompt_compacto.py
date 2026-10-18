"""Que el prompt sea corto SIN que Violeta pierda nada.

El primer carácter de cada respuesta tardaba 36 segundos en aparecer. Eso no es
la aplicación: es lo que el modelo tarda en PROCESAR el prompt antes de generar
nada. Su prompt de chat eran 9.175 caracteres, y el 44% se lo llevaba el bloque
de herramientas de memoria — siete plantillas, cinco ejemplos completos y siete
reglas que se repetían entre sí.

Este archivo existe para que el recorte no se convierta en una amputación. Fija
lo que TIENE que sobrevivir; el resto puede encogerse todo lo que haga falta.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import VioletaTestCase
from core.prompts import MEMORY_TOOLS_BLOCK, build_system_prompt
from core.agent import VioletaAgent


class TestElContratoDeMemoriaSobrevive(unittest.TestCase):
    """Sin esto Violeta no sabría guardar nada, por muy corto que sea el prompt."""

    def test_estan_las_cuatro_acciones(self):
        for accion in ("[MEMORY:save]", "[MEMORY:delete]",
                       "[MEMORY:search]", "[MEMORY:read_session]"):
            self.assertIn(accion, MEMORY_TOOLS_BLOCK, f"falta {accion}")

    def test_estan_todas_las_categorias(self):
        for cat in ("fact", "preference", "skill", "learning",
                    "project", "personality_evolution", "user_note"):
            self.assertIn(cat, MEMORY_TOOLS_BLOCK, f"falta la categoría {cat}")

    def test_se_cierra_el_bloque(self):
        self.assertIn("[/MEMORY]", MEMORY_TOOLS_BLOCK)

    def test_queda_al_menos_un_ejemplo_resuelto(self):
        """Un contrato sin ejemplo lo cumple mal cualquier modelo pequeño."""
        self.assertIn('{"category":', MEMORY_TOOLS_BLOCK.replace(" ", ""))

    def test_sigue_diciendo_que_el_bloque_es_invisible(self):
        """Si no, Violeta se disculpa por 'escribir cosas raras' al usuario."""
        self.assertIn("invisible", MEMORY_TOOLS_BLOCK.lower())

    def test_sigue_exigiendo_json_estricto(self):
        self.assertIn("JSON", MEMORY_TOOLS_BLOCK)


class TestElTamano(unittest.TestCase):
    """El límite es el punto de este trabajo: sin número, se vuelve a inflar."""

    def test_el_bloque_de_memoria_cabe_en_la_mitad(self):
        self.assertLess(len(MEMORY_TOOLS_BLOCK), 1500,
                        f"el bloque de memoria son {len(MEMORY_TOOLS_BLOCK)} chars")


class TestElPromptEntero(VioletaTestCase):

    # EL NÚMERO, Y POR QUÉ SE MUEVE UNA VEZ — 15 de septiembre de 2026.
    #
    # Empezó en 6.000 porque el prompt eran 9.175 y el primer carácter tardaba
    # 36 segundos. Ese 6.000 nunca fue un precipicio medido: era un techo
    # redondo para que el recorte no se deshiciera solo.
    #
    # Hoy se pasó a 6.039 al añadir las tres herramientas de tablero que
    # faltaban —mover, editar y borrar—, que son capacidades de verdad y no
    # relleno. Contorsionar el texto para ahorrar 39 caracteres habría sido
    # peor ingeniería que mover un número redondo.
    #
    # LO QUE HAY QUE HACER LA PRÓXIMA VEZ, y no es volver a subirlo: cada
    # herramienta nueva cuesta unos 15 caracteres aquí, porque el bloque lista
    # los 33 nombres uno a uno. Cuando esto vuelva a apretar, la respuesta es
    # AGRUPAR los nombres por familia, no seguir corriendo la línea.
    #
    # 16 DE SEPTIEMBRE: SE PROBÓ AGRUPAR, Y SALE PEOR. MEDIDO.
    #
    # El tope estaba en rojo al empezar el día —6.309 contra 6.300, heredado
    # del commit anterior— y la nota de arriba decía qué hacer: agrupar los
    # nombres por familia. Se hizo, con los nombres ENTEROS (nunca
    # `fs_(read, write)`: Violeta ya se inventó `fs_edit` teniéndolos delante
    # completos, y obligarla a montar el nombre juntando dos trozos es pedirlo
    # otra vez). Espacio dentro de cada familia, «·» entre familias.
    #
    # Resultado medido: **6.309 → 6.312**. Peor. La aritmética, después:
    # con 37 herramientas hay una docena de familias de UNA sola —`avisar`,
    # `reloj`, `shell_run`, `python_run`, `violeta_que_tengo`…— y cada una
    # paga un separador de tres caracteres donde antes pagaba una coma de dos.
    # Lo que se ahorra dentro de `fs_` y `web_` no cubre eso.
    #
    # Así que se revirtió y se mueve el número, con lo probado escrito aquí
    # para que nadie lo vuelva a intentar creyendo que es gratis.
    #
    # Y LO QUE DE VERDAD IMPORTA, medido el mismo día: el prompt en la máquina
    # de Alfa son **10.433** caracteres, no 6.312. La diferencia son sus
    # memorias, que entran sin tope y sin guardia. Este tope vigila al ratón.
    #
    # 23:53 DEL MISMO DÍA: +131 por el bloque RELOJ Y TABLERO. Se probó en un
    # turno real que sin él Violeta contesta «son las 16:30 y tienes 1 tarea»
    # a las 23:42 con 97 tareas. Un bloque que corrige una alucinación
    # verificada vale más que un número redondo; se recortó su cabecera en 43
    # caracteres antes de mover el tope, y va el ÚLTIMO para no romper la
    # caché de prefijo de llama.cpp cada minuto.
    #
    # 21 DE SEPTIEMBRE: +9 por `fs_grep`, la herramienta de buscar TEXTO dentro
    # de los archivos. Nueve caracteres —el contador de herramientas y su
    # familia— a cambio de lo que costaba no tenerla: ese mismo dia, «busca en
    # core donde aparece TECHO_RAZONAR» le costo al agente CUATRO pasos y 3
    # minutos 45 (fs_search por nombre, findstr sin UTF-8, y un os.walk a mano
    # con python_run). Con ella: un paso y 35 ms, medido. El tope vigila que el
    # prompt no se infle solo, no que Violeta no aprenda a hacer su trabajo.
    #
    # 14 DE OCTUBRE: +48 por el tercer ejemplo del bloque [AGENTE], el de
    # MOSTRAR un archivo. Lo pago lo que costaba no tenerlo, medido el mismo
    # dia con la MISMA peticion en los dos modos:
    #
    #     modo agente:  fs_mostrar · 1 paso · 464 lineas, byte a byte
    #     modo chat:    fs_read    · «tengo solo las lineas 1 a 179 de 464»
    #
    # En agente funciona porque alli el modelo TIENE la lista de herramientas.
    # En el chat no hay lista: lo unico que ve del modo agente son los ejemplos
    # de este bloque, y los dos que habia eran «lee» y «ejecuta». Alfa decia
    # «muestrame» y el modelo lo mapeaba al mas parecido que tenia: «lee».
    #
    # Es el C6a de su propio roadmap, escrito el 7 de septiembre --«el bloque
    # [AGENTE] da dos ejemplos y los dos son de archivos, asi que el modelo
    # generaliza de lo que ve»-- mordiendo cinco semanas despues con otra
    # herramienta. Para el chat, una capacidad sin ejemplo no existe.
    #
    # Antes de mover el numero se recortaron 85 caracteres del propio bloque:
    # «muestra EN PANTALLA el archivo» (lo dice la linea de debajo) y la
    # explicacion, de cinco lineas a dos.
    #
    # 16 DE OCTUBRE: +58 por `fs_mostrar`, que aparece en el bloque de
    # capacidades porque Violeta ya sabe ENSEÑAR un archivo, no solo leerlo.
    # Lo que costaba no tenerla, medido el 14 con la misma peticion en los dos
    # modos: en agente `fs_mostrar` daba las 464 lineas en UN paso, byte a
    # byte; en chat `fs_read` daba «tengo solo las lineas 1 a 179» y una
    # parafrasis. El tope admite que Violeta aprenda; esto es aprender.
    #
    # Y UN MARGEN DE 14, QUE NO ES PEREZA. Descubierto el mismo dia: este
    # numero NO depende solo del codigo. El bloque del cerebro escribe el
    # NOMBRE del modelo elegido, asi que cambiar en el selector de
    # `ornith-1.5-35b` a `qwen3.6-35b-a3b` mueve el prompt dos caracteres, y
    # la prueba saltaba acusando al codigo de algo que habia hecho Alfa en la
    # interfaz. El margen cubre un nombre de modelo razonablemente mas largo;
    # cualquier crecimiento de verdad lo sigue cazando.
    # 16 DE OCTUBRE, SEGUNDA ANOTACIÓN: 6.720 → 6.800, y NO porque el prompt
    # haya crecido. Cambió lo que se mide. Hasta hoy el bloque del cerebro
    # entraba en la cuenta con el tamaño que tuviera ese rato —432 con el motor
    # apagado, 558 con Ornith cargado—, así que el número medía el estado de la
    # máquina tanto como el código. Ahora entra fijado en su forma más larga
    # (580) y la cuenta es estable: +22 sobre la medida viva de hoy, más un
    # margen de 14 para el reloj, que también se escribe solo.
    #
    # El tope viejo y el nuevo NO son comparables. Lo que sigue valiendo es
    # para qué está: que nadie meta texto en el prompt sin darse cuenta.
    # 17 DE OCTUBRE: 6.800 → 7.500, y otra vez NO porque el prompt haya
    # crecido: cambió lo que se mide. Ahora entran fijados los TRES bloques
    # que escribe la máquina —cerebro, ficha y capacidades— en su forma más
    # larga, con holgura sobre lo real (1.494 contra 1.319, y 1.672 contra
    # 1.180). Esa holgura es el precio de que el número no dependa de dónde
    # esté instalada Violeta.
    #
    # Los topes de antes y éste NO son comparables. Lo que sigue valiendo es
    # para qué está: que nadie meta texto en el prompt sin darse cuenta.
    TOPE = 7500

    # EL BLOQUE DEL CEREBRO SE FIJA PARA MEDIR — 16 de octubre de 2026.
    #
    # Este tope empezó a saltar sin que nadie tocara un prompt. El bloque del
    # cerebro no es texto fijo: lo escribe `describir()` con lo que llama-server
    # conteste EN ESE MOMENTO. Con el motor apagado son 432 caracteres; con
    # Ornith cargado y declarando su tamaño y su contexto son 558. **126 de
    # diferencia, y el margen que había era de 14.**
    #
    # Así que la prueba acusaba al código de algo que había hecho el motor al
    # encenderse. Una guarda que salta por el tiempo que hace se acaba
    # desactivando, y entonces ya no guarda nada.
    #
    # Aquí se fija en su forma MÁS LARGA --los dos carriles descritos del todo,
    # con nombres de modelo largos-- y lo que se mide es lo único que el código
    # decide: todo lo demás. El bloque tiene su propia guarda debajo.
    CEREBRO_LARGO = (
        "TU CEREBRO AHORA MISMO (dato real, léelo de aquí; no lo adivines ni "
        "digas que no puedes saberlo):\n"
        "  En el chat: qwen3-coder-next-80b-a3b por llama.cpp · 80B · 262.144 "
        "tokens de contexto · sabe usar herramientas, razonar antes de contestar\n"
        "  En modo agente: qwen3-coder-next-80b-a3b por llama.cpp · 80B · "
        "262.144 tokens de contexto · sabe usar herramientas, razonar antes de "
        "contestar\n"
        "Si Alfa te pregunta qué modelo eres, contéstale con esto. Puede "
        "cambiarlo cuando quiera desde el selector, así que si te lo pregunta "
        "otra vez más tarde, vuelve a mirar aquí: puede no ser el mismo.")

    # Y LOS OTROS DOS BLOQUES QUE LOS ESCRIBE LA MAQUINA, no nosotros.
    #
    # ENCONTRADO EL 17 DE OCTUBRE DE 2026 clonando el repo en limpio, como lo
    # hara Marc: en tu maquina 6.785 caracteres, en el clon 6.849. Fallaba sin
    # que nadie tocara un prompt.
    #
    # Son dos:
    #   QUE ERES ........ lo escribe `ficha_corta()` leyendo el codigo
    #   TUS CAPACIDADES . lleva LA LISTA DE CARPETAS, y su longitud depende
    #                     de donde este instalada Violeta
    #
    # En el clon las carpetas colgaban de una ruta temporal larguisima y el
    # bloque crecio 211 caracteres. Una guarda que falla segun DONDE se haya
    # instalado el programa no vigila el prompt: vigila el nombre de una
    # carpeta. Y la primera impresion de quien clona el repo seria una suite
    # en rojo por algo que no ha hecho.
    #
    # Se fijan los tres. Lo que queda medido es lo unico que decidimos
    # nosotros: el texto que escribimos.
    FICHA_LARGA = ("QUÉ ERES (leído de tu propio código ahora mismo; si te "
                   "preguntan, contesta con esto):\n"
                   + "  · una línea de ficha razonablemente larga\n" * 32)
    CAPACIDADES_LARGAS = ("TUS CAPACIDADES (esto es la verdad sobre ti, sale "
                          "de tu propio código):\n"
                          + "  · una línea de capacidades bien larga\n" * 40)

    def entorno_fijado(self):
        """Los tres bloques que no escribimos nosotros, clavados."""
        from contextlib import ExitStack
        from unittest.mock import patch
        from core import cerebro, prompts

        pila = ExitStack()
        pila.enter_context(patch.object(cerebro, "bloque_prompt",
                                        return_value=self.CEREBRO_LARGO))
        pila.enter_context(patch("core.autoconocimiento.ficha_corta",
                                 return_value=self.FICHA_LARGA))
        pila.enter_context(patch.object(prompts, "build_capabilities_block",
                                        return_value=self.CAPACIDADES_LARGAS))
        return pila

    def test_los_tres_bloques_de_la_maquina_caben_en_lo_fijado(self):
        """Fijarlos no puede ser la puerta por la que crezcan sin mirar.

        Se comprueba que lo REAL no se pasa de lo que la prueba asume. Con
        holgura: lo que se vigila es la plantilla, no el nombre de una
        carpeta.
        """
        from core import cerebro
        from core.autoconocimiento import ficha_corta
        from core.agent_prompt import build_capabilities_block

        self.assertLess(len(cerebro.bloque_prompt()), 900)
        self.assertLess(len(ficha_corta()), len(self.FICHA_LARGA))
        self.assertLess(len(build_capabilities_block("C:/AI/ESCARLATIA")),
                        len(self.CAPACIDADES_LARGAS))

    def test_el_prompt_de_chat_no_se_vuelve_a_inflar(self):
        with self.entorno_fijado():
            prompt = VioletaAgent()._build_context()

        self.assertLess(len(prompt), self.TOPE,
                        f"el prompt de chat son {len(prompt)} chars")

    def test_y_el_bloque_del_cerebro_tampoco_se_infla(self):
        """Fijarlo arriba no puede ser la puerta por la que crezca sin mirar.

        Lo que se vigila aquí es la PLANTILLA, no el estado: por eso el tope
        es el de la forma más larga con holgura, y no un número al milímetro
        que vuelva a saltar cada vez que Alfa cambie de modelo.
        """
        from core import cerebro

        self.assertLess(len(cerebro.bloque_prompt()), 900,
                        "el bloque del cerebro ha crecido de verdad")

    def test_y_aun_asi_sabe_lo_que_puede_hacer(self):
        """Recortar no puede volver a dejarla creyendo que no tiene manos."""
        prompt = VioletaAgent()._build_context()

        for tool in ("fs_read", "fs_write", "shell_run", "biblio_buscar"):
            self.assertIn(tool, prompt, f"ya no sabe que tiene {tool}")
        self.assertIn("[AGENTE]", prompt)

    def test_y_sigue_sabiendo_quien_es(self):
        prompt = VioletaAgent()._build_context()

        self.assertIn("Violeta", prompt)


if __name__ == "__main__":
    unittest.main()
