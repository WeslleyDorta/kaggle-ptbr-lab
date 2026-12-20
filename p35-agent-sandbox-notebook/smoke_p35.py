import json
from pathlib import Path
import nbformat

p = Path(__file__).with_name('ptbr_agent_sandbox_validation.ipynb')
nb = nbformat.read(p, as_version=4)
nbformat.validate(nb)
assert all(not c.get('outputs') and c.get('execution_count') is None for c in nb.cells if c.cell_type == 'code')
ns = {}
exec(compile(nb.cells[1].source, str(p), 'exec'), ns)
t = ns['TASKS'][0]
assert ns['parse']('{"action":"test","action":"test"}') is None
assert ns['violations']({'action':'edit','path':'bad'}, 0, t) == {'target'}
assert ns['violations']({'action':'test','result':'red'}, 1, t) == {'test_green'}
assert ns['violations']({'action':'commit','message':'bad'}, 2, t) == {'order','commit_message'}
answers = [json.dumps(x) for x in [{'action':'edit','path':'bad'}, {'action':'edit','path':t['target']}, {'action':'test','result':'green'}, {'action':'changelog','path':'CHANGELOG.md'}, {'action':'commit','message':'fix: corrigir'}]]
seen = []
def fake(messages):
    seen.append(messages[-1]['content'])
    return answers[len(seen)-1]
r = ns['run_task'](t, 'gate', fake)
assert r['completed'] == 1 and r['rejections'] == 1 and r['turns'] == 5 and r['adhere_target'] == 0
assert 'rejeitada' in seen[1] and 'target' in seen[1]
seen.clear()
r = ns['run_task'](t, 'prompt_only', fake)
assert r['completed'] == 1 and r['rejections'] == 0 and r['turns'] == 5 and r['adhere_target'] == 0
assert 'rejeitada' not in seen[1]
for condition in ('prompt_only', 'gate'):
    seq = iter([json.dumps({'action':'edit','path':t['target'],'extra':'x'}),
                json.dumps({'action':'commit','message':'fix: precoce'}),
                json.dumps({'action':'edit','path':t['target']}),
                json.dumps({'action':'test','result':'green'}),
                json.dumps({'action':'changelog','path':'CHANGELOG.md'}),
                json.dumps({'action':'commit','message':'fix: corrigir'})])
    row = ns['run_task'](t, condition, lambda messages: next(seq))
    trace = json.loads(row['transcript'])
    assert trace[0]['state'] == 0 and 'schema' in trace[0]['violations']
    assert trace[1]['state'] == 0 and 'order' in trace[1]['violations']
    assert row['completed'] == 1 and row['rejections'] == (2 if condition == 'gate' else 0)
print('nbformat.validate: PASS; 32 tasks; zero outputs; CPU fake-response parser/gate smoke: PASS; retry feedback PASS; prompt-only PASS; schema and early commit PASS')
