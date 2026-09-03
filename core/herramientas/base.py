"""Lo que es una herramienta de Violeta, en un solo sitio.

Hasta el 2 de septiembre una herramienta vivía en CINCO sitios de
`agent_mode.py`: la definición en `AGENT_TOOLS`, qué hace en `execute_step`,
qué ve Alfa en `step_to_human`, qué lee el modelo en `result_for_model`, y la
línea del terminal en `result_to_human`. Cinco cadenas de `if action == "..."`
que había que mantener a mano y en sincronía. Ese día añadí dos herramientas y
en las dos me faltó un sitio a la primera.

Ahora una herramienta es UN objeto con cinco métodos, en su archivo, y se
registra una vez. Los cinco despachos consultan el registro. Las herramientas
MCP, `python_run` y las skills que vengan son instancias de lo mismo.

Lo que NO cambia: el contrato del resultado. `{"success": True, ...}` o
`{"success": False, "error": "..."}`. Todo lo que hoy consume resultados sigue
funcionando igual.
"""
from __future__ import annotations

from typing import Any


class Herramienta:
    """Una capacidad de Violeta. Se hereda y se rellenan los cinco métodos.

    Los que no se sobreescriben tienen un comportamiento razonable por
    defecto, para que una herramienta sencilla se escriba en diez líneas.
    """

    nombre: str = ""
    descripcion: str = ""          # lo que lee el modelo para decidir usarla
    args: dict[str, str] = {}      # nombre -> descripción del argumento
    pide_permiso: bool = False     # True si puede romper algo o gastar cuota
    icono: str = "⚙️"

    # --- Lo que hace -------------------------------------------------------

    def ejecutar(self, args: dict, cwd: str) -> dict:
        """Devuelve {success, ...} o {success: False, error}. Nunca lanza."""
        raise NotImplementedError(f"{self.nombre} no implementa ejecutar()")

    # --- Lo que se ve ------------------------------------------------------

    def para_humano(self, args: dict) -> str:
        """La línea que ve Alfa cuando el paso se propone. Corta y clara."""
        cortos = ", ".join(f"{k}={str(v)[:30]}" for k, v in list(args.items())[:3])
        return f"{self.icono} {self.nombre}({cortos})"

    def para_modelo(self, resultado: dict, tope: int = 800) -> str:
        """Lo que lee el modelo para razonar sobre el resultado.

        Compacto: cada carácter aquí es contexto que se gasta. Por defecto,
        las claves y valores planos; las herramientas con resultados
        estructurados lo sobreescriben.
        """
        r = resultado.get("result", resultado)
        trozos = []
        for k, v in r.items():
            if k in ("success",) or v is None:
                continue
            s = str(v)
            trozos.append(f"{k}: {s if len(s) < 200 else s[:200] + '...'}")
        texto = "\n".join(trozos) or "ok"
        return texto if len(texto) < tope else texto[:tope] + "..."

    def resumen(self, resultado: dict) -> str:
        """Una línea para el terminal, después de ejecutar."""
        return "ok"

    # --- Cómo se declara ---------------------------------------------------

    def declaracion(self) -> dict:
        """La forma que espera todo lo que hoy lee `AGENT_TOOLS`."""
        return {
            "name": self.nombre,
            "description": self.descripcion,
            "args": dict(self.args),
            "requires_confirm": self.pide_permiso,
        }

    def __repr__(self) -> str:
        return f"<Herramienta {self.nombre}>"


def desde_declaracion(decl: dict, ejecutar_fn, para_humano_fn=None,
                      para_modelo_fn=None, resumen_fn=None) -> Herramienta:
    """Envuelve una herramienta que todavía vive en las cadenas viejas.

    Es el adaptador de la migración: permite meter en el registro lo que aún
    no tiene su archivo, para que el registro esté completo desde el primer
    día y los cinco despachos se puedan borrar antes de terminar de migrar.
    """
    class _Adaptada(Herramienta):
        nombre = decl["name"]
        descripcion = decl["description"]
        args = dict(decl.get("args") or {})
        pide_permiso = bool(decl.get("requires_confirm"))

        def ejecutar(self, args, cwd):
            return ejecutar_fn(args, cwd)

        def para_humano(self, args):
            return para_humano_fn(args) if para_humano_fn else super().para_humano(args)

        def para_modelo(self, resultado, tope=800):
            return (para_modelo_fn(resultado, tope) if para_modelo_fn
                    else super().para_modelo(resultado, tope))

        def resumen(self, resultado):
            return resumen_fn(resultado) if resumen_fn else super().resumen(resultado)

    return _Adaptada()
