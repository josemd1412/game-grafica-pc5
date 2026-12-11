"""Policías 3D hechos con cubos y la pistola en primera persona."""


def dibujar_policia(policia, t):
    """En el mundo (cámara ya aplicada). Pies en (policia.x, 0, policia.z), mirando a
    policia.yaw; altura config.ALTURA_POLICIA, cabeza desde config.ALTURA_CABEZA.
    Camina si vive y no está en alerta; fogonazo si policia.destello > 0;
    si no vive, cae según policia.tiempo_caido y a los 2 s deja de dibujarse."""
    raise NotImplementedError


def dibujar_pistola(retroceso, color, caminando_t=0.0):
    """La pistola y la mano abajo a la derecha, fija a la cámara. Llamar después de
    dibujar el mundo; limpia la profundidad y usa su propia MODELVIEW (la restaura).
    retroceso: 0 a 1 (1 = acaba de disparar, con fogonazo). color: de la manga del ladrón."""
    raise NotImplementedError
