"""Escenas del juego. Cada una tiene:

    actualizar(acciones, dt) -> la escena que sigue (normalmente ella misma)
    dibujar()

`acciones` es un conjunto de nombres que arma main.py:
    mantenidas:  "arriba", "abajo", "izquierda", "derecha", "usar"
    de un golpe: "ladron_1", "ladron_2", "ladron_3", "version_lancha",
                 "version_moto", "version_helicoptero", "reiniciar"
"""
from game import config, level, police, rules, thief
from render import canvas, draw, text

SEGUNDOS_MENSAJE = 3.0
# Al cambiar de ladrón hay un momento en el que no sube la sospecha, para que
# no te castiguen por aparecer justo dentro de un cono.
SEGUNDOS_GRACIA = 1.0
# La gracia no se puede volver a pedir enseguida (si no, bastaría con cambiar
# de ladrón todo el tiempo para ser invisible).
SEGUNDOS_ENTRE_GRACIAS = 5.0


def nombre_corto(indice):
    """"Jason", "Lucia" o "CJ": lo que va antes de la coma en su título."""
    return config.LADRONES[indice]["titulo"].split(",")[0]


def dibujar_ladron(ladron, escondido):
    """Un ladrón. Los escondidos se ven tenues."""
    radio = config.RADIO_PERSONAJE
    if escondido:
        draw.circulo(ladron.x, ladron.y, radio, ladron.color, 0.35)
    else:
        # Borde blanco para que se note cuál es el que controlas
        draw.circulo(ladron.x, ladron.y, radio + 3, config.BLANCO)
        draw.circulo(ladron.x, ladron.y, radio, ladron.color)


def dibujar_policia(policia):
    """Un policía (su cono se dibuja aparte)."""
    draw.circulo(policia.x, policia.y, config.RADIO_PERSONAJE + 2, config.BLANCO)
    draw.circulo(policia.x, policia.y, config.RADIO_PERSONAJE, config.AZUL_POLICIA)


class EscenaJuego:
    """Una partida. Crear una nueva es lo mismo que reiniciar."""

    def __init__(self):
        self.reglas = rules.Reglas()
        self.ladrones = thief.crear_ladrones()
        self.policias = police.crear_policias()
        self.activo = 0                 # índice del ladrón que controlas

        # Datos que necesitará la barra de estado (hud.dibujar_hud)
        self.mensaje = ""
        self.en_punto = False           # ¿está en SU punto de mentira?
        self.seleccion = None           # versión elegida con Z/X/C
        self.progreso = 0.0             # de 0 a 1, cuánto lleva manteniendo E

        self.tiempo_mensaje = 0.0
        self.segundos_usando = 0.0
        self.soltar_usar = False        # después de mentir hay que soltar E
        self.gracia = 0.0
        self.espera_gracia = 0.0

    @property
    def ladron(self):
        """El ladrón activo."""
        return self.ladrones[self.activo]

    # ---------- Lógica ----------

    def actualizar(self, acciones, dt):
        if "reiniciar" in acciones:
            return EscenaJuego()
        if self.reglas.estado != "jugando":
            return self

        self._pasar_tiempo(dt)
        self._cambiar_ladron(acciones)
        self._mover(acciones, dt)
        self._usar_punto(acciones, dt)
        self._revisar_salida()

        for policia in self.policias:
            policia.actualizar(dt)

        visto = self.gracia <= 0 and self._te_ven()
        self.reglas.actualizar(dt, visto)
        return self

    def mostrar(self, mensaje):
        """Enseña un mensaje durante unos segundos."""
        self.mensaje = mensaje
        self.tiempo_mensaje = SEGUNDOS_MENSAJE

    def _pasar_tiempo(self, dt):
        """Descuenta los cronómetros de la escena."""
        self.gracia = max(0.0, self.gracia - dt)
        self.espera_gracia = max(0.0, self.espera_gracia - dt)
        self.tiempo_mensaje = max(0.0, self.tiempo_mensaje - dt)
        if self.tiempo_mensaje == 0:
            self.mensaje = ""

    def _te_ven(self):
        """True si algún policía ve al ladrón activo."""
        return any(p.ve(self.ladron.x, self.ladron.y) for p in self.policias)

    def _cambiar_ladron(self, acciones):
        """Teclas 1, 2, 3."""
        for i, ladron in enumerate(self.ladrones):
            if f"ladron_{i + 1}" not in acciones or i == self.activo:
                continue
            if ladron.a_salvo:
                self.mostrar("Ese ladrón ya está a salvo.")
            else:
                self._activar(i)

    def _activar(self, indice):
        """Pasa a controlar a otro ladrón."""
        self.activo = indice
        self._olvidar_intento()
        if self.espera_gracia <= 0:
            self.gracia = SEGUNDOS_GRACIA
            self.espera_gracia = SEGUNDOS_ENTRE_GRACIAS

    def _olvidar_intento(self):
        """Borra la versión elegida y el progreso de la mentira."""
        self.en_punto = False
        self.seleccion = None
        self.segundos_usando = 0.0
        self.progreso = 0.0

    def _mover(self, acciones, dt):
        # True vale 1 y False vale 0, así que cada resta da -1, 0 o 1
        dx = ("derecha" in acciones) - ("izquierda" in acciones)
        dy = ("abajo" in acciones) - ("arriba" in acciones)
        self.ladron.mover(dx, dy, dt)

    def _usar_punto(self, acciones, dt):
        """Elegir versión (Z/X/C) y mantener E en el punto propio."""
        usando = "usar" in acciones
        if not usando:
            self.soltar_usar = False

        punto = level.punto_en(self.ladron.x, self.ladron.y)
        elegida = None
        for version in config.VERSIONES:
            if f"version_{version}" in acciones:
                elegida = version

        # Fuera de su punto se pierde el intento
        if punto != self.ladron.fuente:
            self._olvidar_intento()
            # Está en el punto de otro e intenta usarlo
            if punto is not None and (usando or elegida):
                self.mostrar(self._mensaje_punto_ajeno(punto))
            return

        self.en_punto = True
        if elegida and elegida != self.seleccion:
            # Cambiar de versión empieza la mentira de nuevo
            self.seleccion = elegida
            self.segundos_usando = 0.0

        if not usando or self.soltar_usar:
            self.segundos_usando = 0.0
        elif self.seleccion is None:
            self.mostrar("Primero elige: Z lancha, X moto, C helicóptero.")
        else:
            self.segundos_usando += dt

        necesarios = config.SEGUNDOS_PARA_MENTIR[punto]
        self.progreso = min(1.0, self.segundos_usando / necesarios)
        if self.progreso >= 1.0:
            self._contar_mentira(punto)

    def _contar_mentira(self, fuente):
        self.mostrar(self.reglas.mentir(fuente, self.seleccion))
        self._olvidar_intento()
        self.en_punto = True            # sigue parado en su punto
        self.soltar_usar = True

        # Con las tres fuentes convencidas, la policía se va
        if self.reglas.creencia == len(config.SEGUNDOS_PARA_MENTIR):
            self.policias = []
            self.mostrar("¡La policía persigue al tigre! Todos a la salida.")

    def _mensaje_punto_ajeno(self, fuente):
        """Explica de quién es el punto que se quiere usar."""
        for i, datos in enumerate(config.LADRONES):
            if datos["fuente"] == fuente:
                return (f"{config.NOMBRES_FUENTE[fuente]}: solo lo usa {nombre_corto(i)} "
                        f"(tecla {i + 1}).")
        return ""

    def _revisar_salida(self):
        """Si el ladrón activo toca la salida abierta, queda a salvo."""
        ladron = self.ladron
        if not level.en_salida(ladron.x, ladron.y):
            return
        if self.reglas.creencia < len(config.SEGUNDOS_PARA_MENTIR):
            self.mostrar("La salida está vigilada. Faltan mentiras.")
            return

        self.reglas.escapar(ladron.nombre)
        ladron.a_salvo = True
        self.mostrar(f"¡{nombre_corto(self.activo)} está a salvo!")

        # Pasa al siguiente que todavía no escapó
        for salto in range(1, len(self.ladrones)):
            siguiente = (self.activo + salto) % len(self.ladrones)
            if not self.ladrones[siguiente].a_salvo:
                self._activar(siguiente)
                break

    # ---------- Dibujo ----------

    def dibujar(self):
        canvas.limpiar(config.FONDO)
        draw.mapa()
        self._dibujar_salida()
        self._dibujar_puntos()

        for policia in self.policias:
            if policia.ve(self.ladron.x, self.ladron.y):
                color = config.ROJO_ALERTA
            else:
                color = config.AZUL_POLICIA
            draw.abanico(policia.cono(), color, 0.35)

        # Primero los escondidos, para que el activo quede encima
        for i, ladron in enumerate(self.ladrones):
            if i != self.activo and not ladron.a_salvo:
                dibujar_ladron(ladron, escondido=True)
        if not self.ladron.a_salvo:
            dibujar_ladron(self.ladron, escondido=False)

        for policia in self.policias:
            dibujar_policia(policia)

        self._dibujar_barra()
        if self.reglas.estado != "jugando":
            self._dibujar_final()

    def _dibujar_salida(self):
        x, y = level.SALIDA
        abierta = self.reglas.creencia == len(config.SEGUNDOS_PARA_MENTIR)
        color = config.TURQUESA if abierta else config.ROJO_ALERTA
        draw.rect(x - 24, y - 24, 48, 48, color, 0.5)
        text.escribir("SALIDA", x, y - 36, 22, config.BLANCO, centrado=True)

    def _dibujar_puntos(self):
        """Un cuadro con el color de su dueño y una etiqueta."""
        for i, datos in enumerate(config.LADRONES):
            fuente = datos["fuente"]
            x, y = level.PUNTOS[fuente]
            # Más apagado si esa fuente ya contó la mentira
            alfa = 0.25 if fuente in self.reglas.fuentes_usadas else 0.9
            draw.rect(x - 16, y - 16, 32, 32, datos["color"], alfa)
            draw.rect(x - 11, y - 11, 22, 22, config.NEGRO, 0.7)
            etiqueta = f"{i + 1}. {config.NOMBRES_FUENTE[fuente]}"
            text.escribir(etiqueta, x, y - 27, 20, datos["color"], centrado=True)

    def _dibujar_barra(self):
        """Barra de estado provisional (la reemplazará hud.dibujar_hud)."""
        reglas = self.reglas
        draw.rect(0, 0, config.ANCHO, config.ALTO_HUD, config.NEGRO)

        estado = (f"Creencia {reglas.creencia}/3    "
                  f"Sospecha {int(reglas.sospecha)}/100    "
                  f"Tiempo {int(reglas.tiempo)} s")
        text.escribir(estado, 16, 10, 26, config.BLANCO)
        titulo = config.LADRONES[self.activo]["titulo"]
        text.escribir(titulo, 720, 10, 26, self.ladron.color)

        # Segunda línea: el mensaje, o las instrucciones del punto
        if self.mensaje:
            text.escribir(self.mensaje, 16, 38, 24, config.AMARILLO)
        elif self.en_punto:
            if self.seleccion is None:
                ayuda = "Elige: Z lancha, X moto, C helicóptero"
            else:
                nombre = config.NOMBRES_VERSION[self.seleccion]
                ayuda = f"Versión: {nombre}. Mantén E"
            text.escribir(ayuda, 16, 38, 24, config.TURQUESA)

        # Barrita de progreso de la mentira
        if self.progreso > 0:
            draw.rect(720, 40, 200, 12, config.PARED)
            draw.rect(720, 40, 200 * self.progreso, 12, config.TURQUESA)

    def _dibujar_final(self):
        """Texto provisional de victoria o derrota."""
        draw.rect(0, 0, config.ANCHO, config.ALTO, config.NEGRO, 0.75)
        if self.reglas.estado == "ganado":
            titulo, detalle = "¡Escaparon los tres!", "Tres personas hacen un tigre."
        else:
            titulo, detalle = "Perdiste", self.reglas.motivo
        x = config.ANCHO / 2
        y = config.ALTO / 2
        text.escribir(titulo, x, y - 50, 64, config.BLANCO, centrado=True)
        text.escribir(detalle, x, y + 10, 30, config.AMARILLO, centrado=True)
        text.escribir("R para reiniciar, Esc para salir", x, y + 60, 26,
                      config.BLANCO, centrado=True)
