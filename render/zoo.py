"""Escena final: el zoológico con un solo tigre.

Todo se dibuja con rectángulos, círculos y triangle fan. Se pinta de atrás
hacia adelante: cielo, suelo, jaula por dentro, tigre, dinero, barrotes,
ladrones, titular y, al final, el velo oscuro del fundido.
"""
import math
import os

from game import config, transforms
from render import draw, text, textures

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


def _titular(version):
    """Cintillo de noticiero en la parte de abajo."""
    centro = config.ANCHO / 2
    lugar = config.NOMBRES_VERSION[version]

    # Etiqueta roja
    draw.rect(20, 474, 230, 30, config.ROJO_ALERTA)
    text.escribir("ÚLTIMA HORA", 135, 489, 28, config.BLANCO, centrado=True)

    # Franja blanca con la noticia
    draw.rect(20, 504, config.ANCHO - 40, 50, config.BLANCO)
    text.escribir(f"Policía aún busca a los ladrones que huyeron en {lugar}",
                  centro, 529, 36, config.NEGRO, centrado=True)

    # Franja oscura con el refrán
    draw.rect(20, 554, config.ANCHO - 40, 42, config.FONDO)
    text.escribir("Tres personas hacen un tigre. Aquí solo hay uno.",
                  centro, 575, 34, config.AMARILLO, centrado=True)

    text.escribir("Presiona R para jugar de nuevo", centro, 619, 28, config.BLANCO,
                  centrado=True)


def dibujar_zoo(t, version):
    """Dibuja toda la pantalla. t = segundos desde que se ganó.
    version: "lancha" | "moto" | "helicoptero"."""
    _paisaje()

    if t >= FIN_FUNDIDO:
        _jaula_fondo()
        _tigre(t)
        _dinero()
        _jaula_frente()
        _ladrones()

    if t >= INICIO_TITULAR:
        _titular(version)

    # Fundido: un velo oscuro que se vuelve transparente en 2 segundos
    if t < FIN_FUNDIDO:
        draw.rect(0, 0, config.ANCHO, config.ALTO, config.FONDO, 1 - t / FIN_FUNDIDO)
