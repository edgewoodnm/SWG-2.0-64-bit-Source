"""Shared geometry operations. Cartesian X, height Y, Z in metres."""
import math


def normal(a,b,c):
    x,y,z = [v-u for u,v in zip(a,b)]
    i,j,k = [v-u for u,v in zip(a,c)]
    n = y*k-z*j, z*i-x*k, x*j-y*i
    length = math.hypot(*n)
    if length <= 1e-9:
        raise ValueError("Degenerate face")
    return tuple(v/length for v in n)


def strip(xs, z, Z, y, Y):
    for x, X in zip(xs, xs[1:]):
        a, b, c, d = (x,y,z), (X,y,z), (X,Y,Z), (x,Y,Z)
        yield a,c,b
        yield a,d,c
