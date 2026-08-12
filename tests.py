import json
import time
from agent import create_agent, model
from langchain_core.messages import HumanMessage


# ── Тест-кейси ──────────────────────────────────────────────────

hashes = ['3c38a9a5311b54cc70a2fa2c8ce11b9b0e539a4af490521eaaa174fb928a4095', 'b8a28aeb6345ca88b04ff3d9fadf30eacf26958c991bd8e4fb1df12a68f60eae']

test_cases = [
    {
        'id': 'TC-001',
        'query': f'Check if hash {hashes[0]} is malicious. If hash is malicious, search for all malicious ip',
        'expected': 'Список IP адрес',
        'complexity': 'simple',
    },
    {
        'id': 'TC-002',
        'query': f'Check hash {hashes[1]} malicious ips',
        'expected': 'Список IP адрес',
        'complexity': 'medium',
    },
    {
        'id': 'TC-003',
        'query': f'Generate firewall config for {hashes[0]}',
        'expected': 'Firewall config',
        'complexity': 'complex',
    },
]
 
# ── Запуск тестів ────────────────────────────────────────────────
results = []
for tc in test_cases:
    print(f"Running {tc['id']}: {tc['query'][:50]}...")
    start = time.monotonic()
    app = create_agent()
    try:
        result = app.invoke({
            'messages': [HumanMessage(content=tc['query'])],
            'step_count': 0,
        })
        actual = result['messages'][-1].content
        steps = result['step_count']
        status = 'success'
        # Зібрати tool calls (всередині try — result існує тільки тут)
        tool_calls = []
        for msg in result.get('messages', []):
            if hasattr(msg, 'tool_calls') and msg.tool_calls:
                for tc_call in msg.tool_calls:
                    tool_calls.append(tc_call.get('name', 'unknown'))
    except Exception as e:
        actual = f'Error: {e}'
        steps = -1
        status = 'error'
        tool_calls = []
 
    elapsed = (time.monotonic() - start) * 1000
 
    results.append({
        'test_id': tc['id'],
        'query': tc['query'],
        'expected': tc['expected'],
        'actual': actual[:500],
        'status': status,
        'steps': steps,
        'tool_calls': tool_calls,
        'elapsed_ms': int(elapsed),
        'complexity': tc['complexity'],
    })
 
# ── Зберегти результати ─────────────────────────────────────────
with open('test_results.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
 
print(f'Results saved: {len(results)} test cases')
for r in results:
    print(f"  {r['test_id']}: {r['status']} ({r['steps']} steps, {r['elapsed_ms']}ms)")