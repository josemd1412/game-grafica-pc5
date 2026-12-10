"""Escenas del juego, en este orden:

    EscenaTitulo -> EscenaInstrucciones -> EscenaJuego -> EscenaZoo (ganas)
                                                       -> EscenaDerrota (pierdes)

Cada una tiene:

    actualizar(acciones, dt) -> la escena que sigue (normalmente ella misma)
    dibujar()

`acciones` es un conjunto de nombres que arma main.py:
    mantenidas:  "arriba", "abajo", "izquierda", "derecha", "usar"
    de un golpe: "ladron_1", "ladron_2", "ladron_3", "version_lancha",
                 "version_moto", "version_helicoptero", "reiniciar",
                 "confirmar" (Enter)
"""
import math
import os

from game import config, level, police, rules, thief
from render import canvas, draw, hud, lights, text, textures, zoo

SEGUNDOS_MENSAJE = 3.0
# Al cambiar de ladrón hay un momento en el que no sube la sospecha, para que
# no te castiguen por aparecer justo dentro de un cono.
SEGUNDOS_GRACIA = 1.0
# La gracia no se puede volver a pedir enseguida (si no, bastaría con cambiar
# de ladrón todo el tiempo para ser invisible).
SEGUNDOS_ENTRE_GRACIAS = 5.0
# R está junto a E: durante la partida hay que pulsarla dos veces en este tiempo
SEGUNDOS_CONFIRMAR_REINICIO = 2.0


def nombre_corto(indice):
    """"Jason", "Lucia" o "CJ": lo que va antes de la coma en su título."""
    return config.LADRONES[indice]["titulo"].split(",")[0]


# Ruta completa: así funciona aunque se ejecute main.py desde otra carpeta
CARPETA_SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "assets", "sprites")
TAM_LADRON = 52
TAM_POLICIA = 40
# En la imagen los pies están abajo: se sube el sprite para que caigan en (x, y)
SUBIR_SPRITE = 19

GRIS = (180, 172, 205)
PANEL = (45, 31, 82)


def textura(nombre):
    """Textura de assets/sprites/<nombre>.png (textures la guarda en caché)."""
    return textures.cargar(os.path.join(CARPETA_SPRITES, nombre + ".png"))


def dibujar_ladron(ladron, escondido, rebote=0.0):
    """Un ladrón de pie, visto de frente (nunca se gira).
    Los escondidos se ven tenues; `rebote` lo levanta al caminar."""
    imagen = textura(ladron.nombre)
    y = ladron.y - SUBIR_SPRITE
    if escondido:
        draw.sprite(imagen, ladron.x, y, 0, TAM_LADRON, 0.4)
        return

    # El que controlas: brillo en el suelo y una flecha sobre la cabeza
    draw.circulo(ladron.x, ladron.y + 2, 19, config.BLANCO, 0.35)
    draw.sprite(imagen, ladron.x, y - rebote, 0, TAM_LADRON)
    punta = y - rebote - TAM_LADRON / 2 + 2
    draw.abanico([(ladron.x - 11, punta - 15), (ladron.x + 11, punta - 15),
                  (ladron.x, punta + 1)], config.BLANCO)
    draw.abanico([(ladron.x - 7, punta - 13), (ladron.x + 7, punta - 13),
                  (ladron.x, punta - 3)], ladron.color)


def dibujar_policia(policia):
    """Un policía visto desde arriba, girado hacia donde mira
    (su cono se dibuja aparte)."""
    draw.sprite(textura("policia"), policia.x, policia.y, policia.angulo, TAM_POLICIA)


def dibujar_sirenas(t):
    """Las luces de patrulla, sumadas a lo que ya está dibujado."""
    for i, (x, y) in enumerate(level.SIRENAS):
        # Media vuelta de diferencia: una está azul cuando la otra está roja
        lights.dibujar_sirena(x, y, t + 0.5 * i)


def centrado(mensaje, y, tam, color, x=config.ANCHO / 2):
    """Atajo para escribir un texto centrado."""
    text.escribir(mensaje, x, y, tam, color, centrado=True)


def parpadeo(mensaje, y, t):
    """Aviso de "presiona una tecla" que cambia de color para llamar la atención."""
    color = config.BLANCO if t % 1.0 < 0.65 else config.AMARILLO
    draw.rect(config.ANCHO / 2 - 200, y - 21, 400, 42, PANEL)
    centrado(mensaje, y, 34, color)


class EscenaTitulo:
    """Primera pantalla: nombre del juego y los tres ladrones."""

    def __init__(self):
        self.t = 0.0

    def actualizar(self, acciones, dt):
        self.t += dt
        if "confirmar" in acciones:
            return EscenaInstrucciones()
        return self

    def dibujar(self):
        canvas.limpiar(config.FONDO)
        lights.dibujar_sirena(110, 110, self.t)
        lights.dibujar_sirena(config.ANCHO - 110, 110, self.t + 0.5)

        centrado("TRES VOCES", 110, 130, config.BLANCO)
        centrado("Tres personas hacen un tigre", 195, 44, config.NARANJA_TIGRE)

        for i, datos in enumerate(config.LADRONES):
            x = config.ANCHO / 2 + (i - 1) * 220
            draw.sprite(textura(datos["nombre"]), x, 355, 0, 200)
            centrado(datos["titulo"], 480, 30, datos["color"], x)

        parpadeo("Presiona ENTER", 560, self.t)
        centrado("Esc para salir", 612, 22, GRIS)


class EscenaInstrucciones:
    """Una sola pantalla con todo lo necesario para jugar sin ayuda."""

    # Dónde está el punto de cada fuente, para que el jugador lo encuentre
    LUGARES = {
        "telefono": "en la oficina, a la izquierda",
        "vehiculo": "en la calle, abajo",
        "computadora": "arriba a la derecha",
    }

    PASOS = (
        ("Lleva a un ladrón a SU punto sin pisar los conos azules:",
         "es lo que ve la policía. Si te ven, sube la SOSPECHA."),
        ("Allí elige un cuento (Z, X o C) y MANTÉN la tecla E.",
         "Haz lo mismo con los otros dos ladrones, con el MISMO cuento."),
        ("Cuando los tres hayan mentido, la policía se va.",
         "Lleva a los tres ladrones, uno por uno, a la SALIDA."),
    )

    CONTROLES = (
        ("WASD o flechas", "moverse"),
        ("1  2  3", "cambiar de ladrón"),
        ("Z  X  C", "elegir el cuento"),
        ("E (mantener)", "mentir"),
        ("R", "reiniciar"),
        ("Esc", "salir"),
    )

    def __init__(self):
        self.t = 0.0

    def actualizar(self, acciones, dt):
        self.t += dt
        if "confirmar" in acciones:
            return EscenaJuego()
        return self

    def dibujar(self):
        canvas.limpiar(config.FONDO)
        self._objetivo()
        self._pasos()
        self._ladrones()
        self._aviso()
        self._controles()
        parpadeo("Presiona ENTER para empezar", 612, self.t)

    def _objetivo(self):
        centrado("OBJETIVO: escapar del banco engañando a la policía", 22, 28, GRIS)
        centrado("Que la policía oiga la MISMA mentira de tus TRES ladrones.", 55, 40,
                 config.BLANCO)
        centrado("No dejes que te vean.", 88, 40, config.ROJO_ALERTA)

    def _pasos(self):
        for i, (linea1, linea2) in enumerate(self.PASOS):
            y = 130 + i * 56
            draw.circulo(150, y + 11, 18, config.BLANCO)
            centrado(str(i + 1), y + 12, 32, config.NEGRO, 150)
            text.escribir(linea1, 182, y - 8, 28, config.BLANCO)
            text.escribir(linea2, 182, y + 16, 28, config.BLANCO)

    def _ladrones(self):
        """Tres tarjetas: qué ladrón va a qué punto."""
        centrado("CADA LADRÓN SOLO PUEDE MENTIR EN SU PUNTO", 307, 26, GRIS)
        for i, datos in enumerate(config.LADRONES):
            x = 24 + i * 308
            color = datos["color"]
            fuente = datos["fuente"]
            draw.rect(x, 323, 296, 100, PANEL)
            draw.rect(x, 323, 296, 4, color)
            draw.sprite(textura(datos["nombre"]), x + 38, 376, 0, 84)
            nombre = nombre_corto(i)
            text.escribir(f"Tecla {i + 1}: {nombre}", x + 76, 336, 28, color)
            text.escribir(config.NOMBRES_FUENTE[fuente].upper(), x + 76, 364, 34,
                          config.BLANCO)
            text.escribir(self.LUGARES[fuente], x + 76, 396, 21, GRIS)

    def _aviso(self):
        """Lo que más se olvida."""
        draw.rect(24, 434, config.ANCHO - 48, 62, config.AMARILLO)
        centrado("¡RECUERDA TU PRIMERA VERSIÓN! El juego no te la vuelve a mostrar.",
                 453, 31, config.NEGRO)
        centrado("Cambiar de cuento sube la sospecha. Pierdes si llega a 100% "
                 "o si pasan 3 minutos.", 480, 24, config.NEGRO)

    def _controles(self):
        """Dos filas de tres: la tecla y lo que hace."""
        for i, (tecla, accion) in enumerate(self.CONTROLES):
            x = (30, 330, 650)[i % 3]
            y = 511 + (i // 3) * 34
            draw.rect(x, y, 132, 27, PANEL)
            centrado(tecla, y + 14, 24, config.TURQUESA, x + 66)
            text.escribir(accion, x + 140, y + 5, 22, config.BLANCO)


class EscenaZoo:
    """Final de victoria: el zoológico (render/zoo.py)."""

    def __init__(self, version):
        self.version = version
        self.t = 0.0                    # segundos desde la victoria

    def actualizar(self, acciones, dt):
        if "reiniciar" in acciones:
            return EscenaJuego()
        self.t += dt
        return self

    def dibujar(self):
        zoo.dibujar_zoo(self.t, self.version)


class EscenaDerrota:
    """Final de derrota, con el motivo."""

    def __init__(self, motivo):
        self.motivo = motivo
        self.t = 0.0

    def actualizar(self, acciones, dt):
        if "reiniciar" in acciones:
            return EscenaJuego()
        self.t += dt
        return self

    def dibujar(self):
        canvas.limpiar(config.FONDO)
        lights.dibujar_sirena(config.ANCHO / 2 - 150, 330, self.t)
        lights.dibujar_sirena(config.ANCHO / 2 + 150, 330, self.t + 0.5)

        centrado("PERDISTE", 140, 130, config.ROJO_ALERTA)
        centrado(self.motivo, 230, 40, config.BLANCO)
        draw.sprite(textura("policia"), config.ANCHO / 2, 350, -90, 140)
        centrado("El rumor no convenció a nadie.", 470, 30, GRIS)
        parpadeo("R para jugar de nuevo", 540, self.t)
        centrado("Esc para salir", 595, 24, GRIS)


class EscenaJuego:
    """Una partida. Crear una nueva es lo mismo que reiniciar."""

    def __init__(self):
        self.reglas = rules.Reglas()
        self.ladrones = thief.crear_ladrones()
        self.policias = police.crear_policias()
        self.activo = 0                 # índice del ladrón que controlas

        # Datos que usa la barra de estado (hud.dibujar_hud)
        self.mensaje = ""
        self.en_punto = False           # ¿está en SU punto de mentira?
        self.seleccion = None           # versión elegida con Z/X/C
        self.progreso = 0.0             # de 0 a 1, cuánto lleva manteniendo E

        self.tiempo_mensaje = 0.0
        self.segundos_usando = 0.0
        self.soltar_usar = False        # después de mentir hay que soltar E
        self.gracia = 0.0
        self.espera_gracia = 0.0
        self.espera_reinicio = 0.0      # mayor que 0: otra R reinicia

        # Solo para el dibujo
        self.t = 0.0                    # segundos de partida (sirenas)
        self.caminando = 0.0            # segundos que lleva caminando (rebote)

    @property
    def ladron(self):
        """El ladrón activo."""
        return self.ladrones[self.activo]

    # ---------- Lógica ----------

    def actualizar(self, acciones, dt):
        if "reiniciar" in acciones:
            # Con la partida terminada basta una vez; jugando, hay que repetir
            if self.espera_reinicio > 0 or self.reglas.estado != "jugando":
                return EscenaJuego()
        if self.reglas.estado != "jugando":
            return self._escena_final()

        self._pasar_tiempo(dt)
        if "reiniciar" in acciones:
            self._pedir_confirmacion()
        self._cambiar_ladron(acciones)
        self._mover(acciones, dt)
        self._usar_punto(acciones, dt)
        self._revisar_salida()

        for policia in self.policias:
            policia.actualizar(dt)

        visto = self.gracia <= 0 and self._te_ven()
        self.reglas.actualizar(dt, visto)
        if self.reglas.estado != "jugando":
            return self._escena_final()
        return self

    def _escena_final(self):
        """La pantalla que toca cuando la partida termina."""
        if self.reglas.estado == "ganado":
            return EscenaZoo(self.reglas.version)
        return EscenaDerrota(self.reglas.motivo)

    def mostrar(self, mensaje, segundos=SEGUNDOS_MENSAJE):
        """Enseña un mensaje durante unos segundos."""
        self.mensaje = mensaje
        self.tiempo_mensaje = segundos

    def _pedir_confirmacion(self):
        """Primera R: avisa y espera la segunda."""
        self.espera_reinicio = SEGUNDOS_CONFIRMAR_REINICIO
        self.mostrar("Pulsa R otra vez para reiniciar", SEGUNDOS_CONFIRMAR_REINICIO)

    def _pasar_tiempo(self, dt):
        """Descuenta los cronómetros de la escena."""
        self.t += dt
        self.gracia = max(0.0, self.gracia - dt)
        self.espera_gracia = max(0.0, self.espera_gracia - dt)
        self.espera_reinicio = max(0.0, self.espera_reinicio - dt)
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
        # Ese aviso era del ladrón anterior
        if self.mensaje == hud.MENSAJE_LISTO:
            self.mensaje = ""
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
        antes = (self.ladron.x, self.ladron.y)
        self.ladron.mover(dx, dy, dt)
        # Solo rebota si de verdad avanzó (no si empuja una pared)
        if (self.ladron.x, self.ladron.y) != antes:
            self.caminando += dt
        else:
            self.caminando = 0.0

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
        # Si ya mintió aquí (o ya le creen los tres) el intento se ignora,
        # sin castigo
        salida_abierta = self.reglas.creencia >= len(config.SEGUNDOS_PARA_MENTIR)
        if salida_abierta or punto in self.reglas.fuentes_usadas:
            intenta = elegida or (usando and not self.soltar_usar)
            if intenta and not salida_abierta:
                self.mostrar(hud.MENSAJE_LISTO)
            return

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
            self.mostrar("¡La policía persigue al tigre!")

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
        dibujar_sirenas(self.t)
        self._dibujar_salida()
        self._dibujar_puntos()

        for policia in self.policias:
            if policia.ve(self.ladron.x, self.ladron.y):
                color = config.ROJO_ALERTA
            else:
                color = config.AZUL_POLICIA
            draw.abanico(policia.cono(), color, 0.35)

        # Primero los escondidos y al final el activo, para que quede encima
        for i, ladron in enumerate(self.ladrones):
            if i != self.activo and not ladron.a_salvo:
                dibujar_ladron(ladron, escondido=True)
        for policia in self.policias:
            dibujar_policia(policia)
        if not self.ladron.a_salvo:
            rebote = 4 * abs(math.sin(self.caminando * 12))
            dibujar_ladron(self.ladron, escondido=False, rebote=rebote)

        hud.dibujar_hud(self.reglas, self.ladron, self.mensaje, self.en_punto,
                        self.seleccion, self.progreso)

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
