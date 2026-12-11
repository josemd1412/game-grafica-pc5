"""Escena final: el zoológico al atardecer, en 3D.

Una jaula de barrotes con UN SOLO tigre que camina de lado a lado (traslación y
rotación), el diamante brillando sobre una roca y los tres ladrones afuera, mirándolo.
La cámara hace un travelling lento con gluLookAt y la luz es fija (GL_LIGHTING).
Encima, en 2D, van el cintillo de noticias y el fundido desde negro.

Si falta algún modelo 3D se dibuja la versión 2D de antes (_zoo_2d), hecha con
rectángulos, círculos y triangle fan.
"""
import math
import os

import numpy as np
import pygame
from OpenGL.GL import *
from OpenGL.GLU import gluCylinder, gluLookAt, gluNewQuadric, gluQuadricNormals, gluSphere, GLU_SMOOTH

from game import config, transforms
from render import canvas, draw, mesh, text, textures


# Momentos de la escena, en segundos
FIN_FUNDIDO = 2.0
INICIO_TITULAR = 4.0

# Colores propios de esta escena
CIELO_MEDIO = (150, 55, 120)
CIELO_BAJO = (255, 170, 110)
SOL = (255, 214, 130)
ARBUSTO = (38, 30, 60)
PASTO = (62, 74, 70)
CAMINO = (112, 86, 92)
FONDO_JAULA = (190, 176, 190)
PISO_JAULA = (120, 108, 124)
METAL = (50, 46, 66)
BRILLO_METAL = (130, 124, 155)
NARANJA_SOMBRA = (214, 104, 16)
CREMA = (255, 236, 208)
ROSA_NARIZ = (235, 110, 130)
OJO = (250, 225, 70)
BOLSA = (176, 132, 78)
BILLETE = (110, 190, 110)
VERDE_OSCURO = (28, 90, 48)

HORIZONTE = 340

# La jaula
JAULA_X = 350
JAULA_Y = 95
JAULA_ANCHO = 580
JAULA_ALTO = 355

CARPETA_SPRITES = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")


def _elipse(x, y, radio_x, radio_y, color, alfa=1.0):
    """Elipse rellena: un triangle fan como el círculo, pero con dos radios."""
    vertices = [(x, y)]
    for i in range(33):
        angulo = 2 * math.pi * i / 32
        vertices.append((x + radio_x * math.cos(angulo), y + radio_y * math.sin(angulo)))
    draw.abanico(vertices, color, alfa)


def _triangulo(p1, p2, p3, color):
    """Un triángulo es un abanico de solo tres vértices."""
    draw.abanico([p1, p2, p3], color)


def _degradado(y_inicio, y_fin, color_arriba, color_abajo):
    """Franjas horizontales que pasan poco a poco de un color al otro."""
    franjas = 40
    alto = (y_fin - y_inicio) / franjas
    for i in range(franjas):
        p = i / (franjas - 1)     # va de 0 (arriba) a 1 (abajo)
        color = tuple(a + (b - a) * p for a, b in zip(color_arriba, color_abajo))
        draw.rect(0, y_inicio + i * alto, config.ANCHO, alto + 1, color)


def _paisaje():
    """Cielo de atardecer, sol, arbustos y suelo."""
    _degradado(0, 220, config.FONDO, CIELO_MEDIO)
    _degradado(220, HORIZONTE, CIELO_MEDIO, CIELO_BAJO)

    # Sol detrás del horizonte
    draw.circulo(180, 300, 75, SOL, 0.3)
    draw.circulo(180, 300, 55, SOL)

    # Fila de arbustos: círculos de dos tamaños
    for i in range(17):
        radio = 34 if i % 2 == 0 else 24
        draw.circulo(i * 62, HORIZONTE, radio, ARBUSTO)

    draw.rect(0, HORIZONTE, config.ANCHO, config.ALTO - HORIZONTE, PASTO)
    draw.rect(0, 420, config.ANCHO, config.ALTO - 420, CAMINO)


def _jaula_fondo():
    """La pared de atrás y el piso de la jaula (van detrás del tigre)."""
    draw.rect(JAULA_X, JAULA_Y, JAULA_ANCHO, JAULA_ALTO, FONDO_JAULA)
    draw.rect(JAULA_X, 390, JAULA_ANCHO, JAULA_Y + JAULA_ALTO - 390, PISO_JAULA)


def _jaula_frente():
    """Barrotes, techo, base y letrero (van delante del tigre)."""
    # Barrotes verticales cada 106 píxeles, con una línea de brillo.
    # (Con esta separación ningún barrote tapa los ojos del tigre.)
    for x in range(463, JAULA_X + JAULA_ANCHO - 20, 106):
        draw.rect(x, JAULA_Y, 8, JAULA_ALTO, METAL)
        draw.rect(x + 2, JAULA_Y, 2, JAULA_ALTO, BRILLO_METAL)

    # Marco: izquierda, derecha, techo y base
    draw.rect(JAULA_X - 6, JAULA_Y, 16, JAULA_ALTO, METAL)
    draw.rect(JAULA_X + JAULA_ANCHO - 10, JAULA_Y, 16, JAULA_ALTO, METAL)
    draw.rect(JAULA_X - 16, JAULA_Y - 14, JAULA_ANCHO + 32, 28, METAL)
    draw.rect(JAULA_X - 16, JAULA_Y + JAULA_ALTO - 8, JAULA_ANCHO + 32, 22, METAL)

    # Letrero sobre el techo
    centro = JAULA_X + JAULA_ANCHO / 2
    draw.rect(centro - 104, 34, 208, 50, config.AMARILLO)
    draw.rect(centro - 98, 40, 196, 38, METAL)
    text.escribir("ZOOLÓGICO", centro, 59, 34, config.AMARILLO, centrado=True)


def _cola(t):
    """La cola es una cadena de círculos. Cada eslabón parte del anterior:
    se rota un poco y se avanza, multiplicando matrices."""
    # Ángulo que oscila con el tiempo: así la cola se mueve
    vaiven = math.sin(t * 3)

    # La matriz empieza en el nacimiento de la cola, apuntando arriba a la derecha
    matriz = transforms.traslacion(790, 300) @ transforms.rotacion(-15 + 12 * vaiven)
    puntos = []
    for i in range(12):
        # Avanzar 11 píxeles y curvar la cola hacia arriba
        matriz = matriz @ transforms.traslacion(11, 0) @ transforms.rotacion(-7 + 3 * vaiven)
        puntos.append(transforms.aplicar(matriz, (0, 0)))

    # Primero el borde oscuro y encima los colores
    for x, y in puntos:
        draw.circulo(x, y, 15, config.NEGRO)
    for i, (x, y) in enumerate(puntos):
        # Un anillo negro cada tres eslabones, y la punta negra
        negro = i % 3 == 2 or i >= 10
        draw.circulo(x, y, 12, config.NEGRO if negro else config.NARANJA_TIGRE)


def _pata(x, y, color):
    """Una pata: borde negro, color, dos rayas y la garra redondeada."""
    draw.rect(x - 22, y, 44, 90, config.NEGRO)
    draw.rect(x - 19, y, 38, 90, color)
    _triangulo((x - 19, y + 36), (x - 19, y + 50), (x + 6, y + 45), config.NEGRO)
    _triangulo((x + 19, y + 56), (x + 19, y + 70), (x - 6, y + 65), config.NEGRO)
    _elipse(x - 4, y + 90, 31, 17, config.NEGRO)
    _elipse(x - 4, y + 90, 28, 14, CREMA)
    # Las separaciones de los dedos
    draw.rect(x - 14, y + 90, 3, 13, config.NEGRO)
    draw.rect(x + 2, y + 90, 3, 13, config.NEGRO)


def _cuerpo():
    """Patas y tronco del tigre, de perfil."""
    # Patas de atrás (más oscuras, quedan detrás del cuerpo)
    _pata(600, 315, NARANJA_SOMBRA)
    _pata(722, 315, NARANJA_SOMBRA)

    # Tronco: elipse con borde negro y barriga clara
    _elipse(675, 300, 144, 79, config.NEGRO)
    _elipse(675, 300, 140, 75, config.NARANJA_TIGRE)
    _elipse(665, 345, 95, 25, CREMA)

    # Rayas del lomo: triángulos que nacen en el borde de arriba de la elipse
    for x, largo in ((625, 68), (665, 85), (708, 72), (748, 82), (782, 48)):
        # Altura del borde de la elipse en x, de su ecuación
        borde_izq = 300 - 75 * math.sqrt(1 - ((x - 13 - 675) / 140) ** 2)
        borde_der = 300 - 75 * math.sqrt(max(0, 1 - ((x + 13 - 675) / 140) ** 2))
        _triangulo((x - 13, borde_izq), (x + 13, borde_der), (x - 10, borde_izq + largo),
                   config.NEGRO)

    # Patas de adelante
    _pata(565, 325, config.NARANJA_TIGRE)
    _pata(760, 325, config.NARANJA_TIGRE)


def _cabeza(x, y):
    """Cabeza vista de frente, con centro en (x, y). `lado` vale -1 (izquierda)
    o 1 (derecha) para dibujar las dos mitades con el mismo código."""
    # Orejas
    for lado in (-1, 1):
        draw.circulo(x + 55 * lado, y - 58, 31, config.NEGRO)
        draw.circulo(x + 55 * lado, y - 58, 27, config.NARANJA_TIGRE)
        draw.circulo(x + 55 * lado, y - 58, 14, ROSA_NARIZ)

    # Pelos de las mejillas: triángulos que sobresalen, uno negro un poco
    # más grande (el borde) y encima uno naranja
    for lado in (-1, 1):
        _triangulo((x + 62 * lado, y - 10), (x + 110 * lado, y + 27), (x + 52 * lado, y + 40),
                   config.NEGRO)
        _triangulo((x + 62 * lado, y + 16), (x + 94 * lado, y + 63), (x + 30 * lado, y + 59),
                   config.NEGRO)
        _triangulo((x + 65 * lado, y - 5), (x + 103 * lado, y + 25), (x + 55 * lado, y + 36),
                   config.NARANJA_TIGRE)
        _triangulo((x + 65 * lado, y + 20), (x + 89 * lado, y + 58), (x + 35 * lado, y + 56),
                   config.NARANJA_TIGRE)

    # Cara
    _elipse(x, y, 84, 79, config.NEGRO)
    _elipse(x, y, 80, 75, config.NARANJA_TIGRE)

    # Rayas de la frente
    _triangulo((x - 9, y - 74), (x + 9, y - 74), (x, y - 33), config.NEGRO)
    for lado in (-1, 1):
        _triangulo((x + 23 * lado, y - 72), (x + 39 * lado, y - 66), (x + 18 * lado, y - 42),
                   config.NEGRO)
        # Rayas de los lados
        _triangulo((x + 79 * lado, y - 16), (x + 77 * lado, y - 1), (x + 47 * lado, y - 3),
                   config.NEGRO)
        _triangulo((x + 79 * lado, y + 13), (x + 73 * lado, y + 29), (x + 47 * lado, y + 15),
                   config.NEGRO)

    # Ojos: mancha clara, ojo amarillo, pupila y brillo
    for lado in (-1, 1):
        ojo_x = x + 31 * lado
        _elipse(ojo_x, y - 21, 22, 19, CREMA)
        _elipse(ojo_x, y - 17, 15, 13, config.NEGRO)
        _elipse(ojo_x, y - 17, 12, 10, OJO)
        _elipse(ojo_x, y - 17, 5, 9, config.NEGRO)
        draw.circulo(ojo_x - 3, y - 21, 3, config.BLANCO)

    # Hocico y barbilla
    _elipse(x, y + 49, 24, 19, CREMA)
    _elipse(x - 20, y + 30, 28, 23, CREMA)
    _elipse(x + 20, y + 30, 28, 23, CREMA)

    # Nariz (triángulo) y boca
    _triangulo((x - 17, y + 9), (x + 17, y + 9), (x, y + 28), config.NEGRO)
    _triangulo((x - 12, y + 11), (x + 12, y + 11), (x, y + 24), ROSA_NARIZ)
    draw.rect(x - 2, y + 25, 4, 18, config.NEGRO)
    _triangulo((x, y + 40), (x - 20, y + 50), (x - 17, y + 54), config.NEGRO)
    _triangulo((x, y + 40), (x + 20, y + 50), (x + 17, y + 54), config.NEGRO)

    # Bigotes: triángulos muy delgados
    for lado in (-1, 1):
        for inicio, fin in ((26, 15), (33, 34), (40, 53)):
            _triangulo((x + 24 * lado, y + inicio - 2), (x + 24 * lado, y + inicio + 2),
                       (x + 108 * lado, y + fin), config.NEGRO)


def _tigre(t):
    """El único tigre de verdad."""
    # Sombra en el piso
    _elipse(660, 420, 190, 18, config.NEGRO, 0.3)
    _cola(t)
    _cuerpo()
    _cabeza(520, 270)


def _bolsa(x, y, radio):
    """Bolsa de dinero con centro en (x, y): cuello, cuerda, panza y signo $."""
    # Boca de la bolsa: un triángulo con la punta hacia abajo
    _triangulo((x - radio * 0.7, y - radio * 1.5), (x + radio * 0.7, y - radio * 1.5),
               (x, y - radio * 0.5), BOLSA)
    # Panza, con borde negro
    draw.circulo(x, y, radio + 3, config.NEGRO)
    draw.circulo(x, y, radio, BOLSA)
    # Cuerda que la amarra
    draw.rect(x - radio * 0.45, y - radio - 3, radio * 0.9, 6, config.NEGRO)
    text.escribir("$", x, y + 2, int(radio * 1.7), VERDE_OSCURO, centrado=True)


def _billete(x, y):
    """Un billete tirado en el piso, con la esquina superior izquierda en (x, y)."""
    draw.rect(x, y, 42, 22, VERDE_OSCURO)
    draw.rect(x + 2, y + 2, 38, 18, BILLETE)
    text.escribir("$", x + 21, y + 12, 22, VERDE_OSCURO, centrado=True)


def _dinero():
    """Todo el dinero se lo quedó el tigre: bolsas y billetes junto a sus patas."""
    # Billetes sueltos por el piso
    for x, y in ((476, 418), (620, 416), (645, 424), (800, 422), (360, 418)):
        _billete(x, y)
    # Bolsas a los dos lados, por debajo de la cara (x, y, radio)
    for x, y, radio in ((397, 402, 29), (438, 422, 20), (826, 399, 31), (864, 421, 21)):
        _bolsa(x, y, radio)


def _ladrones():
    """Los tres ladrones de pie, fuera de la jaula, mirando al tigre."""
    for i, ladron in enumerate(config.LADRONES):
        x = 65 + i * 105
        textura = textures.cargar(os.path.join(CARPETA_SPRITES, ladron["nombre"] + ".png"))
        draw.sprite(textura, x, 385, 0, 140)


def _titular():
    """Cintillo de noticiero en la parte de abajo."""
    centro = config.ANCHO / 2

    # Etiqueta roja
    draw.rect(20, 474, 230, 30, config.ROJO_ALERTA)
    text.escribir("ÚLTIMA HORA", 135, 489, 28, config.BLANCO, centrado=True)

    # Franja blanca con la noticia
    draw.rect(20, 504, config.ANCHO - 40, 50, config.BLANCO)
    text.escribir("Tres testigos lo confirman: un tigre robó el banco",
                  centro, 529, 36, config.NEGRO, centrado=True)

    # Franja oscura con el refrán
    draw.rect(20, 554, config.ANCHO - 40, 42, config.FONDO)
    text.escribir("Tres personas hacen un tigre.",
                  centro, 575, 34, config.AMARILLO, centrado=True)

    text.escribir("R: jugar de nuevo     Esc: salir", centro, 619, 28, config.BLANCO,
                  centrado=True)



def _zoo_2d(t):
    """Versión 2D de respaldo (la anterior): se usa si falta algún modelo 3D."""
    _paisaje()

    if t >= FIN_FUNDIDO:
        _jaula_fondo()
        _tigre(t)
        _dinero()
        _jaula_frente()
        _ladrones()

    if t >= INICIO_TITULAR:
        _titular()

    # Fundido: un velo oscuro que se vuelve transparente en 2 segundos
    if t < FIN_FUNDIDO:
        draw.rect(0, 0, config.ANCHO, config.ALTO, config.FONDO, 1 - t / FIN_FUNDIDO)


# ======================================================================== versión 3D
#
# Coordenadas del mundo en metros, y = altura. La jaula está centrada en el origen;
# la cámara está del lado +z, detrás de los tres ladrones.

CARPETA_MODELOS = os.path.join(os.path.dirname(__file__), "..", "assets", "modelos")

# La jaula: de -JAULA_MEDIO_X a +JAULA_MEDIO_X en x, igual en z, y JAULA_ALTURA de alto
JAULA_MEDIO_X = 3.0
JAULA_MEDIO_Z = 1.8
JAULA_ALTURA = 2.6
SEPARACION_BARROTES = 0.6

# El tigre camina en x entre -RECORRIDO y +RECORRIDO, sobre la línea z = CARRIL_TIGRE
RECORRIDO = 1.2
CARRIL_TIGRE = 0.35
SEGUNDOS_CAMINAR = 4.0
SEGUNDOS_GIRO = 1.2
ESCALA_TIGRE = 1.45          # un poco más grande que uno real: es el protagonista

# Roca con el diamante, al fondo de la jaula
ROCA = (0.0, -1.05)

# Ladrones fuera de la jaula: (x, z) de cada uno, en el orden de config.LADRONES
POSICIONES_LADRONES = ((-2.7, 2.6), (-1.4, 2.9), (2.6, 2.6))

# Colores 3D
TIERRA = (150, 112, 86)
CONCRETO = (170, 160, 170)
METAL_3D = (70, 66, 90)
ROCA_COLOR = (150, 132, 140)
TRONCO = (96, 64, 56)
HOJAS = (64, 92, 70)
SILUETA = (60, 40, 78)
LUZ_CALIDA = (1.0, 0.84, 0.62, 1.0)
LUZ_AMBIENTE = (0.42, 0.32, 0.44, 1.0)

_recursos = None        # se llena la primera vez que se dibuja en 3D (necesita ventana)
_falta_modelo = False   # si algún modelo no carga, se queda la versión 2D


def _cargar_recursos():
    """Carga los modelos y graba en display lists lo que no se mueve.
    Devuelve False si falta algún modelo."""
    global _recursos, _falta_modelo
    if _recursos is not None or _falta_modelo:
        return not _falta_modelo
    try:
        modelos = {}
        for nombre in ("tigre", "diamante", "jason", "lucia", "cj"):
            ruta = os.path.join(CARPETA_MODELOS, nombre, nombre + ".obj")
            if not os.path.exists(ruta):
                raise FileNotFoundError(ruta)
            modelos[nombre] = mesh.cargar(ruta)
    except Exception:
        _falta_modelo = True
        return False

    quadric = gluNewQuadric()
    gluQuadricNormals(quadric, GLU_SMOOTH)
    pasto = _textura_pasto()
    _recursos = {
        "modelos": modelos,
        "quadric": quadric,
        "cielo": _lista(_cielo),
        "escenario": _lista(lambda: _escenario(quadric, pasto)),
        "jaula": _lista(lambda: _jaula(quadric)),
    }
    return True


def _lista(funcion):
    """Graba en una display list lo que dibuja `funcion` (se llama una sola vez)."""
    lista = glGenLists(1)
    glNewList(lista, GL_COMPILE)
    funcion()
    glEndList()
    return lista


def _textura_pasto():
    """Textura de pasto generada con numpy: verde con grano y briznas más oscuras."""
    tam = 128
    rnd = np.random.default_rng(5)
    img = np.zeros((tam, tam, 3), dtype=np.float32) + np.array((92, 120, 80), dtype=np.float32)
    img += rnd.integers(-14, 15, (tam, tam, 1))
    # Briznas: puntos sueltos más oscuros y más claros
    for _ in range(900):
        x, y = rnd.integers(0, tam, 2)
        img[y, x] *= rnd.choice((0.7, 1.25))
    img = np.clip(img, 0, 255).astype(np.uint8)
    superficie = pygame.surfarray.make_surface(np.ascontiguousarray(img.swapaxes(0, 1)))
    tex = textures.subir(superficie)
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glBindTexture(GL_TEXTURE_2D, 0)
    return tex


# ---------------------------------------------------------------- piezas fijas

def _color_cielo(e):
    """Color del atardecer según la elevación e (0 = horizonte, 1 = arriba)."""
    paradas = [(-1.0, (60, 30, 70)), (0.0, (255, 170, 110)), (0.12, (230, 100, 130)),
               (0.35, CIELO_MEDIO), (1.0, config.FONDO)]
    for (e0, c0), (e1, c1) in zip(paradas, paradas[1:]):
        if e <= e1:
            p = (e - e0) / (e1 - e0)
            return [int(a + (b - a) * p) for a, b in zip(c0, c1)]
    return paradas[-1][1]


def _cielo():
    """Domo: anillos de quads con un color por altura (el degradado lo hace OpenGL)
    y un sol. Se dibuja sin luz ni profundidad, siempre centrado en la cámara."""
    radio = 80.0
    angulos = [math.radians(g) for g in (-30, -2, 0, 3, 8, 15, 25, 40, 60, 90)]
    for a0, a1 in zip(angulos, angulos[1:]):
        glBegin(GL_QUAD_STRIP)
        for i in range(33):
            az = 2 * math.pi * i / 32
            for a in (a0, a1):
                glColor3ub(*_color_cielo(math.sin(a)))
                glVertex3f(radio * math.cos(a) * math.cos(az), radio * math.sin(a),
                           radio * math.cos(a) * math.sin(az))
        glEnd()
    # Sol: dos discos cerca del horizonte, al fondo a la izquierda (-x, -z)
    for r, color in ((9, (255, 190, 120)), (6, SOL)):
        glColor3ub(*color)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(-50, 7, -60)
        for i in range(33):
            a = 2 * math.pi * i / 32
            # El disco está en un plano que mira al centro: lo armamos con dos ejes
            glVertex3f(-50 + r * 0.77 * math.cos(a), 7 + r * math.sin(a),
                       -60 - r * 0.64 * math.cos(a))
        glEnd()


def _caja(x0, y0, z0, x1, y1, z1):
    """Caja alineada a los ejes, con una normal por cara (para la luz)."""
    caras = (((0, 1, 0), ((x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0))),
             ((0, -1, 0), ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))),
             ((0, 0, 1), ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))),
             ((0, 0, -1), ((x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0))),
             ((1, 0, 0), ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))),
             ((-1, 0, 0), ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))))
    glBegin(GL_QUADS)
    for normal, esquinas in caras:
        glNormal3f(*normal)
        for p in esquinas:
            glVertex3f(*p)
    glEnd()


def _esfera(quadric, x, y, z, escala, color):
    """Esfera de radio 1 deformada con glScalef: sirve para rocas, copas y arbustos."""
    glColor3ub(*color)
    glPushMatrix()
    glTranslatef(x, y, z)
    glScalef(*escala)
    gluSphere(quadric, 1.0, 16, 12)
    glPopMatrix()


def _arbol(quadric, x, z, alto):
    """Tronco (cilindro) y copa de tres esferas."""
    glColor3ub(*TRONCO)
    glPushMatrix()
    glTranslatef(x, 0, z)
    glRotatef(-90, 1, 0, 0)            # el cilindro de GLU crece en +z; lo paramos en +y
    gluCylinder(quadric, 0.22, 0.14, alto, 10, 1)
    glPopMatrix()
    for dx, dy, r in ((0, 0.4, 1.3), (-0.7, -0.1, 0.9), (0.7, 0.0, 0.95)):
        _esfera(quadric, x + dx, alto + dy, z, (r, r * 0.85, r), HOJAS)


def _escenario(quadric, pasto):
    """Suelo de pasto, camino de tierra, árboles, rocas y siluetas lejanas."""
    # Pasto: un cuadrado grande con la textura repetida 40 veces
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, pasto)
    glColor3ub(255, 255, 255)
    glNormal3f(0, 1, 0)
    glBegin(GL_QUADS)
    for x, z, u, v in ((-60, -60, 0, 0), (-60, 60, 0, 40), (60, 60, 40, 40), (60, -60, 40, 0)):
        glTexCoord2f(u, v)
        glVertex3f(x, 0, z)
    glEnd()
    glDisable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, 0)

    # Camino de tierra delante de la jaula (un poco arriba del pasto para que no parpadee)
    glColor3ub(*TIERRA)
    glNormal3f(0, 1, 0)
    glBegin(GL_QUADS)
    for x, z in ((-12, 2.2), (-12, 5.4), (12, 5.4), (12, 2.2)):
        glVertex3f(x, 0.01, z)
    glEnd()

    # Árboles a los lados de la jaula y rocas sueltas
    _arbol(quadric, -5.6, -2.0, 2.8)
    _arbol(quadric, 5.8, -2.6, 3.2)
    _arbol(quadric, -9.0, -6.0, 3.0)
    for x, z, escala in ((4.3, 1.6, (0.6, 0.4, 0.5)), (4.9, 2.0, (0.35, 0.25, 0.3)),
                         (-4.2, 1.2, (0.5, 0.32, 0.45))):
        _esfera(quadric, x, 0, z, escala, ROCA_COLOR)

    # Siluetas de arbustos en un anillo lejano, para que el horizonte no quede vacío
    for i in range(36):
        a = 2 * math.pi * i / 36
        r = 3.5 if i % 2 == 0 else 2.6
        _esfera(quadric, 28 * math.cos(a), 0, 28 * math.sin(a), (r, r * 0.8, r), SILUETA)


def _barrote(quadric, x, z):
    """Un barrote: cilindro delgado de la base al techo."""
    glPushMatrix()
    glTranslatef(x, 0.15, z)
    glRotatef(-90, 1, 0, 0)
    gluCylinder(quadric, 0.035, 0.035, JAULA_ALTURA - 0.15, 8, 1)
    glPopMatrix()


def _jaula(quadric):
    """Piso de concreto, roca, barrotes en los cuatro lados y marco del techo."""
    mx, mz, h = JAULA_MEDIO_X, JAULA_MEDIO_Z, JAULA_ALTURA
    glColor3ub(*CONCRETO)
    _caja(-mx - 0.1, 0, -mz - 0.1, mx + 0.1, 0.15, mz + 0.1)

    # La roca del diamante
    _esfera(quadric, ROCA[0], 0.15, ROCA[1], (0.5, 0.8, 0.45), ROCA_COLOR)

    glColor3ub(*METAL_3D)
    # Barrotes: los de adelante y atrás recorren x; los de los lados recorren z
    n = int(2 * mx / SEPARACION_BARROTES)
    for i in range(n + 1):
        x = -mx + 2 * mx * i / n
        _barrote(quadric, x, mz)
        _barrote(quadric, x, -mz)
    n = int(2 * mz / SEPARACION_BARROTES)
    for i in range(1, n):
        z = -mz + 2 * mz * i / n
        _barrote(quadric, mx, z)
        _barrote(quadric, -mx, z)

    # Postes de las esquinas y marco de arriba (cajas finas)
    for x in (-mx, mx):
        for z in (-mz, mz):
            _caja(x - 0.08, 0, z - 0.08, x + 0.08, h, z + 0.08)
    g = 0.07
    _caja(-mx, h - g, mz - g, mx, h + g, mz + g)
    _caja(-mx, h - g, -mz - g, mx, h + g, -mz + g)
    _caja(-mx - g, h - g, -mz, -mx + g, h + g, mz)
    _caja(mx - g, h - g, -mz, mx + g, h + g, mz)


# ---------------------------------------------------------------- lo que se mueve

def _pose_tigre(t):
    """Dónde está el tigre y hacia dónde mira en el instante t.
    Ciclo: camina a la derecha, gira 180°, camina a la izquierda, gira 180° más.
    Devuelve (x, angulo_en_grados)."""
    ciclo = 2 * (SEGUNDOS_CAMINAR + SEGUNDOS_GIRO)
    u = t % ciclo
    if u < SEGUNDOS_CAMINAR:                                    # va hacia +x
        return -RECORRIDO + 2 * RECORRIDO * u / SEGUNDOS_CAMINAR, 0.0
    u -= SEGUNDOS_CAMINAR
    if u < SEGUNDOS_GIRO:                                       # gira en el extremo derecho
        return RECORRIDO, 180.0 * _suave(u / SEGUNDOS_GIRO)
    u -= SEGUNDOS_GIRO
    if u < SEGUNDOS_CAMINAR:                                    # va hacia -x
        return RECORRIDO - 2 * RECORRIDO * u / SEGUNDOS_CAMINAR, 180.0
    u -= SEGUNDOS_CAMINAR                                       # gira en el extremo izquierdo
    return -RECORRIDO, 180.0 + 180.0 * _suave(u / SEGUNDOS_GIRO)


def _suave(p):
    """Curva 0..1 que arranca y frena despacio (smoothstep)."""
    return p * p * (3 - 2 * p)


_cuadros_tigre = None      # {"caminar": [Malla...], "quieto": [...]} o {} si faltan


def _tigre_animado():
    """Cuadros del tigre animado (assets/modelos/tigre_anim), cargados una sola vez."""
    global _cuadros_tigre
    if _cuadros_tigre is None:
        carpeta = os.path.join(CARPETA_MODELOS, "tigre_anim")
        _cuadros_tigre = {}
        try:
            cuadros = {a: mesh.cargar_animacion(carpeta, "tigre_" + a) for a in ("caminar", "quieto")}
            if len(cuadros["caminar"]) == 8 and len(cuadros["quieto"]) == 6:
                _cuadros_tigre = cuadros
        except Exception:
            pass
    return _cuadros_tigre


def _dibujar_tigre(t, malla):
    """Transformaciones del curso: primero se traslada al punto del recorrido y luego
    se rota alrededor de y. OpenGL aplica al modelo la ÚLTIMA llamada primero:
    el tigre se gira en su origen y después se lleva a su lugar.
    Con el tigre animado: cuadros de 'caminar' al avanzar y de 'quieto' al girar."""
    x, angulo = _pose_tigre(t)
    cuadros = _tigre_animado()
    glPushMatrix()
    if cuadros:
        glTranslatef(x, 0.15, CARRIL_TIGRE)
        glRotatef(angulo, 0, 1, 0)
        if angulo in (0.0, 180.0):         # avanza: la zancada sigue a la distancia recorrida
            recorrido = t * 2 * RECORRIDO / SEGUNDOS_CAMINAR
            cuadros["caminar"][int(recorrido / 1.2 * 8) % 8].dibujar()   # 8 cuadros cada 1.2 m
        else:                              # gira en el extremo
            cuadros["quieto"][int(t * 6) % 6].dibujar()
    else:
        paso = abs(math.sin(t * 5.0))      # pequeño rebote al caminar
        glTranslatef(x, 0.15 + 0.03 * paso, CARRIL_TIGRE)
        glRotatef(angulo, 0, 1, 0)
        glRotatef(1.5 * math.sin(t * 10.0), 0, 0, 1)   # cabeceo leve
        glScalef(ESCALA_TIGRE, ESCALA_TIGRE, ESCALA_TIGRE)
        malla.dibujar()
    glPopMatrix()


def _dibujar_diamante(t, malla):
    """El diamante gira sobre la roca y brilla: se le suma emisión que late."""
    brillo = 0.45 + 0.35 * math.sin(t * 4.0)
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (brillo * 0.6, brillo * 0.8, brillo, 1.0))
    glPushMatrix()
    glTranslatef(ROCA[0], 0.98 + 0.05 * math.sin(t * 2.0), ROCA[1])
    glRotatef(t * 60.0, 0, 1, 0)
    glScalef(0.8, 0.8, 0.8)
    malla.dibujar()
    glPopMatrix()
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.0, 0.0, 0.0, 1.0))


def _destello(t, angulo_camara):
    """Halo del diamante: cuadros con mezcla aditiva que giran hacia la cámara (billboard)."""
    glDisable(GL_LIGHTING)
    glDepthMask(GL_FALSE)                  # el halo no tapa nada
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)      # aditivo: suma luz
    glPushMatrix()
    glTranslatef(ROCA[0], 1.1, ROCA[1])
    glRotatef(angulo_camara, 0, 1, 0)      # mismo giro que la cámara: el cuadro la mira
    pulso = 0.5 + 0.5 * math.sin(t * 4.0)
    for radio, alfa in ((0.55, 0.18), (0.3, 0.35)):
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(0.75, 0.9, 1.0, alfa * (0.6 + 0.4 * pulso))
        glVertex3f(0, 0, 0)
        glColor4f(0.75, 0.9, 1.0, 0.0)     # borde transparente: se desvanece
        for i in range(25):
            a = 2 * math.pi * i / 24
            glVertex3f(radio * math.cos(a), radio * math.sin(a), 0)
        glEnd()
    # Estrella de cuatro puntas que gira
    glRotatef(t * 40.0, 0, 0, 1)
    glColor4f(1.0, 1.0, 1.0, 0.5 * pulso)
    glBegin(GL_TRIANGLES)
    for k in range(4):
        a = math.pi / 2 * k
        largo = 0.45
        glVertex3f(0.04 * math.cos(a + math.pi / 2), 0.04 * math.sin(a + math.pi / 2), 0)
        glVertex3f(0.04 * math.cos(a - math.pi / 2), 0.04 * math.sin(a - math.pi / 2), 0)
        glVertex3f(largo * math.cos(a), largo * math.sin(a), 0)
    glEnd()
    glPopMatrix()
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_TRUE)
    glEnable(GL_LIGHTING)


def _dibujar_ladrones(modelos):
    """Los tres de pie fuera de la jaula, mirando hacia ella (-z), de espaldas a la cámara.
    Los modelos miran a +x; girar 90° en y los deja mirando a -z."""
    for ladron, (x, z) in zip(config.LADRONES, POSICIONES_LADRONES):
        glPushMatrix()
        glTranslatef(x, 0, z)
        # Cada uno un poco girado hacia el centro de la jaula
        glRotatef(90 - math.degrees(math.atan2(x, z)) * 0.6, 0, 1, 0)
        modelos[ladron["nombre"]].dibujar()
        glPopMatrix()


def _camara(t):
    """Travelling lento: la cámara va y viene en un arco alrededor de la jaula, sin dejar de
    mirarla, y se acerca un poco al principio. Devuelve el ángulo de giro (grados)."""
    angulo = 24.0 * math.sin(0.15 * t - 0.9)
    radio = 6.0 + 2.5 * max(0.0, 1 - t / 6.0)
    a = math.radians(angulo)
    ojo = (radio * math.sin(a), 2.4, radio * math.cos(a))
    gluLookAt(*ojo, 0.0, 0.6, 0.0, 0, 1, 0)
    return angulo, ojo


def _luz():
    """Iluminación fija (tema del curso): una luz DIRECCIONAL (w = 0) cálida, de atardecer.
    Se fija con la MODELVIEW en identidad, antes de gluLookAt: así la dirección está en
    coordenadas de la cámara y la luz llega siempre desde atrás de ella, un poco desde arriba.
    GL_COLOR_MATERIAL hace que glColor sea el color difuso y ambiente del material."""
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glLightfv(GL_LIGHT0, GL_POSITION, (0.35, 0.6, 1.0, 0.0))
    glLightfv(GL_LIGHT0, GL_DIFFUSE, LUZ_CALIDA)
    glLightfv(GL_LIGHT0, GL_AMBIENT, LUZ_AMBIENTE)
    glLightfv(GL_LIGHT0, GL_SPECULAR, (0.0, 0.0, 0.0, 1.0))
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (0.0, 0.0, 0.0, 1.0))
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glEnable(GL_NORMALIZE)      # glScalef deforma las normales; esto las vuelve a largo 1


def _escena_3d(t):
    """Todo lo 3D: cielo, escenario, jaula, tigre, diamante y ladrones."""
    r = _recursos
    canvas.modo_3d()
    glUseProgram(0)
    glClear(GL_DEPTH_BUFFER_BIT)
    _luz()
    angulo, ojo = _camara(t)

    # Cielo: sin luz ni profundidad, centrado en el ojo para que parezca infinito
    glDisable(GL_LIGHTING)
    glDisable(GL_DEPTH_TEST)
    glPushMatrix()
    glTranslatef(ojo[0], 0, ojo[2])
    glCallList(r["cielo"])
    glPopMatrix()
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)

    glCallList(r["escenario"])
    glCallList(r["jaula"])
    m = r["modelos"]
    _dibujar_tigre(t, m["tigre"])
    _dibujar_diamante(t, m["diamante"])
    _dibujar_ladrones(m)
    _destello(t, angulo)

    # Dejar el estado limpio para el resto del juego
    glDisable(GL_LIGHTING)
    glDisable(GL_LIGHT0)
    glDisable(GL_COLOR_MATERIAL)
    glDisable(GL_NORMALIZE)
    glDisable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, 0)
    glColor4f(1, 1, 1, 1)
    canvas.modo_2d()


def dibujar_zoo(t, version=None):
    """Dibuja toda la pantalla. t = segundos desde que se ganó.
    version: ya no se usa (quedó de la versión 2D)."""
    if not _cargar_recursos():
        _zoo_2d(t)
        return

    _escena_3d(t)

    # Encima, en 2D: el cintillo de noticias y el fundido desde negro
    if t >= INICIO_TITULAR:
        _titular()
    if t < FIN_FUNDIDO:
        draw.rect(0, 0, config.ANCHO, config.ALTO, (0, 0, 0), 1 - t / FIN_FUNDIDO)
