"""Efectos con sprites: billboards (cuadrados que siempre miran a la cámara) y calcomanías
en el suelo, con las tiras de assets/efectos/fx_*.png.

Cada PNG es una tira horizontal de n cuadros de 128 px: el cuadro i ocupa u en [i/n, (i+1)/n].
Se dibujan con GL_BLEND (transparencia) y glDepthMask(False): los tapan las paredes, pero
no escriben profundidad, así no se tapan entre ellos.

Uso:
    efectos.lanzar("fx_polvo", x, y, z, tam, duracion)    # una vez
    efectos.actualizar(dt)                                # cada paso
    efectos.dibujar()                                     # con la cámara ya aplicada
    efectos.sombra(x, z, radio)                           # sombra redonda en el suelo
"""
import os

from OpenGL.GL import *

from render import textures

_CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "assets", "efectos")

# Cuántos cuadros tiene cada tira (tabla del README de recursos)
CUADROS = {
    "fx_fogonazo": 4, "fx_chispas": 4, "fx_zarpazo": 6, "fx_polvo": 6,
    "fx_brillo": 4, "fx_sirena": 2, "fx_sombra": 1, "fx_huella": 1,
}

_texturas = {}      # nombre -> id de textura, o None si falta el archivo
_vivos = []         # efectos en pantalla (diccionarios)


def _textura(nombre):
    """Carga perezosa: la primera vez que se pide (la ventana ya está abierta)."""
    if nombre not in _texturas:
        ruta = os.path.join(_CARPETA, nombre + ".png")
        _texturas[nombre] = textures.cargar(ruta) if os.path.exists(ruta) else None
    return _texturas[nombre]


def lanzar(nombre, x, y, z, tam, duracion, suelo=False, yaw=0.0):
    """Agrega un efecto centrado en (x, y, z) de tam metros que dura `duracion` segundos.
    suelo=True: se dibuja acostado en el piso (huellas), girado yaw grados."""
    _vivos.append({"nombre": nombre, "x": x, "y": y, "z": z, "tam": tam,
                   "duracion": duracion, "t": 0.0, "suelo": suelo, "yaw": yaw})


def actualizar(dt):
    """Avanza el tiempo de cada efecto y quita los que terminaron."""
    for e in _vivos:
        e["t"] += dt
    _vivos[:] = [e for e in _vivos if e["t"] < e["duracion"]]


def limpiar():
    """Borra todos los efectos (al empezar una partida)."""
    _vivos.clear()


def _cuadro_u(nombre, p):
    """Rango de u del cuadro que toca cuando ya pasó la fracción p (0..1) de la duración."""
    n = CUADROS.get(nombre, 1)
    i = min(int(p * n), n - 1)
    return i / n, (i + 1) / n


def _empezar():
    """Estado de OpenGL para sprites; glPushAttrib lo guarda y _terminar lo devuelve."""
    glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_CURRENT_BIT)
    glDisable(GL_LIGHTING)
    glDisable(GL_FOG)
    glDisable(GL_CULL_FACE)
    glEnable(GL_TEXTURE_2D)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_FALSE)


def _terminar():
    glBindTexture(GL_TEXTURE_2D, 0)
    glPopAttrib()
    glColor4f(1, 1, 1, 1)


def _quad_suelo(x, z, mitad, yaw, u0, u1, y=0.01):
    """Cuadrado acostado en el piso (normal hacia +y), girado yaw grados alrededor de y."""
    glPushMatrix()
    glTranslatef(x, y, z)
    glRotatef(-yaw, 0, 1, 0)
    glBegin(GL_QUADS)
    glTexCoord2f(u0, 0); glVertex3f(-mitad, 0, mitad)
    glTexCoord2f(u1, 0); glVertex3f(mitad, 0, mitad)
    glTexCoord2f(u1, 1); glVertex3f(mitad, 0, -mitad)
    glTexCoord2f(u0, 1); glVertex3f(-mitad, 0, -mitad)
    glEnd()
    glPopMatrix()


def sombra(x, z, radio, alfa=0.7):
    """Sombra redonda (fx_sombra) en el suelo, en y = 0.01."""
    tex = _textura("fx_sombra")
    if tex is None:
        return
    _empezar()
    glBindTexture(GL_TEXTURE_2D, tex)
    glColor4f(1, 1, 1, alfa)
    _quad_suelo(x, z, radio, 0.0, 0.0, 1.0)
    _terminar()


def dibujar():
    """Dibuja todos los efectos vivos. Llamar con la cámara ya aplicada (MODELVIEW)."""
    if not _vivos:
        return
    # Ejes de la cámara: las filas de la parte de rotación de la MODELVIEW son los ejes
    # derecha y arriba de la pantalla expresados en el mundo (PyOpenGL la da por columnas).
    m = glGetFloatv(GL_MODELVIEW_MATRIX)
    derecha = (m[0][0], m[1][0], m[2][0])
    arriba = (m[0][1], m[1][1], m[2][1])

    _empezar()
    for e in _vivos:
        tex = _textura(e["nombre"])
        if tex is None:
            continue
        p = e["t"] / e["duracion"]               # 0 al nacer, 1 al terminar
        u0, u1 = _cuadro_u(e["nombre"], p)
        mitad = e["tam"] / 2
        y = e["y"]
        alfa = 1.0
        if e["nombre"] == "fx_polvo":            # el polvo sube, crece y se desvanece
            mitad *= 1.0 + p
            y += 0.4 * p
            alfa = 1.0 - p
        elif e["suelo"]:                         # las huellas se borran poco a poco
            alfa = 1.0 - p
        glBindTexture(GL_TEXTURE_2D, tex)
        glColor4f(1, 1, 1, alfa)
        if e["suelo"]:
            _quad_suelo(e["x"], e["z"], mitad, e["yaw"], u0, u1, y=max(y, 0.012))
            continue
        # Billboard: centro ± derecha ± arriba
        rx, ry, rz = (c * mitad for c in derecha)
        ax, ay, az = (c * mitad for c in arriba)
        x, z = e["x"], e["z"]
        glBegin(GL_QUADS)
        glTexCoord2f(u0, 0); glVertex3f(x - rx - ax, y - ry - ay, z - rz - az)
        glTexCoord2f(u1, 0); glVertex3f(x + rx - ax, y + ry - ay, z + rz - az)
        glTexCoord2f(u1, 1); glVertex3f(x + rx + ax, y + ry + ay, z + rz + az)
        glTexCoord2f(u0, 1); glVertex3f(x - rx + ax, y - ry + ay, z - rz + az)
        glEnd()
    _terminar()
