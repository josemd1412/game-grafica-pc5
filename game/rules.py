"""Reglas del juego: creencia, sospecha, tiempo, victoria y derrota.

No importa pygame ni OpenGL. Los números salen de game/config.py.
"""
from game import config


class Reglas:
    """Estado de una partida.

    creencia: int de 0 a 3
    sospecha: float de 0 a 100
    tiempo: float, segundos restantes
    estado: "jugando" | "ganado" | "perdido"
    motivo: str, por qué se perdió ("" si no se ha perdido)
    version: None hasta la primera mentira; luego "lancha" | "moto" | "helicoptero"
    fuentes_usadas: set de "telefono" | "vehiculo" | "computadora"
    a_salvo: set de "jason" | "lucia" | "cj"

    Al contar una mentira, en este orden:
      1. fuente ya usada      -> sospecha +CASTIGO_REPETIR
      2. versión distinta     -> sospecha +CASTIGO_CONTRADECIR (la fuente no queda usada)
      3. si no                -> creencia +1 (la primera mentira fija la versión)
    Cuando la partida terminó, ningún método cambia nada.
    """

    def __init__(self):
        raise NotImplementedError

    def mentir(self, fuente, version):
        """Cuenta una mentira y devuelve el mensaje corto en español para la pantalla.

        El mensaje explica qué pasó y NO revela cuál era la versión correcta.
        """
        raise NotImplementedError

    def actualizar(self, dt, visto):
        """Avanza dt segundos. visto = True si algún policía ve al ladrón activo."""
        raise NotImplementedError

    def escapar(self, ladron):
        """El ladrón llegó a la salida. Solo cuenta con creencia 3. Con los tres, se gana."""
        raise NotImplementedError
