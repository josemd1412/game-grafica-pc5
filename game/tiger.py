"""El tigre suelto del zoológico. Sin pygame ni OpenGL.

Cómo se mueve:
- Rondar: elige una casilla libre cercana al azar y camina hasta ella despacio.
- Perseguir: si tiene línea de vista con el jugador va recto hacia él; si no, busca
  un camino por la rejilla del mapa (BFS) y camina de centro en centro de casilla.
  Tras ver al jugador lo sigue persiguiendo unos segundos aunque lo pierda de vista.
- Atacar: al llegar al alcance se queda quieto y da zarpazos con una cadencia fija.
"""
import math
import random
from collections import deque

from game import config, level

RADIO_CHOQUE = 0.5          # radio del tigre contra las paredes
MEMORIA = 4.0               # segundos que sigue persiguiendo tras perder de vista
RECALCULAR = 0.25           # segundos entre cálculos del camino (4 veces por segundo)
DURACION_ZARPAZO = 0.4      # segundos que dura la animación del golpe
RONDAR_RADIO = 3            # casillas alrededor donde busca un sitio al rondar
RONDAR_MAXIMO = 6.0         # si tarda más en llegar, elige otro sitio (por si se atasca)
LLEGADA = 0.3               # metros para dar por alcanzado el centro de una casilla


def casilla(x, z):
    """(columna, fila) de la casilla donde cae un punto."""
    return int(x // config.CASILLA), int(z // config.CASILLA)


def libre(columna, fila):
    """True si la casilla existe en el mapa y no es pared."""
    return (0 <= columna < level.COLUMNAS and 0 <= fila < level.FILAS
            and level.MAPA[fila][columna] not in "#P")      # el portón: el tigre no sale


def buscar_camino(origen, destino):
    """BFS sobre la rejilla (solo 4 vecinos, así no corta esquinas de pared).
    Devuelve la lista de casillas desde la siguiente al origen hasta el destino,
    o [] si no hay camino."""
    if origen == destino or not libre(*destino):
        return []
    anterior = {origen: None}
    cola = deque([origen])
    while cola:
        actual = cola.popleft()
        if actual == destino:
            break
        c, f = actual
        for vecino in ((c + 1, f), (c - 1, f), (c, f + 1), (c, f - 1)):
            if vecino not in anterior and libre(*vecino):
                anterior[vecino] = actual
                cola.append(vecino)
    if destino not in anterior:
        return []
    # Reconstruir el camino yendo hacia atrás desde el destino
    camino = []
    actual = destino
    while actual != origen:
        camino.append(actual)
        actual = anterior[actual]
    camino.reverse()
    return camino


class Tigre:
    """x, z, yaw (grados; 0 = +x, 90 = +z)
    vida: int     vivo: bool
    estado: "rondar" | "perseguir" | "atacar"
    zarpazo: float    segundos que dura la animación del ataque (>0 justo al golpear)
    tiempo_caido: float    segundos desde que cayó (0 si vive)
    herido: float     segundos desde el último disparo recibido (grande si nunca)
    t_estado: float   segundos en el estado actual (vuelve a 0 al cambiar de estado)
    radio, altura, altura_cabeza: para que shooting.disparo lo pueda alcanzar
    """

    def __init__(self, x, z):
        self.x, self.z = x, z
        self.yaw = 90.0
        self.vida = config.TIGRE_VIDA
        self.vivo = True
        self.estado = "rondar"
        self.zarpazo = 0.0
        self.tiempo_caido = 0.0
        # Temporizadores para las animaciones (render/actors.py los lee)
        self.herido = 99.0
        self.t_estado = 0.0
        # Cilindro para el disparo (shooting.disparo los lee con getattr)
        self.radio = config.TIGRE_RADIO
        self.altura = config.TIGRE_ALTURA
        self.altura_cabeza = config.TIGRE_ALTURA_CABEZA
        # Estado interno
        self.memoria = 0.0          # segundos que le quedan persiguiendo sin ver
        self.enfriamiento = 0.0     # espera hasta el próximo zarpazo
        self.recalcular = 0.0       # espera hasta recalcular el camino
        self.camino = []            # casillas por recorrer
        self.tiempo_rondando = 0.0  # tiempo yendo al sitio elegido al rondar

    def _yaw_hacia(self, x, z):
        return math.degrees(math.atan2(z - self.z, x - self.x))

    def ve(self, x, z):
        """Vivo, a config.TIGRE_VISION metros o menos y sin pared en medio (huele: sin ángulo)."""
        if not self.vivo:
            return False
        if math.hypot(x - self.x, z - self.z) > config.TIGRE_VISION:
            return False
        return level.hay_linea_de_vista((self.x, self.z), (x, z))

    def actualizar(self, dt, x_jugador, z_jugador, azar=random.random):
        """Rondar: camina despacio por el zoológico sin chocar. Si ve al jugador: lo persigue
        a config.TIGRE_VELOCIDAD rodeando paredes. A config.TIGRE_ALCANCE metros o menos: ataca,
        un zarpazo cada config.TIGRE_SEGUNDOS_ENTRE_ZARPAZOS. Muerto: solo avanza tiempo_caido.
        Devuelve True si en este paso el zarpazo alcanzó al jugador."""
        # Temporizadores de animación: no cambian el comportamiento
        self.herido += dt
        estado_antes = self.estado
        golpe = self._actualizar(dt, x_jugador, z_jugador, azar)
        if self.estado != estado_antes:
            self.t_estado = 0.0
        else:
            self.t_estado += dt
        return golpe

    def _actualizar(self, dt, x_jugador, z_jugador, azar):
        """La lógica de actualizar (sin los temporizadores de animación)."""
        if not self.vivo:
            self.tiempo_caido += dt
            return False

        self.zarpazo = max(0.0, self.zarpazo - dt)
        self.enfriamiento = max(0.0, self.enfriamiento - dt)

        # Si lo ve, recuerda al jugador MEMORIA segundos
        viendo = self.ve(x_jugador, z_jugador)
        if viendo:
            self.memoria = MEMORIA
        else:
            self.memoria = max(0.0, self.memoria - dt)

        if self.memoria <= 0:
            if self.estado != "rondar":
                self.camino = []        # deja el camino de persecución
            self.estado = "rondar"
            self._rondar(dt, azar)
            return False

        # Al alcance (y sin pared en medio): se queda y da zarpazos
        distancia = math.hypot(x_jugador - self.x, z_jugador - self.z)
        if distancia <= config.TIGRE_ALCANCE and viendo:
            self.estado = "atacar"
            self.yaw = self._yaw_hacia(x_jugador, z_jugador)
            if self.enfriamiento <= 0:
                self.enfriamiento = config.TIGRE_SEGUNDOS_ENTRE_ZARPAZOS
                self.zarpazo = DURACION_ZARPAZO
                return True
            return False

        self.estado = "perseguir"
        self._perseguir(dt, x_jugador, z_jugador)
        return False

    # --- Movimiento ---------------------------------------------------------

    def _camino_libre(self, x, z):
        """Línea de vista ancha: el centro y los dos costados del tigre ven el punto,
        así al ir recto no se engancha en la esquina de una pared."""
        dx, dz = x - self.x, z - self.z
        largo = math.hypot(dx, dz)
        if largo < 1e-6:
            return True
        # Vector perpendicular de largo RADIO_CHOQUE
        px, pz = -dz / largo * RADIO_CHOQUE, dx / largo * RADIO_CHOQUE
        return all(level.hay_linea_de_vista((self.x + s * px, self.z + s * pz),
                                            (x + s * px, z + s * pz))
                   for s in (-1, 0, 1))

    def _perseguir(self, dt, x_jugador, z_jugador):
        if self._camino_libre(x_jugador, z_jugador):
            # Va recto hacia el jugador
            self.camino = []
            self._caminar_hacia(x_jugador, z_jugador, config.TIGRE_VELOCIDAD, dt)
            return
        # Rodea paredes: recalcula el camino BFS unas 4 veces por segundo
        self.recalcular -= dt
        if self.recalcular <= 0 or not self.camino:
            self.recalcular = RECALCULAR
            self.camino = buscar_camino(casilla(self.x, self.z), casilla(x_jugador, z_jugador))
        self._seguir_camino(dt, config.TIGRE_VELOCIDAD, (x_jugador, z_jugador))

    def _rondar(self, dt, azar):
        self.tiempo_rondando += dt
        if not self.camino or self.tiempo_rondando > RONDAR_MAXIMO:
            self._elegir_sitio(azar)
        self._seguir_camino(dt, config.TIGRE_VELOCIDAD_RONDAR, None)

    def _elegir_sitio(self, azar):
        """Elige al azar una casilla libre cercana y calcula el camino hasta ella."""
        self.tiempo_rondando = 0.0
        c, f = casilla(self.x, self.z)
        for _ in range(10):
            destino = (c + int(azar() * (2 * RONDAR_RADIO + 1)) - RONDAR_RADIO,
                       f + int(azar() * (2 * RONDAR_RADIO + 1)) - RONDAR_RADIO)
            camino = buscar_camino((c, f), destino)
            if camino:
                self.camino = camino
                return
        self.camino = []

    def _seguir_camino(self, dt, velocidad, final):
        """Camina hacia el centro de la siguiente casilla del camino.
        Si ya no quedan casillas, va hacia `final` (el jugador) si lo hay."""
        if self.camino:
            cx, cz = level.centro(*self.camino[0])
            if math.hypot(cx - self.x, cz - self.z) <= LLEGADA:
                self.camino.pop(0)
        if self.camino:
            self._caminar_hacia(*level.centro(*self.camino[0]), velocidad, dt)
        elif final is not None:
            self._caminar_hacia(final[0], final[1], velocidad, dt)

    def _caminar_hacia(self, x, z, velocidad, dt):
        """Avanza hacia (x, z) sin atravesar paredes; si choca, intenta deslizar por un eje."""
        dx, dz = x - self.x, z - self.z
        distancia = math.hypot(dx, dz)
        if distancia < 1e-6:
            return
        paso = min(velocidad * dt, distancia)
        mx, mz = dx / distancia * paso, dz / distancia * paso
        self.yaw = math.degrees(math.atan2(dz, dx))
        cerrado = True          # para el tigre el portón siempre está cerrado
        if not level.choca(self.x + mx, self.z + mz, RADIO_CHOQUE, cerrado):
            self.x += mx
            self.z += mz
        elif not level.choca(self.x + mx, self.z, RADIO_CHOQUE, cerrado):
            self.x += mx
        elif not level.choca(self.x, self.z + mz, RADIO_CHOQUE, cerrado):
            self.z += mz

    def recibir(self, en_cabeza):
        """Disparo: resta 2 a la cabeza y 1 al cuerpo. Al recibirlo se enfurece y persigue."""
        if not self.vivo:
            return
        self.vida -= 2 if en_cabeza else 1
        self.herido = 0.0               # para la animación 'herido'
        if self.vida <= 0:
            self.vida = 0
            self.vivo = False
            self.zarpazo = 0.0
            self.tiempo_caido = 0.0
        else:
            self.memoria = MEMORIA
            if self.estado != "perseguir":
                self.t_estado = 0.0
            self.estado = "perseguir"
