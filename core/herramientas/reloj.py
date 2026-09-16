"""Que Violeta sepa la hora y pueda poner alarmas.

Alfa, 16 de septiembre de 2026. Lo que de verdad importa de esto no es el
reloj: es que «avisame en 20 minutos» CREE UNA ALARMA en vez de que Violeta
conteste «vale» y no pase nada. Eso ultimo es lo que hace un asistente que no
sirve, y pasa siempre que la capacidad no existe pero suena razonable decir
que si.
"""
from __future__ import annotations

from datetime import datetime

from .base import Herramienta


def _r(resultado: dict) -> dict:
    return resultado.get("result", resultado) if isinstance(resultado, dict) else {}


_DIAS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
          "agosto", "septiembre", "octubre", "noviembre", "diciembre")


class QueHoraEs(Herramienta):
    nombre = "reloj"
    descripcion = ("Que hora y que dia es AHORA. Usala siempre que haga falta "
                   "la fecha o la hora: no la deduzcas ni la des por sabida, "
                   "que tu no la sabes.")
    args = {}
    icono = "\U0001f552"

    def ejecutar(self, args, cwd):
        a = datetime.now()
        return {"success": True, "iso": a.isoformat(timespec="seconds"),
                "dia": _DIAS[a.weekday()], "numero": a.day,
                "mes": _MESES[a.month - 1], "anio": a.year,
                "hora": a.strftime("%H:%M")}

    def para_humano(self, args):
        return "\U0001f552 Mirar la hora"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        return (f"{r.get('dia')} {r.get('numero')} de {r.get('mes')} de "
                f"{r.get('anio')}, {r.get('hora')}")

    def resumen(self, resultado):
        return _r(resultado).get("hora", "?")


class AlarmaPoner(Herramienta):
    nombre = "alarma_poner"
    descripcion = ("Pone una alarma que avisa a Alfa en el escritorio. Usala "
                   "cuando diga «avisame en X», «recuerdame a las X» o "
                   "similar. NO le digas que le avisaras sin usar esto: sin "
                   "alarma no hay aviso.")
    args = {"texto": "de que hay que avisarle",
            "cuando": "«en 20 minutos», «a las 15:30», «mañana a las 8»"}
    icono = "\u23f0"

    def ejecutar(self, args, cwd):
        from ..alarmas import poner
        texto = args.get("texto", "")
        # El «cuando» puede venir aparte o dentro del texto: el modelo lo dice
        # de las dos formas y rechazar una por no acertar el hueco cuesta una
        # vuelta entera para nada.
        return poner(texto, para="") if not args.get("cuando") else \
            poner(texto + " " + str(args.get("cuando")))

    def para_humano(self, args):
        return (f"\u23f0 Alarma: {args.get('texto', '?')} "
                f"({args.get('cuando', '?')})")

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        if not r.get("success"):
            return r.get("error", "no pude ponerla")
        a = r.get("alarma", {})
        return f"Alarma puesta: «{a.get('texto')}» para el {a.get('vence')}."

    def resumen(self, resultado):
        r = _r(resultado)
        return r.get("error") or r.get("alarma", {}).get("vence", "puesta")


class AlarmaVer(Herramienta):
    nombre = "alarma_ver"
    descripcion = ("Que alarmas tiene Alfa puestas. Usala cuando pregunte de "
                   "que le vas a avisar.")
    args = {}
    icono = "\u23f0"

    def ejecutar(self, args, cwd):
        from ..alarmas import listar
        return {"success": True, **listar()}

    def para_humano(self, args):
        return "\u23f0 Ver las alarmas"

    def para_modelo(self, resultado, tope=800):
        alarmas = _r(resultado).get("alarmas", [])
        if not alarmas:
            return "(no hay ninguna alarma puesta)"
        return self.recorte(
            [f"- {a.get('vence')} · {a.get('texto')}" for a in alarmas],
            20, "alarmas")

    def resumen(self, resultado):
        return f"{_r(resultado).get('total', 0)} alarma(s)"


class AlarmaQuitar(Herramienta):
    nombre = "alarma_quitar"
    descripcion = "Quita una alarma. Usala cuando Alfa diga que ya no hace falta."
    args = {"alarma": "un trozo de su texto, o su id"}
    pide_permiso = True
    icono = "\u23f0"

    def ejecutar(self, args, cwd):
        from ..alarmas import quitar
        return quitar(args.get("alarma", ""))

    def para_humano(self, args):
        return f"\u23f0 Quitar la alarma: {args.get('alarma', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        return r.get("error") or f"Quitada{'s' if r.get('quitadas',1)>1 else ''}."

    def resumen(self, resultado):
        r = _r(resultado)
        return r.get("error") or f"{r.get('quitadas', 0)} quitada(s)"


TODAS = [QueHoraEs(), AlarmaPoner(), AlarmaVer(), AlarmaQuitar()]
