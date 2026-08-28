"""M5: Evaluation benchmark for Violeta agent mode.

Tests 5 instructions against 2 models and produces a comparison table.
This is NOT a unit test — it's a measurement benchmark.
"""

import sys
import os
import json
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from server import app
from fastapi.testclient import TestClient


# 5 test instructions
TEST_INSTRUCTIONS = [
    {
        "id": 1,
        "instruction": "¿puedes leer run.py y decirme qué dice?",
        "expect_agent": True,
        "expect_tool": True,
        "validate": lambda resp: "uvicorn" in resp.lower() or "def main" in resp.lower(),
        "real_content": "uvicorn"  # run.py contains uvicorn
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


def run_evaluation(model_name: str, backend: str, base_url: str = None):
    """Run all 5 instructions against a specific model/backend."""
    client = TestClient(app, raise_server_exceptions=False)
    results = []

    # Set the backend/model
    if backend == "llamacpp":
        client.post("/api/backends/select", json={
            "backend": "llamacpp",
            "model": model_name
        })
    else:
        client.post("/api/backends/select", json={
            "backend": backend,
            "model": model_name
        })

    for test in TEST_INSTRUCTIONS:
        print(f"  Testing instruction {test['id']}: {test['instruction'][:50]}...")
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
                active_backend = data.get("active_backend", "")
                active_model = data.get("active_model", "")
                fallback = data.get("fallback_notice", "")

                # Check if [AGENTE] was emitted (look for agent-related content)
                has_agent = "[AGENTE]" in content or data.get("agent_status") is not None

                # Check if tools were executed
                has_tool = data.get("agent_history") is not None and len(data.get("agent_history", [])) > 0

                # Validate content
                is_valid = test["validate"](content)

                results.append({
                    "id": test["id"],
                    "instruction": test["instruction"][:40],
                    "emitted_agent": has_agent,
                    "executed_tool": has_tool,
                    "real_data": is_valid,
                    "elapsed": f"{elapsed:.1f}s",
                    "fallback": fallback,
                    "content_preview": content[:100],
                })
            else:
                results.append({
                    "id": test["id"],
                    "instruction": test["instruction"][:40],
                    "emitted_agent": False,
                    "executed_tool": False,
                    "real_data": False,
                    "elapsed": f"{elapsed:.1f}s",
                    "fallback": "",
                    "content_preview": f"ERROR: {resp.status_code}",
                })
        except Exception as e:
            elapsed = time.time() - start
            results.append({
                "id": test["id"],
                "instruction": test["instruction"][:40],
                "emitted_agent": False,
                "executed_tool": False,
                "real_data": False,
                "elapsed": f"{elapsed:.1f}s",
                "fallback": "",
                "content_preview": f"EXCEPTION: {str(e)[:80]}",
            })

    return results


def print_table(model_name: str, results: list):
    """Print results table for a model."""
    print(f"\n{'='*80}")
    print(f"Modelo: {model_name}")
    print(f"{'='*80}")
    print(f"{'#':<3} {'Instruccion':<42} {'AGENTE':<10} {'Tool':<6} {'Real':<6} {'Tiempo':<8}")
    print(f"{'-'*80}")

    agent_count = 0
    tool_count = 0
    real_count = 0

    for r in results:
        agent_sym = "Y" if r["emitted_agent"] else "N"
        tool_sym = "Y" if r["executed_tool"] else "N"
        real_sym = "Y" if r["real_data"] else "N"

        if r["emitted_agent"]: agent_count += 1
        if r["executed_tool"]: tool_count += 1
        if r["real_data"]: real_count += 1

        print(f"{r['id']:<3} {r['instruction']:<42} {agent_sym:<10} {tool_sym:<6} {real_sym:<6} {r['elapsed']:<8}")

    print(f"{'-'*80}")
    print(f"TOTAL: {agent_count}/5 emitted AGENTE, {tool_count}/5 executed tools, {real_count}/5 real data")


def main():
    print("="*80)
    print("M5: EVALUATION BENCHMARK - Violeta Agent Mode")
    print("="*80)

    # Check which backends are available
    client = TestClient(app, raise_server_exceptions=False)
    health = client.get("/api/backends/health").json()
    print(f"\nBackend health: {json.dumps(health, indent=2)}")

    models_to_test = []

    if health.get("llamacpp"):
        models_to_test.append(("qwen3.6-35b-a3b (llamacpp)", "llamacpp", "qwen3.6-35b-a3b"))
    else:
        print("\nWARNING: llama.cpp not available, skipping llamacpp tests")

    if health.get("ollama_local"):
        # Get available models
        models_resp = client.get("/api/backends/models").json()
        ollama_models = models_resp.get("ollama_local", [])
        if ollama_models:
            models_to_test.append((f"{ollama_models[0]} (ollama_local)", "ollama_local", ollama_models[0]))
        else:
            models_to_test.append(("omnicoder-9b (ollama_local)", "ollama_local", "carstenuhlig/omnicoder-9b:latest"))
    else:
        print("\nWARNING: Ollama local not available, skipping ollama tests")

    if not models_to_test:
        print("\nERROR: No backends available for testing!")
        return

    all_results = {}

    for model_label, backend, model_name in models_to_test:
        print(f"\n{'#'*80}")
        print(f"Testing: {model_label}")
        print(f"{'#'*80}")

        results = run_evaluation(model_name, backend)
        all_results[model_label] = results
        print_table(model_label, results)

    # Print comparison table
    print("\n" + "="*80)
    print("COMPARISON TABLE")
    print("="*80)
    print(f"{'Modelo':<35} {'AGENTE':<10} {'Tool':<6} {'Real':<6}")
    print(f"{'-'*60}")

    for model_label, results in all_results.items():
        agent_count = sum(1 for r in results if r["emitted_agent"])
        tool_count = sum(1 for r in results if r["executed_tool"])
        real_count = sum(1 for r in results if r["real_data"])
        print(f"{model_label:<35} {agent_count}/5{'':<5} {tool_count}/5{'':<1} {real_count}/5{'':<1}")

    print(f"\n{'='*80}")


if __name__ == "__main__":
    main()
