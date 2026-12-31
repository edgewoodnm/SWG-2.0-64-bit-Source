"""Fit the four original kitchen and mansion stools from native exports. Python 3.10+."""
from pathlib import Path
import math,struct,sys

# Each knot gives the original vertex height and a rigid vertical offset.
# Keep the rings, bases and backs intact. Interpolate only the pedestal spans.
REBEL=((.0271,0),(.279,-.161),(.305,-.161),(.4369,-.247),(.4391,-.247),(.722,-.4192))
KITCHEN=((.1901,0),(.250,-.041),(.284,-.041),(.6499,-.345))
MANSION=((.0901,0),(.6699,-.340))
PARTS={'imperial_bath_kitchen_stool':KITCHEN,'imperial_mansion_decor_stool':MANSION,
       'rebel_bath_kitchen_stool':REBEL,'rebel_mansion_decor_stool':REBEL}

def lower(y,knots):
    for (a,da),(b,db) in zip(knots,knots[1:]):
        if y<=a:return y+da
        if y<b:return y+da+(db-da)*(y-a)/(b-a)
    return y+knots[-1][1]

def chunks(src,start=0,end=None):
    if end is None:end=len(src)
    while start<end:
        kind,n=struct.unpack_from('>4sI',src,start)
        offset=start+8
        start=offset+n
        assert start<=end
        if kind==b'FORM':
            assert n>=4
            yield from chunks(src,offset+4,start)
        else:yield kind,offset,n
    assert start==end

def fit(raw,name):
    key=Path(name).stem
    mesh=name.endswith('.msh')
    if mesh:
        assert key.endswith(('_l0','_l1'))
        key=key[:-3]
    knots=PARTS[key]
    assert raw[8:12]==(b'MESH' if mesh else b'DTLA')
    parts=list(chunks(raw))
    out=bytearray(raw)
    def one(kind,size):
        p,=[off for t,off,n in parts if t==kind and n==size]
        return p
    box=one(b'BOX ',24)
    hi=list(struct.unpack_from('<3f',raw,box))
    lo=struct.unpack_from('<3f',raw,box+12)
    oldtop=hi[1]
    expected={REBEL:.8692,KITCHEN:1.02458,MANSION:1.08}[knots]
    assert abs(oldtop-expected)<.0001,'Expected original stool height'
    hi[1]=lower(oldtop,knots)
    struct.pack_into('<f',out,box+4,hi[1])
    center=[(a+b)/2 for a,b in zip(hi,lo)]
    struct.pack_into('<4f',out,one(b'SPHR',16),*center,math.dist(hi,lo)/2)
    if not mesh:
        hp=one(b'HPNT',53)
        assert raw[hp+48:hp+53]==b'foot\0'
        m=struct.unpack_from('<12f',raw,hp)
        assert math.dist(m[:3]+m[4:7]+m[8:11],(-1,0,0,0,1,0,0,0,-1))<1.e-6
        assert abs(m[7]-.26)<.00001 and abs(m[11]+.39)<.00001
        struct.pack_into('<f',out,hp+28,0.)
        struct.pack_into('<f',out,hp+44,-.41 if knots==REBEL else -.45)
    else:
        count=0
        for i,(tag,p,n) in enumerate(parts):
            if tag!=b'DATA' or n==1:continue
            assert parts[i-1][0]==b'INFO' and struct.unpack_from('<II',raw,parts[i-1][1])==(0x1105,n//32) and n%32==0
            kind,idx,size=parts[i+1]
            assert kind==b'INDX' and size==4+2*struct.unpack_from('<I',raw,idx)[0]
            verts=list(struct.iter_unpack('<8f',raw[p:p+n]))
            spans=[set([v[1]]) for v in verts]
            for face in struct.iter_unpack('<HHH',raw[idx+4:idx+size]):
                for v in face:spans[v].update(verts[j][1] for j in face)
            for j,(x,y,z,nx,ny,nz,u,v) in enumerate(verts):
                a,b=min(spans[j]),max(spans[j])
                scale=(lower(b,knots)-lower(a,knots))/(b-a) if b-a>.000001 else 1.
                assert scale>0
                h=lower(y,knots)
                assert lo[1]-.0001<=h<=hi[1]+.0001
                struct.pack_into('<f',out,p+j*32+4,h)
                if abs(scale-1)>1e-6:
                    ny/=scale
                    length=math.hypot(nx,ny,nz)
                    assert 0<length<100
                    struct.pack_into('<3f',out,p+j*32+12,nx/length,ny/length,nz/length)
                count+=1
        assert count>0
    assert len(out)==len(raw) and list(chunks(out))==parts
    return bytes(out)

def paths():
    for name in PARTS:
        yield 'appearance/lod/'+name+'.lod'
        for level in range(2):yield f'appearance/mesh/{name}_l{level}.msh'

def main():
    if not __debug__:raise SystemExit('Run without optimization to keep input checks enabled')
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--imperial-only',action='store_true',help='Use the two original designs in the community catalog')
    options=parser.parse_args()
    src,dst=options.source,options.output
    if dst.resolve()==src.resolve():parser.error('Choose a separate output directory')
    records={key:fit((src/key).read_bytes(),key) for key in paths()
             if not options.imperial_only or Path(key).name.startswith('imperial_')}
    for key in records:
        target=dst/key
        if dst.resolve() not in target.resolve().parents or target.exists():parser.error('Invalid or existing output '+key)
    for key,data in records.items():
        target=dst/key
        assert dst.resolve() in target.resolve().parents
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as stream:stream.write(data)
if __name__=='__main__':main()
