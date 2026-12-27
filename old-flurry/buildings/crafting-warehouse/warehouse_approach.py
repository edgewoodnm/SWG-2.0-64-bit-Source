"""Shared dimensions for the warehouse apron, terrain skirt, FLR and collision.
Native SWG coordinates run X, height, depth. All routes fit the original 5x5 SFP.
"""
from collections import Counter

BASE, DECK, TOE = -16., .52, -8.25
LEFT, RIGHT = -10.25, 15.25
BACK, JOIN, FRONT = -9.99, -15.3, -19.5
FLAT, TIP, MID = 2.25, 18.75, -1.40
RIB = 18.14
INSET = .26
TRACK = (JOIN + FRONT) / 2
# A straight run meets level or mildly sloping soil. Beyond it the two
# transverse runs give the extra length needed for the full 8 m relief.
PROFILE = [(JOIN, MID), (-13.3, -.28), (-11.3, DECK), (BACK, DECK)]
XS = [-TIP, LEFT, -9.75, -FLAT, FLAT, 11.20, 14.80, RIGHT, TIP]


def wing(x):
    return MID + (TOE - MID) * max(0., abs(x) - FLAT) / (TIP - FLAT)


def top():
    for x, X in zip(XS, XS[1:]):
        yield ((x, wing(x), FRONT), (x, wing(x), JOIN),
               (X, wing(X), JOIN), (X, wing(X), FRONT))
        if LEFT <= x and X <= RIGHT:
            for (z, y), (Z, Y) in zip(PROFILE, PROFILE[1:]):
                yield ((x, y, z), (x, Y, Z), (X, Y, Z), (X, y, z))


def prism():
    """Closed foundation including the retaining wall behind each cross ramp.
    Split the two end walls where the lower deck meets the upper apron.
    """
    def foot(p):
        return (p[0], BASE, p[2])

    def panel(*points):
        return tuple(dict.fromkeys(points))

    for q in top():
        yield 'deck', q
        yield 'bottom', tuple(map(foot, reversed(q)))
        a,b,c,d = q
        if a[2] == FRONT:
            yield 'fascia', (a, d, foot(d), foot(a))
            if a[0] == -TIP:
                yield 'fascia', (a, foot(a), foot(b), b)
            if d[0] == TIP:
                yield 'fascia', (d, c, foot(c), foot(d))
            if c[0] <= LEFT or b[0] >= RIGHT:
                yield 'fascia', (b, foot(b), foot(c), c)
            elif b[1] != MID or c[1] != MID:
                yield 'fascia', panel((b[0], MID, JOIN), (c[0], MID, JOIN), c, b)
            continue
        if b[2] == BACK:
            yield 'back', (b, foot(b), foot(c), c)
        if a[0] == LEFT:
            if a[2] == JOIN:
                p = (LEFT, wing(LEFT), JOIN)
                yield 'fascia', (a, p, b)
                yield 'fascia', (p, foot(a), foot(b), b)
            else:
                yield 'fascia', (a, foot(a), foot(b), b)
        if c[0] == RIGHT:
            if d[2] == JOIN:
                p = (RIGHT, wing(RIGHT), JOIN)
                yield 'fascia', (d, c, p)
                yield 'fascia', (p, c, foot(c), foot(d))
            else:
                yield 'fascia', (d, c, foot(c), foot(d))


def collision_mesh():
    from io_scene_swg import extents
    mesh = extents.MeshExtent()
    ids = {}
    edges = Counter()
    for _, face in prism():
        poly = []
        for x, y, z in face:
            p = (x, y if y == BASE else y - INSET, z)
            if p not in ids:
                ids[p] = len(mesh.verts)
                mesh.verts.append(p)
            poly.append(ids[p])
        for i in range(2, len(poly)):
            a,b,c = poly[0],poly[i-1],poly[i]
            mesh.triangles.append((a,b,c))
            edges.update(((a,b), (b,c), (c,a)))
    assert all(n == edges[b,a] == 1 for (a,b),n in edges.items())
    assert len(mesh.verts) - len(edges)//2 + len(mesh.triangles) == 2
    return mesh


def add_art(add, box):
    import numpy as np
    # The shell and tanks need support even when soil falls toward the back.
    # Slight setbacks keep the trim, tank pad and apron faces on distinct planes.
    box('E', (-18.03,BASE,-9.97), (18.03,.18,18.03), 1, name='foundation')
    box('E', (-18.09,.12,-9.98), (18.09,.34,18.09), 4, name='base cap')
    box('E', (-17.99,BASE,-13.65), (-11.98,.10,-9.90), 1, name='tank pad')
    box('E', (-18.02,.06,-13.69), (-11.95,.26,-9.91), 4, name='tank cap')
    # Divide the top faces to retain the four painted guide lines without
    # laying a duplicate mesh over the deck.
    lines = (LEFT, 2.665, 10.75, RIGHT-.085)
    for name, q in prism():
        p = np.array(q)
        if name == 'deck':
            uv = np.array([[0,1],[0,0],[1,0],[1,1]])
            cuts = [p[0,0], p[2,0]]
            if p[0,2] >= JOIN:
                cuts += [x for start in lines for x in (start,start+.085) if cuts[0]+1e-6<x<cuts[1]-1e-6]
            cuts.sort()
            ix = [[0,1,2],[2,3,0]]
            for x,X in zip(cuts,cuts[1:]):
                part = p.copy()
                part[:,0] = (x,x,X,X)
                slot = 7 if p[0,2]>=JOIN and any(a<(x+X)/2<a+.085 for a in lines) else 3
                tex = (np.array([slot%3,slot//3])*680+5+uv*670)/2048
                add('E','alloy',part[ix],tex[ix],3,'apron deck')
            continue
        else:
            u = p[:,0] if np.ptp(p[:,0]) else p[:,2]
            v = p[:,1] if np.ptp(p[:,1]) else p[:,2]
            uv = np.stack(((u-u.min())/np.ptp(u), (v.max()-v)/np.ptp(v)),axis=1)
            slot = 1
        tex = (np.array([slot%3,slot//3])*680+5+uv*670)/2048
        ix = [[0,1,2],[2,3,0]] if len(q)==4 else [[0,1,2]]
        add('E','alloy',p[ix],tex[ix],3,'apron '+name)
