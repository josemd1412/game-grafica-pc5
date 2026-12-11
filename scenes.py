"""Escenas del juego, en este orden:

    EscenaTitulo -> EscenaInstrucciones -> EscenaJuego -> EscenaZoo     (ganas)
                                                       -> EscenaDerrota (pierdes)

Cada escena tiene:

    actualizar(acciones, dt) -> la escena que sigue (normalmente ella misma)
    dibujar()
    captura_raton: True si el mouse debe quedar encerrado (solo en el juego)

`acciones` (clase Acciones) la arma main.py:
    mantenidas:  "adelante", "atras", "izquierda", "derecha",
                 "girar_izquierda", "girar_derecha" (flechas, por si el mouse no sirve)
    de un golpe: "disparar", "tomar", "confirmar", "reiniciar"
    acciones.raton = (dx, dy) que se movió el mouse

Importar este archivo no dibuja nada: OpenGL solo se usa dentro de dibujar().
"""
import math
import os
import random

from game import config, level, police, rules, shooting
from game.tiger import Tigre
from game.player import Jugador
from render import actors, camera, canvas, draw, efectos, hud, text, textures, world, zoo

SEGUNDOS_MENSAJE = 3.0
SEGUNDOS_INVULNERABLE = 2.0      # al entrar un ladrón nuevo nadie le acierta
SEGUNDOS_CONFIRMAR_REINICIO = 2.0  # en el juego, R se pulsa dos veces (está junto a E)
VELOCIDAD_GIRO = 120.0           # grados por segundo al girar con las flechas

CARPETA_SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "assets", "sprites")
GRIS = (180, 172, 205)
PANEL = (45, 31, 82)


class Acciones:
    """Lo que el jugador pidió en un paso: nombres de acciones y el movimiento del mouse."""

    def __init__(self, nombres=(), raton=(0, 0)):
        self.nombres = set(nombres)
        self.raton = raton

    def __contains__(self, nombre):
        # Permite escribir: if "disparar" in acciones
        return nombre in self.nombres


def sprite_ladron(indice):
    """Textura del sprite del ladrón (textures la guarda en caché)."""
    nombre = config.LADRONES[indice]["nombre"]
    return textures.cargar(os.path.join(CARPETA_SPRITES, nombre + ".png"))


def _sombra(texto, x, y, tam, color, centrado=True):
    """Texto con sombra negra, para que se lea sobre cualquier fondo."""
    text.escribir(texto, x + 2, y + 2, tam, config.NEGRO, centrado)
    text.escribir(texto, x, y, tam, color, centrado)


# --------------------------------------------------------------- pantallas de menú

class EscenaTitulo:
    captura_raton = False

    def __init__(self):
        self.t = 0.0

    def actualizar(self, acciones, dt):
        self.t += dt
        if "confirmar" in acciones:
            return EscenaInstrucciones()
        return self

    def dibujar(self):
        canvas.limpiar(config.FONDO)
        canvas.modo_2d()
        cx = config.ANCHO / 2

        _sombra("TRES BALAS", cx, 140, 120, config.NARANJA_TIGRE)
        _sombra("Tres personas hacen un tigre", cx, 225, 40, config.BLANCO)

        # Los tres ladrones, cada uno sobre un círculo de su color
        for i, ladron in enumerate(config.LADRONES):
            x = cx + (i - 1) * 200
            salto = 6 * abs(math.sin(self.t * 3 + i))     # rebotan por turnos
            draw.circulo(x, 380, 78, ladron["color"], 0.25)
            draw.sprite(sprite_ladron(i), x, 370 - salto, 0, 150)
            _sombra(ladron["titulo"], x, 480, 36, ladron["color"])

        # Parpadea para que se note que hay que pulsar Enter
        if int(self.t * 2) % 2 == 0:
            _sombra("Pulsa Enter", cx, 570, 40, config.AMARILLO)


class EscenaInstrucciones:
    """Una sola pantalla con todo lo necesario para jugar."""
    captura_raton = False

    def actualizar(self, acciones, dt):
        if "confirmar" in acciones:
            return EscenaJuego()
        return self

    def dibujar(self):
        canvas.limpiar(config.FONDO)
        canvas.modo_2d()
        cx = config.ANCHO / 2

        _sombra("CÓMO SE JUEGA", cx, 45, 56, config.NARANJA_TIGRE)
        _sombra("Roban un banco y escapan por un zoológico... donde hay un tigre suelto.",
                cx, 92, 28, GRIS)

        # Objetivo en tres pasos
        draw.rect(60, 116, config.ANCHO - 120, 100, PANEL)
        text.escribir("1. Toma el diamante de la bóveda (tecla E)", 85, 124, 30, config.AMARILLO)
        text.escribir("2. Cruza la calle hasta el portón del zoológico", 85, 154, 30,
                      config.TURQUESA)
        text.escribir("3. Cruza el zoológico: ¡cuidado con el tigre!", 85, 184, 30,
                      config.NARANJA_TIGRE)

        # Reglas
        x, y = 85, 225
        reglas = [
            ("Tienes 3 ladrones con 3 balas cada uno. Si cae uno, entra el siguiente.",
             config.BLANCO),
            ("3 policías: 1 tiro en la cabeza o 2 al cuerpo. El tigre aguanta más: corre.",
             config.AZUL_POLICIA),
            ("Pierdes si caen los tres ladrones o pasan 3 minutos.", config.ROJO_ALERTA),
        ]
        for linea, color in reglas:
            text.escribir(linea, x, y, 30, color)
            y += 36

        # Controles en dos columnas
        draw.rect(60, 345, config.ANCHO - 120, 212, PANEL)
        text.escribir("CONTROLES", 85, 357, 30, config.ROSA)
        controles = [
            ("Mouse", "mirar"),
            ("W A S D", "moverse"),
            ("Clic izquierdo", "disparar"),
            ("Clic derecho", "apuntar"),
            ("Espacio", "saltar"),
            ("E", "tomar el diamante"),
            ("Flechas", "moverse y girar"),
            ("R / Esc dos veces", "reiniciar / salir"),
        ]
        for i, (tecla, accion) in enumerate(controles):
            columna, fila = i % 2, i // 2
            tx = 85 + columna * 410
            ty = 395 + fila * 44
            text.escribir(tecla, tx, ty, 30, config.AMARILLO)
            text.escribir(accion, tx + 190, ty, 30, config.BLANCO)

        _sombra("Enter para empezar", cx, 585, 44, config.AMARILLO)


# --------------------------------------------------------------- el juego

# Escenario cuyas display lists están en la tarjeta de video. Al pasar del banco al
# zoológico (o volver a jugar) se reconstruyen una sola vez.
_escenario_en_gpu = level.ESCENARIO


def _preparar_escenario():
    global _escenario_en_gpu
    if level.ESCENARIO != _escenario_en_gpu and hasattr(world, "preparar"):
        world.preparar()
        _escenario_en_gpu = level.ESCENARIO


class EscenaJuego:
    captura_raton = True

    def __init__(self, azar=random.random):
        level.cambiar("completo")         # banco + calle + zoológico; el portón cerrado
        self.jugador = Jugador()
        self.reglas = rules.Reglas()
        self.policias = police.crear_policias()
        self.azar = azar                  # las pruebas lo fijan para que no sea al azar
        self.t = 0.0                      # segundos de partida (animaciones)
        self.paso = 0.0                   # avanza al caminar: balanceo de la pistola
        self.apuntando = False            # clic derecho: la cámara se acerca al hombro
        self.caminando = False
        self.retroceso = 0.0              # 1 al disparar, baja a 0
        self.dano = 0.0                   # 1 al recibir un disparo, baja a 0
        self.invulnerable = 0.0           # segundos sin recibir daño
        self.mensaje = ""
        self.tiempo_mensaje = 0.0
        self.espera_reinicio = 0.0        # > 0 tras la primera R
        self.espera_salida = 0.0          # > 0 tras el primer Esc
        self.tigre = Tigre(*level.TIGRE)  # suelto en el zoológico; no puede cruzar el portón
        self.cartel = 0.0                 # segundos que queda el cartel "ZOOLÓGICO"
        efectos.limpiar()                 # sin efectos de la partida anterior

    def avisar(self, texto):
        self.mensaje = texto
        self.tiempo_mensaje = SEGUNDOS_MENSAJE

    def quiere_salir(self):
        """Esc dos veces seguidas sale (una sola podría ser para soltar el mouse)."""
        if self.espera_salida > 0:
            return True
        self.espera_salida = SEGUNDOS_CONFIRMAR_REINICIO
        self.avisar("Pulsa Esc otra vez para salir")
        return False

    def actualizar(self, acciones, dt):
        # R dos veces seguidas reinicia (una sola podría ser un error al buscar la E)
        if "reiniciar" in acciones:
            if self.espera_reinicio > 0:
                return EscenaJuego(self.azar)
            self.espera_reinicio = SEGUNDOS_CONFIRMAR_REINICIO
            self.avisar("Pulsa R otra vez para reiniciar")

        self.t += dt
        self.espera_reinicio = max(0.0, self.espera_reinicio - dt)
        self.espera_salida = max(0.0, self.espera_salida - dt)
        self.retroceso = max(0.0, self.retroceso - dt * 4)
        self.dano = max(0.0, self.dano - dt * 1.5)
        self.invulnerable = max(0.0, self.invulnerable - dt)
        self.cartel = max(0.0, self.cartel - dt)
        self.tiempo_mensaje = max(0.0, self.tiempo_mensaje - dt)
        if self.tiempo_mensaje == 0:
            self.mensaje = ""

        # Se apunta con el clic derecho y, un momento, justo después de disparar
        self.apuntando = "apuntar" in acciones or self.retroceso > 0
        self._mirar_y_moverse(acciones, dt)
        if "saltar" in acciones:
            self.jugador.saltar()
        self.jugador.actualizar_salto(dt)
        if "disparar" in acciones:
            self._disparar()
        self._botin_y_salida(acciones)
        self._policias(dt)
        efectos.actualizar(dt)
        if self.tigre:
            actors.actualizar_efectos_tigre(self.tigre, dt)
        self.reglas.actualizar(dt)

        if self.reglas.estado == "ganado":
            return EscenaZoo()
        if self.reglas.estado == "perdido":
            return EscenaDerrota(self.reglas.motivo)
        return self

    def _mirar_y_moverse(self, acciones, dt):
        j = self.jugador
        j.mirar(*acciones.raton)
        # Respaldo sin mouse: las flechas izquierda/derecha giran
        if "girar_izquierda" in acciones:
            j.yaw -= VELOCIDAD_GIRO * dt
        if "girar_derecha" in acciones:
            j.yaw += VELOCIDAD_GIRO * dt

        adelante = ("adelante" in acciones) - ("atras" in acciones)
        lado = ("derecha" in acciones) - ("izquierda" in acciones)
        j.mover(adelante, lado, dt)
        j.girar_cuerpo(adelante, lado, self.apuntando, dt)   # como GTA
        self.caminando = bool(adelante or lado)
        if self.caminando:
            self.paso += dt * 10

    def _disparar(self):
        if not self.reglas.disparar():
            if self.reglas.tiene_botin:
                self.avisar("Sin balas: ¡corre a la furgoneta!")
            else:
                self.avisar("Sin balas: ¡esquívalos!")
            return
        self.retroceso = 1.0
        self.apuntando = True
        j = self.jugador
        # Tercera persona: el disparo sale del hombro y sigue exactamente la mira de la cámara
        x, y, z = shooting.rayo_desde_camara(j, self.apuntando)
        policia, en_cabeza = shooting.disparo(x, z, j.yaw, j.pitch, self._blancos(), y=y)
        # Fogonazo en la boca del arma, un poco delante del hombro
        fx, fy, fz = shooting.frente(j.yaw, j.pitch)
        efectos.lanzar("fx_fogonazo", x + fx * 0.8, y - 0.15 + fy * 0.8, z + fz * 0.8, 0.6, 0.12)
        if policia is None:
            return
        # Chispas donde pegó la bala
        efectos.lanzar("fx_chispas", policia.x, 1.2, policia.z, 0.8, 0.3)
        policia.recibir(en_cabeza)
        if policia is self.tigre:
            if not self.tigre.vivo:
                self.avisar("¡El tigre cayó! Corre a la salida")
            else:
                self.avisar("¡Le diste al tigre! Está furioso")
        elif en_cabeza:
            self.avisar("¡En la cabeza!")
        elif not policia.vivo:
            self.avisar("Policía abatido")
        else:
            self.avisar("¡Le diste! Uno más y cae")

    def _botin_y_salida(self, acciones):
        j = self.jugador
        if "tomar" in acciones and not self.reglas.tiene_botin and level.cerca_botin(j.x, j.z):
            self.reglas.tomar_botin()
            level.porton_abierto = True    # la única salida: cruzar el zoológico
            self.avisar("¡Alarma! Huye por el portón del zoológico")
        # Frente al portón cerrado
        cerca_porton = math.hypot(j.x - level.ENTRADA_ZOO[0], j.z - level.ENTRADA_ZOO[1]) < 3.5
        if cerca_porton and not level.porton_abierto and self.tiempo_mensaje == 0:
            self.avisar("El portón está cerrado: primero toma el diamante")
        # Cruzó el portón: ya está en el zoológico
        if level.en_zoo(j.z) and self.reglas.entrar_zoo():
            self.cartel = 3.0
            self.avisar("¡Cuidado! Hay un tigre suelto")
        if level.en_zoo(j.z) and level.en_salida(j.x, j.z):
            self.reglas.llegar_salida()

    def _blancos(self):
        """A qué se le puede disparar: los policías y, en el zoológico, el tigre."""
        return self.policias + ([self.tigre] if self.tigre else [])

    def _policias(self, dt):
        j = self.jugador
        for p in self.policias:
            acerto = p.actualizar(dt, j.x, j.z, self.azar)
            if acerto and self.invulnerable == 0 and self.reglas.estado == "jugando":
                self._recibir_disparo()
        if self.tigre:
            zarpazo = self.tigre.actualizar(dt, j.x, j.z, self.azar)
            if zarpazo and self.invulnerable == 0 and self.reglas.estado == "jugando":
                self._recibir_disparo()
                if self.reglas.estado == "jugando":
                    self.avisar("¡Zarpazo del tigre!")

    def _recibir_disparo(self):
        self.dano = 1.0
        anterior = self.reglas.ladron
        cayo = self.reglas.recibir_disparo()
        if cayo and self.reglas.estado == "jugando":
            # Entra el siguiente: en la entrada del banco, o en la del zoológico si ya llegaron
            if self.reglas.escenario == "zoo":
                self.jugador = Jugador(*level.INICIO_ZOO, yaw=90.0)
            else:
                self.jugador = Jugador()
            self.invulnerable = SEGUNDOS_INVULNERABLE
            if self.tigre and self.tigre.vivo:
                # Para que no ataque al recién llegado, el tigre vuelve a su jaula
                self.tigre.x, self.tigre.z = level.TIGRE
                self.tigre.estado = "rondar"
            self.avisar("Cayó %s. Ahora juega %s" % (
                config.LADRONES[anterior]["titulo"],
                config.LADRONES[self.reglas.ladron]["titulo"]))

    def dibujar(self):
        _preparar_escenario()
        canvas.limpiar(config.FONDO)
        canvas.modo_3d()
        camera.aplicar(self.jugador, self.apuntando)      # tercera persona, como GTA
        world.dibujar(self.t, self.reglas.tiene_botin)
        for p in self.policias:
            actors.dibujar_policia(p, self.t)
        if self.tigre and hasattr(actors, "dibujar_tigre"):
            actors.dibujar_tigre(self.tigre, self.t)

        # El ladrón que controlas; parpadea mientras es invulnerable al reaparecer
        ladron = config.LADRONES[self.reglas.ladron]
        if self.invulnerable == 0 or int(self.t * 8) % 2 == 0:
            if self.apuntando:
                estado = "apuntar"
            elif self.caminando:
                estado = "caminar"
            else:
                estado = "quieto"
            j = self.jugador
            if not j.en_el_suelo() and estado != "apuntar":
                estado = "quieto"          # en el aire no mueve las piernas
            actors.dibujar_ladron(ladron["nombre"], estado, self.t, j.x, j.z, j.cuerpo,
                                  ladron["color"], j.y)
        efectos.dibujar()                  # sprites transparentes: después de los actores

        canvas.modo_2d()
        j = self.jugador
        hud.dibujar_hud(self.reglas, j, self.policias, self.mensaje, self.dano,
                        level.cerca_botin(j.x, j.z))
        if self.cartel > 0:
            alfa = min(1.0, self.cartel)
            cx, cy = config.ANCHO / 2, config.ALTO / 2 - 120
            draw.rect(cx - 260, cy - 45, 520, 90, config.NEGRO, 0.7 * alfa)
            _sombra("ZOOLÓGICO", cx, cy - 12, 56, config.NARANJA_TIGRE)
            _sombra("Hay un tigre suelto. ¡Llega a la salida!", cx, cy + 26, 28, config.BLANCO)


# --------------------------------------------------------------- finales

class EscenaFinal:
    """Base de las pantallas finales: R (o Enter) juega de nuevo. Esc sale (main.py)."""
    captura_raton = False

    def __init__(self):
        self.t = 0.0

    def actualizar(self, acciones, dt):
        self.t += dt
        # Las primeras 2 s se ignoran las teclas, para no saltarse el final sin verlo
        if self.t > 2 and ("reiniciar" in acciones or "confirmar" in acciones):
            return EscenaJuego()
        return self


class EscenaZoo(EscenaFinal):
    def dibujar(self):
        canvas.limpiar(config.FONDO)
        canvas.modo_2d()
        zoo.dibujar_zoo(self.t)


class EscenaDerrota(EscenaFinal):
    def __init__(self, motivo):
        super().__init__()
        self.motivo = motivo

    def dibujar(self):
        canvas.limpiar(config.FONDO)
        canvas.modo_2d()
        cx = config.ANCHO / 2

        # Luces de sirena que se alternan arriba
        rojo_encendido = int(self.t * 3) % 2 == 0
        draw.rect(0, 0, cx, 18, config.ROJO_ALERTA, 0.9 if rojo_encendido else 0.25)
        draw.rect(cx, 0, cx, 18, config.AZUL_POLICIA, 0.25 if rojo_encendido else 0.9)

        _sombra("ATRAPADOS", cx, 130, 110, config.ROJO_ALERTA)
        _sombra(self.motivo, cx, 215, 44, config.BLANCO)

        # Los tres ladrones, tenues: el golpe salió mal
        for i, ladron in enumerate(config.LADRONES):
            x = cx + (i - 1) * 180
            draw.sprite(sprite_ladron(i), x, 360, 0, 130, 0.45)
            _sombra(ladron["titulo"], x, 445, 32, GRIS)

        _sombra("Nadie vio ningún tigre.", cx, 505, 34, config.NARANJA_TIGRE)
        _sombra("R: intentar de nuevo     Esc: salir", cx, 580, 36, config.AMARILLO)
