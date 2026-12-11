"""El escenario 3D: cielo, piso, paredes, diamante, furgoneta y sirenas.

Todo se construye UNA vez en iniciar() y se guarda en display lists (semana 12);
dibujar() solo las llama. Las coordenadas son las del mundo: x y z como en level.MAPA,
y = altura. Así la normal de cada cara ya sirve directamente para la luz (render/lights.py).
"""
import math
import os
import random

import numpy as np
import pygame
from OpenGL.GL import *
from OpenGL.GLU import (gluNewQuadric, gluQuadricNormals, gluSphere, gluCylinder,
                        GLU_SMOOTH)

from game import config, level
from render import lights, mesh, textures

H = config.ALTURA_PARED
C = config.CASILLA

# Display lists y recursos (se llenan en iniciar)
_luces = None            # shader (o None si no compiló)
_tex = {}                # nombre -> id de textura
_cielo = _ciudad = _mundo = _neon = _bolsa = None
_diamante = None         # malla del botín (o None: se usan las bolsas de respaldo)

RUTA_DIAMANTE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             "assets", "modelos", "diamante", "diamante.obj")
ESCALA_DIAMANTE = 1.8    # el OBJ mide 0,4 m de alto: queda de ~0,7 m
AZUL_DIAMANTE = (0.35, 0.55, 1.0)
_quadric = None


# ---------------------------------------------------------------- texturas

def _a_textura(arreglo):
    """Convierte un arreglo numpy (alto, ancho, 3) en textura que se repite."""
    superficie = pygame.surfarray.make_surface(np.ascontiguousarray(arreglo.swapaxes(0, 1)))
    tex = textures.subir(superficie)
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    try:    # mipmaps: se ve mejor de lejos
        glGenerateMipmap(GL_TEXTURE_2D)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    except Exception:
        pass
    return tex


def _base(color, ruido, tam=256):
    """Imagen de un color con un poco de grano."""
    img = np.zeros((tam, tam, 3), dtype=np.float32) + np.array(color, dtype=np.float32)
    img += np.random.randint(-ruido, ruido + 1, (tam, tam, 1))
    return img


def _fin(img):
    return np.clip(img, 0, 255).astype(np.uint8)


def _tex_panel():
    """Pared del banco: paneles morados con franja de neón rosa arriba."""
    img = _base(config.PARED, 5)
    img[:, 126:130] *= 0.6          # junta vertical
    img[138:142, :] *= 0.6          # junta horizontal
    img[226:256, :] *= 0.55         # zócalo oscuro
    # franja rosa con resplandor
    for fila in range(8, 40):
        fuerza = max(0.0, 1.0 - abs(fila - 24) / 14.0)
        img[fila, :] = img[fila, :] * (1 - 0.6 * fuerza) + np.array(config.ROSA) * 0.6 * fuerza
    img[22:27, :] = config.ROSA
    return _fin(img)


def _tex_ladrillo():
    """Pared de la calle: ladrillo con una franja turquesa."""
    img = _base((115, 52, 85), 4)
    for fila in range(0, 256, 16):
        desfase = 32 if (fila // 16) % 2 else 0
        for col in range(-64, 256, 64):
            x0 = col + desfase
            tono = random.uniform(0.8, 1.15)
            a, b = max(x0, 0), min(x0 + 64, 256)
            if a < b:
                img[fila:fila + 16, a:b] *= tono
            if 0 <= x0 < 256:
                img[fila:fila + 16, x0:x0 + 2] = (38, 24, 52)     # mortero vertical
        img[fila:fila + 2, :] = (38, 24, 52)                      # mortero horizontal
    img[10:16, :] = config.TURQUESA
    return _fin(img)


def _tex_boveda():
    """Pared de la bóveda: acero con marco ámbar y franjas de peligro abajo."""
    img = _base((62, 68, 96), 4)
    img[:, :6] = config.AMARILLO
    img[:, 250:] = config.AMARILLO
    img[:6, :] = config.AMARILLO
    img[120:124, :] *= 0.5
    for fila in range(216, 250):
        for col in range(256):
            img[fila, col] = config.AMARILLO if ((col + fila) // 16) % 2 else (25, 20, 40)
    for x in (24, 232):             # remaches
        for y in (24, 100, 180):
            img[y - 3:y + 3, x - 3:x + 3] = (150, 155, 180)
    return _fin(img)


def _tex_baldosa():
    """Piso del banco: baldosas de 1 m en dos tonos con junta."""
    img = _base(config.PISO_BANCO, 4)
    for i in range(2):
        for j in range(2):
            if (i + j) % 2:
                img[i * 128:(i + 1) * 128, j * 128:(j + 1) * 128] *= 1.35
    for p in (0, 128):
        img[p:p + 3, :] = (110, 60, 150)
        img[:, p:p + 3] = (110, 60, 150)
    return _fin(img)


def _tex_asfalto():
    """Calle: asfalto con granos y una raya amarilla gastada."""
    img = _base(config.CALLE, 7)
    puntos = np.random.randint(0, 256, (900, 2))
    for y, x in puntos:
        img[y, x] += 40
    img[124:132, 0:128] = (200, 160, 70)
    return _fin(img)


def _tex_techo():
    img = _base((34, 24, 66), 3)
    for p in range(0, 256, 64):
        img[p:p + 2, :] = (60, 42, 105)
        img[:, p:p + 2] = (60, 42, 105)
    return _fin(img)


def _tex_ventanas():
    """Edificios lejanos: fachada oscura con ventanas encendidas."""
    img = _base((22, 14, 42), 2)
    colores = [config.ROSA, config.TURQUESA, config.AMARILLO, (120, 90, 200)]
    for y in range(8, 248, 16):
        for x in range(8, 248, 16):
            if random.random() < 0.35:
                img[y:y + 8, x:x + 8] = random.choice(colores)
    return _fin(img)


def _crear_texturas():
    random.seed(7)
    np.random.seed(7)
    _tex["panel"] = _a_textura(_tex_panel())
    _tex["ladrillo"] = _a_textura(_tex_ladrillo())
    _tex["boveda"] = _a_textura(_tex_boveda())
    _tex["piso"] = _a_textura(_tex_baldosa())
    _tex["calle"] = _a_textura(_tex_asfalto())
    _tex["techo"] = _a_textura(_tex_techo())
    _tex["ventanas"] = _a_textura(_tex_ventanas())
    _tex["blanco"] = _a_textura(np.full((4, 4, 3), 255, dtype=np.uint8))


# ---------------------------------------------------------------- dibujo de piezas

_LUZ = np.array([0.6, 0.55, 0.35]) / np.linalg.norm([0.6, 0.55, 0.35])


def _tono(color, normal):
    """Con shader el color queda tal cual. Sin shader, se oscurece según la cara (Lambert falso)."""
    if _luces is not None:
        return color
    n = np.array(normal, dtype=float)
    n /= (np.linalg.norm(n) or 1.0)
    f = 0.55 + 0.45 * max(0.0, float(n @ _LUZ))
    return tuple(int(c * f) for c in color)


def _cuadro(a, b, c, d, normal, color=(255, 255, 255), uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    """Un cuadrilátero con normal, color y coordenadas de textura (glTexCoord)."""
    glColor3ub(*_tono(color, normal))
    glNormal3f(*normal)
    glBegin(GL_QUADS)
    for punto, (u, v) in zip((a, b, c, d), uv):
        glTexCoord2f(u, v)
        glVertex3f(*punto)
    glEnd()


def _caja(x0, y0, z0, x1, y1, z1, color, uvs=1.0, abajo=True):
    """Una caja con sus 6 caras. uvs = cuántas veces se repite la textura."""
    u = uvs
    uv = ((0, 0), (u, 0), (u, u), (0, u))
    _cuadro((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), (0, 1, 0), color, uv)
    if abajo:
        _cuadro((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0), color, uv)
    _cuadro((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (0, 0, -1), color, uv)
    _cuadro((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1), color, uv)
    _cuadro((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1, 0, 0), color, uv)
    _cuadro((x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0), (1, 0, 0), color, uv)


def _lista(funcion):
    """Graba lo que dibuje `funcion` en una display list y devuelve su id."""
    lista = glGenLists(1)
    glNewList(lista, GL_COMPILE)
    funcion()
    glEndList()
    return lista


# ---------------------------------------------------------------- construcción del banco

def _es_pared(c, f):
    return 0 <= c < level.COLUMNAS and 0 <= f < level.FILAS and level.MAPA[f][c] == "#"


def _textura_cara(c, f, vc, vf):
    """Qué textura lleva la cara de la pared (c, f) que mira a la casilla vecina (vc, vf)."""
    if level.MAPA[vf][vc] == ",":
        return "ladrillo"
    if 5 <= vc <= 9 and 1 <= vf <= 3:
        return "boveda"
    return "panel"


def _paredes():
    """Solo las caras que dan a una casilla libre: las demás nunca se ven."""
    caras = {"panel": [], "ladrillo": [], "boveda": []}
    for f in range(level.FILAS):
        for c in range(level.COLUMNAS):
            if not _es_pared(c, f):
                continue
            x0, x1, z0, z1 = c * C, (c + 1) * C, f * C, (f + 1) * C
            for dc, df in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                vc, vf = c + dc, f + df
                if not (0 <= vc < level.COLUMNAS and 0 <= vf < level.FILAS) or _es_pared(vc, vf):
                    continue
                if df == -1:
                    p, n = ((x0, z0), (x1, z0)), (0, 0, -1)
                elif df == 1:
                    p, n = ((x0, z1), (x1, z1)), (0, 0, 1)
                elif dc == -1:
                    p, n = ((x0, z0), (x0, z1)), (-1, 0, 0)
                else:
                    p, n = ((x1, z0), (x1, z1)), (1, 0, 0)
                caras[_textura_cara(c, f, vc, vf)].append((p, n))
    for nombre, lista in caras.items():
        glBindTexture(GL_TEXTURE_2D, _tex[nombre])
        for (p0, p1), n in lista:
            _cuadro((p0[0], 0, p0[1]), (p1[0], 0, p1[1]), (p1[0], H, p1[1]), (p0[0], H, p0[1]), n)


def _pisos():
    """Un cuadrado por casilla: baldosas dentro del banco, asfalto en la calle."""
    for nombre, simbolo in (("piso", "."), ("calle", ",")):
        glBindTexture(GL_TEXTURE_2D, _tex[nombre])
        for f in range(level.FILAS):
            for c in range(level.COLUMNAS):
                if level.MAPA[f][c] == simbolo:
                    x0, z0 = c * C, f * C
                    _cuadro((x0, 0, z0), (x0 + C, 0, z0), (x0 + C, 0, z0 + C), (x0, 0, z0 + C),
                            (0, 1, 0))


def _color_zona(c, f):
    """Color de las lámparas del techo: cada zona del banco tiene el suyo (ayuda a ubicarse)."""
    if 5 <= c <= 9 and 1 <= f <= 3:
        return config.AMARILLO          # bóveda: dorada
    if f <= 4:
        return config.ROSA              # cuartos laterales: rosa
    if f <= 9:
        return config.ROSA              # salón
    return config.TURQUESA              # entrada: turquesa


def _techo():
    """Techo oscuro con lámparas de neón (brillan por sí solas: van en la lista neón)."""
    glBindTexture(GL_TEXTURE_2D, _tex["techo"])
    for f in range(level.FILAS):
        for c in range(level.COLUMNAS):
            if level.MAPA[f][c] == ".":
                x0, z0 = c * C, f * C
                _cuadro((x0, H, z0), (x0 + C, H, z0), (x0 + C, H, z0 + C), (x0, H, z0 + C),
                        (0, -1, 0))
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    for f in range(level.FILAS):
        for c in range(level.COLUMNAS):
            if level.MAPA[f][c] == "." and (c + f) % 2 == 0:
                x, z = (c + 0.5) * C, (f + 0.5) * C
                _cuadro((x - 0.4, H - 0.02, z - 0.4), (x + 0.4, H - 0.02, z - 0.4),
                        (x + 0.4, H - 0.02, z + 0.4), (x - 0.4, H - 0.02, z + 0.4),
                        (0, -1, 0), _color_zona(c, f))


def _boveda():
    """Dintel de acero sobre la puerta y aro de neón (la puerta redonda abierta)."""
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    cx, cz = (7 + 0.5) * C, (4 + 0.5) * C
    _caja(cx - C / 2, 2.35, cz - C / 2, cx + C / 2, H, cz + C / 2, (70, 76, 104))
    _caja(cx - C / 2, 2.35, cz - C / 2 - 0.02, cx + C / 2, 2.55, cz + C / 2 + 0.02, config.AMARILLO)


def _aro_boveda():
    """Aro de la puerta de la bóveda: 16 segmentos de neón en el plano x-y."""
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    cx, cy, cz = (7 + 0.5) * C, 1.3, (4 + 0.5) * C
    grosor = 0.18
    for radio_ext, radio_int, color in ((1.12, 0.96, config.TURQUESA), (0.96, 0.9, config.ROSA)):
        for i in range(16):
            a0, a1 = 2 * math.pi * i / 16, 2 * math.pi * (i + 1) / 16
            p = [(cx + math.cos(a) * r, cy + math.sin(a) * r)
                 for a, r in ((a0, radio_ext), (a1, radio_ext), (a1, radio_int), (a0, radio_int))]
            for dz in (-grosor, grosor):    # cara de adelante y de atrás
                _cuadro((p[0][0], p[0][1], cz + dz), (p[1][0], p[1][1], cz + dz),
                        (p[2][0], p[2][1], cz + dz), (p[3][0], p[3][1], cz + dz),
                        (0, 0, 1 if dz > 0 else -1), color)
            am = (a0 + a1) / 2
            for r, signo in ((radio_ext, 1), (radio_int, -1)):    # canto exterior e interior
                x0, y0 = cx + math.cos(a0) * r, cy + math.sin(a0) * r
                x1, y1 = cx + math.cos(a1) * r, cy + math.sin(a1) * r
                _cuadro((x0, y0, cz - grosor), (x1, y1, cz - grosor), (x1, y1, cz + grosor),
                        (x0, y0, cz + grosor), (math.cos(am) * signo, math.sin(am) * signo, 0), color)


def _pedestal():
    """Pedestal donde flota el diamante, con un borde dorado."""
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    x, z = level.BOTIN
    _caja(x - 0.7, 0, z - 0.7, x + 0.7, 0.7, z + 0.7, (70, 76, 104))
    _caja(x - 0.75, 0.7, z - 0.75, x + 0.75, 0.78, z + 0.75, config.AMARILLO)


def _furgoneta():
    """Furgoneta hecha con cajas, a lo largo del eje z, en level.SALIDA."""
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    x, z = level.SALIDA
    blanco, oscuro = (225, 225, 240), (25, 20, 35)
    _caja(x - 0.9, 0.35, z - 1.0, x + 0.9, 1.7, z + 1.8, blanco)          # caja de carga
    _caja(x - 0.9, 0.35, z - 1.9, x + 0.9, 1.15, z - 1.0, blanco)         # capó
    _caja(x - 0.88, 1.15, z - 1.4, x + 0.88, 1.7, z - 1.0, blanco)        # cabina
    _caja(x - 0.92, 0.7, z - 1.0, x + 0.92, 0.95, z + 1.8, config.ROSA)   # franja rosa
    _caja(x - 0.95, 0.25, z - 1.95, x + 0.95, 0.4, z + 1.85, oscuro)      # defensa
    for dx in (-0.95, 0.75):                                             # ruedas
        for dz in (-1.3, 1.1):
            _caja(x + dx, 0, z + dz - 0.4, x + dx + 0.2, 0.55, z + dz + 0.4, oscuro)


def _furgoneta_neon():
    """Luces de la furgoneta: ventana turquesa, faros amarillos y luces rojas."""
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    x, z = level.SALIDA
    _caja(x - 0.8, 1.2, z - 1.43, x + 0.8, 1.6, z - 1.38, config.TURQUESA)
    for dx in (-0.65, 0.4):
        _caja(x + dx, 0.55, z - 1.97, x + dx + 0.25, 0.8, z - 1.9, (255, 240, 170))
        _caja(x + dx, 0.9, z + 1.8, x + dx + 0.25, 1.1, z + 1.84, config.ROJO_ALERTA)


def _farolas():
    """Postes de luz en la calle: un poste oscuro con lámpara cálida."""
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    for c, f in ((2, 17), (7, 15), (12, 14)):
        x, z = (c + 0.5) * C, (f + 0.5) * C
        _caja(x - 0.07, 0, z - 0.07, x + 0.07, 2.6, z + 0.07, (30, 24, 44))


def _farolas_neon():
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    for c, f in ((2, 17), (7, 15), (12, 14)):
        x, z = (c + 0.5) * C, (f + 0.5) * C
        _caja(x - 0.25, 2.6, z - 0.25, x + 0.25, 2.8, z + 0.25, config.AMARILLO)


def _mundo_opaco():
    _paredes()
    _pisos()
    _boveda()
    _pedestal()
    _furgoneta()
    _farolas()


def _mundo_neon():
    _techo()
    _aro_boveda()
    _furgoneta_neon()
    _farolas_neon()


# ---------------------------------------------------------------- cielo

def _color_cielo(e):
    """Color del cielo según la elevación e (-1 abajo, 0 horizonte, 1 arriba): atardecer de neón."""
    paradas = [(-1.0, (30, 16, 56)), (-0.05, (45, 22, 70)), (0.0, (255, 120, 90)),
               (0.1, (230, 70, 140)), (0.35, (120, 45, 150)), (1.0, (27, 16, 53))]
    for (e0, c0), (e1, c1) in zip(paradas, paradas[1:]):
        if e <= e1:
            t = (e - e0) / (e1 - e0)
            return tuple(c0[i] + (c1[i] - c0[i]) * t for i in range(3))
    return paradas[-1][1]


def _domo():
    """Esfera grande con degradado, un sol y estrellas."""
    radio, franjas, gajos = 150.0, 24, 24
    elevaciones = [math.asin(-1 + 2 * i / franjas) for i in range(franjas + 1)]
    # Más franjas cerca del horizonte para que el degradado sea suave
    elevaciones = sorted(set([math.radians(d) for d in (-60, -20, -6, -1, 0, 1, 3, 6, 10, 16, 25, 40, 60, 90)]
                             + [-math.pi / 2]))
    for a0, a1 in zip(elevaciones, elevaciones[1:]):
        glBegin(GL_QUAD_STRIP)
        for g in range(gajos + 1):
            az = 2 * math.pi * g / gajos
            for ang in (a0, a1):
                glColor3ub(*[int(v) for v in _color_cielo(math.sin(ang))])
                glVertex3f(radio * math.cos(ang) * math.cos(az), radio * math.sin(ang),
                           radio * math.cos(ang) * math.sin(az))
        glEnd()
    # Sol: un disco naranja cerca del horizonte
    dx, dy, dz = 0.8, 0.10, 0.45
    norma = math.sqrt(dx * dx + dy * dy + dz * dz)
    centro = np.array([dx, dy, dz]) / norma * 140
    lado = np.cross(centro, [0, 1, 0])
    lado = lado / np.linalg.norm(lado)
    arriba = np.cross(lado, centro)
    arriba = arriba / np.linalg.norm(arriba)
    for r, color in ((22, (255, 150, 90)), (15, (255, 198, 92))):
        glColor3ub(*color)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(*centro)
        for i in range(33):
            a = 2 * math.pi * i / 32
            glVertex3f(*(centro + (lado * math.cos(a) + arriba * math.sin(a)) * r))
        glEnd()
    # Estrellas
    rnd = random.Random(3)
    glPointSize(2)
    glBegin(GL_POINTS)
    for _ in range(120):
        az, el = rnd.uniform(0, 2 * math.pi), math.radians(rnd.uniform(25, 85))
        glColor3ub(230, 220, 255)
        glVertex3f(145 * math.cos(el) * math.cos(az), 145 * math.sin(el), 145 * math.cos(el) * math.sin(az))
    glEnd()


def _ciudad_lejana():
    """Anillo de edificios con ventanas encendidas, para que el horizonte no esté vacío."""
    rnd = random.Random(11)
    glBindTexture(GL_TEXTURE_2D, _tex["ventanas"])
    glColor3ub(255, 255, 255)
    n = 30
    for i in range(n):
        ang = 2 * math.pi * i / n + rnd.uniform(-0.05, 0.05)
        dist = rnd.uniform(75, 100)
        ancho, alto = rnd.uniform(10, 18), rnd.uniform(14, 48)
        x, z = dist * math.cos(ang), dist * math.sin(ang)
        x0, x1, z0, z1 = x - ancho / 2, x + ancho / 2, z - ancho / 2, z + ancho / 2
        u, v = ancho / 8, alto / 8
        for a, b, c, d in (((x0, 0, z0), (x1, 0, z0), (x1, alto, z0), (x0, alto, z0)),
                           ((x0, 0, z1), (x1, 0, z1), (x1, alto, z1), (x0, alto, z1)),
                           ((x0, 0, z0), (x0, 0, z1), (x0, alto, z1), (x0, alto, z0)),
                           ((x1, 0, z0), (x1, 0, z1), (x1, alto, z1), (x1, alto, z0))):
            glBegin(GL_QUADS)
            for p, (tu, tv) in zip((a, b, c, d), ((0, 0), (u, 0), (u, v), (0, v))):
                glTexCoord2f(tu, tv)
                glVertex3f(*p)
            glEnd()


# ---------------------------------------------------------------- botín: diamante

def _una_bolsa():
    """Respaldo si falta el diamante: una bolsa de dinero en el origen: cuerpo, cuello y un nudo turquesa."""
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    glColor3ub(*config.AMARILLO)
    glPushMatrix()
    glTranslatef(0, 0.2, 0)
    glScalef(1.0, 0.9, 1.0)
    gluSphere(_quadric, 0.22, 14, 10)
    glPopMatrix()
    glPushMatrix()
    glTranslatef(0, 0.36, 0)
    glRotatef(-90, 1, 0, 0)
    gluCylinder(_quadric, 0.1, 0.05, 0.12, 10, 1)
    glPopMatrix()
    glColor3ub(*config.TURQUESA)
    glPushMatrix()
    glTranslatef(0, 0.37, 0)
    glScalef(1.0, 0.5, 1.0)
    gluSphere(_quadric, 0.08, 8, 6)
    glPopMatrix()


def _dibujar_bolsas(t):
    """Cuatro bolsas sobre el pedestal, que flotan un poco y giran."""
    x, z = level.BOTIN
    puestos = ((-0.3, 0.0, 0.0), (0.3, 0.0, 0.1), (0.0, 0.0, -0.3), (0.0, 0.35, 0.0))
    for i, (dx, dy, dz) in enumerate(puestos):
        glPushMatrix()
        glTranslatef(x + dx, 0.78 + dy + 0.03 * math.sin(t * 2 + i), z + dz)
        glRotatef(math.degrees(t * 0.8) + i * 40, 0, 1, 0)
        glCallList(_bolsa)
        glPopMatrix()


def _dibujar_diamante(t):
    """El diamante flota y gira sobre el pedestal. Como el shader usa la normal sin rotar,
    al girar la luz se mueve por sus caras: parece que destella."""
    x, z = level.BOTIN
    glPushMatrix()
    glTranslatef(x, 1.05 + 0.08 * math.sin(t * 2), z)
    glRotatef(math.degrees(t * 1.2), 0, 1, 0)
    glScalef(ESCALA_DIAMANTE, ESCALA_DIAMANTE, ESCALA_DIAMANTE)
    _diamante.dibujar((200, 225, 255))
    glPopMatrix()


def _dibujar_brillos(t, tiene_botin):
    """Luces aditivas (se suman al fondo): halo del diamante y rayo de la salida."""
    glDisable(GL_TEXTURE_2D)
    glDepthMask(GL_FALSE)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    if not tiene_botin:
        x, z = level.BOTIN
        pulso = 0.5 + 0.5 * math.sin(t * 3)
        r, g, b = AZUL_DIAMANTE
        y = 1.05 + 0.08 * math.sin(t * 2) + 0.2 * ESCALA_DIAMANTE     # centro del diamante
        # Halo: esferas que se suman alrededor del diamante
        for radio, alfa in ((1.1, 0.08), (0.75, 0.12), (0.5, 0.16)):
            glColor4f(r, g, b, alfa * (0.7 + 0.3 * pulso))
            glPushMatrix()
            glTranslatef(x, y, z)
            gluSphere(_quadric, radio, 16, 12)
            glPopMatrix()
        # Columna de luz azul que sube desde el pedestal (se ve desde lejos)
        for radio, alfa in ((0.6, 0.10), (0.35, 0.16)):
            glColor4f(r, g, b, alfa * (0.6 + 0.4 * pulso))
            glPushMatrix()
            glTranslatef(x, 0.78, z)
            glRotatef(-90, 1, 0, 0)
            gluCylinder(_quadric, radio, radio * 0.5, 3.0, 16, 1)
            glPopMatrix()
        # Luz azul en el piso de la bóveda: un disco que se desvanece hacia afuera
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(r, g, b, 0.35 * (0.7 + 0.3 * pulso))
        glVertex3f(x, 0.02, z)
        glColor4f(r, g, b, 0.0)
        for i in range(33):
            a = 2 * math.pi * i / 32
            glVertex3f(x + math.cos(a) * 3.0, 0.02, z + math.sin(a) * 3.0)
        glEnd()
        # Destellos que giran alrededor
        glPointSize(4)
        glBegin(GL_POINTS)
        for i in range(12):
            a = t * 1.5 + i * 0.52
            glColor4f(0.8, 0.9, 1.0, 0.9)
            glVertex3f(x + math.cos(a) * 0.6, 0.9 + (i * 0.17 + t * 0.3) % 1.8, z + math.sin(a) * 0.6)
        glEnd()
    # Rayo de la furgoneta: se ve desde lejos (más fuerte cuando ya hay botín)
    x, z = level.SALIDA
    fuerza = 1.0 if tiene_botin else 0.5
    pulso = 0.75 + 0.25 * math.sin(t * 4)
    for radio, alfa in ((1.2, 0.12), (0.8, 0.16), (0.4, 0.3)):
        glColor4f(0.18, 0.9, 0.84, alfa * fuerza * pulso)
        glPushMatrix()
        glTranslatef(x, 0, z)
        glRotatef(-90, 1, 0, 0)
        gluCylinder(_quadric, radio, radio * 0.7, 30, 20, 1)
        glPopMatrix()
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_TRUE)


def _dibujar_flecha(t):
    """Rombo que gira sobre la furgoneta, también luminoso."""
    x, z = level.SALIDA
    glPushMatrix()
    glTranslatef(x, 4.0 + 0.25 * math.sin(t * 3), z)
    glRotatef(math.degrees(t), 0, 1, 0)
    glColor3ub(*config.TURQUESA)
    for sentido in (1, -1):
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0, sentido, 0)
        glVertex3f(0, -sentido * 0.7, 0)
        for px, pz in ((0.4, 0), (0, 0.4), (-0.4, 0), (0, -0.4), (0.4, 0)):
            glVertex3f(px, 0, pz)
        glEnd()
    glPopMatrix()


# ---------------------------------------------------------------- interfaz pública

def iniciar():
    """Crea texturas, shader y display lists. Llamar una vez, con la ventana abierta."""
    global _luces, _cielo, _ciudad, _mundo, _neon, _bolsa, _diamante, _quadric
    _luces = lights.crear()
    _crear_texturas()
    _quadric = gluNewQuadric()
    gluQuadricNormals(_quadric, GLU_SMOOTH)
    _cielo = _lista(_domo)
    _ciudad = _lista(_ciudad_lejana)
    _mundo = _lista(_mundo_opaco)
    _neon = _lista(_mundo_neon)
    _bolsa = _lista(_una_bolsa)
    if os.path.exists(RUTA_DIAMANTE):
        try:
            _diamante = mesh.cargar(RUTA_DIAMANTE)
        except Exception as error:      # si el OBJ falla, quedan las bolsas
            print("Aviso: no se pudo cargar el diamante:", error)


def _posicion_camara():
    """Saca de la matriz de vista dónde está el ojo (para que el cielo lo siga)."""
    m = glGetFloatv(GL_MODELVIEW_MATRIX)
    t = m[3][:3]
    return [-float(np.dot(m[i][:3], t)) for i in range(3)]


def dibujar(t, tiene_botin):
    """Dibuja el mundo. Se llama con canvas.modo_3d() y la cámara ya aplicada.
    t = segundos. Si tiene_botin, el diamante ya no está y hay alarma."""
    # Cielo: sin luz ni profundidad, centrado en la cámara para que parezca infinito
    ex, _, ez = _posicion_camara()
    glDisable(GL_DEPTH_TEST)
    glDisable(GL_TEXTURE_2D)
    glPushMatrix()
    glTranslatef(ex, 0, ez)
    glCallList(_cielo)
    glEnable(GL_TEXTURE_2D)
    glCallList(_ciudad)
    glPopMatrix()
    glEnable(GL_DEPTH_TEST)

    # Mundo con luz
    glEnable(GL_TEXTURE_2D)
    if _luces:
        _luces.usar(t, tiene_botin)
    glCallList(_mundo)
    if not tiene_botin:
        if _diamante:
            if _luces:
                _luces.brillo(0.6)      # brilla con luz propia, pero se ven las caras
            _dibujar_diamante(t)
        else:
            if _luces:
                _luces.brillo(0.55)
            _dibujar_bolsas(t)
    if _luces:
        _luces.brillo(1.0)
    glCallList(_neon)
    _dibujar_flecha(t)
    if _luces:
        glUseProgram(0)

    # Luces que se suman (halo y rayo)
    _dibujar_brillos(t, tiene_botin)

    # Dejar el estado limpio para el resto del juego
    glUseProgram(0)
    glDisable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, 0)
    glColor3f(1, 1, 1)
