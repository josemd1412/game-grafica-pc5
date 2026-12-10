"""Demo de la barra de estado sobre el mapa.

    python -m demo.demo_hud                      ventana abierta
    python -m demo.demo_hud --captura foto.png   guarda un fotograma y sale

El estado es de ejemplo: Jason ya mintió y Lucia está en el vehículo,
con una versión elegida y la tecla E a medio mantener.
"""
import argparse

import pygame

from game import config, level, rules, thief
from render import canvas, draw, hud


def estado_de_ejemplo():
    """Devuelve (reglas, lucia) a mitad de una partida."""
    reglas = rules.Reglas()
    reglas.mentir("telefono", "moto")
    reglas.sospecha = 45.0
    reglas.tiempo = 107.0

    lucia = thief.crear_ladrones()[1]
    lucia.x, lucia.y = level.PUNTOS["vehiculo"]
    return reglas, lucia


def dibujar(reglas, ladron):
    canvas.limpiar(config.FONDO)
    draw.mapa()
    draw.circulo(ladron.x, ladron.y, config.RADIO_PERSONAJE, ladron.color)
    hud.dibujar_hud(reglas, ladron, mensaje="¡Se lo creyeron!", en_punto=True,
                    seleccion="moto", progreso=0.6)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--captura", help="ruta del PNG; dibuja un fotograma y sale")
    args = parser.parse_args()

    canvas.iniciar_ventana()
    reglas, ladron = estado_de_ejemplo()

    if args.captura:
        dibujar(reglas, ladron)
        canvas.capturar(args.captura)   # antes de flip()
        pygame.quit()
        return

    reloj = pygame.time.Clock()
    abierto = True
    while abierto:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                abierto = False
            elif evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                abierto = False
        dibujar(reglas, ladron)
        pygame.display.flip()
        reloj.tick(config.FPS)
    pygame.quit()


if __name__ == "__main__":
    main()
