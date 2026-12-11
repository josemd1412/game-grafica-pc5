"""El escenario 3D: cielo, piso, paredes, dinero, furgoneta y sirenas."""


def iniciar():
    """Crea texturas, shader y display lists. Llamar una vez, con la ventana abierta."""
    raise NotImplementedError


def dibujar(t, tiene_botin):
    """Dibuja el mundo. Se llama con canvas.modo_3d() y la cámara ya aplicada.
    t = segundos. Si tiene_botin, el dinero ya no está y hay alarma."""
    raise NotImplementedError
