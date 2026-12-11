"""El escenario 3D: cielo, piso, paredes, diamante, portón del zoológico y sirenas.

Modo "completo" (el del juego): filas 0-18 banco y calle, fila 19 el portón ('P') y
filas 20-38 el zoológico. Las funciones del zoológico usan filas "locales" (0 = fila del
portón) y les suman _F0, la fila donde empieza el zoológico en el mapa.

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
from OpenGL.GLU import (gluNewQuadric, gluQuadricNormals, gluQuadricTexture, gluSphere,
                        gluCylinder, GLU_SMOOTH)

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
_hoja = None             # display list de una hoja de reja del portón (se gira al abrir)
_F0 = 0                  # fila del mapa donde empieza el zoológico (0 en el modo "zoo")
_FIN_BANCO = 0           # filas del banco: 0.._FIN_BANCO-1 (0 en el modo "zoo")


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


CARPETA_TEXTURAS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "assets", "texturas")

# Texturas PNG del paquete: nombre en _tex -> (archivo, nombre de la generada que sirve de respaldo).
# Las de superficie cubren una casilla de 2 x 2 m por repetición.
PNG = {
    "piso": ("banco_piso_marmol", "piso"),
    "panel": ("banco_pared_estuco", "panel"),
    "zocalo": ("madera_oscura", "panel"),
    "techo": ("banco_techo", "techo"),
    "alfombra": ("banco_alfombra", "piso"),
    "boveda": ("boveda_acero", "boveda"),
    "calle": ("calle_asfalto", "calle"),
    "calle_linea": ("calle_asfalto_linea", "calle"),
    "acera": ("acera_concreto", "calle"),
    "ladrillo": ("pared_ladrillo", "ladrillo"),
    "pasto": ("zoo_pasto", "pasto"),
    "camino": ("zoo_camino_tierra", "camino"),
    "adoquin": ("zoo_adoquin", "camino"),
    "ladrillo_zoo": ("zoo_muro_ladrillo", "ladrillo_zoo"),
    "reja": ("zoo_reja", None),             # sin PNG se dibujan barrotes (ver _zoo_muros)
    "concreto": ("zoo_concreto_jaula", "concreto"),
    "barrotes": ("zoo_barrotes_oxido", "blanco"),
    "seto": ("zoo_seto", "seto"),
    "follaje": ("follaje", "blanco"),
    "corteza": ("corteza", "blanco"),
    "roca": ("roca", "concreto"),
    "cielo_noche": ("cielo_noche", None),   # sin PNG queda la ciudad de cajas
}


def _cargar_png(archivo):
    """Carga assets/texturas/<archivo>.png como textura que se repite, con mipmaps.
    Devuelve None si el archivo no está (entonces se usa la textura generada)."""
    ruta = os.path.join(CARPETA_TEXTURAS, archivo + ".png")
    if not os.path.exists(ruta):
        return None
    try:
        superficie = pygame.image.load(ruta)
    except Exception as error:
        print("Aviso: no se pudo cargar", ruta, error)
        return None
    tex = textures.subir(superficie)     # sube con las filas volteadas (t=0 abajo)
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    try:
        glGenerateMipmap(GL_TEXTURE_2D)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    except Exception:
        pass
    return tex


_color_arriba_cielo = (0.05, 0.04, 0.12)   # color de arriba de cielo_noche.png (0..1)


def _crear_texturas():
    global _color_arriba_cielo
    _crear_generadas()
    ruta = os.path.join(CARPETA_TEXTURAS, "cielo_noche.png")
    if os.path.exists(ruta):
        img = pygame.image.load(ruta)
        franja = img.subsurface((0, 0, img.get_width(), 6))
        _color_arriba_cielo = tuple(v / 255 for v in pygame.transform.average_color(franja)[:3])
    # Encima, las PNG del paquete; si falta una, queda la generada de respaldo.
    for nombre, (archivo, respaldo) in PNG.items():
        tex = _cargar_png(archivo)
        if tex is None:
            tex = _tex.get(respaldo) if respaldo else None
        _tex[nombre] = tex


def _crear_generadas():
    """Texturas hechas con numpy (respaldo si faltan las PNG)."""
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
    # Zoológico (después de las del banco, para que las del banco no cambien)
    _tex["pasto"] = _a_textura(_tex_pasto())
    _tex["camino"] = _a_textura(_tex_camino())
    _tex["concreto"] = _a_textura(_tex_concreto())
    _tex["seto"] = _a_textura(_tex_seto())
    _tex["ladrillo_zoo"] = _a_textura(_tex_ladrillo_zoo())


def _tex_pasto():
    """Pasto: verde con manchas y briznas más claras."""
    img = _base((70, 135, 60), 10)
    for y, x in np.random.randint(0, 256, (2500, 2)):
        img[y:y + 3, x] += np.random.choice((-30, 30))
    return _fin(img)


def _tex_camino():
    """Camino de adoquines de tierra: piedras redondeadas con junta oscura."""
    img = _base((150, 118, 85), 6)
    for fila in range(0, 256, 32):
        desfase = 16 if (fila // 32) % 2 else 0
        for col in range(-32, 256, 32):
            x0 = col + desfase
            a, b = max(x0, 0), min(x0 + 32, 256)
            if a < b:
                img[fila:fila + 32, a:b] *= random.uniform(0.85, 1.12)
            if 0 <= x0 < 256:
                img[fila:fila + 32, x0:x0 + 3] = (85, 65, 50)
        img[fila:fila + 3, :] = (85, 65, 50)
    return _fin(img)


def _tex_concreto():
    img = _base((150, 148, 158), 8)
    img[:, 0:3] *= 0.7
    img[0:3, :] *= 0.7
    return _fin(img)


def _tex_seto():
    img = _base((45, 105, 50), 14)
    for y, x in np.random.randint(0, 252, (1500, 2)):
        img[y:y + 4, x:x + 4] += np.random.choice((-25, 25))
    return _fin(img)


def _tex_ladrillo_zoo():
    """Ladrillo rojizo del muro del zoológico."""
    img = _base((150, 72, 55), 5)
    for fila in range(0, 256, 32):
        desfase = 32 if (fila // 32) % 2 else 0
        for col in range(-64, 256, 64):
            x0 = col + desfase
            a, b = max(x0, 0), min(x0 + 64, 256)
            if a < b:
                img[fila:fila + 32, a:b] *= random.uniform(0.8, 1.15)
            if 0 <= x0 < 256:
                img[fila:fila + 32, x0:x0 + 3] = (70, 55, 55)
        img[fila:fila + 3, :] = (70, 55, 55)
    return _fin(img)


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
    for f in range(_FIN_BANCO):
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
    v = H / C       # la textura cubre 2 x 2 m: en la altura de la pared se repite H / C veces
    for nombre, lista in caras.items():
        glBindTexture(GL_TEXTURE_2D, _tex[nombre])
        for (p0, p1), n in lista:
            _cuadro((p0[0], 0, p0[1]), (p1[0], 0, p1[1]), (p1[0], H, p1[1]), (p0[0], H, p0[1]), n,
                    uv=((0, 0), (1, 0), (1, v), (0, v)))
    # Zócalo de madera oscura en las paredes de estuco: una franja de 35 cm un poco despegada
    glBindTexture(GL_TEXTURE_2D, _tex["zocalo"])
    alto = 0.35
    for (p0, p1), n in caras["panel"]:
        dx, dz = n[0] * 0.01, n[2] * 0.01
        _cuadro((p0[0] + dx, 0, p0[1] + dz), (p1[0] + dx, 0, p1[1] + dz),
                (p1[0] + dx, alto, p1[1] + dz), (p0[0] + dx, alto, p0[1] + dz), n,
                uv=((0, 0), (1, 0), (1, alto / C), (0, alto / C)))


def _tipo_piso(c, f):
    """Qué textura lleva el suelo de la casilla libre (c, f) del banco o de la calle."""
    if level.MAPA[f][c] == ".":
        if 5 <= c <= 9 and 1 <= f <= 3:
            return "boveda"             # piso de acero de la bóveda
        if 5 <= c <= 9 and 10 <= f <= 12:
            return "alfombra"           # pasillo de la entrada
        return "piso"                   # mármol
    if f in (14, 18):
        return "acera"                  # veredas: frente al banco y frente al muro del zoo
    if c == 7:
        return "calle_linea"            # línea amarilla a lo largo de z, hacia el portón
    return "calle"


def _pisos():
    """Un cuadrado por casilla (2 x 2 m = una repetición de la textura)."""
    for nombre in ("piso", "boveda", "alfombra", "acera", "calle_linea", "calle"):
        glBindTexture(GL_TEXTURE_2D, _tex[nombre])
        for f in range(_FIN_BANCO):
            for c in range(level.COLUMNAS):
                if level.MAPA[f][c] in ".," and _tipo_piso(c, f) == nombre:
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


# El techo va en la lista neón (brilla solo): la placa blanca se tiñe de morado para no deslumbrar
TINTE_TECHO = (95, 80, 135)


def _techo():
    """Techo oscuro con lámparas de neón (brillan por sí solas: van en la lista neón)."""
    glBindTexture(GL_TEXTURE_2D, _tex["techo"])
    for f in range(level.FILAS):
        for c in range(level.COLUMNAS):
            if level.MAPA[f][c] == ".":
                x0, z0 = c * C, f * C
                _cuadro((x0, H, z0), (x0 + C, H, z0), (x0 + C, H, z0 + C), (x0, H, z0 + C),
                        (0, -1, 0), TINTE_TECHO)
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
    for c, f in ((2, 17), (11, 16), (12, 14)):     # ninguna delante del portón
        x, z = (c + 0.5) * C, (f + 0.5) * C
        _caja(x - 0.07, 0, z - 0.07, x + 0.07, 2.6, z + 0.07, (30, 24, 44))


def _farolas_neon():
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    for c, f in ((2, 17), (11, 16), (12, 14)):     # ninguna delante del portón
        x, z = (c + 0.5) * C, (f + 0.5) * C
        _caja(x - 0.25, 2.6, z - 0.25, x + 0.25, 2.8, z + 0.25, config.AMARILLO)


def _mundo_opaco():
    _paredes()
    _pisos()
    _boveda()
    _pedestal()
    if level.ESCENARIO == "banco":      # en el mapa completo, en su lugar está el portón
        _furgoneta()
    _farolas()


def _mundo_neon():
    _techo()
    _aro_boveda()
    if level.ESCENARIO == "banco":
        _furgoneta_neon()
    _farolas_neon()


# ---------------------------------------------------------------- construcción del zoológico

HIERRO = (55, 52, 70)          # barrotes y rejas
OXIDO = (235, 225, 215)        # tinte de los barrotes de las jaulas (ya llevan textura de óxido)
CONCRETO = (150, 148, 160)
JAULA_TIGRE = (6, 7, 8, 9)     # columnas 6-8, filas 7-9: la jaula abierta (de ahí salió)
FILA_SETOS = 15
PUERTA_COLUMNAS = (6, 7, 8)    # el portón de entrada (fila 0) y el de salida (última fila)
ALTO_MURO = 1.2                # muro de ladrillo bajo del borde, con reja encima
ALTO_REJA = 2.7


def _borde(c, f):
    return c == 0 or f == _F0 or c == level.COLUMNAS - 1 or f == level.FILAS - 1


def _en_porton(c, f):
    """Casillas del borde donde va un portón (no llevan muro)."""
    return f in (_F0, level.FILAS - 1) and c in PUERTA_COLUMNAS


def _caras_libres(c, f):
    """Las caras de la casilla (c, f) que dan a una casilla libre: ((x, z) inicio, (x, z) fin, normal)."""
    x0, x1, z0, z1 = c * C, (c + 1) * C, f * C, (f + 1) * C
    caras = []
    for dc, df, p, n in ((0, -1, ((x0, z0), (x1, z0)), (0, 0, -1)),
                         (0, 1, ((x0, z1), (x1, z1)), (0, 0, 1)),
                         (-1, 0, ((x0, z0), (x0, z1)), (-1, 0, 0)),
                         (1, 0, ((x1, z0), (x1, z1)), (1, 0, 0))):
        vc, vf = c + dc, f + df
        if 0 <= vc < level.COLUMNAS and 0 <= vf < level.FILAS and not _es_pared(vc, vf):
            caras.append((p, n))
    return caras


def _reja_borde(caras):
    """Reja de alambre sobre el muro del borde: un cuadro con la textura RGBA zoo_reja.
    Los huecos (alfa 0) se descartan con la prueba de alfa (ver dibujar)."""
    if _tex["reja"] is None:            # sin la PNG: los barrotes de antes
        glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
        for (p0, p1), n in caras:
            _barrotes(p0, p1, ALTO_MURO, ALTO_REJA, 0.3)
        return
    v = (ALTO_REJA - ALTO_MURO) / C
    glBindTexture(GL_TEXTURE_2D, _tex["reja"])
    for (p0, p1), n in caras:
        _cuadro((p0[0], ALTO_MURO, p0[1]), (p1[0], ALTO_MURO, p1[1]), (p1[0], ALTO_REJA, p1[1]),
                (p0[0], ALTO_REJA, p0[1]), n, uv=((0, 0), (1, 0), (1, v), (0, v)))
    # Postes y riel de arriba, de hierro
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    for (p0, p1), n in caras:
        for x, z in (p0, p1):
            _caja(x - 0.05, ALTO_MURO, z - 0.05, x + 0.05, ALTO_REJA, z + 0.05, HIERRO, abajo=False)
        _caja(min(p0[0], p1[0]) - 0.04, ALTO_REJA - 0.06, min(p0[1], p1[1]) - 0.04,
              max(p0[0], p1[0]) + 0.04, ALTO_REJA + 0.02, max(p0[1], p1[1]) + 0.04, HIERRO)


def _barrotes(p0, p1, y0, y1, paso, grosor=0.05, color=HIERRO):
    """Barrotes verticales (cajas finas) a lo largo del segmento p0 -> p1, con un riel arriba."""
    largo = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(1, int(largo / paso))
    for i in range(n + 1):
        k = i / n
        x, z = p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k
        _caja(x - grosor, y0, z - grosor, x + grosor, y1, z + grosor, color, abajo=False)
    g = grosor * 1.6
    for y in (y1 - 0.12, y0 + 0.9 if y1 - y0 > 1.5 else y0):   # riel de arriba y uno a media altura
        _caja(min(p0[0], p1[0]) - g, y, min(p0[1], p1[1]) - g,
              max(p0[0], p1[0]) + g, y + 0.1, max(p0[1], p1[1]) + g, color)


def _tipo_casilla_zoo(c, f):
    """Qué suelo lleva una casilla libre del zoológico (f = fila del mapa)."""
    fl = f - _F0                    # fila local del zoológico
    if (c, fl) in ((7, 8), (7, 9)) or level.MAPA[f][c] in ",;" and all(
            _es_pared(c + dc, f + df) for dc, df in ((0, -1), (0, 1), (-1, 0), (1, 0))):
        return "concreto"           # piso de las jaulas
    if c == 7:
        return "adoquin"            # camino principal de adoquín, a lo largo de z
    if fl in (2, 6, 10, 14, 17):
        return "camino"             # caminos de tierra que lo cruzan
    return "pasto"


def _zoo_suelo():
    """Pasto, caminos de adoquín y piso de concreto en las jaulas; afuera, pasto oscuro."""
    for nombre in ("pasto", "camino", "adoquin", "concreto"):
        glBindTexture(GL_TEXTURE_2D, _tex[nombre])
        for f in range(_F0, level.FILAS):
            for c in range(level.COLUMNAS):
                if level.MAPA[f][c] in ",;" and _tipo_casilla_zoo(c, f) == nombre:
                    x0, z0 = c * C, f * C
                    _cuadro((x0, 0, z0), (x0 + C, 0, z0), (x0 + C, 0, z0 + C), (x0, 0, z0 + C),
                            (0, 1, 0))
    # El camino sigue por los portones de entrada y salida
    glBindTexture(GL_TEXTURE_2D, _tex["adoquin"])
    casillas = [(7, _F0), (7, level.FILAS - 1)]
    if level.ESCENARIO == "completo":      # el portón de entrada ocupa 3 casillas
        casillas += [(6, _F0), (8, _F0)]
    for c, f in casillas:
        x0, z0 = c * C, f * C
        _cuadro((x0, 0, z0), (x0 + C, 0, z0), (x0 + C, 0, z0 + C), (x0, 0, z0 + C), (0, 1, 0))
    # Terreno de afuera, un poco más abajo para que no pelee con el suelo del zoológico
    glBindTexture(GL_TEXTURE_2D, _tex["pasto"])
    a = 120.0
    _cuadro((-a, -0.02, -a), (a, -0.02, -a), (a, -0.02, a), (-a, -0.02, a), (0, 1, 0),
            (90, 80, 110), ((0, 0), (60, 0), (60, 60), (0, 60)))


def _zoo_muros():
    """Borde: muro de ladrillo bajo con reja alta. Setos verdes. Jaulas: base de concreto y barrotes."""
    for f in range(_F0, level.FILAS):
        for c in range(level.COLUMNAS):
            if not _es_pared(c, f):
                continue
            x0, x1, z0, z1 = c * C, (c + 1) * C, f * C, (f + 1) * C
            caras = _caras_libres(c, f)
            if _borde(c, f):
                if _en_porton(c, f):
                    continue
                glBindTexture(GL_TEXTURE_2D, _tex["ladrillo_zoo"])
                for (p0, p1), n in caras:
                    _cuadro((p0[0], 0, p0[1]), (p1[0], 0, p1[1]), (p1[0], ALTO_MURO, p1[1]),
                            (p0[0], ALTO_MURO, p0[1]), n, uv=((0, 0), (1, 0), (1, ALTO_MURO / C),
                                                              (0, ALTO_MURO / C)))
                glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
                _cuadro((x0, ALTO_MURO, z0), (x1, ALTO_MURO, z0), (x1, ALTO_MURO, z1),
                        (x0, ALTO_MURO, z1), (0, 1, 0), (95, 70, 80))
                _reja_borde(caras)
            elif f - _F0 == FILA_SETOS:
                glBindTexture(GL_TEXTURE_2D, _tex["seto"])
                _caja(x0 + 0.05, 0, z0 + 0.15, x1 - 0.05, 1.9, z1 - 0.15, (255, 255, 255), abajo=False)
            else:
                # Jaula: base de concreto y barrotes en cada cara visible, con techo de rejas
                glBindTexture(GL_TEXTURE_2D, _tex["concreto"])
                _caja(x0, 0, z0, x1, 0.45, z1, (255, 255, 255), abajo=False)
                glBindTexture(GL_TEXTURE_2D, _tex["barrotes"])
                for (p0, p1), n in caras:
                    _barrotes(p0, p1, 0.45, 2.9, 0.2, color=OXIDO)
                for k in range(5):      # techo de rejas sobre la casilla
                    x = x0 + (k + 0.5) * C / 5
                    _caja(x - 0.04, 2.8, z0, x + 0.04, 2.88, z1, OXIDO)


def _zoo_puerta_rota():
    """La jaula del tigre: la puerta (una reja) arrancada y tirada en el camino, y paja adentro."""
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    x, z = 7 * C, (10 + _F0) * C      # borde de abajo de la jaula, casilla de la puerta
    glPushMatrix()
    glTranslatef(x + 0.2, 0.05, z + 0.3)
    glRotatef(25, 0, 1, 0)
    glRotatef(-82, 1, 0, 0)   # casi acostada en el suelo
    _caja(0, 0, -0.04, 1.8, 0.08, 0.04, HIERRO)          # marco
    _caja(0, 2.2, -0.04, 1.8, 2.28, 0.04, HIERRO)
    for i in range(8):
        bx = 0.1 + i * 0.23
        largo = 2.28 if i not in (3, 4) else 1.3          # dos barrotes partidos
        _caja(bx - 0.03, 0, -0.03, bx + 0.03, largo, 0.03, HIERRO)
    glPopMatrix()
    # Un barrote doblado colgando en el hueco
    _caja(x + 0.1, 0.45, z - 0.06, x + 0.18, 2.6, z + 0.02, HIERRO)
    _caja(x + 0.1, 0.45, z, x + 0.7, 0.53, z + 0.08, HIERRO)
    # Paja dentro de la jaula
    rnd = random.Random(5)
    for _ in range(40):
        px = rnd.uniform(7 * C + 0.1, 8 * C - 0.1)
        pz = rnd.uniform((8 + _F0) * C + 0.1, (10 + _F0) * C - 0.4)
        a = rnd.uniform(0, math.pi)
        dx, dz = math.cos(a) * 0.25, math.sin(a) * 0.25
        _cuadro((px - dx, 0.02, pz - dz), (px + dx, 0.02, pz + dz), (px + dx + 0.04, 0.02, pz + dz + 0.04),
                (px - dx + 0.04, 0.02, pz - dz + 0.04), (0, 1, 0), (210, 175, 90))


ARBOLES = ((1, 1), (13, 1), (1, 8), (13, 8), (5, 9), (9, 9), (1, 17), (13, 17), (3, 16), (11, 16))
ARBUSTOS = ((1, 6), (13, 6), (1, 10), (13, 10), (5, 3), (9, 3), (5, 13), (9, 13), (1, 14), (13, 14),
            (6, 15), (8, 15))


def _cerca_del_muro(c, f, cuanto):
    """Corre la decoración hacia el muro más cercano para que no estorbe en el camino.
    f es la fila local del zoológico."""
    x, z = (c + 0.5) * C, (f + _F0 + 0.5) * C
    if c == 1:
        x -= cuanto
    elif c == level.COLUMNAS - 2:
        x += cuanto
    if f == 1:
        z -= cuanto
    elif f + _F0 == level.FILAS - 2:
        z += cuanto
    return x, z


def _zoo_plantas():
    """Árboles (tronco + copa de esferas) y arbustos, con gluSphere y gluCylinder.
    El quadric genera coordenadas de textura (gluQuadricTexture): corteza, follaje y seto."""
    rnd = random.Random(9)
    for c, f in ARBOLES:
        x, z = _cerca_del_muro(c, f, 0.5)
        alto = rnd.uniform(2.6, 3.4)
        glBindTexture(GL_TEXTURE_2D, _tex["corteza"])
        glColor3ub(*_tinte((95, 62, 45), "corteza"))
        glNormal3f(0, 1, 0)
        glPushMatrix()
        glTranslatef(x, 0, z)
        glRotatef(-90, 1, 0, 0)
        gluCylinder(_quadric, 0.18, 0.12, alto, 10, 1)
        glPopMatrix()
        for dx, dy, dz, r in ((0, 0, 0, 1.1), (0.5, -0.35, 0.2, 0.8), (-0.45, -0.3, -0.25, 0.8),
                              (0.1, 0.55, -0.1, 0.75)):
            verde = rnd.choice(((60, 130, 60), (45, 115, 70), (75, 140, 55)))
            glBindTexture(GL_TEXTURE_2D, _tex["follaje"])
            glColor3ub(*_tinte(verde, "follaje"))
            glPushMatrix()
            glTranslatef(x + dx, alto + dy, z + dz)
            gluSphere(_quadric, r, 14, 10)
            glPopMatrix()
    for c, f in ARBUSTOS:
        x, z = _cerca_del_muro(c, f, 0.55)
        for dx, dz, r in ((0, 0, 0.5), (0.35, 0.2, 0.35), (-0.3, -0.2, 0.38)):
            glBindTexture(GL_TEXTURE_2D, _tex["seto"])
            glColor3ub(*_tinte(rnd.choice(((50, 120, 55), (70, 135, 60))), "seto"))
            glPushMatrix()
            glTranslatef(x + dx, r * 0.6, z + dz)
            glScalef(1.0, 0.75, 1.0)
            gluSphere(_quadric, r, 12, 8)
            glPopMatrix()


def _tinte(color, nombre):
    """Con la PNG cargada la textura ya trae el color: se tiñe casi blanco.
    Con la textura de respaldo (blanca) se usa el color plano de antes."""
    if _tex[nombre] != _tex["blanco"]:
        return tuple(min(255, 150 + v) for v in color)
    return color


def _zoo_rocas():
    """Una roca (esfera aplastada con textura) en el centro de cada jaula vacía."""
    glBindTexture(GL_TEXTURE_2D, _tex["roca"])
    rnd = random.Random(4)
    for c, fl in ((3, 4), (11, 4), (3, 12), (11, 12)):
        x, z = (c + 0.5) * C, (fl + _F0 + 0.5) * C
        glColor3ub(235, 230, 225)
        glPushMatrix()
        glTranslatef(x + rnd.uniform(-0.2, 0.2), 0.2, z + rnd.uniform(-0.2, 0.2))
        glScalef(1.0, 0.55, 0.8)
        gluSphere(_quadric, 0.6, 12, 8)
        glPopMatrix()


def _zoo_portones():
    """Pilares y arco de la entrada (fila 0) y de la salida (portón abierto en level.SALIDA)."""
    glBindTexture(GL_TEXTURE_2D, _tex["ladrillo_zoo"])
    completo = level.ESCENARIO == "completo"
    for f in ((level.FILAS - 1,) if completo else (0, level.FILAS - 1)):
        z0, z1 = f * C, (f + 1) * C
        # Muro bajo en las casillas a los lados del camino (columnas 6 y 8)
        for c in (6, 8):
            x0 = c * C + (0.0 if c == 6 else 0.6)
            _caja(x0, 0, z0 + 0.6, x0 + C - 0.6, ALTO_MURO, z1 - 0.6, (255, 255, 255), 0.5)
        # Pilares y viga del arco
        for x in (7 * C - 0.6, 8 * C):
            _caja(x, 0, z0 + 0.4, x + 0.6, 3.6, z1 - 0.4, (255, 255, 255), 1.0)
        _caja(7 * C - 0.6, 3.6, z0 + 0.5, 8 * C + 0.6, 4.2, z1 - 0.5, (255, 255, 255), 1.0)
    # Salida: hojas del portón abiertas hacia afuera
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    zs = (level.FILAS - 1) * C + C / 2
    for x, signo in ((7 * C, -1), (8 * C, 1)):
        _barrotes((x, zs), (x + signo * 0.6, zs + 0.8), 0.0, 2.4, 0.2, 0.035)
    if completo:
        _porton_entrada()
        return
    _barrotes((7 * C, 1.0), (8 * C, 1.0), 0.0, 2.4, 0.2, 0.035)     # la entrada queda cerrada
    # Letrero de la entrada: tablero oscuro sobre el arco
    _caja(7 * C - 1.6, 4.2, 0.8, 8 * C + 1.6, 5.4, 1.2, (40, 26, 60))


# Portón de entrada del mapa completo: casillas 'P' (columnas 6-8 de la fila level.FILA_PORTON)
P_X0, P_X1 = 6 * C, 9 * C        # bordes del hueco del portón
ALTO_HOJA = 2.6


def _porton_entrada():
    """Arco grande sobre las casillas 'P' con el tablero del letrero mirando a la calle."""
    z0, z1 = _F0 * C, (_F0 + 1) * C
    glBindTexture(GL_TEXTURE_2D, _tex["ladrillo_zoo"])
    for x in (P_X0 - 0.7, P_X1):                                     # pilares
        _caja(x, 0, z0 + 0.3, x + 0.7, 4.0, z1 - 0.3, (255, 255, 255), 1.0)
    _caja(P_X0 - 0.8, 4.0, z0 + 0.4, P_X1 + 0.8, 4.6, z1 - 0.4, (255, 255, 255), 1.0)   # viga
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    _caja(7.5 * C - 2.0, 4.6, z0 + 0.5, 7.5 * C + 2.0, 6.0, z0 + 0.9, (40, 26, 60))     # tablero


def _hoja_reja():
    """Una hoja del portón en coordenadas locales: de x=0 (bisagra) a x=1,5 casillas."""
    largo = (P_X1 - P_X0) / 2
    _caja(0, 0, -0.05, largo, 0.12, 0.05, HIERRO)                    # marco de abajo
    _barrotes((0.0, 0.0), (largo, 0.0), 0.0, ALTO_HOJA, 0.2, 0.04)
    _caja(largo - 0.12, 0, -0.06, largo, ALTO_HOJA, 0.06, HIERRO)    # larguero del cierre


def _dibujar_hojas():
    """Las dos hojas del portón, fuera de la display list: cerradas o abiertas 90° hacia el zoo."""
    zc = (_F0 + 0.5) * C
    abierto = level.porton_abierto
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    # Rotación en y: la hoja izquierda va hacia +x (cerrada) o +z (abierta, -90°);
    # la derecha hacia -x (180°) o +z (90°).
    for x, angulo in ((P_X0, -90 if abierto else 0), (P_X1, 90 if abierto else 180)):
        glPushMatrix()
        glTranslatef(x, 0, zc)
        glRotatef(angulo, 0, 1, 0)
        glCallList(_hoja)
        glPopMatrix()


def _letra(segmentos, x, y, z, alto=0.8, ancho=0.55, g=0.1):
    """Dibuja una letra con cajas, mirando a +z. segmentos: lista de (x0, y0, x1, y1) en 0..1."""
    for sx0, sy0, sx1, sy1 in segmentos:
        _caja(x + sx0 * ancho - g / 2, y + sy0 * alto - g / 2, z,
              x + sx1 * ancho + g / 2, y + sy1 * alto + g / 2, z + 0.08, config.AMARILLO)


def _letras_zoo(x, y, z, escala=1.0):
    """La palabra "ZOO" con cajas desde (x, y, z), mirando a +z."""
    alto, ancho = 0.8 * escala, 0.55 * escala
    _letra([(0, 1, 1, 1), (0, 0, 1, 0)], x, y, z, alto, ancho)
    for k in range(6):                       # diagonal en escalones
        px, py = 1 - (k + 0.5) / 6, (k + 0.5) / 6
        g = 0.07 * escala
        _caja(x + px * ancho - g, y + (1 - py) * alto - g, z,
              x + px * ancho + g, y + (1 - py) * alto + g, z + 0.08, config.AMARILLO)
    o = [(0, 0, 1, 0), (0, 1, 1, 1), (0, 0, 0, 1), (1, 0, 1, 1)]
    _letra(o, x + 0.8 * escala, y, z, alto, ancho)
    _letra(o, x + 1.6 * escala, y, z, alto, ancho)


def _zoo_neon():
    """Lo que brilla: letrero "ZOO", luces del portón de salida y faroles."""
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    if level.ESCENARIO == "completo":
        # Letrero mirando a la calle (-z): se gira 180° para que se lea desde allí
        glPushMatrix()
        glTranslatef(7.5 * C, 0, _F0 * C + 0.5)
        glRotatef(180, 0, 1, 0)
        _letras_zoo(-1.6, 4.72, 0.0, 1.5)
        glPopMatrix()
        # Franja turquesa en la viga y los pilares, del lado de la calle
        zf = _F0 * C + 0.25
        _caja(P_X0 - 0.85, 4.15, zf, P_X1 + 0.85, 4.35, zf + 0.06, config.TURQUESA)
        for x in (P_X0 - 0.75, P_X1 + 0.65):
            _caja(x, 0.3, zf, x + 0.1, 4.0, zf + 0.06, config.TURQUESA)
    else:
        # "ZOO" en el tablero. Se mira desde el parque (hacia -z): la derecha es +x.
        _letras_zoo(7 * C - 0.1, 4.4, 1.2)
    # Salida: franja turquesa en el arco y en los pilares
    zs0, zs1 = (level.FILAS - 1) * C + 0.45, level.FILAS * C - 0.45
    _caja(7 * C - 0.65, 3.75, zs0, 8 * C + 0.65, 3.95, zs1, config.TURQUESA)
    for x in (7 * C - 0.65, 8 * C + 0.55):
        _caja(x, 0.3, zs0, x + 0.1, 3.6, zs1, config.TURQUESA)
    # Faroles
    for c, f in FAROLES_ZOO:
        px, pz = _cerca_del_muro(c, f, 0.6)
        _caja(px - 0.22, 2.6, pz - 0.22, px + 0.22, 2.8, pz + 0.22, config.AMARILLO)


FAROLES_ZOO = ((1, 3), (13, 3), (1, 12), (13, 12), (6, 17), (8, 17))


def _zoo_faroles():
    glBindTexture(GL_TEXTURE_2D, _tex["blanco"])
    for c, f in FAROLES_ZOO:
        x, z = _cerca_del_muro(c, f, 0.6)
        _caja(x - 0.07, 0, z - 0.07, x + 0.07, 2.6, z + 0.07, (30, 24, 44))


def _zoo_opaco():
    _zoo_suelo()
    _zoo_muros()
    _zoo_puerta_rota()
    _zoo_plantas()
    _zoo_rocas()
    _zoo_portones()
    _zoo_faroles()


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
    """Horizonte: con cielo_noche.png, un cilindro con la silueta de la ciudad de noche
    (se repite 4 veces alrededor); sin ella, un anillo de edificios hechos con cajas."""
    if _tex["cielo_noche"] is not None:
        glBindTexture(GL_TEXTURE_2D, _tex["cielo_noche"])
        glColor3ub(255, 255, 255)
        radio, y0, y1, gajos = 100.0, -4.0, 46.0, 48
        glBegin(GL_QUAD_STRIP)
        for g in range(gajos + 1):
            az = 2 * math.pi * g / gajos
            x, z = radio * math.cos(az), radio * math.sin(az)
            u = 4.0 * g / gajos
            glTexCoord2f(u, 0.0)
            glVertex3f(x, y0, z)
            glTexCoord2f(u, 1.0)
            glVertex3f(x, y1, z)
        glEnd()
        # Encima, el color de arriba de la imagen se desvanece (alfa) hacia el degradado del domo
        # (sin textura: el color promedio de la fila de arriba de la imagen)
        y2 = 80.0
        r, g_, b = _color_arriba_cielo
        glDisable(GL_TEXTURE_2D)
        glBegin(GL_QUAD_STRIP)
        for g in range(gajos + 1):
            az = 2 * math.pi * g / gajos
            glColor4f(r, g_, b, 1)
            glVertex3f(radio * math.cos(az), y1, radio * math.sin(az))
            glColor4f(r, g_, b, 0)
            glVertex3f(radio * 0.8 * math.cos(az), y2, radio * 0.8 * math.sin(az))
        glEnd()
        glEnable(GL_TEXTURE_2D)
        glColor4f(1, 1, 1, 1)
        return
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
    if not tiene_botin and level.BOTIN is not None:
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
    # Rayo de la salida: se ve desde lejos (más fuerte cuando ya hay botín).
    # En el mapa completo, con el botín también marca la entrada del zoológico.
    fuerza = 1.0 if tiene_botin else 0.5
    for x, z in _metas(tiene_botin):
        _haz(x, z, fuerza, t)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_TRUE)


def _metas(tiene_botin):
    """Dónde va el rayo de luz: la salida y, con botín en el mapa completo, la entrada al zoo."""
    if level.ESCENARIO == "completo" and tiene_botin:
        return [level.ENTRADA_ZOO, level.SALIDA]
    return [level.SALIDA]


def _haz(x, z, fuerza, t):
    """Columna de luz turquesa (cilindros aditivos) en (x, z)."""
    pulso = 0.75 + 0.25 * math.sin(t * 4)
    for radio, alfa in ((1.2, 0.12), (0.8, 0.16), (0.4, 0.3)):
        glColor4f(0.18, 0.9, 0.84, alfa * fuerza * pulso)
        glPushMatrix()
        glTranslatef(x, 0, z)
        glRotatef(-90, 1, 0, 0)
        gluCylinder(_quadric, radio, radio * 0.7, 30, 20, 1)
        glPopMatrix()


def _dibujar_flecha(t, x, z, alto=4.0):
    """Rombo que gira sobre la meta (salida o entrada al zoo), también luminoso."""
    glPushMatrix()
    glTranslatef(x, alto + 0.25 * math.sin(t * 3), z)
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
    global _luces, _cielo, _ciudad, _mundo, _neon, _bolsa, _diamante, _quadric, _hoja
    _luces = lights.crear()
    _crear_texturas()
    _quadric = gluNewQuadric()
    gluQuadricNormals(_quadric, GLU_SMOOTH)
    gluQuadricTexture(_quadric, GL_TRUE)    # esferas y cilindros con coordenadas de textura
    _cielo = _lista(_domo)
    _ciudad = _lista(_ciudad_lejana)
    _bolsa = _lista(_una_bolsa)
    _hoja = _lista(_hoja_reja)
    if os.path.exists(RUTA_DIAMANTE):
        try:
            _diamante = mesh.cargar(RUTA_DIAMANTE)
        except Exception as error:      # si el OBJ falla, quedan las bolsas
            print("Aviso: no se pudo cargar el diamante:", error)
    preparar()


def preparar():
    """Reconstruye las display lists del escenario actual (level.ESCENARIO).
    Llamar después de level.cambiar(); borra las listas del escenario anterior."""
    global _mundo, _neon, _F0, _FIN_BANCO
    for lista in (_mundo, _neon):
        if lista is not None:
            glDeleteLists(lista, 1)
    if level.ESCENARIO == "zoo":
        _F0, _FIN_BANCO = 0, 0
        _mundo = _lista(_zoo_opaco)
        _neon = _lista(_zoo_neon)
    elif level.ESCENARIO == "completo":
        # Un solo mapa: el banco arriba y el zoológico desde la fila del portón
        _F0 = _FIN_BANCO = level.FILA_PORTON

        def opaco():
            _mundo_opaco()
            _zoo_opaco()

        def neon():
            _mundo_neon()
            _zoo_neon()
        _mundo = _lista(opaco)
        _neon = _lista(neon)
    else:
        _F0, _FIN_BANCO = level.FILAS, level.FILAS
        _mundo = _lista(_mundo_opaco)
        _neon = _lista(_mundo_neon)


def _posicion_camara():
    """Saca de la matriz de vista dónde está el ojo (para que el cielo lo siga)."""
    m = glGetFloatv(GL_MODELVIEW_MATRIX)
    t = m[3][:3]
    return [-float(np.dot(m[i][:3], t)) for i in range(3)]


def dibujar(t, tiene_botin):
    """Dibuja el mundo. Se llama con canvas.modo_3d() y la cámara ya aplicada.
    t = segundos. Si tiene_botin, el diamante ya no está y hay alarma.
    En el zoológico no hay diamante y las sirenas se ven más suaves."""
    zoo = level.ESCENARIO == "zoo"
    completo = level.ESCENARIO == "completo"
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
        _luces.usar(t, tiene_botin and not zoo)
        if completo and tiene_botin and level.en_zoo(ez):
            glUniform1f(_luces.sitio["alarma"], 0.3)    # sirenas lejanas: más suaves en el zoo
    glEnable(GL_ALPHA_TEST)             # huecos de la reja del zoológico (textura RGBA)
    glAlphaFunc(GL_GREATER, 0.5)
    glCallList(_mundo)
    glDisable(GL_ALPHA_TEST)
    if completo:
        _dibujar_hojas()
    if not tiene_botin and level.BOTIN is not None:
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
    for x, z in _metas(tiene_botin or zoo):
        entrada = completo and (x, z) == level.ENTRADA_ZOO
        _dibujar_flecha(t, x, z, 7.0 if entrada else 4.0)     # sobre el letrero en la entrada
    if _luces:
        glUseProgram(0)

    # Luces que se suman (halo y rayo)
    _dibujar_brillos(t, tiene_botin or zoo)

    # Dejar el estado limpio para el resto del juego
    glUseProgram(0)
    glDisable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, 0)
    glColor3f(1, 1, 1)
