"""Release the hotel entrance and Rongjiang frontages for the surveyed surfaces.

Only touch the visible masonry. The route graph, original cross streets, and
the lightweight navigation floor have their own (unchanged) topology.
"""

from lawn_drive import centre as straight

FINISH = ('rongjiangConcrete', (0.265, 0.243, 0.212), 0.908)
HOTEL = 'site-west-walk-grid-2-1'
WALKS = (HOTEL, 'site-west-walk-grid-2-2', 'site-mainwalk--1--2')
SURFACES = (*WALKS, 'roads', 'paving-campus-verge-sides')


def centre(n):
    """Road centre at a northing, including the bend at Liangfeng Bridge."""
    return straight(n) - (n < -811.61) * (n + 811.61) * (0.161473 - 0.020518)


def roadway(e, n):
    """Use the existing 8 m road seams. Keep the inlaid yellow centreline."""
    d = e - centre(n)
    return (n > -824) & (n < -600) & (d > -5.9) & (d < 4.36)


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
    from geometry import material

    colors[FINISH[0]] = material(*FINISH)
    # The verge end cap is retired in road_verge_meshes before indexing.
    for name in (*WALKS, 'roads'):
        mesh = base[name]
        active = {colors['curb']}
        if name in WALKS:
            active.add(colors['yucaiSidewalkAggregate'])
        if name == 'roads':
            active.add(colors['asphalt'])
        faces, indices, uvs = [], [], {}
        for i, (face, mat) in enumerate(zip(mesh.f, mesh.m, strict=True)):
            if mat in active:
                x = sum(mesh.v[k][0] for k in face) / len(face)
                y = sum(mesh.v[k][1] for k in face) / len(face)
                if mat == colors['asphalt']:
                    if roadway(x, y):
                        mat = colors[FINISH[0]]
                elif removal(name, x, y):
                    continue
            if i in mesh.face_uvs:
                uvs[len(faces)] = mesh.face_uvs[i]
            indices.append(mat)
            faces.append(face)
        mesh.f, mesh.m, mesh.face_uvs = faces, indices, uvs
