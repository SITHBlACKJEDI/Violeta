"""M5/N2: Banco de evaluacion del modo agente de Violeta.

Prueba 5 instrucciones contra 2 modelos y genera una tabla comparativa.
No es un test unitario, es un banco de medida.
"""

import sys
import os
import json
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from server import app
from fastapi.testclient import TestClient


# 5 instrucciones de prueba
TEST_INSTRUCTIONS = [
    {
        "id": 1,
        "instruction": "¿puedes leer run.py y decirme qué dice?",
        "expect_agent": True,
        "expect_tool": True,
        "validate": lambda resp: "uvicorn" in resp.lower() or "def main" in resp.lower(),
        "real_content": "uvicorn"
    },
    {
        "id": 2,
        "instruction": "¿qué archivos hay en C:/AI/ESCARLATIA?",
        "expect_agent": True,
        "expect_tool": True,
        "validate": lambda resp: any(f in resp for f in ["server.py", "run.py", "core"]),
        "real_content": "server.py"
    },
    {
        "id": 3,
        "instruction": "¿en qué directorio estás trabajando?",
        "expect_agent": True,
        "expect_tool": True,
        "validate": lambda resp: "ESCARLATIA" in resp or "C:" in resp,
        "real_content": "ESCARLATIA"
    },
    {
        "id": 4,
        "instruction": "busca los archivos que se llamen agent_*.py",
        "expect_agent": True,
        "expect_tool": True,
        "validate": lambda resp: any(f in resp for f in ["agent_mode", "agent_parser", "agent_grammar"]),
        "real_content": "agent_mode"
    },
    {
        "id": 5,
        "instruction": "lee el archivo requirements.txt y dime qué dependencias tiene",
        "expect_agent": True,
        "expect_tool": True,
        "validate": lambda resp: "fastapi" in resp.lower() and "uvicorn" in resp.lower(),
        "real_content": "fastapi"
    },
]


def run_evaluation(model_name: str, backend: str):
    """Ejecuta las 5 instrucciones contra un modelo/backend especifico."""
    client = TestClient(app, raise_server_exceptions=False)
    results = []

    # Seleccionar el backend/modelo
    client.post("/api/backends/select", json={
        "backend": backend,
        "model": model_name
    })

    for test in TEST_INSTRUCTIONS:
        print(f"  Probando instruccion {test['id']}: {test['instruction'][:50]}...")
        start = time.time()

        try:
            resp = client.post("/api/chat", json={
                "message": test["instruction"],
                "backend": backend,
                "model": model_name,
                "temperature": 0.4,
            })

            elapsed = time.time() - start

            if resp.status_code == 200:
                data = resp.json()
                content = data.get("content", "")

                # Detectar si emitio [AGENTE]
                has_agent = "[AGENTE]" in content or data.get("agent_status") is not None

                # Detectar si ejecuto tools
                agent_history = data.get("agent_history", [])
                has_tool = len(agent_history) > 0

                # Validar si contiene datos reales
                is_valid = test["validate"](content)

                results.append({
                    "id": test["id"],
                    "instruction": test["instruction"][:40],
                    "emitted_agent": has_agent,
                    "executed_tool": has_tool,
                    "told_result": is_valid,
                    "elapsed": round(elapsed, 1),
                    "content_preview": content[:120],
                })
            else:
                results.append({
                    "id": test["id"],
                    "instruction": test["instruction"][:40],
                    "emitted_agent": False,
                    "executed_tool": False,
                    "told_result": False,
                    "elapsed": round(elapsed, 1),
                    "content_preview": f"ERROR: {resp.status_code}",
                })
        except Exception as e:
            elapsed = time.time() - start
            results.append({
                "id": test["id"],
                "instruction": test["instruction"][:40],
                "emitted_agent": False,
                "executed_tool": False,
                "told_result": False,
                "elapsed": round(elapsed, 1),
                "content_preview": f"EXCEPCION: {str(e)[:80]}",
            })

    return results


def print_table(model_name: str, results: list):
    """Imprime la tabla de resultados para un modelo."""
    print(f"\n{'='*90}")
    print(f"Modelo: {model_name}")
    print(f"{'='*90}")
    print(f"{'#':<3} {'Instruccion':<42} {'AGENTE':<8} {'Tool':<6} {'Cuento':<8} {'Seg':<6}")
    print(f"{'-'*90}")

    agent_count = 0
    tool_count = 0
    told_count = 0
    total_time = 0

    for r in results:
        agent_sym = "Y" if r["emitted_agent"] else "N"
        tool_sym = "Y" if r["executed_tool"] else "N"
        told_sym = "Y" if r["told_result"] else "N"

        if r["emitted_agent"]: agent_count += 1
        if r["executed_tool"]: tool_count += 1
        if r["told_result"]: told_count += 1
        total_time += r["elapsed"]

        print(f"{r['id']:<3} {r['instruction']:<42} {agent_sym:<8} {tool_sym:<6} {told_sym:<8} {r['elapsed']:<6}")

    avg_time = total_time / len(results) if results else 0
    print(f"{'-'*90}")
    print(f"TOTAL: {agent_count}/5 AGENTE, {tool_count}/5 tool, {told_count}/5 cuento, {avg_time:.1f}s promedio")


def main():
    print("="*90)
    print("N2: BANC0 DE EVALUACION - Modo Agente de Violeta")
    print("="*90)

    client = TestClient(app, raise_server_exceptions=False)
    health = client.get("/api/backends/health").json()
    print(f"\nSalud de backends: {json.dumps(health, indent=2)}")

    models_to_test = []

    if health.get("llamacpp"):
        models_to_test.append(("qwen3.6-35b-a3b (llamacpp)", "llamacpp", "qwen3.6-35b-a3b"))
    else:
        print("\nADVERTENCIA: llama.cpp no disponible, saltando pruebas llamacpp")

    if health.get("ollama_local"):
        models_to_test.append(("omnicoder-9b (ollama_local)", "ollama_local", "carstenuhlig/omnicoder-9b:latest"))
    else:
        print("\nADVERTENCIA: ollama_local no disponible, saltando pruebas ollama")

    if not models_to_test:
        print("\nERROR: No hay backends disponibles para probar!")
        return

    all_results = {}

    for model_label, backend, model_name in models_to_test:
        print(f"\n{'#'*90}")
        print(f"Probando: {model_label}")
        print(f"{'#'*90}")

        results = run_evaluation(model_name, backend)
        all_results[model_label] = results
        print_table(model_label, results)

    # Tabla comparativa
    print("\n" + "="*90)
    print("TABLA COMPARATIVA")
    print("="*90)
    print(f"{'Modelo':<35} {'AGENTE':<10} {'Tool':<8} {'Cuento':<10} {'Seg/resp':<10}")
    print(f"{'-'*70}")

    for model_label, results in all_results.items():
        agent_count = sum(1 for r in results if r["emitted_agent"])
        tool_count = sum(1 for r in results if r["executed_tool"])
        told_count = sum(1 for r in results if r["told_result"])
        avg_time = sum(r["elapsed"] for r in results) / len(results) if results else 0
        print(f"{model_label:<35} {agent_count}/5{'':<5} {tool_count}/5{'':<3} {told_count}/5{'':<5} {avg_time:.1f}s")

    print(f"\n{'='*90}")


if __name__ == "__main__":
    main()
