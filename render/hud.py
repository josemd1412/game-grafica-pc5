"""Barra de estado. Solo lee el estado; no lo cambia."""
import math

from game import config
from render import draw
from render.text import escribir

GRIS = (160, 150, 190)          # etiquetas y cosas apagadas
CASILLERO = (55, 40, 95)        # fondo de barras y casillas vacías
TIEMPO_URGENTE = 30             # segundos; desde aquí el reloj se pone rojo

# Panel de avisos
ANCHO_PANEL = 470
MARGEN = 8
# Sale en el panel cuando el ladrón está en su punto y ya mintió
MENSAJE_LISTO = "Listo. Cambia de ladrón (1, 2, 3)"


def dibujar_hud(reglas, ladron, mensaje="", en_punto=False, seleccion=None, progreso=0.0):
    """reglas: game.rules.Reglas.  ladron: el Ladron activo.
    mensaje: texto temporal para el jugador.
    en_punto: True si el ladrón está en SU punto de mentira (mostrar opciones Z/X/C y E).
    seleccion: versión elegida con Z/X/C para este intento, o None.
    progreso: de 0 a 1, cuánto lleva manteniendo E.
    La barra ocupa los config.ALTO_HUD píxeles de arriba. NO muestra reglas.version.
    """
    # Fondo de la barra y una línea que la separa del mapa
    draw.rect(0, 0, config.ANCHO, config.ALTO_HUD, config.NEGRO)
    draw.rect(0, config.ALTO_HUD - 2, config.ANCHO, 2, config.ROSA)

    _creencia(reglas)
    _sospecha(reglas)
    _tiempo(reglas)
    _ladrones(reglas, ladron)
    _punto_del_activo(reglas, ladron)
    _panel(reglas, ladron, mensaje, en_punto, seleccion, progreso)


def _marco(x, y, ancho, alto, color, grosor=2):
    """Contorno de un rectángulo."""
    draw.rect(x, y, ancho, grosor, color)
    draw.rect(x, y + alto - grosor, ancho, grosor, color)
    draw.rect(x, y, grosor, alto, color)
    draw.rect(x + ancho - grosor, y, grosor, alto, color)


def _mezcla(a, b, t):
    """Color intermedio entre a (t = 0) y b (t = 1)."""
    return tuple(round(ca + (cb - ca) * t) for ca, cb in zip(a, b))


def _creencia(reglas):
    """Tres casillas: cuántas fuentes ya creen el rumor."""
    escribir("CREEN EL RUMOR", 82, 16, 22, config.BLANCO, centrado=True)
    for i in range(3):
        x = 20 + i * 32
        lleno = i < reglas.creencia
        draw.rect(x, 29, 26, 24, config.NARANJA_TIGRE if lleno else CASILLERO)
        _marco(x, 29, 26, 24, config.NARANJA_TIGRE)
    escribir(f"{reglas.creencia}/3", 133, 41, 26, config.BLANCO, centrado=True)


def _sospecha(reglas):
    """Barra que se vuelve más roja cuanto más sube."""
    parte = reglas.sospecha / config.SOSPECHA_MAXIMA
    # Llega al rojo total antes del 100 para que el peligro se note a tiempo
    color = _mezcla(config.BLANCO, config.ROJO_ALERTA, min(1.0, parte / 0.7))
    escribir(f"SOSPECHA {int(reglas.sospecha)}%", 250, 16, 22, color, centrado=True)
    draw.rect(170, 29, 160, 24, CASILLERO)
    draw.rect(170, 29, 160 * parte, 24, color)
    _marco(170, 29, 160, 24, color)


def _tiempo(reglas):
    """Reloj m:ss."""
    # Hacia arriba: solo marca 0:00 cuando de verdad se acabó
    segundos = math.ceil(reglas.tiempo)
    color = config.ROJO_ALERTA if segundos <= TIEMPO_URGENTE else config.BLANCO
    escribir("TIEMPO", 388, 16, 22, GRIS, centrado=True)
    escribir(f"{segundos // 60}:{segundos % 60:02d}", 388, 42, 38, color, centrado=True)


def _ladrones(reglas, activo):
    """Una ficha por ladrón: tecla, nombre y si está activo o a salvo."""
    for i, datos in enumerate(config.LADRONES):
        x = 440 + i * 110
        color = datos["color"]
        es_activo = datos["nombre"] == activo.nombre
        a_salvo = datos["nombre"] in reglas.a_salvo

        # El activo se resalta con fondo de su color y contorno
        if es_activo:
            draw.rect(x, 6, 104, 50, color, 0.28)
            _marco(x, 6, 104, 50, color, 3)

        # Tecla para elegirlo
        draw.rect(x + 8, 14, 20, 20, color)
        escribir(str(i + 1), x + 18, 25, 24, config.NEGRO, centrado=True)

        nombre = datos["titulo"].split(",")[0]
        escribir(nombre, x + 66, 25, 26, color, centrado=True)

        if a_salvo:
            estado, color_estado = "A SALVO", config.BLANCO
        elif es_activo:
            estado, color_estado = "controlas", config.BLANCO
        else:
            estado, color_estado = "escondido", GRIS
        escribir(estado, x + 52, 45, 19, color_estado, centrado=True)


def _punto_del_activo(reglas, ladron):
    """Dónde tiene que mentir el ladrón activo, o si ya lo hizo."""
    centro = 862
    nombre = config.NOMBRES_FUENTE[ladron.fuente]
    if ladron.fuente in reglas.fuentes_usadas:
        escribir(f"{nombre}:", centro, 18, 22, GRIS, centrado=True)
        # Cuadro relleno: marca de que esta fuente ya se usó
        draw.rect(centro - 58, 33, 116, 22, ladron.color)
        escribir("YA MINTIÓ", centro, 45, 23, config.NEGRO, centrado=True)
    else:
        escribir("MIENTE EN:", centro, 18, 22, GRIS, centrado=True)
        escribir(nombre, centro, 42, 30, ladron.color, centrado=True)


def _panel(reglas, ladron, mensaje, en_punto, seleccion, progreso):
    """Avisos: mensaje temporal, opciones de mentira y aviso de salida."""
    salida_abierta = reglas.creencia >= 3
    # Con la salida abierta ya no hay nada que mentir
    en_su_punto = en_punto and not salida_abierta
    # Si ya mintió aquí no se le ofrece mentir otra vez (sería un castigo)
    listo = en_su_punto and ladron.fuente in reglas.fuentes_usadas
    mostrar_opciones = en_su_punto and not listo
    if listo and mensaje == MENSAJE_LISTO:
        mensaje = ""            # para no escribirlo dos veces

    # Primero se calcula el alto según lo que haya que mostrar
    alto = 0
    if mensaje:
        alto += 30
    if mostrar_opciones:
        alto += 90
    if listo:
        alto += 30
    if salida_abierta:
        alto += 30
    if alto == 0:
        return
    alto += 12

    # Centrado; si el ladrón está en la mitad de abajo, el panel va arriba
    # (debajo de la barra) para no taparlo a él, al policía ni la salida
    x = (config.ANCHO - ANCHO_PANEL) / 2
    if ladron.y > config.ALTO / 2:
        y = config.ALTO_HUD + MARGEN
    else:
        y = config.ALTO - alto - MARGEN
    centro = x + ANCHO_PANEL / 2

    draw.rect(x, y, ANCHO_PANEL, alto, config.NEGRO, 0.75)
    _marco(x, y, ANCHO_PANEL, alto, ladron.color)
    y += 6

    if mensaje:
        escribir(mensaje, centro, y + 15, 28, config.BLANCO, centrado=True)
        y += 30

    if mostrar_opciones:
        _opciones(x, y, seleccion)
        if seleccion is None:
            instruccion = "Elige una versión"
        else:
            instruccion = "Mantén E para mentir"
        escribir(instruccion, centro, y + 47, 26, config.BLANCO, centrado=True)
        # Barra de progreso de la tecla E
        parte = max(0.0, min(1.0, progreso))
        draw.rect(x + 20, y + 65, ANCHO_PANEL - 40, 16, CASILLERO)
        draw.rect(x + 20, y + 65, (ANCHO_PANEL - 40) * parte, 16, ladron.color)
        _marco(x + 20, y + 65, ANCHO_PANEL - 40, 16, config.BLANCO, 1)
        y += 90

    if listo:
        escribir(MENSAJE_LISTO, centro, y + 15, 28, ladron.color, centrado=True)
        y += 30

    if salida_abierta:
        escribir("¡La policía se fue! Lleva a los tres a la SALIDA", centro, y + 15, 26,
                 config.BLANCO, centrado=True)


def _opciones(x, y, seleccion):
    """Las tres versiones con su tecla; la elegida sale en blanco."""
    for i, (tecla, version) in enumerate(zip("ZXC", config.VERSIONES)):
        ox = x + 20 + i * 147
        elegida = version == seleccion
        draw.rect(ox, y + 3, 136, 28, config.BLANCO if elegida else CASILLERO)
        _marco(ox, y + 3, 136, 28, config.BLANCO, 2 if elegida else 1)
        texto = f"{tecla}  {config.NOMBRES_VERSION[version]}"
        escribir(texto, ox + 68, y + 17, 26,
                 config.NEGRO if elegida else config.BLANCO, centrado=True)
