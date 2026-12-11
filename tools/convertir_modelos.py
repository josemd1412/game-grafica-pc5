"""Convierte los modelos 3D originales a OBJ sencillos para el juego.

Uso, desde la raiz del repo:
    blender --background --python tools/convertir_modelos.py
    blender --background --python tools/convertir_modelos.py -- tigre arma
    blender --background --python tools/convertir_modelos.py -- ladrones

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
from mathutils import Matrix, Vector, kdtree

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


def hornear(objetos=None):
    """Une todas las mallas visibles (o las de `objetos`), ya deformadas, en un objeto nuevo.

    Usa el depsgraph para que la malla quede tal como se ve en el cuadro
    actual (con el esqueleto aplicado) y en coordenadas del mundo.
    """
    dg = bpy.context.evaluated_depsgraph_get()
    partes = []
    for obj in list(objetos or bpy.context.scene.objects):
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


def compactar_obj(ruta):
    """Achica un OBJ: menos decimales y sin vt/vn repetidos.

    Los cuadros de los ladrones son muchos archivos; con 4 decimales (0,1 mm
    en v) y normales a 3 decimales no se nota diferencia y pesan menos.
    """
    decimales = {"v": 4, "vt": 4, "vn": 3}
    indices = {"vt": {}, "vn": {}}
    nuevo_indice = {"vt": [], "vn": []}
    lineas = []
    with open(ruta) as f:
        for linea in f:
            partes = linea.split()
            tipo = partes[0] if partes else ""
            if tipo in decimales:
                texto = " ".join("%.*f" % (decimales[tipo], float(x)) for x in partes[1:])
                if tipo == "v":
                    lineas.append("v %s\n" % texto)
                    continue
                vistos = indices[tipo]
                if texto not in vistos:
                    vistos[texto] = len(vistos) + 1
                    lineas.append("%s %s\n" % (tipo, texto))
                nuevo_indice[tipo].append(vistos[texto])
            elif tipo == "f":
                esquinas = []
                for esquina in partes[1:]:
                    v, vt, vn = esquina.split("/")
                    esquinas.append("%s/%d/%d" % (v, nuevo_indice["vt"][int(vt) - 1],
                                                  nuevo_indice["vn"][int(vn) - 1]))
                lineas.append("f %s\n" % " ".join(esquinas))
            else:
                lineas.append(linea)
    with open(ruta, "w") as f:
        f.writelines(lineas)


def carpeta_nueva(nombre, prefijos=None):
    """Vacia la carpeta del modelo; con `prefijos`, solo borra esos archivos.

    Las carpetas de los ladrones guardan dos conversiones (el modelo del
    zoologico y los cuadros animados): cada una borra solo lo suyo.
    """
    carpeta = os.path.join(SALIDA, nombre)
    if prefijos is None and os.path.isdir(carpeta):
        shutil.rmtree(carpeta)
    os.makedirs(carpeta, exist_ok=True)
    for archivo in os.listdir(carpeta):
        if prefijos and archivo.startswith(tuple(prefijos)):
            os.remove(os.path.join(carpeta, archivo))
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
    carpeta = carpeta_nueva(nombre, [nombre + "."] if nombre in LADRONES else None)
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


def con_cj(funcion):
    """CJ viene en un zip: se descomprime en una carpeta temporal nueva.

    Llama a funcion(ruta_del_gltf) y borra la carpeta al terminar. Del zip
    solo se leen el gltf, su .bin y las texturas; no se ejecuta nada.
    """
    carpeta_cj = os.path.join(FUENTE, "personajes", "cj")
    temporal = tempfile.mkdtemp(prefix="cj_")
    try:
        zips = sorted(f for f in os.listdir(carpeta_cj) if f.endswith(".zip"))
        with zipfile.ZipFile(os.path.join(carpeta_cj, zips[0])) as z:
            z.extractall(temporal)
        funcion(os.path.join(temporal, "scene.gltf"))
    finally:
        shutil.rmtree(temporal)


def cj():
    con_cj(lambda ruta: modelo_fijo("cj", ruta, GIROS["cj"], 1.75, 2,
                                    max_tri=4000, accion="Idle"))


# ---------------------------------------------------------------- ladrones animados
#
# Los tres ladrones usan el esqueleto Mixamo de CJ y sus animaciones. Jason y
# Lucia no tienen esqueleto: se les da una copia del de CJ, ajustada a sus
# brazos, con pesos automaticos; cada hueso de la copia copia el giro (en el
# mundo) del mismo hueso de CJ, asi se mueven como el aunque sus brazos
# esten en otra pose de reposo y midan distinto.

LADRONES = ("jason", "lucia", "cj")
# Triangulos de los cuadros: 13 OBJ por ladron, y assets/modelos debe
# quedar por debajo de 15 MB (Lucia tiene muchas costuras de UV y pesa mas).
MAX_TRI_LADRON = {"jason": 2500, "lucia": 2500}
CUADROS_LADRON = [("quieto", "Idle", 4), ("caminar", "Walking", 8)]


def hueso(esqueleto, nombre):
    """El hueso Mixamo `nombre` (los del gltf se llaman 'mixamorig:Hips_40')."""
    for b in esqueleto.pose.bones:
        if b.name.split(":")[-1].rsplit("_", 1)[0] == nombre:
            return b
    raise KeyError(nombre)


def mundo(esqueleto, punto):
    return esqueleto.matrix_world @ punto


def mallas_de(esqueleto):
    return [o for o in bpy.data.objects if o.type == "MESH" and o.parent is esqueleto]


def modelo_reducido(nombre):
    """Importa el gltf de Jason o Lucia como una sola malla de 1,75 m, ya reducida."""
    antes = set(bpy.data.objects)
    importar(os.path.join(FUENTE, "personajes", nombre, "scene.gltf"))
    nuevos = [o for o in bpy.data.objects if o not in antes]
    objeto = hornear([o for o in nuevos if o.type == "MESH"])
    for obj in nuevos:
        bpy.data.objects.remove(obj, do_unlink=True)
    # Ya mira a -y como CJ; se mide y se reduce en metros.
    objeto.data.transform(ajuste(objeto, Matrix.Identity(4), 1.75, 2))
    reducir(objeto, MAX_TRI_LADRON[nombre])
    return objeto


def giro_mundo(esqueleto, nombre):
    return (esqueleto.matrix_world @ hueso(esqueleto, nombre).matrix).to_3x3()


def poner_giro(esqueleto, nombre, giro):
    """Pone el giro (3x3, en el mundo) del hueso sin mover su cabeza."""
    b = hueso(esqueleto, nombre)
    nueva = giro.to_4x4()
    nueva.translation = mundo(esqueleto, b.head)
    b.matrix = esqueleto.matrix_world.inverted() @ nueva
    bpy.context.view_layer.update()


def apuntar_hueso(esqueleto, nombre, direccion):
    """Gira el hueso para que apunte a `direccion` (en el mundo), sin moverlo."""
    m = giro_mundo(esqueleto, nombre)
    eje = (m @ Vector((0, 1, 0))).normalized()
    poner_giro(esqueleto, nombre, eje.rotation_difference(direccion).to_matrix() @ m)


def esqueleto_para(fuente, modelo):
    """Copia el esqueleto de CJ, la ajusta a los brazos de `modelo` y lo vincula.

    `fuente` esta en el primer cuadro de Idle. La copia se queda con esa pose
    (brazos girados y estirados hasta las manos del modelo, piernas rectas
    como las suyas) como pose de
    reposo, se vincula la malla con pesos automaticos y cada hueso copia el
    giro del de CJ.
    """
    copia = fuente.copy()
    copia.data = fuente.data.copy()
    for coleccion in fuente.users_collection:
        coleccion.objects.link(copia)
    copia.animation_data_clear()   # se queda con la pose del cuadro actual
    bpy.context.view_layer.update()

    hombro_d = mundo(copia, hueso(copia, "RightArm").head)
    hombro_i = mundo(copia, hueso(copia, "LeftArm").head)
    lado = hombro_i - hombro_d
    lado.z = 0
    lado.normalize()
    puntos = [v.co for v in modelo.data.vertices]
    centro = sum(puntos, Vector()) / len(puntos)
    escalas = {}
    for prefijo, signo in (("Left", 1), ("Right", -1)):
        # La punta de los dedos: el vertice mas alejado hacia ese lado.
        punta = max(puntos, key=lambda p: signo * (p - centro).dot(lado))
        hombro = mundo(copia, hueso(copia, prefijo + "Arm").head)
        direccion = (punta - hombro).normalized()
        for nombre in ("Arm", "ForeArm", "Hand", "HandIndex1", "HandIndex2", "HandIndex3"):
            apuntar_hueso(copia, prefijo + nombre, direccion)
        punta_cj = mundo(copia, hueso(copia, prefijo + "HandIndex4").tail)
        escalas[prefijo] = ((punta - hombro).length / (punta_cj - hombro).length, hombro)

        # Piernas rectas, de la cadera al tobillo del modelo; los pies se
        # quedan planos como en Idle.
        suelo = min(p.z for p in puntos)
        alto = max(p.z for p in puntos) - suelo
        pie = [p for p in puntos if p.z < suelo + 0.06 * alto and signo * (p - centro).dot(lado) > 0]
        tobillo = sum(pie, Vector()) / len(pie)
        tobillo.z = suelo + 0.05 * alto
        pies = {n: giro_mundo(copia, prefijo + n) for n in ("Foot", "ToeBase")}
        cadera = mundo(copia, hueso(copia, prefijo + "UpLeg").head)
        for nombre in ("UpLeg", "Leg"):
            apuntar_hueso(copia, prefijo + nombre, (tobillo - cadera).normalized())
        for nombre, giro in pies.items():
            poner_giro(copia, prefijo + nombre, giro)

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = copia
    copia.select_set(True)
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.pose.armature_apply(selected=False)
    # Brazos del largo del modelo: se escalan desde el hombro.
    bpy.ops.object.mode_set(mode="EDIT")
    inversa = copia.matrix_world.inverted()
    for prefijo, (k, hombro) in escalas.items():
        base = inversa @ hombro
        brazo = copia.data.edit_bones[hueso(copia, prefijo + "Arm").name]
        for eb in [brazo] + list(brazo.children_recursive):
            eb.head = base + k * (eb.head - base)
            eb.tail = base + k * (eb.tail - base)
    bpy.ops.object.mode_set(mode="OBJECT")

    # La raiz (en el suelo) y las puntas no deforman: si no, se quedan con
    # los pies y las piernas no caminan.
    for b in copia.data.bones:
        corto = b.name.split(":")[-1].rsplit("_", 1)[0]
        if b.parent is None or corto.endswith(("_End", "4")):
            b.use_deform = False

    bpy.ops.object.select_all(action="DESELECT")
    modelo.select_set(True)
    copia.select_set(True)
    bpy.context.view_layer.objects.active = copia
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    completar_pesos(modelo)

    for b in copia.pose.bones:
        c = b.constraints.new("COPY_ROTATION")
        c.target, c.subtarget = fuente, b.name
        if b.name == hueso(copia, "Hips").name:
            c = b.constraints.new("COPY_LOCATION")
            c.target, c.subtarget = fuente, b.name
    return copia


def completar_pesos(modelo):
    """Los vertices sin peso (si los pesos automaticos fallan en alguna parte)
    toman los pesos del vertice con peso mas cercano."""
    vertices = modelo.data.vertices
    con_peso = [v.index for v in vertices if any(g.weight > 0 for g in v.groups)]
    sin_peso = [v.index for v in vertices if not any(g.weight > 0 for g in v.groups)]
    print("  pesos: %d vertices sin peso de %d" % (len(sin_peso), len(vertices)))
    if not sin_peso or not con_peso:
        return
    arbol = kdtree.KDTree(len(con_peso))
    for i in con_peso:
        arbol.insert(vertices[i].co, i)
    arbol.balance()
    grupos = modelo.vertex_groups
    for i in sin_peso:
        _, cercano, _ = arbol.find(vertices[i].co)
        for g in vertices[cercano].groups:
            grupos[g.group].add([i], g.weight, "REPLACE")


def pose_apuntar(fuente):
    """Brazo derecho al frente a la altura del hombro; el izquierdo lo sostiene (IK)."""
    hombro_d = mundo(fuente, hueso(fuente, "RightArm").head)
    hombro_i = mundo(fuente, hueso(fuente, "LeftArm").head)
    lado = hombro_i - hombro_d
    lado.z = 0
    lado.normalize()
    frente = lado.cross(Vector((0, 0, 1)))  # izquierda x arriba = frente
    largo = sum((mundo(fuente, hueso(fuente, n).tail) - mundo(fuente, hueso(fuente, n).head)).length
                for n in ("RightArm", "RightForeArm"))
    mano_d = hombro_d + frente * 0.92 * largo
    mano_i = mano_d - frente * 0.07 * largo + lado * 0.05 * largo
    for prefijo, destino in (("Right", mano_d), ("Left", mano_i)):
        meta = bpy.data.objects.new("meta_" + prefijo, None)
        meta.location = destino
        bpy.context.scene.collection.objects.link(meta)
        ik = hueso(fuente, prefijo + "ForeArm").constraints.new("IK")
        ik.target, ik.chain_count = meta, 2
    bpy.context.view_layer.update()


def cargar_arma():
    """El revolver de objetos/arma, en metros, canon a +x, origen en la empunadura."""
    antes = set(bpy.data.objects)
    importar(os.path.join(FUENTE, "objetos", "arma", "REDS_magnump.obj"))
    nuevos = [o for o in bpy.data.objects if o not in antes]
    arma = hornear([o for o in nuevos if o.type == "MESH"])
    for obj in nuevos:
        bpy.data.objects.remove(obj, do_unlink=True)
    arma.data.transform(ajuste(arma, GIROS["arma"], 0.3, 0))
    arma.data.transform(Matrix.Translation(-origen_empunadura(arma)))
    return arma


def ladron(nombre, ruta_cj):
    """quieto_00..03, caminar_00..07 y apuntar_00 de un ladron."""
    print("ladron", nombre)
    escena_vacia()
    importar(ruta_cj)
    quitar_formas_de_huesos()
    fuente = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    carpeta = carpeta_nueva(nombre, ["quieto_", "caminar_", "apuntar_"])
    guardadas = {}

    inicio, _ = poner_accion("Idle")
    ir_a_cuadro(inicio)
    esqueleto = fuente
    if nombre != "cj":
        # El modelo, con el alto de CJ y los pies donde los suyos.
        referencia = hornear(mallas_de(fuente))
        minimo, maximo = caja(referencia)
        bpy.data.objects.remove(referencia, do_unlink=True)
        for obj in mallas_de(fuente):
            bpy.data.objects.remove(obj, do_unlink=True)
        modelo = modelo_reducido(nombre)
        pies = Vector(((minimo.x + maximo.x) / 2, (minimo.y + maximo.y) / 2, minimo.z))
        modelo.data.transform(Matrix.Translation(pies) @ Matrix.Scale(maximo.z - minimo.z, 4)
                              @ ajuste(modelo, Matrix.Identity(4), 1.0, 2))
        esqueleto = esqueleto_para(fuente, modelo)
        ir_a_cuadro(inicio)

    # Misma escala y origen para todos los cuadros: los del primer cuadro de Idle.
    referencia = hornear()
    matriz = ajuste(referencia, GIROS["cj"], 1.75, 2)
    bpy.data.objects.remove(referencia, do_unlink=True)

    def guardar(objeto, archivo):
        materiales_simples(objeto, carpeta, guardadas)
        exportar(objeto, os.path.join(carpeta, archivo))
        compactar_obj(os.path.join(carpeta, archivo))
        bpy.data.objects.remove(objeto, do_unlink=True)

    caderas = hueso(fuente, "Hips")
    for prefijo, accion, n in CUADROS_LADRON:
        inicio, fin = poner_accion(accion)
        # Si la animacion avanza (root motion), se quita ese avance: el juego
        # mueve al personaje y el ciclo queda en el sitio.
        ir_a_cuadro(inicio)
        a = mundo(fuente, caderas.head)
        ir_a_cuadro(fin)
        avance = mundo(fuente, caderas.head) - a
        avance.z = 0
        for i, t in enumerate(muestras(inicio, fin, n, True)):
            ir_a_cuadro(t)
            objeto = hornear()
            objeto.data.transform(matriz @ Matrix.Translation(-avance * ((t - inicio) / (fin - inicio))))
            guardar(objeto, "%s_%02d.obj" % (prefijo, i))

    inicio, _ = poner_accion("Idle")
    ir_a_cuadro(inicio)
    pose_apuntar(fuente)
    ir_a_cuadro(inicio)
    objeto = hornear()
    objeto.data.transform(matriz)
    # La pose final (con IK y restricciones) solo esta en la copia evaluada.
    evaluado = esqueleto.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mano = hueso(evaluado, "RightHand")
    agarre = matriz @ mundo(evaluado, (mano.head + mano.tail) / 2)
    arma = cargar_arma()
    arma.data.transform(Matrix.Translation(agarre))
    bpy.ops.object.select_all(action="DESELECT")
    arma.select_set(True)
    objeto.select_set(True)
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.object.join()
    guardar(objeto, "apuntar_00.obj")


def ladrones():
    con_cj(lambda ruta: [ladron(nombre, ruta) for nombre in LADRONES])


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
        "ladrones": ladrones,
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
