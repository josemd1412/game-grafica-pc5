"""Demo de las formas básicas.

    python -m demo.demo_dibujo                      ventana abierta
    python -m demo.demo_dibujo --captura foto.png   guarda un fotograma y sale
"""
import argparse
import math

import pygame
from OpenGL.GL import *

from game import config
from render import canvas, draw


def crear_textura():
    """Genera una textura de prueba: un personaje visto desde arriba, mirando
    a la derecha. La marca blanca va ARRIBA, para notar si sale volteada."""
    imagen = pygame.Surface((64, 64), pygame.SRCALPHA)   # fondo transparente
    pygame.draw.circle(imagen, config.TURQUESA, (32, 32), 24)
    pygame.draw.circle(imagen, config.BLANCO, (32, 32), 24, 3)
    # Flecha que apunta a la derecha.
    pygame.draw.polygon(imagen, config.NEGRO, [(54, 32), (34, 20), (34, 44)])
    # Marca de la parte de arriba.
    pygame.draw.rect(imagen, config.BLANCO, (22, 12, 12, 8))

    # Se sube a OpenGL como en la semana 12 (el 1 voltea las filas).
    datos = pygame.image.tostring(imagen, "RGBA", 1)
    textura = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, textura)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, 64, 64, 0, GL_RGBA, GL_UNSIGNED_BYTE, datos)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    return textura


def cono(x, y, mirada, radio, apertura, rayos):
    """Vértices de un cono: el centro y las puntas de cada rayo (sin paredes)."""
    vertices = [(x, y)]
    for i in range(rayos):
        angulo = math.radians(mirada - apertura / 2 + apertura * i / (rayos - 1))
        vertices.append((x + radio * math.cos(angulo), y + radio * math.sin(angulo)))
    return vertices


def dibujar(textura):
    canvas.limpiar(config.FONDO)
    draw.mapa()

    # Rectángulos: uno opaco y otro semitransparente encima.
    draw.rect(96, 128, 120, 70, config.AMARILLO)
    draw.rect(160, 165, 120, 70, config.ROSA, 0.6)

    # Círculo.
    draw.circulo(420, 180, 45, config.TURQUESA)

    # Cono de visión semitransparente de un "policía" que mira a la derecha.
    vertices = cono(590, 230, 20, config.CONO_RADIO, config.CONO_ANGULO, config.CONO_RAYOS)
    draw.abanico(vertices, config.AZUL_POLICIA, 0.4)
    draw.circulo(590, 230, config.RADIO_PERSONAJE, config.AZUL_POLICIA)

    # El mismo sprite a 0, 90, 180 y 270 grados.
    for i, angulo in enumerate((0, 90, 180, 270)):
        draw.sprite(textura, 240 + i * 160, 420, angulo, 96)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--captura", help="ruta del PNG; dibuja un fotograma y sale")
    args = parser.parse_args()

    canvas.iniciar_ventana()
    textura = crear_textura()

    if args.captura:
        dibujar(textura)
        canvas.capturar(args.captura)   # antes de flip()
        pygame.quit()
        return

    reloj = pygame.time.Clock()
    abierto = True
    while abierto:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                abierto = False
        dibujar(textura)
        pygame.display.flip()
        reloj.tick(config.FPS)
    pygame.quit()


if __name__ == "__main__":
    main()
