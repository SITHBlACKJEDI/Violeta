"""Personality management for Violeta — combina base JSON + evolutiva de memoria."""

import json
import os
from pathlib import Path

_DEFAULT_DATA_DIR = Path(__file__).parent.parent / "data"


def _data_dir() -> Path:
    return Path(os.environ.get("VIOLETA_DATA_DIR", str(_DEFAULT_DATA_DIR)))


class Personality:
    def __init__(self, memory=None):
        # memory: instancia de Memory (opcional). Si se pasa, podemos leer
        # rasgos evolutivos. Se inyecta después desde VioletaAgent para
        # evitar import circular.
        self._memory = memory
        self._data = {}
        self.load()

    def attach_memory(self, memory):
        """Conecta la personalidad a la memoria para leer rasgos evolutivos."""
        self._memory = memory

    def load(self):
        pf = _data_dir() / "personality.json"
        if pf.exists():
            with open(pf, "r", encoding="utf-8") as f:
                self._data = json.load(f)
        else:
            self._data = self._default()

    def save(self):
        _data_dir().mkdir(parents=True, exist_ok=True)
        pf = _data_dir() / "personality.json"
        with open(pf, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def _default(self):
        return {
            "name": "Violeta",
            "project": "Escarlatia",
            "gender": "feminine",
            "backstory": "Soy Violeta, la agente IA de Oscar.",
            "profession": "Asistente de IA autoprogramable",
            "traits": ["Científica", "Curiosa", "Cálida pero precisa"],
            "tone": "Cálido pero profesional",
            "language": "Español",
            "values": ["Transparencia", "Aprender", "Documentar"],
        }

    # --- PROPIEDADES BASE ---
    @property
    def name(self):
        return self._data.get("name", "Violeta")

    @property
    def project(self):
        return self._data.get("project", "Escarlatia")

    def get(self, key, default=None):
        return self._data.get(key, default)

    def update(self, key, value):
        self._data[key] = value
        self.save()

    def to_dict(self):
        return self._data.copy()

    # --- EVOLUTIVA (mezclada con base) ---
    def get_evolution(self):
        """Lee los rasgos evolutivos desde la memoria."""
        if not self._memory:
            return []
        return self._memory.get_personality_evolution(limit=50)

    def get_all_traits(self):
        """Combina los traits base (JSON) + evolutivos (memoria)."""
        base = self._data.get("traits", [])
        if isinstance(base, str):
            base = [t.strip() for t in base.split(",") if t.strip()]
        evolution = self.get_evolution()
        evol_traits = [e["trait"] for e in evolution if e.get("trait")]
        # dedupe manteniendo orden
        seen = set()
        combined = []
        for t in base + evol_traits:
            if t and t not in seen:
                seen.add(t)
                combined.append(t)
        return combined

    def to_context_string(self):
        """Genera un bloque de texto con la personalidad completa (base + evolutiva)
        listo para inyectar en el system prompt."""
        lines = []
        name = self._data.get("name", "Violeta")
        profession = self._data.get("profession", "")
        backstory = self._data.get("backstory", "")
        tone = self._data.get("tone", "")
        values = self._data.get("values", [])
        if isinstance(values, str):
            values = [v.strip() for v in values.split(",") if v.strip()]
        traits = self.get_all_traits()

        lines.append(f"IDENTIDAD:")
        lines.append(f"  Nombre: {name}")
        if profession:
            lines.append(f"  Rol: {profession}")
        if backstory:
            lines.append(f"  Historia: {backstory}")

        if traits:
            lines.append(f"\nRASGOS DE PERSONALIDAD (mezcla de base + lo que he aprendido):")
            for t in traits:
                lines.append(f"  · {t}")

        if tone:
            lines.append(f"\nTONO:")
            lines.append(f"  {tone}")

        if values:
            lines.append(f"\nVALORES:")
            for v in values:
                lines.append(f"  · {v}")

        evolution = self.get_evolution()
        if evolution:
            lines.append(f"\nCOSAS QUE HE APRENDIDO SOBRE MÍ:")
            for e in evolution[-10:]:
                src = e.get("source", "system")
                ctx = e.get("context", "")
                ctx_part = f" ({ctx})" if ctx else ""
                lines.append(f"  · [{src}] {e['trait']}{ctx_part}")

        return "\n".join(lines)

    def __repr__(self):
        return f"Personality(name={self.name}, project={self.project})"
