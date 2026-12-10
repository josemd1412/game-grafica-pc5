"""Tres Voces: abre la ventana, lee el teclado y ejecuta la escena actual.

    python main.py
"""
import pygame

import scenes
from game import config
from render import canvas, lights

PASO = 1 / 60   # la simulación siempre avanza en pasos de este tamaño

# Teclas que valen mientras estén apretadas
MANTENIDAS = {
    pygame.K_w: "arriba", pygame.K_UP: "arriba",
    pygame.K_s: "abajo", pygame.K_DOWN: "abajo",
    pygame.K_a: "izquierda", pygame.K_LEFT: "izquierda",
    pygame.K_d: "derecha", pygame.K_RIGHT: "derecha",
    pygame.K_e: "usar",
}

# Teclas que valen una sola vez por pulsación
PULSADAS = {
    pygame.K_1: "ladron_1", pygame.K_KP1: "ladron_1",
    pygame.K_2: "ladron_2", pygame.K_KP2: "ladron_2",
    pygame.K_3: "ladron_3", pygame.K_KP3: "ladron_3",
    pygame.K_z: "version_lancha",
    pygame.K_x: "version_moto",
    pygame.K_c: "version_helicoptero",
    pygame.K_r: "reiniciar",
    pygame.K_RETURN: "confirmar", pygame.K_KP_ENTER: "confirmar",
    pygame.K_ESCAPE: "salir",
}


def leer_teclado(pulsadas):
    """Añade a `pulsadas` las teclas recién apretadas y devuelve las mantenidas.
    Cerrar la ventana cuenta como "salir"."""
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            pulsadas.add("salir")
        elif evento.type == pygame.KEYDOWN and evento.key in PULSADAS:
            pulsadas.add(PULSADAS[evento.key])

    teclas = pygame.key.get_pressed()
    return {accion for tecla, accion in MANTENIDAS.items() if teclas[tecla]}


def simular(escena, mantenidas, pulsadas, acumulado):
    """Da todos los pasos fijos que quepan en `acumulado`.

    Las pulsaciones van solo en el primer paso y luego se borran. Si en este
    fotograma no cabe ningún paso, se quedan guardadas para el siguiente.
    Devuelve (escena, tiempo que sobró).
    """
    while acumulado >= PASO:
        escena = escena.actualizar(mantenidas | pulsadas, PASO)
        pulsadas.clear()
        acumulado -= PASO
    return escena, acumulado


def main():
    canvas.iniciar_ventana()
    lights.iniciar_luces()           # necesita la ventana ya abierta
    reloj = pygame.time.Clock()
    escena = scenes.EscenaTitulo()
    pulsadas = set()
    acumulado = 0.0

    while True:
        # Como máximo 0,25 s: si la ventana se congela, el juego no da un salto
        acumulado += min(reloj.tick(config.FPS) / 1000, 0.25)
        mantenidas = leer_teclado(pulsadas)
        if "salir" in pulsadas:
            break
        escena, acumulado = simular(escena, mantenidas, pulsadas, acumulado)
        escena.dibujar()
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
