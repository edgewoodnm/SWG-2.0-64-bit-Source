"""Optional texture helpers for your own exported garments. Requires NumPy and Pillow."""
from io import BytesIO

import numpy as np
from PIL import Image


def elder_tint(image, cloth):
    """Apply the Old Flurry Elder palette to a single diffuse layer, preserving alpha."""
    rgba = np.array(image.convert("RGBA"), dtype=np.float32)
    rgb = rgba[:, :, :3]
    if cloth == "ivory":
        rgb *= [1.04, 1.03, 1.01]
    else:
        color = {"crimson": (74, 19, 28), "blue": (54, 85, 110)}[cloth]
        lum = rgb.mean(axis=2)
        rgb[:] = np.maximum(0.25, lum / max(1., float(lum.mean())))[:, :, None] * color
    return Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8))


def project_crest(texture, xyz, uv, triangles, crest):
    """Split a hood-down cloth material into untouched and crest triangles.

    Use game-space XYZ, one UV pair per expanded vertex, and zero-based indices.
    Returns (original faces, crest faces, new UVs, painted RGBA image).
    The caller must bind a separate shader to the crest faces.
    """
    texture = np.asarray(texture.convert("RGBA"))
    mark = np.asarray(crest.convert("RGBA"))
    xyz = np.asarray(xyz, dtype=float)
    uv = np.asarray(uv, dtype=float)
    triangles = np.asarray(triangles)
    if (xyz.ndim != 2 or xyz.shape[1] != 3 or uv.shape != (len(xyz), 2)
            or triangles.ndim != 2 or triangles.shape[1] != 3
            or triangles.dtype.kind not in "iu" or not triangles.size
            or triangles.min() < 0 or triangles.max() >= len(xyz)
            or not np.isfinite(xyz).all() or not np.isfinite(uv).all()):
        raise ValueError("Expected finite mesh positions, UVs and valid triangle indices")
    points = xyz[triangles]
    normals = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    rear = ((np.abs(normals[:, 2]) >= 0.35 * np.linalg.norm(normals, axis=1))
            & (points[:, :, 2].mean(axis=1) < -0.07)
            & (points[:, :, 0].min(axis=1) < 0.20) & (points[:, :, 0].max(axis=1) > -0.20)
            & (points[:, :, 1].max(axis=1) > 0.94) & (points[:, :, 1].min(axis=1) < 1.32))
    if not rear.any() or rear.all():
        raise ValueError("No separate back panel found in the selected material")
    back_points = points[rear].reshape(-1, 3)
    low = back_points.min(axis=0) - 0.025
    high = back_points.max(axis=0) + 0.025
    # Give the back panel its own UV space so mirrored stock UVs cannot duplicate the lettering.
    planar = np.column_stack(((high[0] - xyz[:, 0]) / (high[0] - low[0]),
                              (high[1] - xyz[:, 1]) / (high[1] - low[1]))).astype("<f4")
    size = 512
    pixels = np.zeros((size, size, 4), dtype=np.uint8)
    pixels[:, :, :3] = (18, 18, 18)
    pixels[:, :, 3] = 255
    artwork = np.zeros((size, size, 4), dtype=np.uint8)
    depth = np.full((size, size), np.inf)
    height, width = texture.shape[:2]
    for indices in triangles[rear]:
        points_on_back, source_uv = xyz[indices], uv[indices]
        px = planar[indices] * size
        x0, y0 = np.floor(px.min(axis=0)).astype(int)
        x1, y1 = np.ceil(px.max(axis=0)).astype(int)
        basis = (px[1:] - px[0]).T
        if abs(np.linalg.det(basis)) < 1e-7:
            continue
        grid_x, grid_y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        weights = np.stack((grid_x - px[0, 0], grid_y - px[0, 1]), axis=-1) @ np.linalg.inv(basis).T
        position = points_on_back[0] + weights @ (points_on_back[1:] - points_on_back[0])
        z = depth[y0:y1, x0:x1]
        inside = (weights >= 0).all(axis=-1) & (weights.sum(axis=-1) <= 1) & (position[:, :, 2] < z)
        source = source_uv[0] + weights[inside] @ (source_uv[1:] - source_uv[0])
        pixels[y0:y1, x0:x1][inside] = texture[(source[:, 1] * height).astype(int) % height,
                                               (source[:, 0] * width).astype(int) % width]
        z[inside] = position[:, :, 2][inside]
        # From behind the robe, its positive X points to the viewer's right.
        u = (position[:, :, 0] + 0.18) / 0.36
        v = (1.30 - position[:, :, 1]) / 0.36
        mark_area = inside & (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
        channel = artwork[y0:y1, x0:x1]
        channel[inside] = 0
        channel[mark_area] = mark[(v[mark_area] * mark.shape[0]).astype(int),
                                 (u[mark_area] * mark.shape[1]).astype(int)]
    if np.count_nonzero(artwork[:, :, 3] > 80) <= 1000:
        raise ValueError("Too little visible crest area. Check scale, orientation and alpha.")
    base = Image.fromarray(pixels)
    painted = Image.alpha_composite(base, Image.fromarray(artwork))
    painted.putalpha(base.getchannel("A"))
    return triangles[~rear], triangles[rear], planar, painted
