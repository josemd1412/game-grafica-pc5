"""Demo de la luz de sirena.

    python -m demo.demo_sirena                               ventana animada
    python -m demo.demo_sirena --captura foto.png --t 0.5    guarda ese instante y sale

En t = 0 la luz es azul y en t = 0.5 es roja.
"""
import argparse

import pygame

from game import config, level
from render import canvas, draw, lights


def dibujar(t):
    """Un fotograma: el mapa y, encima, las dos sirenas en el instante t."""
    canvas.limpiar(config.FONDO)
    draw.mapa()
    for x, y in level.SIRENAS:
        lights.dibujar_sirena(x, y, t)
        # Un punto blanco marca dónde está la lámpara; además comprueba que
        # después de la luz se puede seguir dibujando con normalidad.
        draw.circulo(x, y, 5, config.BLANCO)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--captura", help="ruta del PNG; dibuja un fotograma y sale")
    parser.add_argument("--t", type=float, default=0.0, help="instante en segundos para la captura")
    args = parser.parse_args()

    canvas.iniciar_ventana()
    lights.iniciar_luces()
    print("Sirena dibujada con:", "shader" if lights.usa_shader() else "respaldo sin shader")

    if args.captura:
        dibujar(args.t)
        canvas.capturar(args.captura)   # antes de flip()
        pygame.quit()
        return

    reloj = pygame.time.Clock()
    abierto = True
    while abierto:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                abierto = False
        dibujar(pygame.time.get_ticks() / 1000)
        pygame.display.flip()
        reloj.tick(config.FPS)
    pygame.quit()


if __name__ == "__main__":
    main()
