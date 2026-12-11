"""Genera los sprites (64x64, fondo transparente) con Blender.

Uso, desde la raiz del repo:
    blender --background --python tools/render_sprites.py

Los ladrones se renderizan desde modelos 3D de Sketchfab (CC-BY 4.0, ver README),
que estan fuera del repo en ../documentation/objetos3d/personajes/. El policia se arma con
figuras simples y mira hacia +X porque el juego lo rota. Los ladrones se ven de
pie y de frente: el juego los dibuja sin rotar.
"""
import math
import os
import tempfile
import zipfile

import bpy
from mathutils import Matrix, Vector

SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "..", "assets", "sprites")
TAMANO = 64
MODELOS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "documentation", "objetos3d", "personajes")

PIEL = (232, 172, 128)
OSCURO = (38, 34, 52)
BLANCO = (245, 245, 250)


def lineal(c):
    """Convierte un canal sRGB (0-255) al espacio lineal que usa Blender."""
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def material(rgb, brillo=0.25):
    """Material mate con algo de luz propia para que no se apague en pequeno."""
    nombre = "m_%d_%d_%d_%d" % (*rgb, int(brillo * 100))
    if nombre in bpy.data.materials:
        return bpy.data.materials[nombre]
    mat = bpy.data.materials.new(nombre)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    color = (*[lineal(c) for c in rgb], 1)
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = 0.7
    bsdf.inputs["Emission Color"].default_value = color
    bsdf.inputs["Emission Strength"].default_value = brillo
    return mat


def terminar(rgb, brillo=0.25):
    obj = bpy.context.object
    obj.data.materials.append(material(rgb, brillo))
    return obj


def bola(pos, radios, rgb):
    """Elipsoide centrado en pos con los tres radios dados."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=pos)
    obj = terminar(rgb)
    obj.scale = radios
    bpy.ops.object.shade_smooth()
    return obj


def caja(pos, medidas, rgb, giro=0.0):
    """Caja con bordes redondeados; giro en grados alrededor de Z."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    obj = terminar(rgb)
    obj.scale = medidas
    obj.rotation_euler.z = math.radians(giro)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bisel = obj.modifiers.new("bisel", "BEVEL")
    bisel.width = min(medidas) * 0.3
    bisel.segments = 3
    return obj


def aro(radio, grosor, z, rgb):
    bpy.ops.mesh.primitive_torus_add(major_radius=radio, minor_radius=grosor,
                                     major_segments=96, location=(0, 0, z))
    obj = terminar(rgb, brillo=1.0)
    # sin color base el aro no recibe luz y conserva su color exacto
    mat = material(rgb, 1.0)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Specular IOR Level"].default_value = 0
    return obj


def ruta_modelo(carpeta):
    """Devuelve el scene.gltf del personaje; si viene en zip, lo descomprime."""
    directorio = os.path.join(MODELOS, carpeta)
    suelto = os.path.join(directorio, "scene.gltf")
    if os.path.exists(suelto):
        return suelto
    comprimido = next(f for f in os.listdir(directorio) if f.endswith(".zip"))
    destino = tempfile.mkdtemp()
    with zipfile.ZipFile(os.path.join(directorio, comprimido)) as z:
        z.extractall(destino)
    return os.path.join(destino, "scene.gltf")


def puntos_del_modelo(mallas):
    """Vertices en coordenadas del mundo, con la pose ya aplicada."""
    grafo = bpy.context.evaluated_depsgraph_get()
    puntos = []
    for obj in mallas:
        evaluado = obj.evaluated_get(grafo)
        malla = evaluado.to_mesh()
        puntos += [evaluado.matrix_world @ v.co for v in malla.vertices]
        evaluado.to_mesh_clear()
    return puntos


def modelo(carpeta, color):
    """Importa el modelo de pie, lo centra y lo escala. Debajo pone un aro."""
    aro(0.50, 0.055, -ALTURA / 2, color)
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=ruta_modelo(carpeta))
    nuevos = [o for o in bpy.data.objects if o not in antes]

    # Si trae animaciones (CJ), usamos el primer cuadro de "Idle"
    for obj in nuevos:
        if obj.type == "ARMATURE" and obj.animation_data:
            reposo = next((a for a in bpy.data.actions
                           if a.name.startswith("Idle")), None)
            if reposo:
                obj.animation_data.action = reposo
                if reposo.slots:
                    obj.animation_data.action_slot = reposo.slots[0]
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    # Las esferas que dibujan los huesos no son parte del personaje
    huesos = {b.custom_shape for o in nuevos if o.type == "ARMATURE"
              for b in o.pose.bones if b.custom_shape}
    for obj in huesos:
        obj.hide_render = True
    mallas = [o for o in nuevos if o.type == "MESH" and o not in huesos]

    puntos = puntos_del_modelo(mallas)
    minimo = Vector([min(p[i] for p in puntos) for i in range(3)])
    maximo = Vector([max(p[i] for p in puntos) for i in range(3)])
    centro = (minimo + maximo) / 2
    # Que quepan tanto el alto como los brazos abiertos
    escala = min(ALTURA / (maximo.z - minimo.z), ANCHO_MAXIMO / (maximo.x - minimo.x))
    # Los pies quedan siempre sobre el aro
    pies = Matrix.Translation((0, 0, -ALTURA / 2))
    ajuste = (pies @ Matrix.Diagonal((escala, escala, escala, 1))
              @ Matrix.Translation((-centro.x, -centro.y, -minimo.z)))
    for obj in nuevos:
        if obj.parent is None:
            obj.matrix_world = ajuste @ obj.matrix_world


def policia(color):
    """Disco azul con gorra de visera e inicial P."""
    aro(0.90, 0.075, 0.05, color)
    bola((0, 0, 0.40), (0.72, 0.72, 0.24), color)
    azul = (28, 52, 130)
    bola((0.40, 0, 0.78), (0.38, 0.40, 0.07), OSCURO)  # visera
    bola((-0.06, 0, 0.84), (0.49, 0.49, 0.22), azul)
    bpy.ops.object.text_add(location=(-0.08, 0, 1.10))
    letra = bpy.context.object
    letra.data.body = "P"
    letra.data.size = 0.72
    letra.data.align_x = "CENTER"
    letra.data.align_y = "CENTER"
    letra.data.extrude = 0.02
    letra.data.offset = 0.025  # engrosa el trazo
    # la letra queda derecha cuando el policia mira hacia arriba
    letra.rotation_euler.z = math.radians(-90)
    letra.data.materials.append(material(BLANCO, 0.9))


def preparar_escena(de_frente):
    """Escena vacia con camara ortografica, dos soles y fondo transparente."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    escena = bpy.context.scene

    camara = bpy.data.cameras.new("camara")
    camara.type = "ORTHO"
    camara.ortho_scale = 2.15
    obj = bpy.data.objects.new("camara", camara)
    if de_frente:
        # Camara delante del personaje (en -Y), un poco elevada
        camara.ortho_scale = 2.25
        elevacion = math.radians(20)
        obj.rotation_euler = (math.radians(90) - elevacion, 0, 0)
        obj.location = (0, -10 * math.cos(elevacion), 10 * math.sin(elevacion))
        soles = ((3.0, (50, -25, 0)), (1.5, (65, 40, 0)))
    else:
        # Camara desde arriba, para el policia
        obj.rotation_euler = (math.radians(10), 0, 0)
        obj.location = (0, -10 * math.sin(math.radians(10)),
                        0.50 + 10 * math.cos(math.radians(10)))
        soles = ((2.6, (-35, -30, 0)), (0.9, (40, 35, 0)))
    escena.collection.objects.link(obj)
    escena.camera = obj

    for fuerza, giro in soles:
        luz = bpy.data.lights.new("sol", "SUN")
        luz.energy = fuerza
        sol = bpy.data.objects.new("sol", luz)
        sol.rotation_euler = [math.radians(a) for a in giro]
        escena.collection.objects.link(sol)

    mundo = bpy.data.worlds.new("mundo")
    mundo.use_nodes = True
    fondo = mundo.node_tree.nodes["Background"]
    fondo.inputs["Color"].default_value = (1, 1, 1, 1)
    fondo.inputs["Strength"].default_value = 0.5 if de_frente else 0.25
    escena.world = mundo

    escena.render.engine = "CYCLES"
    escena.cycles.samples = 128
    escena.cycles.filter_width = 1.2
    escena.render.film_transparent = True
    escena.render.resolution_x = TAMANO
    escena.render.resolution_y = TAMANO
    escena.render.image_settings.file_format = "PNG"
    escena.render.image_settings.color_mode = "RGBA"
    escena.view_settings.view_transform = "Standard"
    return escena


ALTURA = 1.95        # alto maximo del personaje en unidades de Blender
ANCHO_MAXIMO = 2.0   # ancho maximo (brazos abiertos)

SPRITES = {
    "jason": ("jason", (255, 198, 92)),
    "lucia": ("lucia", (255, 79, 163)),
    "cj": ("cj", (46, 230, 214)),
    "policia": (None, (61, 123, 255)),
}


def main():
    os.makedirs(SALIDA, exist_ok=True)
    for nombre, (carpeta, color) in SPRITES.items():
        if carpeta:
            escena = preparar_escena(True)
            modelo(carpeta, color)
        else:
            escena = preparar_escena(False)
            policia(color)
        escena.render.filepath = os.path.abspath(
            os.path.join(SALIDA, nombre + ".png"))
        bpy.ops.render.render(write_still=True)
        print("Sprite generado:", escena.render.filepath)


main()
