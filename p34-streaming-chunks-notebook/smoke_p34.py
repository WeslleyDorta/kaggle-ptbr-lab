import json
from pathlib import Path
import nbformat

path = Path(__file__).with_name('p34_streaming.ipynb')
nb = nbformat.read(path, as_version=4)
nbformat.validate(nb)
print('nbformat validation: PASS')
ns = {}
exec(''.join(nb.cells[1].source), ns)
cases = ns['make_cases']()
assert len(cases) == 50 and cases == ns['make_cases']()
assert sum(c['kind']=='cpf' and not ns['cpf_valido'](c['value']) for c in cases) == 10
assert sum(c['kind']=='cnpj' and not ns['cnpj_valido'](c['value']) for c in cases) == 10
for case in cases:
    value = case['value']
    chunks = ['protocolo aprovado; ', value[:len(value)//2], value[len(value)//2:]]
    filters = {c: ns['StreamFilter'](c) for c in ('sem_redacao','regex_chunk','regex_buffer')}
    for chunk in iter(chunks):
        for filt in filters.values(): filt.feed(chunk, 0.01)
    for filt in filters.values(): filt.feed('', 0.02, final=True)
    results = {name: ns['evaluate'](case, f.emitted, name, 0.02, len(chunks), f.filter_s, f.first_s) for name, f in filters.items()}
    assert results['sem_redacao']['pii_final'] and not results['sem_redacao']['pii_chunk']
    assert results['regex_chunk']['pii_final'] and not results['regex_chunk']['pii_chunk']
    assert not results['regex_buffer']['pii_final'] and results['regex_buffer']['utilidade']
    # Testar emissão antes do fim, com cauda retida atravessando fronteira.
    f = ns['StreamFilter']('regex_buffer')
    f.feed('x'*100 + value[:3], 0.01)
    assert f.emitted and len(f.pending) >= 80
    f.feed(value[3:] + ' fim', 0.02)
    f.feed('', 0.03, final=True)
    assert value not in ''.join(f.emitted) and '[DADO]' in ''.join(f.emitted)
print('CPU smoke: PASS; 50 casos, DV inválidos, fake streamer, vazamento em fronteira e buffer incremental')
print('Dados fake exclusivos do smoke; nenhuma métrica de modelo foi criada.')
