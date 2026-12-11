"""HUD en 2D. Se llama después de canvas.modo_2d(). Solo lee el estado."""
import math
import time

from game import config, level
from render import draw, text

# Minimapa: píxeles por casilla y margen con el borde de la ventana
ESCALA_MAPA = 8
MARGEN = 14


def _sombra(texto, x, y, tam, color, centrado=False):
    """Texto con una sombra negra para que se lea sobre cualquier fondo."""
    text.escribir(texto, x + 2, y + 2, tam, config.NEGRO, centrado)
    text.escribir(texto, x, y, tam, color, centrado)


def _mira():
    """Cruz en el centro de la pantalla, con un hueco en medio."""
    cx, cy = config.ANCHO / 2, config.ALTO / 2
    for dx, dy, ancho, alto in ((-14, -1, 9, 2), (5, -1, 9, 2), (-1, -14, 2, 9), (-1, 5, 2, 9)):
        draw.rect(cx + dx - 1, cy + dy - 1, ancho + 2, alto + 2, config.NEGRO, 0.6)  # contorno
        draw.rect(cx + dx, cy + dy, ancho, alto, config.BLANCO)
    draw.circulo(cx, cy, 2, config.ROJO_ALERTA)


def _borde_dano(dano):
    """Marco rojo en los cuatro bordes; más grueso y opaco cuanto mayor es el daño."""
    if dano <= 0:
        return
    dano = min(dano, 1.0)
    grosor = 12 + 40 * dano
    alfa = 0.75 * dano
    w, h = config.ANCHO, config.ALTO
    draw.rect(0, 0, w, grosor, config.ROJO_ALERTA, alfa)
    draw.rect(0, h - grosor, w, grosor, config.ROJO_ALERTA, alfa)
    draw.rect(0, grosor, grosor, h - 2 * grosor, config.ROJO_ALERTA, alfa)
    draw.rect(w - grosor, grosor, grosor, h - 2 * grosor, config.ROJO_ALERTA, alfa)


def _vida_y_ladron(reglas):
    """Abajo a la izquierda: nombre del ladrón actual y sus bloques de vida."""
    ladron = config.LADRONES[reglas.ladron]
    x, y = MARGEN, config.ALTO - 90
    draw.rect(x, y, 230, 76, config.NEGRO, 0.55)
    draw.rect(x, y, 6, 76, ladron["color"])          # franja con el color del ladrón
    _sombra(ladron["titulo"].upper(), x + 18, y + 8, 30, ladron["color"])
    for i in range(config.VIDA_LADRON):
        lleno = i < reglas.vida
        draw.rect(x + 18 + i * 44, y + 42, 38, 22, config.ROJO_ALERTA if lleno else config.PARED,
                  1.0 if lleno else 0.5)


def _balas(reglas):
    """Abajo a la derecha: un icono por bala (vacío si ya se gastó)."""
    ancho = 64 * config.BALAS_POR_LADRON + 20
    x0 = config.ANCHO - ancho - MARGEN
    y0 = config.ALTO - 90
    draw.rect(x0, y0, ancho, 76, config.NEGRO, 0.55)
    for i in range(config.BALAS_POR_LADRON):
        x = x0 + 16 + i * 64
        if i < reglas.balas:
            draw.rect(x + 6, y0 + 22, 22, 36, config.AMARILLO)    # casquillo
            draw.circulo(x + 17, y0 + 22, 11, config.NARANJA_TIGRE)  # punta
            draw.rect(x + 6, y0 + 52, 22, 6, config.BLANCO, 0.5)
        else:
            draw.rect(x + 6, y0 + 22, 22, 36, config.PARED, 0.5)
            draw.circulo(x + 17, y0 + 22, 11, config.PARED, 0.5)
    if reglas.balas <= 0:
        # Parpadea para llamar la atención
        if int(time.time() * 3) % 2 == 0:
            _sombra("SIN BALAS: ¡corre!", config.ANCHO - MARGEN - 150, y0 - 28, 30,
                    config.ROJO_ALERTA, True)


def _tiempo_y_ladrones(reglas):
    """Arriba a la izquierda: tiempo m:ss y ladrones que quedan."""
    segundos = max(0, int(math.ceil(reglas.tiempo)))
    texto = "%d:%02d" % (segundos // 60, segundos % 60)
    urgente = reglas.tiempo <= 30
    draw.rect(MARGEN, MARGEN, 150, 78, config.NEGRO, 0.55)
    _sombra(texto, MARGEN + 12, MARGEN + 6, 52, config.ROJO_ALERTA if urgente else config.BLANCO)
    _sombra("Ladrones: %d" % reglas.ladrones_restantes, MARGEN + 12, MARGEN + 52, 24,
            config.AMARILLO)


def _objetivo(reglas):
    """Arriba al centro: qué hay que hacer ahora, en grande."""
    if getattr(reglas, "escenario", "banco") == "zoo":
        texto, color = "3. ¡Escapa del zoológico!", config.NARANJA_TIGRE
    elif reglas.tiene_botin:
        texto, color = "2. ¡Corre al portón del zoológico!", config.TURQUESA
    else:
        texto, color = "1. Toma el diamante de la bóveda", config.AMARILLO
    cx = config.ANCHO / 2 - 40
    draw.rect(cx - 220, MARGEN, 440, 44, config.NEGRO, 0.6)
    _sombra(texto, cx, MARGEN + 22, 34, color, True)


def _minimapa(reglas, jugador, policias):
    """Arriba a la derecha: paredes, jugador, policías y objetivo parpadeando."""
    e = min(ESCALA_MAPA, 200 / level.FILAS)     # el mapa completo tiene 39 filas: máx. ~200 px
    ancho, alto = level.COLUMNAS * e, level.FILAS * e
    x0, y0 = config.ANCHO - ancho - MARGEN, MARGEN
    px_por_metro = e / config.CASILLA

    draw.rect(x0 - 3, y0 - 3, ancho + 6, alto + 6, config.NEGRO, 0.75)
    for fila, linea in enumerate(level.MAPA):
        for col, simbolo in enumerate(linea):
            if simbolo == "#":
                draw.rect(x0 + col * e, y0 + fila * e, e, e, config.PARED)
            elif simbolo == "P" and not level.porton_abierto:     # portón cerrado
                draw.rect(x0 + col * e, y0 + fila * e, e, e, config.NARANJA_TIGRE)

    def a_pantalla(x, z):
        """Metros del mundo a píxeles del minimapa."""
        return x0 + x * px_por_metro, y0 + z * px_por_metro

    # Objetivo actual: círculo que parpadea y letra
    if not reglas.tiene_botin and level.BOTIN is not None:
        meta, nombre = level.BOTIN, "DIAMANTE"
    elif level.ESCENARIO == "completo" and not level.en_zoo(jugador.z):
        meta, nombre = level.ENTRADA_ZOO, "ZOOLÓGICO"
    elif level.ESCENARIO == "banco":
        meta, nombre = level.SALIDA, "FURGONETA"
    else:
        meta, nombre = level.SALIDA, "SALIDA"
    if int(time.time() * 2) % 2 == 0:
        mx, my = a_pantalla(*meta)
        draw.circulo(mx, my, 7, config.AMARILLO if not reglas.tiene_botin else config.TURQUESA)

    # Policías vivos
    for p in policias:
        if p.vivo:
            px, py = a_pantalla(p.x, p.z)
            draw.circulo(px, py, 3.5, config.ROJO_ALERTA if p.alerta else config.AZUL_POLICIA)

    # Jugador: punto blanco y triángulo que apunta hacia donde mira
    jx, jy = a_pantalla(jugador.x, jugador.z)
    rad = math.radians(jugador.yaw)
    dx, dy = math.cos(rad), math.sin(rad)          # yaw 90 = +z = hacia abajo en pantalla
    punta = (jx + dx * 10, jy + dy * 10)
    izq = (jx - dy * 4 - dx * 3, jy + dx * 4 - dy * 3)
    der = (jx + dy * 4 - dx * 3, jy - dx * 4 - dy * 3)
    draw.abanico([punta, izq, der], config.BLANCO)

    # Etiqueta del objetivo bajo el minimapa
    _sombra(nombre, x0 + ancho / 2, y0 + alto + 14, 22, config.AMARILLO, True)


def dibujar_hud(reglas, jugador, policias, mensaje="", dano=0.0, cerca_botin=False):
    """mensaje: texto temporal. dano: 0 a 1, intensidad del borde rojo al recibir un disparo.
    cerca_botin: mostrar "E: tomar el diamante".
    Muestra mira, balas, vida, ladrón actual, ladrones restantes, tiempo, objetivo y minimapa."""
    _borde_dano(dano)
    _mira()
    _tiempo_y_ladrones(reglas)
    _objetivo(reglas)
    _minimapa(reglas, jugador, policias)
    _vida_y_ladron(reglas)
    _balas(reglas)

    # Avisos al centro, bajo la mira
    y = config.ALTO / 2 + 50
    if cerca_botin and not reglas.tiene_botin:
        draw.rect(config.ANCHO / 2 - 150, y - 20, 300, 40, config.NEGRO, 0.6)
        _sombra("E: tomar el diamante", config.ANCHO / 2, y, 32, config.AMARILLO, True)
        y += 50
    if mensaje:
        _sombra(mensaje, config.ANCHO / 2, y, 34, config.BLANCO, True)
