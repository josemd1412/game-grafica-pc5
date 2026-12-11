"""HUD en 2D. Se llama después de canvas.modo_2d(). Solo lee el estado."""


def dibujar_hud(reglas, jugador, policias, mensaje="", dano=0.0, cerca_botin=False):
    """mensaje: texto temporal. dano: 0 a 1, intensidad del borde rojo al recibir un disparo.
    cerca_botin: mostrar "E: tomar el dinero".
    Muestra mira, balas, vida, ladrón actual, ladrones restantes, tiempo, objetivo y minimapa."""
    raise NotImplementedError
