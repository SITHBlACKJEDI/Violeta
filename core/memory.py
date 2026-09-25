import json
import os
from pathlib import Path
from datetime import datetime

# Resuelve DATA_DIR al momento de usarlo, no al importar el módulo.
# Así tests puede cambiar VIOLETA_DATA_DIR después del import.
_DEFAULT_DATA_DIR = Path(__file__).parent.parent / "data"


def _data_dir() -> Path:
    return Path(os.environ.get("VIOLETA_DATA_DIR", str(_DEFAULT_DATA_DIR)))



# El índice existe para NOMBRAR lo que no cupo, no para contarlo entero. 600
# caracteres son unas 40 claves: suficiente para que el modelo sepa que existen.
TOPE_INDICE = 600


def indice_de_lo_que_no_cupo(sobrantes: dict, tope: int = TOPE_INDICE) -> str:
    """Una línea con las claves que el recorte dejó fuera, UNA DE CADA categoría por turno.

    POR QUÉ INTERCALAR Y NO ORDENAR POR RECENCIA (21-sep-2026). Cuarenta
    preferencias empujarían fuera el único hecho que el índice existía para
    nombrar. Con el turno rotatorio, cada categoría coloca su primera clave
    antes de que ninguna coloque la segunda. Lo que no cabe en `tope` se
    cuenta, no se calla: un recorte callado es peor que no enseñar nada.

    `sobrantes`: {"hecho": [claves...], "preferencia": [...], ...}, en el
    orden en que se quiera que empiece el turno.
    """
    colas = {cat: list(claves) for cat, claves in sobrantes.items() if claves}
    if not colas:
        return ""
    total = sum(len(v) for v in colas.values())
    partes, largo, puestas = [], 0, 0
    lleno = False
    while colas and not lleno:
        for cat in list(colas):
            if not colas[cat]:
                del colas[cat]
                continue
            clave = str(colas[cat].pop(0))[:40]
            pieza = f"{clave} ({cat})"
            if largo + len(pieza) + 2 > tope:
                lleno = True
                break
            partes.append(pieza)
            largo += len(pieza) + 2
            puestas += 1
    faltan = total - puestas
    cola = f"; y {faltan} más" if faltan else ""
    return (f"NO CABEN AQUÍ pero SÍ están en tu memoria ({total}): "
            + ", ".join(partes) + cola
            + ". Para leer una, emite [MEMORY:search] {\"query\": \"<clave>\"} [/MEMORY] "
              "ANTES de contestar: se te devuelve el dato y contestas con él.")


class Memory:
    """Sistema de memoria acumulativa de Violeta.
    
    Estructura:
    - identity: datos de Violeta y usuario actual
    - users: perfiles de todos los usuarios conocidos
    - episodes: bitácora de sesiones (qué se hizo, con quién)
    - projects: proyectos, ideas, creaciones del usuario
    - learning: diario de Violeta (observaciones, apreciaciones)
    - preferences: preferencias del usuario actual
    - facts: hechos sueltos aprendidos
    - skills: habilidades del usuario
    """

    def __init__(self):
        self._file = _data_dir() / "memory.json"
        self._data = self._default()
        self.load()

    def _default(self):
        return {
            "identity": {
                "name": "Violeta",
                "project": "Escarlatia",
                "created": datetime.now().isoformat(),
                "needs_name": True,
            },
            "users": {},
            "current_user": None,
            "episodes": [],
            "projects": [],
            "learning": [],
            "preferences": [],
            "facts": [],
            "skills": [],
            "daily_log": [],
            "personality_evolution": [],
        }

    def load(self):
        if self._file.exists():
            try:
                with open(self._file, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                for key in self._data:
                    if key not in loaded:
                        loaded[key] = self._data[key]
                self._data = loaded
            except Exception:
                self._data = self._default()

    def save(self):
        _data_dir().mkdir(parents=True, exist_ok=True)
        with open(self._file, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    # === IDENTITY ===
    def get_identity(self):
        return self._data.get("identity", {})

    def set_identity(self, key: str, value):
        self._data["identity"][key] = value
        self.save()

    def needs_user_name(self) -> bool:
        return self._data["identity"].get("needs_name", True)

    def set_user_name(self, name: str):
        self._data["identity"]["user_name"] = name
        self._data["identity"]["needs_name"] = False
        self._ensure_user_profile(name)
        self.save()

    def get_user_name(self) -> str:
        return self._data["identity"].get("user_name", "")

    # === USERS (multi-usuario) ===
    def _ensure_user_profile(self, name: str):
        if name not in self._data["users"]:
            self._data["users"][name] = {
                "name": name,
                "first_seen": datetime.now().isoformat(),
                "last_seen": datetime.now().isoformat(),
                "communication_style": "",
                "work_style": "",
                "notes": [],
                "session_count": 0,
            }
        self._data["current_user"] = name

    def get_user_profile(self, name: str = None):
        user = name or self._data.get("current_user")
        if not user:
            return None
        return self._data["users"].get(user)

    def update_user_profile(self, name: str, field: str, value: str):
        if name not in self._data["users"]:
            self._ensure_user_profile(name)
        if "notes" not in self._data["users"][name]:
            self._data["users"][name]["notes"] = []
        self._data["users"][name][field] = value
        self._data["users"][name]["last_seen"] = datetime.now().isoformat()
        self.save()

    def add_user_note(self, name: str, note: str):
        if name not in self._data["users"]:
            self._ensure_user_profile(name)
        if "notes" not in self._data["users"][name]:
            self._data["users"][name]["notes"] = []
        self._data["users"][name]["notes"].append({
            "note": note,
            "timestamp": datetime.now().isoformat(),
        })
        self.save()

    def increment_user_sessions(self, name: str):
        if name in self._data["users"]:
            self._data["users"][name]["session_count"] = (
                self._data["users"][name].get("session_count", 0) + 1
            )
            self._data["users"][name]["last_seen"] = datetime.now().isoformat()
            self.save()

    def get_all_users(self):
        return self._data.get("users", {})

    # === EPISODES (bitácora de sesiones) ===
    def add_episode(self, summary: str, user: str = "", context: str = "",
                    session_id: str = "", key_moments: list = None,
                    files_touched: list = None, projects_mentioned: list = None):
        episode = {
            "summary": summary,
            "user": user or self._data.get("current_user", ""),
            "context": context,
            "session_id": session_id,
            "key_moments": key_moments or [],
            "files_touched": files_touched or [],
            "projects_mentioned": projects_mentioned or [],
            "timestamp": datetime.now().isoformat(),
        }
        self._data["episodes"].append(episode)
        self._compact_episodes()
        self.save()
        return episode

    def get_recent_episodes(self, n: int = 5, user: str = None):
        eps = self._data.get("episodes", [])
        if user:
            eps = [e for e in eps if e.get("user") == user]
        return eps[-n:]

    def get_all_episodes(self):
        return self._data.get("episodes", [])

    def _compact_episodes(self):
        episodes = self._data.get("episodes", [])
        if len(episodes) > 100:
            old = episodes[:50]
            compacted = {
                "summary": f"Resumen de {len(old)} sesiones anteriores",
                "context": "auto-compactado",
                "session_id": "compacted",
                "key_moments": [],
                "files_touched": [],
                "projects_mentioned": [],
                "timestamp": old[0]["timestamp"],
                "user": "multiple",
            }
            self._data["episodes"] = [compacted] + episodes[50:]

    # === PROJECTS (proyectos, ideas, creaciones) ===
    def add_project(self, name: str, description: str = "", project_type: str = "",
                    files: list = None, user: str = ""):
        project = {
            "name": name,
            "description": description,
            "type": project_type,
            "files": files or [],
            "user": user or self._data.get("current_user", ""),
            "created": datetime.now().isoformat(),
            "updated": datetime.now().isoformat(),
            "status": "activo",
        }
        self._data["projects"].append(project)
        self.save()
        return project

    def update_project(self, name: str, **kwargs):
        for p in self._data["projects"]:
            if p["name"].lower() == name.lower():
                for k, v in kwargs.items():
                    p[k] = v
                p["updated"] = datetime.now().isoformat()
                self.save()
                return p
        return None

    def get_projects(self, user: str = None):
        projects = self._data.get("projects", [])
        if user:
            projects = [p for p in projects if p.get("user") == user]
        return projects

    def find_project(self, query: str):
        query_lower = query.lower()
        for p in self._data["projects"]:
            if query_lower in p["name"].lower() or query_lower in p.get("description", "").lower():
                return p
        return None

    # === LEARNING (diario de Violeta)
    def add_learning(self, observation: str, category: str = "general",
                     about_user: bool = False, user: str = ""):
        entry = {
            "observation": observation,
            "category": category,
            "about_user": about_user,
            "user": user or self._data.get("current_user", ""),
            "timestamp": datetime.now().isoformat(),
        }
        self._data["learning"].append(entry)
        self.save()
        return entry

    def get_learning(self, category: str = None, about_user: bool = None,
                     user: str = None, limit: int = 20):
        items = self._data.get("learning", [])
        if category:
            items = [i for i in items if i.get("category") == category]
        if about_user is not None:
            items = [i for i in items if i.get("about_user") == about_user]
        if user:
            items = [i for i in items if i.get("user") == user]
        return items[-limit:]

    # === PREFERENCES ===
    def add_preference(self, key: str, value: str, user: str = ""):
        entry = {
            "key": key,
            "value": value,
            "user": user or self._data.get("current_user", ""),
            "timestamp": datetime.now().isoformat(),
        }
        self._data["preferences"].append(entry)
        self.save()
        return entry

    def get_preferences(self, user: str = None):
        prefs = self._data.get("preferences", [])
        if user:
            prefs = [p for p in prefs if p.get("user") == user]
        return prefs

    def update_preference(self, key: str, value: str, user: str = ""):
        user = user or self._data.get("current_user", "")
        for p in self._data["preferences"]:
            if p["key"] == key and p.get("user") == user:
                p["value"] = value
                p["timestamp"] = datetime.now().isoformat()
                self.save()
                return p
        return self.add_preference(key, value, user)

    # === FACTS ===
    def add_fact(self, key: str, value: str, source: str = "chat", user: str = ""):
        entry = {
            "key": key,
            "value": value,
            "source": source,
            "user": user or self._data.get("current_user", ""),
            "timestamp": datetime.now().isoformat(),
        }
        self._data["facts"].append(entry)
        self.save()
        return entry

    def get_facts(self, user: str = None):
        facts = self._data.get("facts", [])
        if user:
            facts = [f for f in facts if f.get("user") == user]
        return facts

    def delete_fact(self, index: int):
        if 0 <= index < len(self._data["facts"]):
            self._data["facts"].pop(index)
            self.save()
            return True
        return False

    # === SKILLS ===
    def add_skill(self, name: str, description: str = "", user: str = ""):
        entry = {
            "name": name,
            "description": description,
            "user": user or self._data.get("current_user", ""),
            "timestamp": datetime.now().isoformat(),
        }
        self._data["skills"].append(entry)
        self.save()
        return entry

    def get_skills(self, user: str = None):
        skills = self._data.get("skills", [])
        if user:
            skills = [s for s in skills if s.get("user") == user]
        return skills

    # === DAILY LOG (bitácora diaria de Violeta) ===
    def add_daily_log(self, entry: str, category: str = "general"):
        log = {
            "entry": entry,
            "category": category,
            "timestamp": datetime.now().isoformat(),
        }
        self._data["daily_log"].append(log)
        self.save()
        return log

    def get_daily_log(self, date: str = None, limit: int = 10):
        logs = self._data.get("daily_log", [])
        if date:
            logs = [l for l in logs if l["timestamp"][:10] == date]
        return logs[-limit:]

    # === PERSONALITY EVOLUTION (rasgos que Violeta aprende de sí misma y del usuario) ===
    def add_personality_evolution(self, trait: str, source: str = "system",
                                  context: str = "", user: str = ""):
        """Añade un rasgo evolutivo a la personalidad de Violeta.

        source: 'system' (ella misma aprende), 'user' (el usuario se lo dice),
                'observation' (inferido de interacciones)
        """
        entry = {
            "trait": trait,
            "source": source,
            "context": context,
            "user": user or self._data.get("current_user", ""),
            "timestamp": datetime.now().isoformat(),
        }
        if "personality_evolution" not in self._data:
            self._data["personality_evolution"] = []
        self._data["personality_evolution"].append(entry)
        self.save()
        return entry

    def get_personality_evolution(self, user: str = None, limit: int = 50):
        items = self._data.get("personality_evolution", [])
        if user:
            items = [i for i in items if i.get("user") == user]
        return items[-limit:]

    def update_personality_evolution(self, index: int, **kwargs):
        items = self._data.get("personality_evolution", [])
        if 0 <= index < len(items):
            for k, v in kwargs.items():
                items[index][k] = v
            items[index]["timestamp"] = datetime.now().isoformat()
            self.save()
            return items[index]
        return None

    def delete_personality_evolution(self, index: int):
        items = self._data.get("personality_evolution", [])
        if 0 <= index < len(items):
            items.pop(index)
            self.save()
            return True
        return False

    # === AUTO-DETECCIÓN ===
    def extract_from_message(self, message: str, user: str = ""):
        """Extrae información automáticamente de un mensaje del usuario."""
        user = user or self._data.get("current_user", "")
        extracted = {"projects": [], "facts": [], "preferences": [], "skills": []}
        lower = message.lower()

        # Detectar archivos
        import re
        files = re.findall(r'[\w\-./]+\.(?:py|js|html|css|json|md|txt|png|jpg|blend|godot|unity)', message)
        if files:
            extracted["facts"].append(("archivos_mencionados", str(files)))

        # Detectar proyectos
        project_words = ["proyecto", "juego", "app", "aplicación", "web", "página",
                        "programa", "script", "herramienta", "sistema", "robot"]
        for word in project_words:
            if word in lower:
                # Extraer contexto alrededor de la palabra
                idx = lower.find(word)
                start = max(0, idx - 30)
                end = min(len(message), idx + 50)
                context = message[start:end].strip()
                extracted["projects"].append(context)
                break

        # Detectar preferencias de trabajo
        work_words = ["prefiero", "me gusta", "odio", "siempre", "nunca",
                     "cuando", "antes", "después", "mejor", "peor"]
        for word in work_words:
            if word in lower:
                idx = lower.find(word)
                start = max(0, idx - 20)
                end = min(len(message), idx + 80)
                pref = message[start:end].strip()
                extracted["preferences"].append(pref)
                break

        # Detectar habilidades
        skill_words = ["sé hacer", "conozco", "domino", "uso mucho",
                      "trabajo con", "programo en", "diseño en"]
        for word in skill_words:
            if word in lower:
                idx = lower.find(word)
                start = max(0, idx - 10)
                end = min(len(message), idx + 60)
                skill = message[start:end].strip()
                extracted["skills"].append(skill)
                break

        return extracted

    # === CONTEXT STRING (para system prompt) ===
    def to_context_string(self):
        lines = []
        user = self._data.get("current_user", "")
        identity = self._data.get("identity", {})

        if self.needs_user_name():
            lines.append("ESTADO: Primera vez que interactúas con un usuario. Debes preguntarle su nombre.")
            return "\n".join(lines)

        if user:
            lines.append(f"USUARIO ACTUAL: {user}")
            profile = self._data["users"].get(user, {})
            if profile.get("communication_style"):
                lines.append(f"  - Estilo de comunicación: {profile['communication_style']}")
            if profile.get("work_style"):
                lines.append(f"  - Estilo de trabajo: {profile['work_style']}")
            if profile.get("session_count", 0) > 1:
                lines.append(f"  - Sesiones anteriores: {profile['session_count']}")
            if profile.get("notes"):
                lines.append(f"  - Notas sobre el usuario:")
                for note in profile["notes"][-3:]:
                    lines.append(f"    · {note['note']}")

        episodes = self.get_recent_episodes(5, user)
        if episodes:
            lines.append("\nÚLTIMAS SESIONES:")
            for ep in episodes:
                lines.append(f"  [{ep.get('timestamp', '')[:10]}] {ep['summary'][:150]}")

        # EL RECORTE ES DEL PROMPT, NO DEL ALMACÉN (21-sep-2026). Cada sección
        # enseña las últimas N, y si hay más LO DICE, y las claves de lo que no
        # cupo van al índice del final. Hasta hoy se recortaba en silencio:
        # con 10 hechos y el corte en 10, el once desaparecía sin aviso.
        sobrantes = {}

        projects = self.get_projects(user)
        if projects:
            lines.append("\nPROYECTOS CONOCIDOS:")
            for p in projects[-5:]:
                lines.append(f"  · {p['name']}: {p.get('description', 'Sin descripción')[:100]}")
            if len(projects) > 5:
                lines.append(f"  (y {len(projects) - 5} proyectos más; sus nombres, en el índice de abajo)")
                sobrantes["proyecto"] = [p["name"] for p in projects[:-5]]

        prefs = self.get_preferences(user)
        if prefs:
            lines.append("\nPREFERENCIAS DEL USUARIO:")
            for p in prefs[-8:]:
                lines.append(f"  · {p['key']}: {p['value']}")
            if len(prefs) > 8:
                lines.append(f"  (y {len(prefs) - 8} preferencias más; sus claves, en el índice de abajo)")
                sobrantes["preferencia"] = [p["key"] for p in prefs[:-8]]

        learnings = self.get_learning(user=user, limit=10)
        if learnings:
            lines.append("\nMI DIARIO (observaciones propias):")
            for l in learnings:
                lines.append(f"  · [{l.get('category', '')}] {l['observation'][:120]}")

        facts = self.get_facts(user)
        if facts:
            lines.append("\nHECHOS CONOCIDOS:")
            for f in facts[-10:]:
                lines.append(f"  · {f['key']}: {f['value']}")
            if len(facts) > 10:
                lines.append(f"  (y {len(facts) - 10} hechos más; sus claves, en el índice de abajo)")
                sobrantes["hecho"] = [f["key"] for f in facts[:-10]]

        skills = self.get_skills(user)
        if skills:
            lines.append("\nHABILIDADES DEL USUARIO:")
            for s in skills[-8:]:
                lines.append(f"  · {s['name']}: {s.get('description', '')[:80]}")
            if len(skills) > 8:
                lines.append(f"  (y {len(skills) - 8} habilidades más; sus nombres, en el índice de abajo)")
                sobrantes["habilidad"] = [s["name"] for s in skills[:-8]]

        # EL ÍNDICE, al final del bloque y en este orden: primero los hechos,
        # que es lo que Alfa le cuenta y espera que recuerde; después
        # proyectos, preferencias y habilidades. El orden de las claves del
        # dict es el orden del turno.
        orden = ("hecho", "proyecto", "preferencia", "habilidad")
        indice = indice_de_lo_que_no_cupo({k: sobrantes[k] for k in orden if k in sobrantes})
        if indice:
            lines.append("\n" + indice)

        return "\n".join(lines) if lines else "Sin memoria registrada aún. Esta es nuestra primera sesión."

    # === GET ALL (para API) ===
    def get_all(self):
        return self._data.copy()

    # === DELETE OPERATIONS (para controles UI) ===
    def delete_episode(self, index: int):
        eps = self._data.get("episodes", [])
        if 0 <= index < len(eps):
            eps.pop(index)
            self.save()
            return True
        return False

    def delete_project(self, index: int):
        projects = self._data.get("projects", [])
        if 0 <= index < len(projects):
            projects.pop(index)
            self.save()
            return True
        return False

    def delete_learning(self, index: int):
        learnings = self._data.get("learning", [])
        if 0 <= index < len(learnings):
            learnings.pop(index)
            self.save()
            return True
        return False

    def delete_preference(self, index: int):
        prefs = self._data.get("preferences", [])
        if 0 <= index < len(prefs):
            prefs.pop(index)
            self.save()
            return True
        return False

    def delete_fact(self, index: int):
        facts = self._data.get("facts", [])
        if 0 <= index < len(facts):
            facts.pop(index)
            self.save()
            return True
        return False

    def delete_skill(self, index: int):
        skills = self._data.get("skills", [])
        if 0 <= index < len(skills):
            skills.pop(index)
            self.save()
            return True
        return False

    def delete_daily_log(self, index: int):
        logs = self._data.get("daily_log", [])
        if 0 <= index < len(logs):
            logs.pop(index)
            self.save()
            return True
        return False

    # === CONSULTAR POR FECHA ===
    #
    # «Que hicimos el martes» no tenia respuesta hasta el 24-sep-2026. Los
    # datos llevaban su marca de tiempo desde siempre --doce episodios,
    # veintiseis del diario, diez hechos-- y `search()` recorria los textos y
    # nunca el `timestamp`: `search("2026-09-21")` devolvia CERO con entradas
    # de ese dia. Un dato que no se puede consultar no esta guardado, esta
    # enterrado.

    # Que campo lleva la fecha en cada categoria, y como se llama cada una al
    # contarla. `projects` usa `updated` y no `timestamp`: se respeta en vez
    # de migrarlo, que es la regla de esta casa desde `_sincronizar`.
    FECHADAS = {
        "daily_log": ("daily_log", "timestamp"),
        "episodes": ("episode", "timestamp"),
        "facts": ("fact", "timestamp"),
        "preferences": ("preference", "timestamp"),
        "learning": ("learning", "timestamp"),
        "skills": ("skill", "timestamp"),
        "projects": ("project", "updated"),
    }

    def por_fecha(self, cuando: str, consulta: str = "", ahora=None) -> dict:
        """Todo lo que paso en ese periodo, de todas las categorias con fecha.

        `consulta` filtra ademas por texto: «que dijimos de Operiva la semana
        pasada» son DOS filtros, no uno.

        La respuesta dice SOBRE QUE PERIODO contesto. Sin eso, un «no hay
        nada» no distingue entre «ese dia no paso nada» y «entendi otro dia»,
        y un malentendido de fechas se disfraza de memoria vacia.
        """
        from .fechas import legible, periodo

        rango = periodo(cuando, ahora=ahora)
        if rango is None:
            return {"success": False,
                    "error": (f"No he entendido que periodo es «{cuando}». "
                              f"Dimelo como «ayer», «el martes», «la semana "
                              f"pasada», «los ultimos 3 dias» o una fecha.")}
        desde, hasta = rango
        aguja = (consulta or "").strip().lower()

        fuera = []
        for categoria, (tipo, campo) in self.FECHADAS.items():
            for x in self._data.get(categoria, []) or []:
                if not isinstance(x, dict):
                    continue
                try:
                    d = datetime.fromisoformat(str(x.get(campo, "")))
                except ValueError:
                    continue
                if not (desde <= d <= hasta):
                    continue
                if aguja and aguja not in json.dumps(x, ensure_ascii=False).lower():
                    continue
                fuera.append({"type": tipo, "data": x,
                              "cuando": d.isoformat(timespec="seconds")})

        fuera.sort(key=lambda r: r["cuando"])
        return {"success": True, "periodo": legible(desde, hasta),
                "desde": desde.isoformat(timespec="seconds"),
                "hasta": hasta.isoformat(timespec="seconds"),
                "consulta": consulta, "total": len(fuera), "resultados": fuera}

    # === SEARCH ===
    def search(self, query: str):
        """Busca en toda la memoria."""
        results = []
        query_lower = query.lower()

        for ep in self._data.get("episodes", []):
            if query_lower in ep.get("summary", "").lower():
                results.append({"type": "episode", "data": ep})

        for p in self._data.get("projects", []):
            if query_lower in p.get("name", "").lower() or query_lower in p.get("description", "").lower():
                results.append({"type": "project", "data": p})

        # Las preferencias no se miraban (hasta el 21-sep-2026), y el índice
        # del prompt las nombra: un índice que promete lo que la búsqueda no
        # encuentra es una promesa rota.
        for p in self._data.get("preferences", []):
            if (query_lower in str(p.get("key", "")).lower()
                    or query_lower in str(p.get("value", "")).lower()):
                results.append({"type": "preference", "data": p})

        for l in self._data.get("learning", []):
            if query_lower in l.get("observation", "").lower():
                results.append({"type": "learning", "data": l})

        for f in self._data.get("facts", []):
            if query_lower in f.get("key", "").lower() or query_lower in f.get("value", "").lower():
                results.append({"type": "fact", "data": f})

        for s in self._data.get("skills", []):
            if query_lower in s.get("name", "").lower():
                results.append({"type": "skill", "data": s})

        return results

    # === USER NOTES ===
    def add_user_note(self, name: str, note: str):
        """Agrega una nota al perfil del usuario."""
        if name not in self._data["users"]:
            self._ensure_user_profile(name)
        if "notes" not in self._data["users"][name]:
            self._data["users"][name]["notes"] = []
        self._data["users"][name]["notes"].append({
            "note": note,
            "timestamp": datetime.now().isoformat(),
        })
        self.save()
