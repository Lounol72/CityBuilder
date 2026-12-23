"""Crée les meshes d'exemple de ABuilding dans /Game/Building/Samples.

Le pivot de chaque pièce est le sommet de la grille (CellSize = 400), au sol.
Orientation pour 0 tour (voir ABuilding::Generate) :
  Wall        : cases côté -Y, façade vers +Y, longueur sur X
  OuterCorner : une seule case, dans le quart (-X, -Y)
  InnerCorner : trois cases, le quart vide est (+X, +Y)

Pour relancer (Unreal fermé de préférence) :
  UnrealEditor-Cmd CityBuilder.uproject -run=pythonscript \
    -script=<chemin absolu de ce fichier> -EnablePlugins=PythonScriptPlugin -nullrhi
"""

HALF = 200.0  # moitié de CellSize
THICK = 20.0  # épaisseur du mur, vers l'intérieur

# (bas, haut, débord vers l'extérieur, matériau)
LAYERS = [
    (0.0, 40.0, 6.0, "Trim"),  # soubassement
    (40.0, 280.0, 0.0, "Wall"),
    (280.0, 300.0, 10.0, "Trim"),  # corniche
]
WINDOW = (-60.0, 60.0, 110.0, 230.0)  # x min, x max, z min, z max


def wall_boxes():
    """Boîtes (min, max, matériau) du mur droit, avec une fenêtre."""
    boxes = []
    x0, x1, z0, z1 = WINDOW
    for low, high, out, mat in LAYERS:
        if mat != "Wall":
            boxes.append(((-HALF, -THICK, low), (HALF, out, high), mat))
            continue
        boxes += [
            ((-HALF, -THICK, low), (HALF, out, z0), mat),
            ((-HALF, -THICK, z1), (HALF, out, high), mat),
            ((-HALF, -THICK, z0), (x0, out, z1), mat),
            ((x1, -THICK, z0), (HALF, out, z1), mat),
        ]
    f = 8.0  # cadre
    boxes += [
        ((x0, -16.0, z0), (x1, 4.0, z0 + f), "Trim"),
        ((x0, -16.0, z1 - f), (x1, 4.0, z1), "Trim"),
        ((x0, -16.0, z0 + f), (x0 + f, 4.0, z1 - f), "Trim"),
        ((x1 - f, -16.0, z0 + f), (x1, 4.0, z1 - f), "Trim"),
        ((x0 + f, -12.0, z0 + f), (x1 - f, -8.0, z1 - f), "Glass"),
    ]
    return boxes


def outer_boxes():
    boxes = []
    for low, high, out, mat in LAYERS:
        mat = "OuterCorner" if mat == "Wall" else mat
        boxes.append(((-HALF, -THICK, low), (out, out, high), mat))
        boxes.append(((-THICK, -HALF, low), (out, -THICK, high), mat))
    return boxes


def inner_boxes():
    boxes = []
    for low, high, out, mat in LAYERS:
        mat = "InnerCorner" if mat == "Wall" else mat
        boxes.append(((-THICK, -THICK, low), (HALF, out, high), mat))
        boxes.append(((-THICK, out, low), (out, HALF, high), mat))
    return boxes


MESHES = {
    "SM_Sample_Wall": wall_boxes,
    "SM_Sample_OuterCorner": outer_boxes,
    "SM_Sample_InnerCorner": inner_boxes,
}

COLORS = {
    "Wall": (0.60, 0.52, 0.40),
    "Trim": (0.80, 0.78, 0.74),
    "Glass": (0.05, 0.12, 0.20),
    "OuterCorner": (0.45, 0.13, 0.06),  # brique : angles sortants
    "InnerCorner": (0.06, 0.25, 0.28),  # bleu-vert : angles rentrants
}


def box_faces(lo, hi):
    """Les 6 faces, sommets dans le sens horaire vus de l'extérieur (Unreal)."""
    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (0, 1):
            quad = []
            for a, b in ((0, 0), (0, 1), (1, 1), (1, 0)):
                p = [0.0, 0.0, 0.0]
                p[axis] = (lo, hi)[side][axis]
                p[u] = (lo, hi)[a][u]
                p[v] = (lo, hi)[b][v]
                quad.append(tuple(p))
            faces.append((quad if side else quad[::-1], axis))
    return faces


def main():
    import unreal

    folder = "/Game/Building/Samples"
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    library = unreal.EditorAssetLibrary
    editing = unreal.MaterialEditingLibrary

    materials = {}
    for name, color in COLORS.items():
        asset = "M_Sample_" + name
        path = folder + "/" + asset
        if library.does_asset_exist(path):
            materials[name] = library.load_asset(path)
            continue
        mat = tools.create_asset(asset, folder, unreal.Material, unreal.MaterialFactoryNew())
        base = editing.create_material_expression(
            mat, unreal.MaterialExpressionConstant3Vector, -350, 0)
        base.set_editor_property("constant", unreal.LinearColor(*color, 1.0))
        editing.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
        rough = editing.create_material_expression(
            mat, unreal.MaterialExpressionConstant, -350, 200)
        rough.set_editor_property("r", 0.15 if name == "Glass" else 0.85)
        editing.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        mat.set_editor_property("used_with_instanced_static_meshes", True)
        editing.recompile_material(mat)
        library.save_asset(path, False)
        materials[name] = mat

    for asset, make in MESHES.items():
        path = folder + "/" + asset
        if library.does_asset_exist(path):
            mesh = library.load_asset(path)
        else:
            mesh = tools.create_asset(asset, folder, unreal.StaticMesh, None)
        boxes = make()
        slots = list(dict.fromkeys(mat for _, _, mat in boxes))
        mesh.set_editor_property("static_materials", [
            unreal.StaticMaterial(
                material_interface=materials[s], material_slot_name=s) for s in slots])
        desc = unreal.StaticMesh.create_static_mesh_description()
        groups = {}
        for slot in slots:
            groups[slot] = desc.create_polygon_group()
            desc.set_polygon_group_material_slot_name(groups[slot], slot)
        for lo, hi, mat in boxes:
            for quad, axis in box_faces(lo, hi):
                corners = []
                for p in quad:
                    vertex = desc.create_vertex()
                    desc.set_vertex_position(vertex, unreal.Vector(*p))
                    corner = desc.create_vertex_instance(vertex)
                    uv = [p[i] / 100.0 for i in range(3) if i != axis]
                    desc.set_vertex_instance_uv(corner, unreal.Vector2D(uv[0], -uv[1]), 0)
                    corners.append(corner)
                for i, j, k in ((0, 1, 2), (0, 2, 3)):
                    desc.create_triangle(groups[mat], [corners[i], corners[j], corners[k]])
        mesh.build_from_static_mesh_descriptions([desc], False, False)
        # Collision exacte : une boîte englobante boucherait l'intérieur des angles.
        body = mesh.get_editor_property("body_setup")
        if body:
            body.set_editor_property(
                "collision_trace_flag",
                unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        library.save_asset(path, False)

        box = mesh.get_bounding_box()
        wrong = 0
        for section in range(len(slots)):
            verts, tris, normals, _, _ = (
                unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, section))
            for t in range(0, len(tris), 3):
                a, b, c = (verts[tris[t + k]] for k in range(3))
                face = (c - a).cross(b - a)
                if any(face.dot(normals[tris[t + k]]) < 0.99 * face.length() for k in range(3)):
                    wrong += 1
        unreal.log("SAMPLE %s min=%s max=%s triangles=%d normales_fausses=%d collision=%s" % (
            asset, box.min, box.max, mesh.get_num_triangles(0), wrong, bool(body)))


if __name__ == "__main__":
    main()
