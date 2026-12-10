"""Demo de texto y texturas.

    python -m demo.demo_texto                      ventana abierta
    python -m demo.demo_texto --captura foto.png   guarda un fotograma y sale
"""
import argparse
import os
import tempfile

import pygame

from game import config
from render import canvas, draw, text, textures

RUTA_JASON = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites", "jason.png")


def crear_png():
    """Genera un PNG de prueba con transparencia y devuelve su textura.
    La marca blanca va ARRIBA, para notar si sale volteada."""
    imagen = pygame.Surface((64, 64), pygame.SRCALPHA)   # fondo transparente
    pygame.draw.circle(imagen, config.TURQUESA, (32, 32), 28)
    pygame.draw.circle(imagen, (0, 0, 0, 0), (32, 32), 12)       # agujero
    pygame.draw.rect(imagen, config.BLANCO, (24, 6, 16, 10))     # marca de arriba
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = os.path.join(carpeta, "prueba.png")
        pygame.image.save(imagen, ruta)
        return textures.cargar(ruta)


def dibujar(prueba, jason, segundos):
    canvas.limpiar(config.FONDO)

    # No centrado: (x, y) es la esquina superior izquierda (punto rosa).
    text.escribir("¿Teléfono? Año, helicóptero", 40, 40, 48, config.BLANCO)
    draw.circulo(40, 40, 4, config.ROSA)

    # Centrado: (x, y) es el centro (las líneas rosas se cruzan ahí).
    centro_x = config.ANCHO / 2
    draw.rect(centro_x, 120, 1, 80, config.ROSA)
    draw.rect(centro_x - 340, 160, 680, 1, config.ROSA)
    text.escribir("¿Teléfono? Año, helicóptero", centro_x, 160, 56, config.AMARILLO, centrado=True)

    # Varios tamaños y colores.
    text.escribir("Pequeño: ¡Señal! áéíóú ÁÉÍÓÚ ñÑ ü", 40, 230, 24, config.TURQUESA)
    text.escribir("Mediano: Vehículo, Computadora", 40, 265, 36, config.ROSA)

    # Un texto que cambia, como el reloj del juego.
    text.escribir(f"Tiempo: {segundos:.1f}", 40, 310, 36, config.BLANCO)

    # PNG con transparencia: la franja amarilla se ve a través de los huecos.
    draw.rect(80, 450, 320, 40, config.AMARILLO)
    draw.sprite(prueba, 160, 470, 0, 128)
    draw.sprite(prueba, 320, 470, 90, 128)
    text.escribir("PNG a 0 y 90 grados", 240, 565, 28, config.BLANCO, centrado=True)

    # El sprite de Jason, si existe.
    if jason is not None:
        draw.rect(560, 450, 320, 40, config.PARED)
        draw.sprite(jason, 640, 470, 0, 128)
        draw.sprite(jason, 800, 470, 90, 128)
        text.escribir("jason.png a 0 y 90 grados", 720, 565, 28, config.BLANCO, centrado=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--captura", help="ruta del PNG; dibuja un fotograma y sale")
    args = parser.parse_args()

    canvas.iniciar_ventana()
    prueba = crear_png()
    jason = textures.cargar(RUTA_JASON) if os.path.exists(RUTA_JASON) else None

    if args.captura:
        dibujar(prueba, jason, 180.0)
        canvas.capturar(args.captura)   # antes de flip()
        pygame.quit()
        return

    reloj = pygame.time.Clock()
    abierto = True
    while abierto:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                abierto = False
        restante = max(0.0, config.TIEMPO_PARTIDA - pygame.time.get_ticks() / 1000)
        dibujar(prueba, jason, restante)
        pygame.display.flip()
        reloj.tick(config.FPS)
    pygame.quit()


if __name__ == "__main__":
    main()
