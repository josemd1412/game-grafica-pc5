"""Convierte los modelos 3D originales a OBJ sencillos para el juego.

Uso, desde la raiz del repo:
    blender --background --python tools/convertir_modelos.py
    blender --background --python tools/convertir_modelos.py -- tigre arma

Lee los modelos de ../documentation/objetos3d/ (fuera del repo) y escribe
assets/modelos/<nombre>/ siguiendo el contrato de 06-modelos-3d.md:
OBJ de triangulos con v/vt/vn, un .mtl con map_Kd y texturas PNG de 512 px
como maximo en la misma carpeta. Metros, y hacia arriba, el modelo mira
hacia +x y el origen queda en el suelo, en el centro de los pies.

Dentro de Blender se trabaja con z arriba y el frente hacia +x; el
exportador de OBJ (forward -Z, up Y) convierte (x, y, z) en (x, z, -y), asi
que +x se conserva y z pasa a ser y.
"""
import math
import os
import shutil
import sys
import tempfile
import zipfile

import bmesh
import bpy
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTE = os.path.normpath(os.path.join(AQUI, "..", "..", "documentation", "objetos3d"))
SALIDA = os.path.normpath(os.path.join(AQUI, "..", "assets", "modelos"))
TEXTURA_MAX = 512


# ---------------------------------------------------------------- escena

def escena_vacia():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def importar(ruta):
    if ruta.lower().endswith(".obj"):
        bpy.ops.wm.obj_import(filepath=ruta)
    else:
        bpy.ops.import_scene.gltf(filepath=ruta)


def quitar_formas_de_huesos():
    """Borra las esferas que solo sirven para dibujar los huesos."""
    formas = set()
    for obj in bpy.data.objects:
        if obj.type == "ARMATURE" and obj.pose:
            for hueso in obj.pose.bones:
                if hueso.custom_shape:
                    formas.add(hueso.custom_shape)
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.name.startswith("Icosphere") and obj.parent is None:
            formas.add(obj)
    for obj in formas:
        bpy.data.objects.remove(obj, do_unlink=True)


def poner_accion(nombre):
    """Asigna la accion `nombre` y devuelve su rango de cuadros.

    En Blender 5 una accion tiene un "slot" por objeto animado (el esqueleto,
    pero tambien la pistola o la radio del policia): se le da a cada objeto
    el suyo.
    """
    accion = bpy.data.actions[nombre]
    for obj in bpy.data.objects:
        hueco = None
        for candidato in accion.slots:
            if candidato.identifier == "OB" + obj.name:
                hueco = candidato
        if hueco is None and obj.animation_data is None:
            continue
        datos = obj.animation_data_create()
        for pista in list(datos.nla_tracks):
            datos.nla_tracks.remove(pista)
        if hueco is None:
            datos.action = None
            continue
        datos.action = accion
        datos.action_slot = hueco
    return accion.frame_range[0], accion.frame_range[1]


def ir_a_cuadro(t):
    entero = math.floor(t)
    bpy.context.scene.frame_set(entero, subframe=t - entero)


def hornear():
    """Une todas las mallas visibles, ya deformadas, en un objeto nuevo.

    Usa el depsgraph para que la malla quede tal como se ve en el cuadro
    actual (con el esqueleto aplicado) y en coordenadas del mundo.
    """
    dg = bpy.context.evaluated_depsgraph_get()
    partes = []
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH" or not obj.visible_get():
            continue
        evaluado = obj.evaluated_get(dg)
        malla = bpy.data.meshes.new_from_object(
            evaluado, preserve_all_data_layers=True, depsgraph=dg)
        malla.transform(evaluado.matrix_world)
        if not malla.materials and obj.material_slots:
            for hueco in obj.material_slots:
                malla.materials.append(hueco.material)
        nuevo = bpy.data.objects.new("horneado", malla)
        bpy.context.scene.collection.objects.link(nuevo)
        partes.append(nuevo)
    bpy.ops.object.select_all(action="DESELECT")
    for parte in partes:
        parte.select_set(True)
    bpy.context.view_layer.objects.active = partes[0]
    if len(partes) > 1:
        bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def borrar_todo_menos(objeto):
    for obj in list(bpy.context.scene.objects):
        if obj is not objeto:
            bpy.data.objects.remove(obj, do_unlink=True)


# ---------------------------------------------------------------- medidas

def caja(objeto):
    puntos = [v.co for v in objeto.data.vertices]
    minimo = Vector([min(p[i] for p in puntos) for i in range(3)])
    maximo = Vector([max(p[i] for p in puntos) for i in range(3)])
    return minimo, maximo


def ajuste(objeto, giro, medida, eje):
    """Matriz que gira el modelo, lo escala a `medida` y lo apoya en el suelo.

    `giro` es una matriz de rotacion que deja el frente en +x y z arriba.
    `eje` es 2 para el alto (z) o 0 para el largo (x).
    """
    objeto.data.transform(giro)
    minimo, maximo = caja(objeto)
    objeto.data.transform(giro.inverted())
    escala = medida / (maximo[eje] - minimo[eje])
    centro = Vector(((minimo.x + maximo.x) / 2, (minimo.y + maximo.y) / 2, minimo.z))
    return Matrix.Scale(escala, 4) @ Matrix.Translation(-centro) @ giro


def triangulos(objeto):
    objeto.data.calc_loop_triangles()
    return len(objeto.data.loop_triangles)


def soldar(objeto, distancia):
    """Une vertices mas cercanos que `distancia` y borra caras degeneradas."""
    bm = bmesh.new()
    bm.from_mesh(objeto.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=distancia)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=distancia * 0.1)
    bm.to_mesh(objeto.data)
    bm.free()


def colapsar(objeto, maximo):
    mod = objeto.modifiers.new("reducir", "DECIMATE")
    mod.ratio = min(1.0, maximo * 0.97 / triangulos(objeto))
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.object.modifier_apply(modifier=mod.name)


def reducir(objeto, maximo):
    """Baja el modelo a `maximo` triangulos o menos.

    Decimate (collapse) se atasca en algunas partes (bordes sueltos, como el
    pelo); en ese caso se sueldan los vertices cercanos, cada vez con una
    distancia algo mayor, y se vuelve a colapsar.
    """
    soldar(objeto, 1e-4)
    colapsar(objeto, maximo)
    distancia = 0.002  # metros, el modelo ya tiene su tamano final
    while triangulos(objeto) > maximo and distancia < 0.05:
        soldar(objeto, distancia)
        colapsar(objeto, maximo)
        distancia *= 1.5


def suavizar(objeto, angulo=40):
    bpy.context.view_layer.objects.active = objeto
    objeto.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angulo))


# ---------------------------------------------------------------- texturas

def imagen_del_color(material):
    """Busca la imagen que llega (directa o indirectamente) al color base."""
    if not material or not material.node_tree:
        return None
    arbol = material.node_tree
    destino = None
    for nodo in arbol.nodes:
        if nodo.type == "BSDF_PRINCIPLED":
            destino = nodo.inputs["Base Color"]
            break
    pendientes = [destino] if destino else []
    vistos = set()
    while pendientes:
        entrada = pendientes.pop()
        for enlace in entrada.links:
            nodo = enlace.from_node
            if nodo.name in vistos:
                continue
            vistos.add(nodo.name)
            if nodo.type == "TEX_IMAGE" and nodo.image:
                return nodo.image
            pendientes.extend(nodo.inputs)
    for nodo in arbol.nodes:  # sin enlace claro: la primera imagen
        if nodo.type == "TEX_IMAGE" and nodo.image and "base" in nodo.image.name.lower():
            return nodo.image
    return None


def guardar_textura(imagen, carpeta, guardadas):
    """Copia la imagen a `carpeta` como PNG de 512 px como maximo."""
    if imagen.name in guardadas:
        return guardadas[imagen.name]
    base = os.path.splitext(os.path.basename(imagen.filepath or imagen.name))[0]
    nombre = "".join(c if c.isalnum() or c in "_-" else "_" for c in base) + ".png"
    ancho, alto = imagen.size
    if max(ancho, alto) > TEXTURA_MAX:
        f = TEXTURA_MAX / max(ancho, alto)
        imagen.scale(max(1, round(ancho * f)), max(1, round(alto * f)))
    imagen.filepath_raw = os.path.join(carpeta, nombre)
    imagen.file_format = "PNG"
    imagen.save()
    guardadas[imagen.name] = imagen
    return imagen


def materiales_simples(objeto, carpeta, guardadas):
    """Deja cada material con solo color base (y su textura, si tiene)."""
    for hueco in objeto.material_slots:
        material = hueco.material
        if material is None:
            continue
        if material.get("simple"):
            continue
        imagen = imagen_del_color(material)
        color = (0.8, 0.8, 0.8, 1)
        if material.node_tree:
            for nodo in material.node_tree.nodes:
                if nodo.type == "BSDF_PRINCIPLED":
                    color = tuple(nodo.inputs["Base Color"].default_value)
        if not material.node_tree:
            material.use_nodes = True
        arbol = material.node_tree
        arbol.nodes.clear()
        bsdf = arbol.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = 0.8
        salida = arbol.nodes.new("ShaderNodeOutputMaterial")
        arbol.links.new(bsdf.outputs["BSDF"], salida.inputs["Surface"])
        if imagen is not None:
            tex = arbol.nodes.new("ShaderNodeTexImage")
            tex.image = guardar_textura(imagen, carpeta, guardadas)
            arbol.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        material["simple"] = True


# ---------------------------------------------------------------- exportar

def exportar(objeto, ruta):
    bpy.ops.object.select_all(action="DESELECT")
    objeto.select_set(True)
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.wm.obj_export(
        filepath=ruta,
        export_selected_objects=True,
        export_animation=False,
        apply_modifiers=True,
        export_triangulated_mesh=True,
        export_normals=True,
        export_uv=True,
        export_materials=True,
        export_pbr_extensions=False,
        path_mode="STRIP",
        forward_axis="NEGATIVE_Z",
        up_axis="Y",
    )
    print("  %s: %d triangulos" % (os.path.relpath(ruta, SALIDA), triangulos(objeto)))


def carpeta_nueva(nombre):
    carpeta = os.path.join(SALIDA, nombre)
    if os.path.isdir(carpeta):
        shutil.rmtree(carpeta)
    os.makedirs(carpeta)
    return carpeta


def giro_z(grados):
    return Matrix.Rotation(math.radians(grados), 4, "Z")


# ---------------------------------------------------------------- modelos

def modelo_fijo(nombre, ruta, giro, medida, eje, max_tri=None, accion=None,
                origen=None, suave=False):
    """Convierte un modelo sin animacion (o en una pose) a <nombre>/<nombre>.obj."""
    print("modelo", nombre)
    escena_vacia()
    importar(ruta)
    quitar_formas_de_huesos()
    if accion:
        inicio, _ = poner_accion(accion)
        ir_a_cuadro(inicio)
    objeto = hornear()
    borrar_todo_menos(objeto)
    objeto.data.transform(ajuste(objeto, giro, medida, eje))
    if max_tri:
        reducir(objeto, max_tri)
        # Reducir mueve un poco los bordes: se vuelve a medir.
        objeto.data.transform(ajuste(objeto, Matrix.Identity(4), medida, eje))
    if origen:
        objeto.data.transform(Matrix.Translation(-origen(objeto)))
    if suave:
        suavizar(objeto)
    carpeta = carpeta_nueva(nombre)
    materiales_simples(objeto, carpeta, {})
    exportar(objeto, os.path.join(carpeta, nombre + ".obj"))


def origen_empunadura(objeto):
    """Centro de la empunadura: la parte baja y trasera del arma."""
    minimo, maximo = caja(objeto)
    corte = minimo.z + 0.45 * (maximo.z - minimo.z)
    bajos = [v.co for v in objeto.data.vertices if v.co.z < corte]
    x = sum(p.x for p in bajos) / len(bajos)
    return Vector((x, (minimo.y + maximo.y) / 2, (minimo.z + corte) / 2))


def muestras(inicio, fin, n, ciclo):
    """n tiempos repartidos en [inicio, fin]; si es un ciclo no repite el final."""
    if n == 1:
        return [inicio]
    paso = (fin - inicio) / (n if ciclo else n - 1)
    return [inicio + i * paso for i in range(n)]


def policia(giro):
    print("modelo policia")
    escena_vacia()
    importar(os.path.join(FUENTE, "personajes", "policia", "cop-black-animations.gltf"))
    quitar_formas_de_huesos()
    carpeta = carpeta_nueva("policia")
    guardadas = {}

    # Una sola escala y un solo origen para todos los cuadros: los del
    # primer cuadro de caminar, para que el modelo no salte al cambiar.
    inicio, _ = poner_accion("walk")
    ir_a_cuadro(inicio)
    referencia = hornear()
    matriz = ajuste(referencia, giro, 1.9, 2)
    bpy.data.objects.remove(referencia, do_unlink=True)

    grupos = [("caminar", "walk", 8, True), ("apuntar", "aim", 1, True),
              ("disparar", "shoot", 3, True), ("morir", "dying_to_die", 8, False)]
    for prefijo, accion, n, ciclo in grupos:
        inicio, fin = poner_accion(accion)
        for i, t in enumerate(muestras(inicio, fin, n, ciclo)):
            ir_a_cuadro(t)
            objeto = hornear()
            objeto.data.transform(matriz)
            materiales_simples(objeto, carpeta, guardadas)
            exportar(objeto, os.path.join(carpeta, "%s_%02d.obj" % (prefijo, i)))
            bpy.data.objects.remove(objeto, do_unlink=True)


def cj():
    """CJ viene en un zip: se descomprime en una carpeta temporal nueva."""
    carpeta_cj = os.path.join(FUENTE, "personajes", "cj")
    temporal = tempfile.mkdtemp(prefix="cj_")
    try:
        zips = [f for f in os.listdir(carpeta_cj) if f.endswith(".zip")]
        with zipfile.ZipFile(os.path.join(carpeta_cj, zips[0])) as z:
            z.extractall(temporal)
        modelo_fijo("cj", os.path.join(temporal, "scene.gltf"), GIROS["cj"],
                    1.75, 2, max_tri=4000, accion="Idle")
    finally:
        shutil.rmtree(temporal)


def main():
    """Convierte todo, o solo los modelos nombrados tras `--`."""
    os.makedirs(SALIDA, exist_ok=True)
    per = os.path.join(FUENTE, "personajes")
    obj = os.path.join(FUENTE, "objetos")
    tareas = {
        "policia": lambda: policia(GIROS["policia"]),
        "arma": lambda: modelo_fijo("arma", os.path.join(obj, "arma", "REDS_magnump.obj"),
                                    GIROS["arma"], 0.3, 0, origen=origen_empunadura),
        "diamante": lambda: modelo_fijo(
            "diamante", os.path.join(obj, "diamante", "REDS_jewelbluev.obj"),
            GIROS["diamante"], 0.4, 2),
        "tigre": lambda: modelo_fijo("tigre", os.path.join(per, "tigre", "object.obj"),
                                     GIROS["tigre"], 2.2, 0),
        "jason": lambda: modelo_fijo("jason", os.path.join(per, "jason", "scene.gltf"),
                                     GIROS["jason"], 1.75, 2, max_tri=4000, suave=True),
        "lucia": lambda: modelo_fijo("lucia", os.path.join(per, "lucia", "scene.gltf"),
                                     GIROS["lucia"], 1.75, 2, max_tri=4000, suave=True),
        "cj": cj,
    }
    pedidos = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(tareas)
    for nombre in pedidos:
        tareas[nombre]()


# Giro de cada modelo para que mire a +x con z arriba (en Blender).
GIROS = {
    "policia": giro_z(90),
    # El revolver viene acostado: el canon apunta a -y y la culata a +x.
    "arma": Matrix(((0, -1, 0, 0), (0, 0, 1, 0), (-1, 0, 0, 0), (0, 0, 0, 1))),
    "diamante": giro_z(0),
    "tigre": giro_z(90),
    "jason": giro_z(90),
    "lucia": giro_z(90),
    "cj": giro_z(90),
}

main()
