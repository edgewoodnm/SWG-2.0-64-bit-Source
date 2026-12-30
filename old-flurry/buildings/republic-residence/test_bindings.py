"""Check standalone house and decor bindings without any game installation."""
import ast
import json
from pathlib import Path
here=Path(__file__).resolve().parent
def verify(doc):
    objs=doc['objects']
    paths=[t[k] for t in objs for k in ('object','shared')]
    assert len(objs)==18 and len(set(paths))==36
    for t in objs:
        d,n=t['object'].rsplit('/',1)
        assert t['shared']==d+'/shared_'+n and all(q not in t['object'] for q in ('..','\\',':'))
        assert t['object'].startswith('object/') and 'of_republic_' in n and n.endswith('.iff')
    assert objs[1]['builds']==objs[0]['object']
    assert objs[0]['script']=='structure.of_republic_residence_capacity'
    assert [x['appearance'] for x in objs[2:]]==['appearance/of_republic_f%02d.apt'%i for i in range(1,17)]
    assert [x.get('projection') for x in objs[3:]]==[None]*15
    assert objs[2]['projection']==dict(offset=[0,.54,0],collision=False,visible=[0,1])
    assert objs[14]['collision'] is False
    assert doc['door']['style']=='door_nboo_emp_s02_x2' and doc['door']['clear']==2.4
    assert doc['terminal']['room']=='salon' and doc['terminal']['at']==[3.95,.52,-5.38]
    assert doc['rooms']==['r0','salon','holonet','workshop','bedroom','bath']
    assert doc['capacity']==8000 and doc['lots']==25//4-1
    limits=doc['limits']
    assert all(len(a)==4 for a in limits.values())
    assert all(a+b==t for a,b,t in zip(limits['house'],limits['decor'],limits['total']))
    for f in (here/'house').glob('*.py'):ast.parse(f.read_text('utf-8'))
    script=(here/'of_republic_residence_capacity.java').read_text()
    assert objs[0]['object'] in script and 'CAPACITY = 8000;' in script
    assert objs[0]['object'] in (here/'ExtendStorage.java').read_text()
if __name__=='__main__':
    assert __debug__
    doc=json.loads((here/'bindings.json').read_bytes())
    verify(doc)
    doc['objects'][2]['projection']['offset'][1]*=2
    try:verify(doc)
    except AssertionError:pass
    else:raise AssertionError('duplicate height offset accepted')
    print('PASS residence, deed, 16 decorations, terminal, door, limits and single child transform')
