"""Demo de la escena final del zoológico.

    python -m demo.demo_zoo                              animación (R reinicia, Esc sale)
    python -m demo.demo_zoo --version moto               otra versión de la mentira
    python -m demo.demo_zoo --captura foto.png --t 6     guarda el segundo 6 y sale
"""
import argparse

import pygame

from game import config
from render import canvas, zoo


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--captura", help="ruta del PNG; dibuja un fotograma y sale")
    parser.add_argument("--t", type=float, default=0.0, help="segundo inicial de la escena")
    parser.add_argument("--version", choices=config.VERSIONES, default="helicoptero")
    args = parser.parse_args()

    canvas.iniciar_ventana()

    if args.captura:
        zoo.dibujar_zoo(args.t, args.version)
        canvas.capturar(args.captura)   # antes de flip()
        pygame.quit()
        return

    reloj = pygame.time.Clock()
    t = args.t
    abierto = True
    while abierto:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                abierto = False
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    abierto = False
                elif evento.key == pygame.K_r:
                    t = 0.0
        zoo.dibujar_zoo(t, args.version)
        pygame.display.flip()
        t += reloj.tick(config.FPS) / 1000   # tick devuelve milisegundos
    pygame.quit()


if __name__ == "__main__":
    main()
