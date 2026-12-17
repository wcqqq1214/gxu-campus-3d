"""Release the hotel entrance and Rongjiang frontages for the surveyed surfaces.

Only touch the visible masonry. The route graph, original cross streets, and
the lightweight navigation floor have their own (unchanged) topology.
"""

from lawn_drive import centre as straight

HOTEL = 'site-west-walk-grid-2-1'
WALKS = (HOTEL, 'site-west-walk-grid-2-2', 'site-mainwalk--1--2')
SURFACES = (*WALKS, 'roads', 'paving-campus-verge-sides')


def centre(n):
    """Road centre at a northing, including the bend at Liangfeng Bridge."""
    return straight(n) - (n < -811.61) * (n + 811.61) * (0.161473 - 0.020518)


def removal(name, e, n):
    """Centres inside the two drive openings or along the north-south walk."""
    portal = (e > -99) & (e < -65) & (n > -596.5) & (n < -593.3)
    if name not in WALKS:
        return portal
    offset = e - centre(n)
    building = (offset > 2.8) & (offset < 7.5) & (n > -824) & (n < -598)
    lake = (offset > -7.15) & (offset < -2.75) & (n > -826.43) & (n < -596.35)
    return building | lake | (portal & (name == HOTEL))


def apply(base, colors):
    """Keep original vertex numbering for the surveyed part groups."""
    # The verge end cap is retired in road_verge_meshes before indexing.
    for name in (*WALKS, 'roads'):
        mesh = base[name]
        active = {colors['curb']}
        if name in WALKS:
            active.add(colors['yucaiSidewalkAggregate'])
        faces, indices, uvs = [], [], {}
        for i, (face, mat) in enumerate(zip(mesh.f, mesh.m, strict=True)):
            if mat in active:
                x = sum(mesh.v[k][0] for k in face) / len(face)
                y = sum(mesh.v[k][1] for k in face) / len(face)
                if removal(name, x, y):
                    continue
            if i in mesh.face_uvs:
                uvs[len(faces)] = mesh.face_uvs[i]
            indices.append(mat)
            faces.append(face)
        mesh.f, mesh.m, mesh.face_uvs = faces, indices, uvs
