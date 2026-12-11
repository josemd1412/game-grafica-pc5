"""Carga de mallas OBJ con textura (como LoadMesh de la semana 11) y dibujo con display lists.

Formato que se acepta (lo genera tools/convertir_modelos.py):
    mtllib, usemtl, v, vt, vn, f con triángulos "v/vt/vn". En el .mtl solo se lee map_Kd.
También aguanta caras de 4 o más vértices (se parten en abanico), índices negativos,
"v//vn", "v/vt" y "v" solo; si una cara no trae normal, se calcula con un producto cruz.

Las texturas se suben con textures.subir, que voltea las filas: así la fila de abajo de
la imagen queda en t=0, igual que el v=0 de los OBJ. Por eso NO hay que hacer 1 - v.
"""
import glob
import os

import pygame
from OpenGL.GL import *

from render import textures

# Mallas ya cargadas: ruta -> Malla.
_cache = {}
# Texturas de modelos ya subidas: ruta del png -> id.
_texturas = {}
_blanca = None      # textura 1x1 blanca para las partes sin map_Kd


class Malla:
    """Una malla lista para dibujar. Se crea con cargar()."""

    def __init__(self, lista, triangulos):
        self.lista = lista              # display list con todos los triángulos
        self.triangulos = triangulos    # cuántos triángulos tiene (para informar)

    def dibujar(self, color=(255, 255, 255)):
        """Dibuja la malla en el origen con sus texturas (color multiplica la textura).
        Deja GL_TEXTURE_2D desactivado y el color blanco."""
        glColor3ub(*color)
        glEnable(GL_TEXTURE_2D)
        # Descarte de alfa: los píxeles casi transparentes de la textura no se dibujan
        # (ni escriben profundidad). Funciona también con el shader de lights.py,
        # porque la prueba de alfa ocurre después del shader de fragmentos.
        glEnable(GL_ALPHA_TEST)
        glAlphaFunc(GL_GREATER, 0.5)
        glCallList(self.lista)
        glDisable(GL_ALPHA_TEST)
        glDisable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, 0)
        glColor3f(1, 1, 1)


# ---------------------------------------------------------------- lectura (sin OpenGL)

def _leer_mtl(ruta):
    """Lee un .mtl y devuelve {material: ruta del png de map_Kd}."""
    materiales = {}
    actual = None
    carpeta = os.path.dirname(ruta)
    if not os.path.exists(ruta):
        return materiales
    with open(ruta, encoding="utf-8", errors="ignore") as archivo:
        for linea in archivo:
            partes = linea.split()
            if not partes:
                continue
            if partes[0] == "newmtl":
                actual = " ".join(partes[1:])
            elif partes[0] == "map_Kd" and actual is not None:
                # El nombre del archivo es lo último (puede haber opciones antes)
                materiales[actual] = os.path.join(carpeta, partes[-1])
    return materiales


def _indice(texto, cantidad):
    """Convierte un índice de OBJ (empieza en 1, o negativo = contar desde el final)
    en índice de lista de Python. Devuelve None si viene vacío."""
    if texto == "":
        return None
    i = int(texto)
    return i - 1 if i > 0 else cantidad + i


def _normal_de_cara(a, b, c):
    """Normal de un triángulo: producto cruz de dos lados, normalizado."""
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    largo = (nx * nx + ny * ny + nz * nz) ** 0.5
    if largo == 0:
        return (0.0, 1.0, 0.0)      # triángulo degenerado: cualquier normal sirve
    return (nx / largo, ny / largo, nz / largo)


def leer_obj(ruta):
    """Solo lee el archivo, SIN OpenGL (se puede probar).
    Devuelve una lista de partes: [(ruta_png_o_None, [(x,y,z, u,v, nx,ny,nz) por vértice, de 3 en 3])]."""
    carpeta = os.path.dirname(ruta)
    posiciones, uvs, normales = [], [], []
    materiales = {}
    partes = {}             # ruta del png (o None) -> lista de vértices
    textura = None          # textura del material activo

    with open(ruta, encoding="utf-8", errors="ignore") as archivo:
        for linea in archivo:
            datos = linea.split()
            if not datos:
                continue
            tipo = datos[0]
            if tipo == "v":
                posiciones.append(tuple(float(x) for x in datos[1:4]))
            elif tipo == "vt":
                uvs.append((float(datos[1]), float(datos[2]) if len(datos) > 2 else 0.0))
            elif tipo == "vn":
                normales.append(tuple(float(x) for x in datos[1:4]))
            elif tipo == "mtllib":
                materiales.update(_leer_mtl(os.path.join(carpeta, " ".join(datos[1:]))))
            elif tipo == "usemtl":
                textura = materiales.get(" ".join(datos[1:]))
            elif tipo == "f":
                # Cada esquina es "v", "v/vt", "v//vn" o "v/vt/vn"
                esquinas = []
                for esquina in datos[1:]:
                    trozos = (esquina.split("/") + ["", ""])[:3]
                    esquinas.append((_indice(trozos[0], len(posiciones)),
                                     _indice(trozos[1], len(uvs)),
                                     _indice(trozos[2], len(normales))))
                # Triangulación en abanico: (0,1,2), (0,2,3), (0,3,4)...
                for k in range(1, len(esquinas) - 1):
                    tri = (esquinas[0], esquinas[k], esquinas[k + 1])
                    puntos = [posiciones[e[0]] for e in tri]
                    plana = None
                    for (iv, it, iN), p in zip(tri, puntos):
                        u, v = uvs[it] if it is not None else (0.0, 0.0)
                        if iN is not None:
                            n = normales[iN]
                        else:
                            if plana is None:
                                plana = _normal_de_cara(*puntos)
                            n = plana
                        partes.setdefault(textura, []).append((*p, u, v, *n))

    return list(partes.items())


# ---------------------------------------------------------------- subida a OpenGL

def _textura(ruta_png):
    """Sube la textura de un modelo: se repite (los UV pueden salir de 0..1) y con mipmaps."""
    global _blanca
    if ruta_png is None or not os.path.exists(ruta_png):
        if _blanca is None:
            blanco = pygame.Surface((1, 1), pygame.SRCALPHA)
            blanco.fill((255, 255, 255, 255))
            _blanca = textures.subir(blanco)
        return _blanca
    if ruta_png not in _texturas:
        tex = textures.subir(pygame.image.load(ruta_png))   # voltea filas: v=0 abajo
        glBindTexture(GL_TEXTURE_2D, tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        try:    # mipmaps: se ve mejor de lejos
            glGenerateMipmap(GL_TEXTURE_2D)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        except Exception:
            pass
        _texturas[ruta_png] = tex
    return _texturas[ruta_png]


def cargar(ruta):
    """Lee el OBJ, sube sus texturas y crea una display list. Necesita la ventana abierta.
    Guarda en caché por ruta."""
    if ruta in _cache:
        return _cache[ruta]
    partes = leer_obj(ruta)
    # Las texturas se suben ANTES de grabar la lista; si no, se volverían a subir en cada glCallList
    ids = [_textura(png) for png, _ in partes]

    lista = glGenLists(1)
    glNewList(lista, GL_COMPILE)
    total = 0
    for tex, (_, vertices) in zip(ids, partes):
        glBindTexture(GL_TEXTURE_2D, tex)       # el cambio de textura queda en la lista
        glBegin(GL_TRIANGLES)
        for x, y, z, u, v, nx, ny, nz in vertices:
            glNormal3f(nx, ny, nz)
            glTexCoord2f(u, v)
            glVertex3f(x, y, z)
        glEnd()
        total += len(vertices) // 3
    glEndList()

    _cache[ruta] = Malla(lista, total)
    return _cache[ruta]


def cargar_animacion(carpeta, nombre):
    """Carga en orden los cuadros carpeta/nombre_00.obj, nombre_01.obj... y devuelve la lista de Malla."""
    rutas = sorted(glob.glob(os.path.join(carpeta, nombre + "_[0-9][0-9].obj")))
    return [cargar(r) for r in rutas]
