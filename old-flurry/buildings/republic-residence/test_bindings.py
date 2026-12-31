"""Check standalone house and decor bindings without any game installation."""
import ast
import json
import runpy
import struct
from pathlib import Path
here=Path(__file__).resolve().parent
def check_extents():
    parser=runpy.run_path(str(here/'furniture/native_forms.py'))
    target=parser['redirect_target']
    off=parser['off_appearance']()
    assert target(off)=='appearance/no_render.iff'
    for bad in (b'FORM\0\0\0\4NRND',off.replace(b'.iff',b'.apt'),off[:-1]):
        try:target(bad)
        except (AssertionError,ValueError,struct.error):pass
        else:raise AssertionError('invalid appearance redirect accepted')
    make=lambda tag,body:tag+struct.pack('>I',len(body))+body
    form=lambda tag,*children:make(b'FORM',tag+b''.join(children))
    sphere=form(b'EXSP',form(b'0001',make(b'SPHR',struct.pack('<4f',0,0,0,2))))
    box=form(b'EXBX',form(b'0001',sphere,make(b'BOX ',struct.pack('<6f',1,1,1,-1,-1,-1))))
    composite=form(b'CPST',form(b'0000',box,box))
    component=form(b'CMPT',form(b'0000',composite))
    floor=form(b'FLOR',make(b'DATA',bytes(1)))
    def parse(collision,tail):
        raw=form(b'APPR',form(b'0003',box,collision,form(b'HPTS'),tail))
        return parser['appearance'](parser['blocks'](raw)[0])
    assert parse(component,floor)=='CMPT'
    for bad,tail in ((composite,floor),(component,b'')):
        try:parse(bad,tail)
        except (AssertionError,ValueError):pass
        else:raise AssertionError('malformed collision or missing floor accepted')

def check_seats():
    tool=runpy.run_path(str(here/'furniture/seating.py'))
    parser=tool['nf']
    assert set(tool['SEATS'])=={2,5,8,9,12,16}
    for key in tool['SEATS']:
        hp=tool['anchor'](key)
        assert hp[48:]==b'foot\0'
        m=struct.unpack('<12f',hp[:48])
        assert m[:3]==(-1,0,0) and m[4:7]==(0,1,0) and m[8:11]==(0,0,-1)
        assert m[3]==0 and 0<=m[7]<.10 and -1.6<m[11]<0
        assert tool['pack'](parser.blocks(tool['pack']([('HPTS',[('HPNT',hp)])])))==tool['pack']([('HPTS',[('HPNT',hp)])])
    f=tool['lower']
    heights=[f(i/1000) for i in range(761)]
    assert heights[0]==0 and abs(heights[-1]-.45)<1e-6
    assert all(a<b for a,b in zip(heights,heights[1:]))
    assert abs(f(.235)-.140)<1e-6 and abs(f(.76)-f(.635)-.125)<1e-6
    point=lambda y:struct.pack('<8f',1,y,2,0,1,0,.125,.75)
    moved=tool['vertices'](point(0)+point(.235)+point(.76),struct.pack('<IHHH',3,0,1,2))
    for height,row in zip([0,.14,.45],struct.iter_unpack('<8f',moved)):
        assert abs(row[1]-height)<1.e-6 and row[0]==1 and row[2:]==(2,0,1,0,.125,.75)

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
    check_extents()
    check_seats()
    doc=json.loads((here/'bindings.json').read_bytes())
    verify(doc)
    doc['objects'][2]['projection']['offset'][1]*=2
    try:verify(doc)
    except AssertionError:pass
    else:raise AssertionError('duplicate height offset accepted')
    print('PASS residence, deed, 16 decorations, terminal, door, limits and single child transform')
