"""Policías 3D y pistola en primera persona, con modelos OBJ (assets/modelos/).

- Policía: animación por cuadros. Cada pose (caminar_00..07, apuntar_00, disparar_00..02,
  morir_00..07) es una malla con su display list; animar = elegir qué lista llamar.
- Pistola: arma.obj fija a la cámara, con mano y manga de cubos.
- Iluminación fija de OpenGL (GL_LIGHTING): el shader de lights.py usa gl_Normal tal cual
  (sirve para el mundo, que no se gira), pero los policías sí se giran. La luz fija de
  OpenGL transforma cada normal con la MODELVIEW, así que funciona con modelos rotados.

Si falta algún archivo se dibujan las figuras de cubos de antes (modelado jerárquico:
cada parte es un cubo colocado con glTranslatef / glRotatef dentro de glPushMatrix).
"""
import json
import math
import os

from OpenGL.GL import *

from game import config
from game.police import DURACION_DESTELLO
from render import efectos, mesh

_CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "assets", "modelos")

# Animación del policía
_ALTO_MODELO = 1.9                                 # alto del OBJ en metros
_ESCALA = config.ALTURA_POLICIA / _ALTO_MODELO     # para que coincida con su caja de impacto
_ZANCADA = 1.4             # metros que avanza en un ciclo completo de caminar (8 cuadros)
_DURACION_MORIR = 0.8      # segundos que dura la caída
_SEGUNDOS_CUERPO = 3.0     # luego el cuerpo deja de dibujarse
_BOCA_POLICIA = (0.90, 1.54, 0.153)   # punta de su pistola, en coordenadas del modelo

# Pistola en primera persona
_BOCA_ARMA = (0.29, 0.111, 0.003)     # punta del cañón de arma.obj

# Luz de atardecer (la misma dirección y colores que el shader de lights.py)
_SOL_DIR = (0.6, 0.55, 0.35, 0.0)     # w = 0: luz direccional (como el sol)
_SOL_COLOR = (1.0, 0.62, 0.45, 1.0)
_AMBIENTE = (0.40, 0.33, 0.55, 1.0)   # morado neón que llega de todas partes
_NIEBLA = (0.17, 0.09, 0.30, 1.0)

# Modelos cargados la primera vez que se dibujan (la ventana ya está abierta).
# None = aún no se intentó; {} = faltan y se usan cubos.
_policia = None    # {"caminar": [Malla...], "apuntar": [...], "disparar": [...], "morir": [...]}
_arma = None       # Malla o False


def _modelos_policia():
    global _policia
    if _policia is None:
        _policia = {}
        try:
            carpeta = os.path.join(_CARPETA, "policia")
            anim = {n: mesh.cargar_animacion(carpeta, n)
                    for n in ("caminar", "apuntar", "disparar", "morir")}
            if all(anim.values()):
                _policia = anim
        except Exception as error:     # archivo roto: seguimos con cubos
            print("No se pudo cargar el policía:", error)
    return _policia


def _modelo_arma():
    global _arma
    if _arma is None:
        _arma = False
        ruta = os.path.join(_CARPETA, "arma", "arma.obj")
        if os.path.exists(ruta):
            try:
                _arma = mesh.cargar(ruta)
            except Exception as error:
                print("No se pudo cargar el arma:", error)
    return _arma


# ---------------------------------------------------------------- iluminación fija

def _encender_luz(ambiente=_AMBIENTE):
    """Luz fija de OpenGL (tema del curso). Llamar con la cámara ya aplicada:
    glLightfv(GL_POSITION) multiplica la dirección por la MODELVIEW actual, así que
    la luz queda fija en el mundo y no se mueve con la cámara."""
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glLightfv(GL_LIGHT0, GL_POSITION, _SOL_DIR)
    glLightfv(GL_LIGHT0, GL_DIFFUSE, _SOL_COLOR)
    glLightfv(GL_LIGHT0, GL_SPECULAR, (0, 0, 0, 1))
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, ambiente)
    glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, GL_TRUE)  # caras vistas por detrás, también iluminadas
    # El color de glColor hace de material (ambiente y difuso)
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    # Escalamos el modelo: GL_NORMALIZE vuelve a dejar las normales de largo 1
    glEnable(GL_NORMALIZE)


def _apagar_luz():
    glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, GL_FALSE)
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (0.2, 0.2, 0.2, 1.0))   # valor por defecto
    glDisable(GL_NORMALIZE)
    glDisable(GL_COLOR_MATERIAL)
    glDisable(GL_LIGHT0)
    glDisable(GL_LIGHTING)


def _encender_niebla():
    """Niebla fija de OpenGL, igual a la del shader: lo lejano se funde con el morado."""
    glEnable(GL_FOG)
    glFogi(GL_FOG_MODE, GL_EXP)
    glFogf(GL_FOG_DENSITY, 0.018)
    glFogfv(GL_FOG_COLOR, _NIEBLA)


# ---------------------------------------------------------------- policía con modelo

def _cuadro_policia(anim, policia, t):
    """Elige la malla (cuadro de animación) según el estado del policía."""
    if not policia.vivo:
        cuadros = anim["morir"]
        i = int(policia.tiempo_caido / _DURACION_MORIR * len(cuadros))
        return cuadros[min(i, len(cuadros) - 1)]           # se queda en el último
    if policia.destello > 0:
        cuadros = anim["disparar"]
        avance = 1 - policia.destello / DURACION_DESTELLO  # 0 al disparar, 1 al terminar
        return cuadros[min(int(avance * len(cuadros)), len(cuadros) - 1)]
    if policia.alerta:
        return anim["apuntar"][0]
    # Caminar: el ciclo avanza al ritmo de la velocidad (metros recorridos / zancada).
    # El desfase según el inicio de la ruta evita que los tres pisen a la vez.
    cuadros = anim["caminar"]
    desfase = policia.ruta[0][0] * 0.37 + policia.ruta[0][1] * 0.21
    ciclo = t * config.VELOCIDAD_POLICIA / _ZANCADA + desfase
    return cuadros[int(ciclo * len(cuadros)) % len(cuadros)]


def _policia_modelo(anim, policia, t):
    glPushMatrix()
    glTranslatef(policia.x, 0, policia.z)
    glRotatef(-policia.yaw, 0, 1, 0)       # yaw 0 = +x, 90 = +z

    glPushMatrix()
    glScalef(_ESCALA, _ESCALA, _ESCALA)
    _encender_luz()
    _encender_niebla()
    _cuadro_policia(anim, policia, t).dibujar()
    glDisable(GL_FOG)
    _apagar_luz()

    # Fogonazo (sin luz: brilla por sí mismo)
    if policia.vivo and policia.destello > 0:
        glTranslatef(*_BOCA_POLICIA)
        _parte((0.05, 0, 0), (0.18, 0.18, 0.18), _AMARILLO)
        _parte((0.1, 0, 0), (0.08, 0.08, 0.32), _DORADO)
    glPopMatrix()

    if policia.vivo and policia.alerta:
        _exclamacion(t)
    glPopMatrix()
    glColor3f(1, 1, 1)


def dibujar_policia(policia, t):
    """En el mundo (cámara ya aplicada). Pies en (policia.x, 0, policia.z), mirando a
    policia.yaw; altura config.ALTURA_POLICIA. Camina si vive y no está en alerta;
    apunta en alerta; anima el disparo si policia.destello > 0; si no vive, cae según
    policia.tiempo_caido y a los 3 s deja de dibujarse."""
    if not policia.vivo and policia.tiempo_caido >= _SEGUNDOS_CUERPO:
        return
    anim = _modelos_policia()
    if anim:
        _policia_modelo(anim, policia, t)
    else:
        _policia_cubos(policia, t)


# ---------------------------------------------------------------- pistola con modelo

def _pistola_modelo(arma, retroceso, color, caminando_t):
    # El sol se coloca con la cámara del mundo todavía puesta: así la pistola recibe
    # la misma luz que el resto (si miras al sol, la ves iluminada de frente).
    _encender_luz((0.55, 0.47, 0.70, 1.0))

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()                       # coordenadas del ojo: la cámara mira hacia -z

    # Abajo a la derecha, balanceo al caminar y retroceso (va atrás y sube)
    glTranslatef(0.17 + 0.01 * math.sin(caminando_t),
                 -0.19 + 0.008 * abs(math.sin(caminando_t)) + 0.015 * retroceso,
                 -0.42 + 0.06 * retroceso)
    # arma.obj tiene el cañón hacia +x: girar 90 lo lleva a -z; unos grados más lo
    # inclinan hacia el centro de la pantalla
    glRotatef(104, 0, 1, 0)
    glRotatef(4, 1, 0, 0)
    glRotatef(18 * retroceso, 0, 0, 1)     # el cañón se levanta, girando en la empuñadura

    arma.dibujar()

    # Mano y manga (cubos con su sombreado propio, sin luz)
    _apagar_luz()
    _parte((-0.008, 0.02, 0), (0.06, 0.07, 0.07), _PIEL, 10)          # mano en la empuñadura
    _parte((-0.12, -0.075, 0.0), (0.085, 0.085, 0.2), color, 30)      # manga
    if retroceso > 0.6:                                                # fogonazo
        glTranslatef(*_BOCA_ARMA)
        _parte((0.02, 0, 0), (0.06, 0.06, 0.06), _AMARILLO)
        _parte((0.04, 0, 0), (0.025, 0.025, 0.11), _DORADO)

    glPopMatrix()


def dibujar_pistola(retroceso, color, caminando_t=0.0):
    """La pistola y la mano abajo a la derecha, fija a la cámara. Llamar después de
    dibujar el mundo; limpia la profundidad y usa su propia MODELVIEW (la restaura).
    retroceso: 0 a 1 (1 = acaba de disparar, con fogonazo). color: de la manga del ladrón."""
    glClear(GL_DEPTH_BUFFER_BIT)           # el arma nunca se mete en las paredes
    arma = _modelo_arma()
    if arma:
        _pistola_modelo(arma, retroceso, color, caminando_t)
    else:
        _pistola_cubos(retroceso, color, caminando_t)
    glColor3f(1, 1, 1)


# ---------------------------------------------------------------- figuras de cubos (respaldo)

# Brillo de cada cara según su orientación (da volumen sin luces ni texturas)
_ARRIBA, _FRENTE, _LADO, _ABAJO = 1.0, 0.85, 0.7, 0.5

_AZUL = config.AZUL_POLICIA
_AZUL_OSCURO = (30, 60, 140)
_PIEL = (235, 190, 150)
_DORADO = (255, 198, 92)
_NEGRO = (30, 30, 40)
_ROJO = (255, 59, 59)
_AMARILLO = (255, 230, 120)


def _tono(color, k):
    """Color 0-255 multiplicado por el brillo k."""
    glColor3f(color[0] / 255 * k, color[1] / 255 * k, color[2] / 255 * k)


def _cubo(ancho, alto, largo, color):
    """Cubo centrado en el origen. Ejes locales: x = largo (adelante), y = alto, z = ancho."""
    x, y, z = largo / 2, alto / 2, ancho / 2
    caras = (  # (brillo, cuatro vértices)
        (_ARRIBA, ((-x, y, -z), (-x, y, z), (x, y, z), (x, y, -z))),
        (_ABAJO, ((-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z))),
        (_FRENTE, ((x, -y, -z), (x, y, -z), (x, y, z), (x, -y, z))),
        (_FRENTE, ((-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z))),
        (_LADO, ((-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))),
        (_LADO, ((-x, -y, -z), (-x, y, -z), (x, y, -z), (x, -y, -z))),
    )
    glBegin(GL_QUADS)
    for brillo, vertices in caras:
        _tono(color, brillo)
        for v in vertices:
            glVertex3f(*v)
    glEnd()


def _parte(pos, tam, color, giro=0.0):
    """Cubo en pos (x, y, z) con tamaño tam = (ancho, alto, largo), girado 'giro' grados en z."""
    glPushMatrix()
    glTranslatef(*pos)
    glRotatef(giro, 0, 0, 1)
    _cubo(tam[0], tam[1], tam[2], color)
    glPopMatrix()


def _pierna(z, angulo):
    """Pierna que cuelga de la cadera (y = 0.85) y se balancea hacia adelante y atrás."""
    glPushMatrix()
    glTranslatef(0, 0.85, z)
    glRotatef(angulo, 0, 0, 1)
    _parte((0, -0.425, 0), (0.22, 0.85, 0.22), _AZUL_OSCURO)
    _parte((0.05, -0.8, 0), (0.24, 0.1, 0.34), _NEGRO)      # bota
    glPopMatrix()


def _brazo(z, angulo, pistola):
    """Brazo que cuelga del hombro (y = 1.6). Con pistola apunta al frente."""
    glPushMatrix()
    glTranslatef(0, 1.6, z)
    glRotatef(angulo, 0, 0, 1)
    _parte((0, -0.3, 0), (0.16, 0.6, 0.16), _AZUL)
    _parte((0, -0.64, 0), (0.14, 0.12, 0.14), _PIEL)        # mano
    if pistola:
        _parte((0.1, -0.64, 0), (0.07, 0.12, 0.25), _NEGRO)  # pistola
    glPopMatrix()


def _exclamacion(t):
    """Signo '!' rojo flotante sobre la cabeza (cubos de sección cuadrada: se ve desde todo lado)."""
    glPushMatrix()
    glTranslatef(0, 2.35 + 0.05 * math.sin(t * 5), 0)
    glRotatef(t * 90, 0, 1, 0)
    _parte((0, 0.15, 0), (0.12, 0.34, 0.12), _ROJO)
    _parte((0, -0.12, 0), (0.12, 0.12, 0.12), _ROJO)
    glPopMatrix()


def _policia_cubos(policia, t):
    """Respaldo si faltan los modelos: el policía hecho con cubos."""
    glPushMatrix()
    glTranslatef(policia.x, 0, policia.z)
    glRotatef(-policia.yaw, 0, 1, 0)       # yaw 0 = +x, 90 = +z

    # Caída hacia atrás (el frente es +x), pivotando en los pies
    if not policia.vivo:
        glRotatef(90 * min(policia.tiempo_caido / 0.5, 1.0), 0, 0, 1)

    alerta = policia.vivo and policia.alerta
    caminando = policia.vivo and not policia.alerta
    swing = 30 * math.sin(t * 6 + policia.x + policia.z) if caminando else 0.0

    # Piernas (en oposición)
    _pierna(-0.12, swing)
    _pierna(0.12, -swing)

    # Torso, cinturón y placa dorada en el pecho
    _parte((0, 1.25, 0), (0.5, 0.8, 0.3), _AZUL)
    _parte((0, 0.88, 0), (0.52, 0.08, 0.32), _NEGRO)
    _parte((0.155, 1.4, 0.12), (0.1, 0.12, 0.02), _DORADO)

    # Brazos: con la pistola al frente si está alerta; si camina, se balancean
    if alerta:
        _brazo(-0.33, 90, True)
        _brazo(0.33, 90, False)
    else:
        _brazo(-0.33, -swing, False)
        _brazo(0.33, swing, False)

    # Cabeza (desde ALTURA_CABEZA) y gorra
    alto_cabeza = config.ALTURA_POLICIA - config.ALTURA_CABEZA
    _parte((0, config.ALTURA_CABEZA + alto_cabeza * 0.4, 0), (0.28, 0.3, 0.28), _PIEL)
    _parte((0, config.ALTURA_POLICIA - 0.05, 0), (0.32, 0.1, 0.32), _AZUL_OSCURO)
    _parte((0.17, config.ALTURA_POLICIA - 0.1, 0), (0.3, 0.03, 0.12), _NEGRO)   # visera

    if alerta:
        _exclamacion(t)

    # Fogonazo en la punta de la pistola
    if policia.vivo and policia.destello > 0:
        _parte((0.78, 1.6, -0.33), (0.2, 0.2, 0.2), _AMARILLO)
        _parte((0.78, 1.6, -0.33), (0.1, 0.1, 0.35), _DORADO)

    glPopMatrix()
    glColor3f(1, 1, 1)


def _pistola_cubos(retroceso, color, caminando_t):
    """Respaldo si falta arma.obj: la pistola hecha con cubos."""
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()                       # la cámara mira hacia -z

    # Posición abajo a la derecha, balanceo al caminar y retroceso (sube y va atrás)
    glTranslatef(0.28 + 0.012 * math.sin(caminando_t),
                 -0.26 + 0.01 * abs(math.sin(caminando_t)) + 0.03 * retroceso,
                 -0.55 + 0.08 * retroceso)
    glRotatef(12 * retroceso, 1, 0, 0)     # el cañón se levanta un poco

    # Dentro de este bloque el cubo tiene: largo -> x, así que giramos 90 para que el
    # largo vaya hacia -z (adelante de la cámara)
    glRotatef(90, 0, 1, 0)
    _parte((0, 0, 0), (0.05, 0.07, 0.26), _NEGRO)                 # corredera
    _parte((-0.1, -0.08, 0), (0.045, 0.12, 0.06), _NEGRO, 15)     # empuñadura
    _parte((-0.1, -0.1, 0), (0.08, 0.1, 0.09), _PIEL)             # mano
    _parte((-0.12, -0.2, 0), (0.1, 0.18, 0.12), color)            # manga
    if retroceso > 0.6:                                           # fogonazo
        _parte((0.2, 0.0, 0), (0.06, 0.06, 0.06), _AMARILLO)
        _parte((0.2, 0.0, 0), (0.025, 0.025, 0.1), _DORADO)

    glPopMatrix()


# ---------------------------------------------------------------- ladrón en tercera persona

_ESTADOS_LADRON = ("quieto", "caminar", "apuntar")
_SEGUNDOS_QUIETO = 0.6     # cada cuadro de "quieto" dura esto (respiración lenta)
_RADIO_SOMBRA = 0.45
_ladrones = {}             # nombre -> {"quieto": [...], ...} | {"estatico": Malla} | {}


def _modelos_ladron(nombre):
    """Carga una sola vez por proceso (si los cuadros aparecen después, se ven al reiniciar).
    Prioridad: cuadros animados -> <nombre>.obj estático -> {} (figura de cubos)."""
    if nombre not in _ladrones:
        datos = {}
        carpeta = os.path.join(_CARPETA, nombre)
        try:
            anim = {e: mesh.cargar_animacion(carpeta, e) for e in _ESTADOS_LADRON}
            if all(anim.values()):
                datos = anim
        except Exception as error:     # cuadro roto o a medio escribir
            print("No se pudo cargar la animación de", nombre + ":", error)
        if not datos:
            ruta = os.path.join(carpeta, nombre + ".obj")
            if os.path.exists(ruta):
                try:
                    datos = {"estatico": mesh.cargar(ruta)}
                except Exception as error:
                    print("No se pudo cargar", ruta + ":", error)
        _ladrones[nombre] = datos
    return _ladrones[nombre]


def _ciclo_caminar(t):
    """Zancadas recorridas: el ciclo avanza al ritmo de la velocidad del jugador."""
    return t * config.VELOCIDAD_JUGADOR / _ZANCADA


def _cuadro_ladron(anim, estado, t):
    cuadros = anim.get(estado) or anim["quieto"]
    if estado == "caminar":
        i = int(_ciclo_caminar(t) * len(cuadros))
    elif estado == "quieto":
        i = int(t / _SEGUNDOS_QUIETO)
    else:
        i = 0
    return cuadros[i % len(cuadros)]


def _disco(radio_in, radio_out, color, alfa, y=0.02, lados=32):
    """Anillo plano en el piso (radio_in = 0 da un disco lleno)."""
    glColor4f(color[0] / 255, color[1] / 255, color[2] / 255, alfa)
    glBegin(GL_TRIANGLE_STRIP)
    for k in range(lados + 1):
        a = 2 * math.pi * k / lados
        c, s = math.cos(a), math.sin(a)
        glVertex3f(radio_out * c, y, radio_out * s)
        glVertex3f(radio_in * c, y, radio_in * s)
    glEnd()


def _piso_ladron(color, t):
    """Sombra circular y aro tenue del color del ladrón, sin luz ni escribir profundidad."""
    glDisable(GL_TEXTURE_2D)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_FALSE)                  # no tapan nada; se dibujan sobre el piso
    _disco(0.0, _RADIO_SOMBRA, (0, 0, 0), 0.45, y=0.015)
    pulso = 0.35 + 0.1 * math.sin(t * 3)
    _disco(0.52, 0.60, color, pulso, y=0.02)
    glDepthMask(GL_TRUE)
    glColor4f(1, 1, 1, 1)


def _ladron_modelo(datos, estado, t):
    glPushMatrix()
    if "estatico" in datos:
        # Respaldo sin cuadros: el modelo quieto con un rebote y balanceo al caminar
        if estado == "caminar":
            fase = 2 * math.pi * _ciclo_caminar(t)
            glTranslatef(0, 0.04 * abs(math.sin(fase)), 0)   # dos pasos por zancada
            glRotatef(3 * math.sin(fase), 1, 0, 0)           # se mece de lado a lado
        elif estado == "quieto":
            glScalef(1, 1 + 0.008 * math.sin(t * 2), 1)      # respiración
        malla = datos["estatico"]
    else:
        malla = _cuadro_ladron(datos, estado, t)
    _encender_luz()
    _encender_niebla()
    malla.dibujar()
    glDisable(GL_FOG)
    _apagar_luz()
    glPopMatrix()


def _ladron_cubos(estado, t, color):
    """Respaldo sin ningún OBJ: figura de cubos del color del ladrón (alto ~1.75 m)."""
    caminando = estado == "caminar"
    swing = 30 * math.sin(2 * math.pi * _ciclo_caminar(t)) if caminando else 0.0
    glPushMatrix()
    glScalef(0.85, 0.85, 0.85)             # las piezas son del policía (2.05 m)
    _pierna(-0.12, swing)
    _pierna(0.12, -swing)
    _parte((0, 1.25, 0), (0.5, 0.8, 0.3), color)
    _parte((0, 0.88, 0), (0.52, 0.08, 0.32), _NEGRO)
    if estado == "apuntar":
        _brazo(0.33, 90, True)             # brazo derecho (+z) al frente con la pistola
        _brazo(-0.33, -10, False)
    else:
        _brazo(-0.33, -swing, False)
        _brazo(0.33, swing, False)
    _parte((0, 1.85, 0), (0.28, 0.3, 0.28), _PIEL)
    _parte((0, 2.02, 0), (0.3, 0.06, 0.3), _NEGRO)          # pelo
    glPopMatrix()


def dibujar_ladron(nombre, estado, t, x, z, yaw, color, y=0.0):
    """En el mundo (cámara ya aplicada). nombre: "jason" | "lucia" | "cj";
    estado: "quieto" | "caminar" | "apuntar". Pies en (x, 0, z), mirando a yaw
    (0 = +x, 90 = +z). color: el del ladrón (aro a sus pies y figura de respaldo).
    Usa assets/modelos/<nombre>/quieto_00..03, caminar_00..07 y apuntar_00; si faltan,
    <nombre>.obj con un rebote al caminar; si tampoco está, una figura de cubos."""
    glPushMatrix()
    glTranslatef(x, 0, z)
    _piso_ladron(color, t)                 # sombra y aro se quedan en el suelo
    glTranslatef(0, y, 0)                  # y: altura del salto
    glRotatef(-yaw, 0, 1, 0)               # el modelo mira a +x
    datos = _modelos_ladron(nombre)
    if datos:
        _ladron_modelo(datos, estado, t)
    else:
        _ladron_cubos(estado, t, color)
    glPopMatrix()
    glColor3f(1, 1, 1)


# ---------------------------------------------------------------- tigre del zoológico
#
# Animación por cuadros (como el policía): cada cuadro es un OBJ de assets/modelos/tigre_anim/
# grabado en su display list. Elegir el cuadro es la lógica de animacion_tigre.py:
#   rondar -> caminar, perseguir -> correr, atacar -> atacar (sincronizado con el zarpazo),
#   recién herido -> herido, muerto -> caer (queda el último cuadro), sin moverse -> quieto.

_CARPETA_TIGRE = os.path.join(_CARPETA, "tigre_anim")
_SEGUNDOS_TIGRE = 4.0      # muerto: luego deja de dibujarse
_NARANJA = config.NARANJA_TIGRE
# Respaldo si falta el JSON: cuadros, cuadros por segundo y si se repite
_ANIM_TIGRE = {
    "quieto": {"cuadros": 6, "fps": 6, "bucle": True},
    "caminar": {"cuadros": 8, "fps": 9.6, "bucle": True},
    "correr": {"cuadros": 8, "fps": 9.8, "bucle": True},
    "atacar": {"cuadros": 8, "fps": 12, "bucle": False},
    "herido": {"cuadros": 4, "fps": 12, "bucle": False},
    "caer": {"cuadros": 8, "fps": 10, "bucle": False},
}
_POR_ESTADO = {"rondar": "caminar", "perseguir": "correr", "atacar": "atacar"}
_tigre = None              # {"caminar": [Malla...], ...} o {} (faltan: cubos)
# Datos que actualizar_efectos_tigre guarda por tigre (id): velocidad y temporizadores
_seguimiento = {}


def _modelos_tigre():
    """Carga una sola vez los 42 cuadros. Si falta alguno, {} y se dibujan cubos."""
    global _tigre
    if _tigre is None:
        _tigre = {}
        try:
            with open(os.path.join(_CARPETA_TIGRE, "tigre_animaciones.json"),
                      encoding="utf-8") as archivo:
                _ANIM_TIGRE.update(json.load(archivo)["animaciones"])
            cuadros = {}
            for anim, datos in _ANIM_TIGRE.items():
                cuadros[anim] = mesh.cargar_animacion(_CARPETA_TIGRE, "tigre_" + anim)
                if len(cuadros[anim]) != datos["cuadros"]:
                    raise FileNotFoundError("faltan cuadros de " + anim)
            _tigre = cuadros
        except Exception as error:
            print("No se pudo cargar el tigre animado:", error)
    return _tigre


def _indice(anim, t):
    """Cuadro que toca t segundos después de empezar la animación."""
    d = _ANIM_TIGRE[anim]
    i = int(t * d["fps"])
    if d["bucle"]:
        return i % d["cuadros"]
    return min(i, d["cuadros"] - 1)        # sin bucle: se queda en el último


def _duracion(anim):
    d = _ANIM_TIGRE[anim]
    return d["cuadros"] / d["fps"]


def _t_desde_zarpazo(tigre):
    """Segundos desde el último zarpazo (el enfriamiento empieza lleno al golpear)."""
    return config.TIGRE_SEGUNDOS_ENTRE_ZARPAZOS - tigre.enfriamiento


def _cuadro_tigre(tigre):
    """(animación, índice de cuadro) según el estado del tigre."""
    if not tigre.vivo:
        return "caer", _indice("caer", tigre.tiempo_caido)
    if tigre.herido < _duracion("herido"):
        return "herido", _indice("herido", tigre.herido)
    anim = _POR_ESTADO.get(tigre.estado, "quieto")
    if anim == "atacar":
        t = _t_desde_zarpazo(tigre)
        if t >= _duracion("atacar"):       # entre zarpazos espera quieto
            return "quieto", _indice("quieto", tigre.t_estado)
        return "atacar", _indice("atacar", t)
    velocidad = _seguimiento.get(id(tigre), {}).get("velocidad")
    if velocidad is not None and velocidad < 0.05:
        return "quieto", _indice("quieto", tigre.t_estado)
    return anim, _indice(anim, tigre.t_estado)


def actualizar_efectos_tigre(tigre, dt):
    """Lanza los efectos del tigre (llamar en cada paso, después de mover al tigre):
    fx_zarpazo delante desde el cuadro 3 de 'atacar', fx_polvo en las patas al correr
    y fx_huella de vez en cuando al caminar. También mide su velocidad (para 'quieto')."""
    datos = _seguimiento.setdefault(id(tigre), {"x": tigre.x, "z": tigre.z, "velocidad": 0.0,
                                                "t_zarpazo": 99.0, "polvo": 0.0,
                                                "huella": 0.0, "pie": 1})
    if dt > 0:
        datos["velocidad"] = math.hypot(tigre.x - datos["x"], tigre.z - datos["z"]) / dt
    datos["x"], datos["z"] = tigre.x, tigre.z
    if not tigre.vivo:
        return
    # Hacia dónde mira (yaw 0 = +x, 90 = +z) y su costado
    fx, fz = math.cos(math.radians(tigre.yaw)), math.sin(math.radians(tigre.yaw))
    px, pz = -fz, fx

    # Zarpazo: cuando el tiempo desde el golpe cruza el cuadro 3 de 'atacar'
    t_z = _t_desde_zarpazo(tigre)
    inicio = 2 / _ANIM_TIGRE["atacar"]["fps"]
    if tigre.estado == "atacar" and datos["t_zarpazo"] < inicio <= t_z:
        efectos.lanzar("fx_zarpazo", tigre.x + fx * 1.3, 1.0, tigre.z + fz * 1.3, 1.5, 6 / 18)
    datos["t_zarpazo"] = t_z

    moviendo = datos["velocidad"] > 0.3
    # Polvo en las patas traseras al correr, cada 0.25 s
    datos["polvo"] -= dt
    if tigre.estado == "perseguir" and moviendo and datos["polvo"] <= 0:
        datos["polvo"] = 0.25
        lado = datos["pie"] = -datos["pie"]
        efectos.lanzar("fx_polvo", tigre.x - fx * 0.8 + px * 0.25 * lado, 0.25,
                       tigre.z - fz * 0.8 + pz * 0.25 * lado, 0.8, 0.6)
    # Huellas de vez en cuando (una pata cada 0.9 s), se borran en 6 s
    datos["huella"] -= dt
    if moviendo and datos["huella"] <= 0:
        datos["huella"] = 0.9
        lado = datos["pie"] = -datos["pie"]
        efectos.lanzar("fx_huella", tigre.x + fx * 0.6 + px * 0.2 * lado, 0.012,
                       tigre.z + fz * 0.6 + pz * 0.2 * lado, 0.32, 6.0,
                       suelo=True, yaw=tigre.yaw)


def _aro_tigre(t):
    """Aro naranja tenue a sus pies (para verlo de lejos). glPushAttrib guarda el estado."""
    glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glDisable(GL_TEXTURE_2D)
    glDisable(GL_LIGHTING)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_FALSE)
    glPushMatrix()
    glScalef(1.7, 1, 0.75)                 # el cuerpo es largo en x
    pulso = 0.22 + 0.08 * math.sin(t * 4)
    _disco(0.95, 1.05, _NARANJA, pulso, y=0.02)
    glPopMatrix()
    glPopAttrib()
    glColor4f(1, 1, 1, 1)


def _tigre_cubos():
    """Respaldo si falta tigre.obj: tigre de cubos naranja (mismo tamaño, mira a +x)."""
    negro = (40, 25, 20)
    _parte((0, 0.5, 0), (0.42, 0.36, 1.3), _NARANJA)               # tronco
    for x in (-0.35, 0.0, 0.35):                                    # rayas
        _parte((x, 0.69, 0), (0.43, 0.02, 0.08), negro)
    _parte((0.75, 0.6, 0), (0.34, 0.32, 0.32), _NARANJA)           # cabeza
    _parte((0.93, 0.55, 0), (0.2, 0.14, 0.08), (255, 235, 210))    # hocico
    for z in (-0.09, 0.09):
        _parte((0.92, 0.66, z), (0.05, 0.05, 0.02), _AMARILLO)     # ojos
        _parte((0.72, 0.8, z), (0.07, 0.08, 0.07), _NARANJA)       # orejas
    for x in (-0.5, 0.5):                                           # patas
        for z in (-0.14, 0.14):
            _parte((x, 0.18, z), (0.12, 0.36, 0.12), _NARANJA)
    _parte((-0.85, 0.62, 0), (0.07, 0.07, 0.5), _NARANJA, 35)       # cola


def dibujar_tigre(tigre, t):
    """En el mundo (cámara ya aplicada). Pies en (tigre.x, 0, tigre.z), mirando a tigre.yaw
    (0 = +x, 90 = +z). Elige el cuadro con _cuadro_tigre; muerto se desploma y a los 4 s
    deja de dibujarse. Sin los OBJ, dibuja el tigre de cubos."""
    if not tigre.vivo and tigre.tiempo_caido >= _SEGUNDOS_TIGRE:
        return
    efectos.sombra(tigre.x, tigre.z, 1.4)
    glPushMatrix()
    glTranslatef(tigre.x, 0, tigre.z)
    glRotatef(-tigre.yaw, 0, 1, 0)         # el modelo mira a +x
    if tigre.vivo:
        _aro_tigre(t)
    cuadros = _modelos_tigre()
    if cuadros:
        anim, i = _cuadro_tigre(tigre)
        _encender_luz()
        _encender_niebla()
        cuadros[anim][i].dibujar()         # escala 1.0: ya mide lo real
        glDisable(GL_FOG)
        _apagar_luz()
    else:
        _tigre_cubos()
    glPopMatrix()
    glColor3f(1, 1, 1)
