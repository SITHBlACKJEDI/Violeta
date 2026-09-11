"""El ánimo lo declara ELLA. No es un libreto.

Alfa, 11 de septiembre de 2026: «esto es lo que quiero lograr totalmente, que
sea ella la que lo genere, no que sea un libreto».

La forma fácil habría sido inferirlo: si el mensaje de Alfa lleva exclamación,
poner cara de alegría. Eso se descubre a la semana y es la regla 4 del SPEC
—«no inventa»— rota con carita.

Aquí Violeta emite `[ANIMO: curiosa]` dentro de la respuesta que ya estaba
escribiendo, por el mismo canal invisible que los bloques de memoria: cero
llamadas extra al modelo. Se quita del texto antes de que Alfa lo vea y
enciende el color del centro del avatar.

Lo que se prueba es lo que sostiene la honestidad de todo el asunto:

  - Que el bloque NUNCA se le enseñe a Alfa. Si se cuela, se ve la tramoya.
  - Que sin declaración no haya ánimo. Un ánimo inventado cuando ella no dijo
    nada es exactamente el libreto que no queremos.
  - Que el texto sobreviva intacto. El ánimo es un extra; la respuesta es lo
    que Alfa pidió.
"""
import re
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core.agent import VioletaAgent  # noqa: E402


class _Suelta(VioletaAgent):
    """El parser sin arrancar la aplicación: no hace falta modelo ni sesión."""

    def __init__(self):
        pass


class SacarElAnimo(unittest.TestCase):

    def setUp(self):
        self.v = _Suelta()

    def test_lo_saca_del_final(self):
        limpio, animo = self.v._parse_animo("Claro, te explico.\n\n[ANIMO: curiosa]")
        self.assertEqual(animo, "curiosa")
        self.assertEqual(limpio, "Claro, te explico.")

    def test_EL_BLOQUE_NUNCA_LLEGA_A_ALFA(self):
        # Si se cuela, se ve la tramoya y se acabó el efecto.
        for texto in ("[ANIMO: contenta] hola",
                      "hola [ANIMO: contenta] adios",
                      "hola\n[ANIMO:contenta]"):
            with self.subTest(texto=texto):
                limpio, _ = self.v._parse_animo(texto)
                self.assertNotIn("ANIMO", limpio.upper())
                self.assertNotIn("[", limpio)

    def test_sin_declaracion_NO_hay_animo(self):
        # La mitad honesta de la idea: si ella no dijo nada, no se inventa.
        for texto in ("Una respuesta normal.", "", None, "   "):
            with self.subTest(texto=texto):
                _, animo = self.v._parse_animo(texto)
                self.assertIsNone(animo)

    def test_el_texto_sobrevive(self):
        largo = "Primera línea.\n\nSegunda línea con datos: 42.\n\nTercera."
        limpio, animo = self.v._parse_animo(largo + "\n[ANIMO: pensativa]")
        self.assertEqual(animo, "pensativa")
        self.assertIn("42", limpio)
        self.assertIn("Primera línea.", limpio)
        self.assertIn("Tercera.", limpio)

    def test_si_emite_varios_vale_el_ULTIMO(self):
        # Es el que escribió al terminar de pensar la respuesta, no al empezar.
        _, animo = self.v._parse_animo("[ANIMO: cauta] texto [ANIMO: contenta]")
        self.assertEqual(animo, "contenta")

    def test_aguanta_como_lo_escriba_de_verdad(self):
        # Con y sin espacios, en mayúsculas, con tilde. Pelearse con el prompt
        # para que acierte la forma exacta sale más caro que aceptarla.
        for texto, esperado in (
            ("[ANIMO: CURIOSA]", "curiosa"),
            ("[ANIMO:curiosa]", "curiosa"),
            ("[ANIMO:   curiosa   ]", "curiosa"),
            ("[animo: Tímida]", "tímida"),
        ):
            with self.subTest(texto=texto):
                _, animo = self.v._parse_animo(texto)
                self.assertEqual(animo, esperado)

    def test_no_se_come_un_corchete_que_no_es_suyo(self):
        texto = "Mira la lista [1] y el array[0]. Nada de ánimo."
        limpio, animo = self.v._parse_animo(texto)
        self.assertIsNone(animo)
        self.assertEqual(limpio, texto)

    def test_NO_DEJA_ASTERISCOS_HUERFANOS(self):
        # Alfa lo vio en su conversacion del 11 de septiembre: Violeta escribio
        # «El estado **[ANIMO: curiosa]** esta activo» y a el le llego
        # «El estado **** esta activo». Yo quitaba el bloque y dejaba la
        # negrita vacia.
        #
        # No es culpa suya por escribirlo asi: el prompt le dice «en linea
        # aparte» y ella lo mete en medio de una frase con formato, porque es
        # lo que hace un modelo cuando redacta.
        for texto in ("El estado **[ANIMO: curiosa]** esta activo.",
                      "Me siento *[ANIMO: contenta]* hoy.",
                      "___[ANIMO: cauta]___"):
            with self.subTest(texto=texto):
                limpio, _ = self.v._parse_animo(texto)
                self.assertNotIn("**", limpio)
                self.assertNotRegex(limpio, r"(^|\s)[*_]+(\s|$)")

    def test_NO_PEGA_LAS_PALABRAS_de_los_lados(self):
        # El arreglo de los asteriscos se comio los espacios de los dos lados y
        # «Normal [ANIMO: cauta] normal» quedo «Normalnormal». Arreglar un
        # estropicio creando otro.
        limpio, _ = self.v._parse_animo("Normal [ANIMO: cauta] normal")
        self.assertEqual(limpio, "Normal normal")

    def test_no_se_come_los_titulos_de_ella(self):
        # Llegue a borrar las lineas que quedaban en «Estado:» y es pasarse:
        # Violeta escribe «Resumen:» como titulo de verdad, y borrarlo seria
        # comerme lo que queria decir por limpiar lo mio.
        limpio, _ = self.v._parse_animo(
            "Resumen:\nuna cosa\n\n[ANIMO: cauta]")
        self.assertIn("Resumen:", limpio)
        self.assertIn("una cosa", limpio)

    def test_un_bloque_absurdamente_largo_no_se_traga_la_respuesta(self):
        # El tope de 40 caracteres existe para que un corchete sin cerrar no
        # se lleve por delante media respuesta.
        texto = "hola [ANIMO: " + "x" * 200 + "] adios"
        limpio, _ = self.v._parse_animo(texto)
        self.assertIn("adios", limpio)


class ElContratoEstaEnElPrompt(unittest.TestCase):
    """Si el prompt no lo enseña, ella no lo emite nunca y el LED no se
    enciende jamás. Son dos piezas y tienen que decir lo mismo."""

    def setUp(self):
        from core import prompts
        self.bloque = prompts.MEMORY_TOOLS_BLOCK

    def test_el_prompt_ensena_el_formato(self):
        self.assertIn("[ANIMO:", self.bloque)

    def test_el_prompt_le_dice_que_es_invisible(self):
        # Si cree que Alfa lo ve, escribirá otra cosa.
        self.assertIn("INVISIBLE", self.bloque.upper())

    def test_el_prompt_le_deja_NO_emitir(self):
        # Un ánimo en cada mensaje no dice nada: si el LED se enciende siempre,
        # da igual lo que ponga. La salida es lo que separa un indicador de una
        # decoración, y por eso está fijada aquí.
        #
        # NO se busca una frase concreta. La primera versión buscaba la palabra
        # «COSTUMBRE» y se cayó el día que reescribí el bloque —con razón, pero
        # por el motivo equivocado: el contrato no había cambiado, sólo la
        # redacción—. Lo que importa es que exista una salida.
        b = self.bloque.lower()
        self.assertTrue(
            any(p in b for p in ("omítela", "omitela", "no emitas",
                                 "no la pongas", "sin ánimo", "sin animo")),
            "el prompt no le deja NO emitir ánimo: entonces el LED se "
            "encenderá siempre y dejará de significar nada")

    def test_el_prompt_le_dice_DONDE_va(self):
        # Medido el 11 de septiembre contra omnicoder-9b: con el bloque que
        # decía «si algo te mueve, dilo aparte» y no decía dónde, emitió ánimo
        # en 0 de 3 respuestas —y eso que en el texto escribía «¡qué alegría
        # escuchar eso!» y «me hace mucha ilusión»—. Lo sentía y lo decía en
        # palabras; lo que no sabía era dónde poner la línea.
        b = self.bloque.lower()
        i = b.find("tu ánimo") if "tu ánimo" in b else b.find("tu animo")
        self.assertGreater(i, -1, "no encuentro el bloque de ánimo")
        trozo = b[i:]
        self.assertTrue(
            any(p in trozo for p in ("termina con", "última", "ultima",
                                     "al final", "línea", "linea")),
            "el bloque de ánimo no dice dónde va la línea")

    def test_el_prompt_trae_un_ejemplo_resuelto(self):
        # El bloque de memoria, que SÍ funciona, trae ejemplos resueltos
        # («recuerda que me gusta Python» -> ...). El de ánimo no tenía
        # ninguno: sólo el formato suelto.
        i = self.bloque.lower().find("tu ánimo")
        if i < 0:
            i = self.bloque.lower().find("tu animo")
        trozo = self.bloque[i:]
        self.assertIn("->", trozo.replace("→", "->"),
                      "el bloque de ánimo no trae un ejemplo resuelto")

    def test_los_animos_del_prompt_son_los_que_pinta_la_interfaz(self):
        # Dos listas que se desincronizan = ella declara un animo que el LED no
        # sabe pintar. Se comprueba contra el JavaScript de verdad, no contra
        # una copia a mano.
        #
        # Y se buscan LOS NOMBRES, no una frase concreta: la primera version de
        # esta prueba buscaba «Vale una de:» y se cayo en cuanto apreté el
        # prompt y quedo en «Vale:». Una prueba que depende de la redaccion
        # falla cuando se mejora la redaccion, que es al reves de lo que hace
        # falta.
        js = (RAIZ / "ui" / "js" / "animo.js").read_text(encoding="utf-8")
        en_js = set(re.findall(r"^\s{8}(\w+):\s*\{\s*txt:", js, re.M))
        self.assertTrue(en_js, "no pude leer los animos de animo.js")

        prompt = self.bloque.lower()
        faltan = sorted(a for a in en_js if a not in prompt)
        self.assertFalse(faltan,
                         f"la interfaz pinta animos que el prompt no enseña: "
                         f"{faltan}. Ella no los declarara nunca.")

    def test_el_prompt_no_ensena_animos_que_la_interfaz_no_pinta(self):
        # El lado contrario: si el prompt ofrece uno que animo.js no conoce,
        # ella lo declara y el LED se queda apagado sin motivo aparente.
        js = (RAIZ / "ui" / "js" / "animo.js").read_text(encoding="utf-8")
        conocidos = set(re.findall(r"^\s{8}(\w+):\s*\{\s*txt:", js, re.M))
        conocidos |= set(re.findall(r"^\s{8}(\w+):\s*'", js, re.M))   # sinonimos

        linea = [l for l in self.bloque.splitlines()
                 if "curiosa" in l.lower() and "[ANIMO" not in l]
        self.assertTrue(linea, "el prompt no lista los animos")
        texto = " ".join(linea).lower().replace(",", " ").replace(".", " ")
        # Las palabras que parecen un animo: cuatro letras o mas, sin acentos.
        candidatas = [p for p in texto.split()
                      if len(p) >= 5 and p.isalpha() and p not in ("vale",)]
        desconocidas = sorted(p for p in candidatas if p not in conocidos)
        self.assertFalse(desconocidas,
                         f"el prompt ofrece animos que la interfaz no pinta: "
                         f"{desconocidas}")


if __name__ == "__main__":
    unittest.main()
