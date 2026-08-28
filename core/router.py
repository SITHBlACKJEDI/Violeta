"""Model router for Violeta - selects backend and model."""


class ModelRouter:
    def __init__(self):
        self.backends = {}
        self.active_backend = None
        self.active_model = None

    def register(self, name: str, backend):
        self.backends[name] = backend

    def select(self, backend_name: str, model: str = None):
        if backend_name not in self.backends:
            return {"success": False, "error": f"Backend '{backend_name}' no registrado"}

        self.active_backend = self.backends[backend_name]
        if model:
            self.active_model = model
            if hasattr(self.active_backend, "model"):
                self.active_backend.model = model

        return {"success": True, "backend": backend_name, "model": model}

    def generate(self, prompt: str, system: str = "", temperature: float = 0.7,
                 **kwargs):
        if not self.active_backend:
            return {"success": False, "error": "No hay backend seleccionado"}
        # Pass grammar if the backend supports it
        grammar = kwargs.pop("grammar", None)
        return self.active_backend.generate(prompt, system, temperature, grammar=grammar)

    def list_backends(self):
        result = []
        for name, backend in self.backends.items():
            info = {
                "name": name,
                "type": type(backend).__name__,
                "active": backend is self.active_backend,
            }
            if hasattr(backend, "model"):
                info["model"] = backend.model
            if hasattr(backend, "cloud"):
                info["cloud"] = backend.cloud
            result.append(info)
        return result

    def health_check_all(self):
        results = {}
        for name, backend in self.backends.items():
            results[name] = backend.health_check()
        return results
