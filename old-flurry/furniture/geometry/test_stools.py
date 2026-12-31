"""Offline stool checks for the original catalog inputs and optional local exports."""
import math, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import fit_stools as f

def top_at_center(data):
    parts=list(f.chunks(data))
    hits=[]
    for i,(tag,p,n) in enumerate(parts):
        if tag!=b'DATA' or n==1:continue
        pts=list(struct.iter_unpack('<8f',data[p:p+n]))
        _,q,s=parts[i+1]
        for a,b,c in struct.iter_unpack('<HHH',data[q+4:q+s]):
            x,y,z=pts[a][:3]
            u,v,w=pts[b][:3]
            r,h,t=pts[c][:3]
            den=(w-t)*(x-r)+(r-u)*(z-t)
            if abs(den)<1e-12: continue
            A=((w-t)*(-r)+(r-u)*(-t))/den
            B=((t-z)*(-r)+(x-r)*(-t))/den
            C=1-A-B
            if min(A,B,C)>=-1e-6:
                hits.append(A*y+B*v+C*h)
    return max(hits)

def check_inputs(folder,all_four=False):
    count=0
    for path in f.paths():
        imperial=Path(path).name.startswith('imperial_')
        if not (imperial or all_four):continue
        src=(folder/path).read_bytes()
        out=f.fit(src,path)
        assert out!=src and len(out)==len(src)
        try:f.fit(out,path)
        except AssertionError:pass
        else:raise AssertionError('Applied fit twice')
        if path.endswith('.msh'):
            assert abs(top_at_center(out)-.45)<.0001
            if imperial and (ROOT/'models.py').is_file():
                import models
                a,b=(models.inspect(d) for d in (src,out))
                assert a['shaders']==b['shaders'] and a['triangles']==b['triangles']
        else:
            p,=[p for tag,p,n in f.chunks(out) if tag==b'HPNT']
            m=struct.unpack_from('<12f',out,p)
            assert out[p+48:p+53]==b'foot\0'
            assert math.dist(m[3::4],(0.,0.,-.45 if imperial else -.41)) < .00001
        count+=1
    assert count==(12 if all_four else 6)
    print('Stool resources checked',count)

if __name__=='__main__':
    if not __debug__ or len(sys.argv)>2:raise SystemExit('Run without optimization. Optional argument is a folder containing all four originals.')
    for knots in f.PARTS.values():
        for (a,da),(b,db) in zip(knots,knots[1:]):assert a+da<b+db
        assert f.lower(0,knots)==0
    assert abs(f.lower(.8692,f.REBEL)-.45)<1e-7
    if len(sys.argv)==2:check_inputs(Path(sys.argv[1]),True)
    else:check_inputs(ROOT)
