"""Punto de entrada. Provisional: prueba la ventana 3D y el mouse (la tarea T07 lo completa)."""
import pygame

from game import config
from render import canvas


def main():
    canvas.iniciar_ventana()
    canvas.capturar_raton(True)
    reloj = pygame.time.Clock()
    while True:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT or (
                    evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE):
                pygame.quit()
                return
        pygame.mouse.get_rel()
        canvas.limpiar(config.FONDO)
        pygame.display.flip()
        reloj.tick(config.FPS)


if __name__ == "__main__":
    main()
