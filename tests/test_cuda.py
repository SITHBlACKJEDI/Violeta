"""N3: Prueba de aislamiento de crash CUDA.

Envia prompts grandes (>20K tokens) a llama.cpp sin -ctk/-ctv q8_0
para ver si sobrevive.
"""
import sys
sys.path.insert(0, '.')
import time
import requests

BASE_URL = "http://127.0.0.1:8080"

# Crear un prompt grande concatenando contenido de archivos del proyecto
def build_large_prompt():
    """Construye un prompt de ~28K tokens leyendo archivos del proyecto."""
    files_to_read = [
        "C:/AI/ESCARLATIA/server.py",
        "C:/AI/ESCARLATIA/core/agent_mode.py",
        "C:/AI/ESCARLATIA/core/agent.py",
    ]

    content_parts = []
    for fpath in files_to_read:
        try:
            with open(fpath, 'r', encoding='utf-8') as f:
                content = f.read()
                content_parts.append(f"=== {fpath} ===\n{content}\n")
        except Exception as e:
            content_parts.append(f"=== {fpath} === [ERROR: {e}]\n")

    big_content = "\n".join(content_parts)
    token_estimate = len(big_content) // 4  # ~4 chars per token

    prompt = (
        f"Aqui tienes el contenido de varios archivos de un proyecto:\n\n"
        f"{big_content}\n\n"
        f"Resume que hace cada archivo en una oracion. "
        f"El total de caracteres es {len(big_content)}, "
        f"aproximadamente {token_estimate} tokens."
    )

    return prompt, token_estimate


def test_large_prompt(prompt, attempt_num):
    """Envia un prompt grande y mide si sobrevive."""
    print(f"\n--- Intento {attempt_num} ---")
    print(f"Tamano del prompt: {len(prompt)} caracteres (~{len(prompt)//4} tokens)")

    start = time.time()
    try:
        resp = requests.post(
            f"{BASE_URL}/v1/chat/completions",
            json={
                "model": "qwen3.6-35b-a3b",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "stream": False,
            },
            timeout=300,  # 5 minutos max
        )
        elapsed = time.time() - start

        if resp.status_code == 200:
            data = resp.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            print(f"EXITO - Tiempo: {elapsed:.1f}s")
            print(f"Respuesta ({len(content)} chars): {content[:200]}...")
            return True
        else:
            print(f"ERROR HTTP {resp.status_code}: {resp.text[:200]}")
            return False

    except requests.exceptions.ConnectionError:
        elapsed = time.time() - start
        print(f"CRASH - Conexion perdida despues de {elapsed:.1f}s")
        return False
    except requests.exceptions.Timeout:
        elapsed = time.time() - start
        print(f"TIMEOUT - Sin respuesta despues de {elapsed:.1f}s")
        return False
    except Exception as e:
        elapsed = time.time() - start
        print(f"EXCEPCION: {type(e).__name__}: {e}")
        return False


def main():
    print("="*70)
    print("N3: Prueba de aislamiento de crash CUDA")
    print("Configuracion: SIN -ctk q8_0, SIN -ctv q8_0, -c 32768")
    print("="*70)

    # Verificar que el servidor esta corriendo
    try:
        resp = requests.get(f"{BASE_URL}/v1/models", timeout=5)
        if resp.status_code != 200:
            print("ERROR: llama.cpp no esta respondiendo")
            return
        print("Servidor OK: qwen3.6-35b-a3b disponible")
    except Exception as e:
        print(f"ERROR: No se pudo conectar a llama.cpp: {e}")
        return

    # Construir prompt grande
    prompt, token_estimate = build_large_prompt()
    print(f"Prompt construido: ~{token_estimate} tokens")

    # Ejecutar 3 intentos
    results = []
    for i in range(1, 4):
        success = test_large_prompt(prompt, i)
        results.append(success)
        if not success:
            print("\nADVERTENCIA: El servidor fallo. Esperando 5s antes del siguiente intento...")
            time.sleep(5)
            # Verificar si el servidor sigue vivo
            try:
                resp = requests.get(f"{BASE_URL}/v1/models", timeout=5)
                if resp.status_code == 200:
                    print("Servidor sigue vivo")
                else:
                    print("Servidor caido")
            except:
                print("Servidor caido")
                break

    # Resumen
    print("\n" + "="*70)
    print("RESUMEN")
    print("="*70)
    for i, r in enumerate(results, 1):
        estado = "SOBREVIVIO" if r else "CRASHEO"
        print(f"  Intento {i}: {estado}")
    exitos = sum(results)
    print(f"\nTotal: {exitos}/3 sobrevivieron sin q8_0")


if __name__ == "__main__":
    main()
