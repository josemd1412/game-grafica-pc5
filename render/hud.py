"""Barra de estado. Solo lee el estado; no lo cambia."""


def dibujar_hud(reglas, ladron, mensaje="", en_punto=False, seleccion=None, progreso=0.0):
    """reglas: game.rules.Reglas.  ladron: el Ladron activo.
    mensaje: texto temporal para el jugador.
    en_punto: True si el ladrón está en SU punto de mentira (mostrar opciones Z/X/C y E).
    seleccion: versión elegida con Z/X/C para este intento, o None.
    progreso: de 0 a 1, cuánto lleva manteniendo E.
    La barra ocupa los config.ALTO_HUD píxeles de arriba. NO muestra reglas.version.
    """
    raise NotImplementedError
