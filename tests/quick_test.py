"""Prueba rapida de omnicoder-9b."""
import sys
sys.path.insert(0, '.')
import time
from fastapi.testclient import TestClient
from server import app

client = TestClient(app, raise_server_exceptions=False)

print('Probando omnicoder-9b...')
start = time.time()
resp = client.post('/api/chat', json={
    'message': 'lee run.py',
    'backend': 'ollama_local',
    'model': 'carstenuhlig/omnicoder-9b:latest',
    'temperature': 0.4
})
elapsed = time.time() - start

if resp.status_code == 200:
    data = resp.json()
    print('Tiempo:', round(elapsed, 1), 's')
    print('Backend:', data.get('active_backend'))
    print('Modelo:', data.get('active_model'))
    print('Contenido:', data.get('content', '')[:300])
    print('Historial:', len(data.get('agent_history', [])))
else:
    print('Error:', resp.status_code)
    print(resp.text[:200])
