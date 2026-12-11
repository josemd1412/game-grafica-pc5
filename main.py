"""Tres Balas: abre la ventana, lee teclado y mouse, y ejecuta la escena actual.

    python main.py
"""
import os

import pygame

import scenes
from game import config
from render import canvas, world

PASO = 1 / 60          # la simulación siempre avanza en pasos de este tamaño
MAXIMO_FOTOGRAMA = 0.25  # si la ventana se congela, el juego no da un salto enorme

# Teclas que valen mientras estén apretadas
MANTENIDAS = {
    pygame.K_w: "adelante", pygame.K_UP: "adelante",
    pygame.K_s: "atras", pygame.K_DOWN: "atras",
    pygame.K_a: "izquierda",
    pygame.K_d: "derecha",
    # Las flechas laterales giran: sirven aunque el mouse no funcione
    pygame.K_LEFT: "girar_izquierda",
    pygame.K_RIGHT: "girar_derecha",
}

# Teclas que valen una sola vez por pulsación
PULSADAS = {
    pygame.K_e: "tomar",
    pygame.K_RETURN: "confirmar", pygame.K_KP_ENTER: "confirmar",
    pygame.K_r: "reiniciar",
    pygame.K_ESCAPE: "salir",
    pygame.K_m: "musica",
    pygame.K_SPACE: "saltar",
}


# Movimiento del mouse sumado desde los eventos (se lee y se pone a cero en cada fotograma)
movimiento_raton = [0, 0]


def leer_entrada(pulsadas):
    """Añade a `pulsadas` las teclas y clics recién hechos y devuelve las teclas
    mantenidas. Cerrar la ventana cuenta como "salir"."""
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            pulsadas.add("salir")
        elif evento.type == pygame.MOUSEMOTION:
            # Con el modo relativo, rel es cuánto se movió el mouse (aunque esté en el borde)
            movimiento_raton[0] += evento.rel[0]
            movimiento_raton[1] += evento.rel[1]
        elif evento.type in (pygame.WINDOWFOCUSGAINED, pygame.WINDOWENTER):
            pulsadas.add("recapturar")    # la ventana volvió: hay que bloquear el mouse otra vez
        elif evento.type == pygame.KEYDOWN and evento.key in PULSADAS:
            pulsadas.add(PULSADAS[evento.key])
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            pulsadas.add("disparar")      # un disparo por clic

    teclas = pygame.key.get_pressed()
    mantenidas = {accion for tecla, accion in MANTENIDAS.items() if teclas[tecla]}
    if pygame.mouse.get_pressed()[2]:
        mantenidas.add("apuntar")         # clic derecho mantenido: apuntar, como en GTA
    return mantenidas


def simular(escena, mantenidas, pulsadas, raton, acumulado):
    """Da todos los pasos fijos que quepan en `acumulado`.

    Las pulsaciones y el movimiento del mouse van solo en el primer paso y luego
    se borran. Si en este fotograma no cabe ningún paso, se quedan guardados
    para el siguiente. Devuelve (escena, raton que sobró, tiempo que sobró).
    """
    while acumulado >= PASO:
        acciones = scenes.Acciones(mantenidas | pulsadas, raton)
        escena = escena.actualizar(acciones, PASO)
        pulsadas.clear()
        raton = (0, 0)
        acumulado -= PASO
    return escena, raton, acumulado


MUSICA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "audio", "musica.mp3")
VOLUMEN = 0.45


def iniciar_musica():
    """Música de fondo en bucle. Si la computadora no tiene audio, el juego sigue sin ella."""
    try:
        pygame.mixer.init()
        pygame.mixer.music.load(MUSICA)
        pygame.mixer.music.set_volume(VOLUMEN)
        pygame.mixer.music.play(-1)          # -1: se repite sin fin
        return True
    except (pygame.error, FileNotFoundError) as error:
        print("Sin música:", error)
        return False


def alternar_musica():
    """La tecla M silencia o vuelve a encender la música."""
    if not pygame.mixer.get_init():
        return
    if pygame.mixer.music.get_volume() > 0:
        pygame.mixer.music.set_volume(0)
    else:
        pygame.mixer.music.set_volume(VOLUMEN)


def main():
    canvas.iniciar_ventana()
    iniciar_musica()
    world.iniciar()                  # texturas, shader y display lists (necesita la ventana)
    reloj = pygame.time.Clock()
    escena = scenes.EscenaTitulo()
    capturado = False
    pulsadas = set()
    raton = (0, 0)
    acumulado = 0.0

    while True:
        acumulado += min(reloj.tick(config.FPS) / 1000, MAXIMO_FOTOGRAMA)
        mantenidas = leer_entrada(pulsadas)
        if "musica" in pulsadas:
            alternar_musica()
            pulsadas.discard("musica")
        if "salir" in pulsadas:
            # En plena partida, Esc pide confirmación; en los menús sale directo
            if not hasattr(escena, "quiere_salir") or escena.quiere_salir():
                break
            pulsadas.discard("salir")

        if "recapturar" in pulsadas:
            pulsadas.discard("recapturar")
            if capturado:
                canvas.capturar_raton(True)

        # Movimiento del mouse desde el fotograma anterior (solo cuenta si está capturado)
        dx, dy = movimiento_raton
        movimiento_raton[0] = movimiento_raton[1] = 0
        if capturado:
            raton = (raton[0] + dx, raton[1] + dy)

        escena, raton, acumulado = simular(escena, mantenidas, pulsadas, raton, acumulado)

        # El mouse se encierra solo durante el juego
        if escena.captura_raton != capturado:
            capturado = escena.captura_raton
            canvas.capturar_raton(capturado)
            raton = (0, 0)

        escena.dibujar()
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
