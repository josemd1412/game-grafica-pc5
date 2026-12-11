"""Carga de mallas OBJ con textura (como LoadMesh de la semana 11) y dibujo con display lists.

Formato que se acepta (lo genera tools/convertir_modelos.py):
    mtllib, usemtl, v, vt, vn, f con triángulos "v/vt/vn". En el .mtl solo se lee map_Kd.
"""


class Malla:
    """Una malla lista para dibujar. Se crea con cargar()."""

    def dibujar(self, color=(255, 255, 255)):
        """Dibuja la malla en el origen con sus texturas (color multiplica la textura).
        Deja GL_TEXTURE_2D desactivado y el color blanco."""
        raise NotImplementedError


def leer_obj(ruta):
    """Solo lee el archivo, SIN OpenGL (se puede probar).
    Devuelve una lista de partes: [(ruta_png_o_None, [(x,y,z, u,v, nx,ny,nz) por vértice, de 3 en 3])]."""
    raise NotImplementedError


def cargar(ruta):
    """Lee el OBJ, sube sus texturas y crea una display list. Necesita la ventana abierta.
    Guarda en caché por ruta."""
    raise NotImplementedError


def cargar_animacion(carpeta, nombre):
    """Carga en orden los cuadros carpeta/nombre_00.obj, nombre_01.obj... y devuelve la lista de Malla."""
    raise NotImplementedError
