"""Mapa, paredes y colisiones. No importa pygame ni OpenGL.

MAPA: FILAS cadenas de COLUMNAS caracteres.
    '#' pared      '.' piso del banco      ',' calle
Las 2 primeras filas son pared porque la barra de estado las tapa.
Todas las posiciones son (x, y) en píxeles, con (0, 0) arriba a la izquierda.
"""
import math

from game import config

# Banco: bóveda (arriba izquierda, inicio), sala de computadoras (arriba derecha),
# oficina con el teléfono (abajo izquierda) y un salón central con pilares.
# Debajo del muro de la fila 14 está la calle, con la salida a la izquierda.
MAPA = [
    "##############################",  # 0  (bajo la barra de estado)
    "##############################",  # 1  (bajo la barra de estado)
    "#.......#............#.......#",  # 2  bóveda | salón | computadoras
    "#.......#............#.......#",  # 3
    "#.......#............#.......#",  # 4
    "#.......#............#.......#",  # 5
    "####..###............###..####",  # 6  puertas de bóveda y computadoras
    "#............####............#",  # 7  pasillo y pilar central
    "#............####............#",  # 8
    "#########....####....#...##..#",  # 9  techo de la oficina
    "#.......#............#...##..#",  # 10
    "#....................#...##..#",  # 11 puerta de la oficina
    "#............................#",  # 12
    "#.......#....................#",  # 13
    "###..#####..#######..#########",  # 14 puertas a la calle
    "#,,,,,,,,,,,,,,,,,,,,,,,,,,,,#",  # 15
    "#,,,,,,,,,,,,,,,,,,,,,,,,,,,,#",  # 16
    "#,,,,,,##,,,,,,,,,,,,,,,,##,,#",  # 17 coches estacionados (sirven de escondite)
    "#,,,,,,,,,,,,,,,,,,,,,,,,,,,,#",  # 18
    "##############################",  # 19
]


def _centro(columna, fila):
    """Centro en píxeles de una casilla."""
    mitad = config.CASILLA // 2
    return (columna * config.CASILLA + mitad, fila * config.CASILLA + mitad)


# fuente -> (x, y): "telefono", "vehiculo", "computadora"
PUNTOS = {
    "telefono": _centro(2, 11),      # en la oficina
    "vehiculo": _centro(16, 18),     # en la calle, junto a la patrulla
    "computadora": _centro(27, 3),   # al fondo del banco
}

# nombre del ladrón -> (x, y). Los tres empiezan escondidos en la bóveda.
INICIOS = {
    "jason": _centro(2, 3),
    "lucia": _centro(4, 3),
    "cj": _centro(6, 3),
}

# 3 rutas de policía; cada una es una lista de (x, y) que se recorre en ciclo.
# Cada ruta vigila un solo punto de mentira, así el jugador puede aprender su
# ritmo: lo ven unos 2,7 s y luego quedan al menos 6 s libres para mentir.
# Hay una prueba (tests/test_level.py) que revisa esos tiempos.
RUTAS = [
    # salón y oficina: baja por el salón y entra a la oficina mirando al teléfono
    [_centro(12, 12), _centro(12, 6), _centro(12, 11), _centro(2, 11),
     _centro(4, 12)],
    # ala derecha: sube a la sala de computadoras y la cruza mirando a la computadora
    [_centro(23, 12), _centro(23, 7), _centro(24, 7), _centro(24, 5),
     _centro(22, 5), _centro(22, 3), _centro(27, 3), _centro(25, 5),
     _centro(25, 7), _centro(23, 8)],
    # calle: va y vuelve; de ida pasa por encima del punto del vehículo
    [_centro(11, 18), _centro(20, 18), _centro(20, 15), _centro(11, 15)],
]

SALIDA = _centro(2, 17)  # centro de la salida, en la calle

# luces de patrulla, en la calle
SIRENAS = [_centro(10, 18), _centro(21, 18)]

ALCANCE_PUNTO = 32    # distancia máxima para usar un punto de mentira
ALCANCE_SALIDA = 32   # distancia máxima para contar como "en la salida"
PASO_VISTA = 4        # separación entre muestras de la línea de vista


def es_pared(x, y):
    """True si el píxel (x, y) cae en una pared o fuera del mapa."""
    columna = int(x // config.CASILLA)
    fila = int(y // config.CASILLA)
    if not (0 <= columna < config.COLUMNAS and 0 <= fila < config.FILAS):
        return True
    return MAPA[fila][columna] == "#"


def choca(x, y, radio):
    """True si un círculo de ese radio con centro en (x, y) toca una pared."""
    lado = config.CASILLA
    # Solo se revisan las casillas que cubre el cuadrado que rodea al círculo.
    for fila in range(int((y - radio) // lado), int((y + radio) // lado) + 1):
        for columna in range(int((x - radio) // lado), int((x + radio) // lado) + 1):
            if not es_pared(columna * lado, fila * lado):
                continue
            # Punto de la casilla más cercano al centro del círculo
            cx = min(max(x, columna * lado), (columna + 1) * lado)
            cy = min(max(y, fila * lado), (fila + 1) * lado)
            if math.hypot(x - cx, y - cy) < radio:
                return True
    return False


def punto_en(x, y):
    """Devuelve la fuente cuyo punto de mentira está al alcance, o None."""
    for fuente, (px, py) in PUNTOS.items():
        if math.hypot(x - px, y - py) <= ALCANCE_PUNTO:
            return fuente
    return None


def en_salida(x, y):
    """True si (x, y) está sobre la salida."""
    return math.hypot(x - SALIDA[0], y - SALIDA[1]) <= ALCANCE_SALIDA


def hay_linea_de_vista(origen, destino):
    """True si no hay ninguna pared entre los dos puntos."""
    x0, y0 = origen
    x1, y1 = destino
    pasos = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / PASO_VISTA))
    for i in range(pasos + 1):
        t = i / pasos
        if es_pared(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t):
            return False
    return True
