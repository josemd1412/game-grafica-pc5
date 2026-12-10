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
        self.creencia = 0
        self.sospecha = 0.0
        self.tiempo = config.TIEMPO_PARTIDA
        self.estado = "jugando"
        self.motivo = ""
        self.version = None
        self.fuentes_usadas = set()
        self.a_salvo = set()

    def mentir(self, fuente, version):
        """Cuenta una mentira y devuelve el mensaje corto en español para la pantalla.

        El mensaje explica qué pasó y NO revela cuál era la versión correcta.
        """
        if self.estado != "jugando":
            return "La partida ya terminó."

        # 1. Fuente repetida
        if fuente in self.fuentes_usadas:
            self._cambiar_sospecha(config.CASTIGO_REPETIR)
            return "Ya usaste esa fuente. ¡Sospechan!"

        # 2. Versión distinta a la primera (la fuente no queda usada)
        if self.version is not None and version != self.version:
            self._cambiar_sospecha(config.CASTIGO_CONTRADECIR)
            return "Las historias no coinciden. ¡Sospechan!"

        # 3. Mentira creída; si es la primera, fija la versión
        self.version = version
        self.fuentes_usadas.add(fuente)
        self.creencia += 1
        return "¡Se lo creyeron!"

    def actualizar(self, dt, visto):
        """Avanza dt segundos. visto = True si algún policía ve al ladrón activo."""
        if self.estado != "jugando":
            return

        # El tiempo corre y nunca baja de 0
        self.tiempo = max(0.0, self.tiempo - dt)

        # La sospecha sube si te ven y baja poco a poco si no
        if visto:
            self._cambiar_sospecha(config.SOSPECHA_POR_SEGUNDO_VISTO * dt)
        else:
            self._cambiar_sospecha(-config.SOSPECHA_BAJA_POR_SEGUNDO * dt)

        # Si la sospecha ya causó la derrota, se conserva ese motivo
        if self.estado == "jugando" and self.tiempo == 0:
            self._perder("Se acabó el tiempo.")

    def escapar(self, ladron):
        """El ladrón llegó a la salida. Solo cuenta con creencia 3. Con los tres, se gana."""
        # Hace falta una creencia por cada fuente (3)
        if self.estado != "jugando" or self.creencia < len(config.SEGUNDOS_PARA_MENTIR):
            return

        # a_salvo es un conjunto: el mismo ladrón no cuenta dos veces
        self.a_salvo.add(ladron)
        if len(self.a_salvo) == len(config.LADRONES):
            self.estado = "ganado"

    def _cambiar_sospecha(self, cantidad):
        """Suma (o resta) sospecha, la deja entre 0 y el máximo y revisa la derrota."""
        nueva = self.sospecha + cantidad
        self.sospecha = max(0.0, min(config.SOSPECHA_MAXIMA, nueva))
        if self.sospecha >= config.SOSPECHA_MAXIMA:
            self._perder("La policía sospechó demasiado y te descubrió.")

    def _perder(self, motivo):
        """Termina la partida con derrota y guarda el porqué."""
        self.estado = "perdido"
        self.motivo = motivo
