"""Debug script para N1."""
import sys
sys.path.insert(0, '.')
from unittest.mock import patch, MagicMock
from pathlib import Path
import tempfile, shutil
from core import agent_mode

SANDBOX = Path('data/.test_tmp')
SANDBOX.mkdir(parents=True, exist_ok=True)
workdir = Path(tempfile.mkdtemp(prefix='debug_', dir=SANDBOX))
state_file = workdir / 'agent_state.json'

# Crear archivo de prueba
test_file = workdir / 'run.py'
test_file.write_text('import uvicorn\n\ndef main():\n    uvicorn.run(app)\n', encoding='utf-8')

DONE = '{"thinking":"tarea completa","plan":"done","steps":[]}'

class DebugRouter:
    def __init__(self, responses):
        self._responses = list(responses)
        self.prompts = []
        self.active_backend = MagicMock()
        self.active_backend.__class__.__name__ = 'FakeBackend'
        self.active_model = 'fake-model'

    def generate(self, prompt, system='', temperature=0.7, **kwargs):
        self.prompts.append(prompt)
        if self._responses:
            resp = self._responses.pop(0)
            print(f'LLAMADA {len(self.prompts)}: {resp[:80]}...')
            return {'success': True, 'content': resp}
        print(f'LLAMADA {len(self.prompts)}: sin respuestas')
        return {'success': True, 'content': 'done'}

path_str = str(test_file).replace('\\', '/')
respuestas = [
    '{"thinking":"Voy a leer","plan":"Leer","steps":[{"action":"fs_read","args":{"path":"' + path_str + '"},"reason":" Leer"}]}',
    '{"thinking":"listo","plan":"done","steps":[]}',
    'Encontre uvicorn en el archivo.',
]
router = DebugRouter(respuestas)

with patch.object(agent_mode, 'AGENT_STATE_FILE', state_file):
    result = agent_mode.run_agent_loop('lee run.py', router, str(workdir), max_steps=3, auto_confirm=True)

print()
print('RESULTADO:', result['status'])
print('FINAL_ANSWER:', result['final_answer'])
print('HISTORY:', len(result['history']))
print('LLAMADAS TOTALES:', len(router.prompts))
shutil.rmtree(workdir, True)
