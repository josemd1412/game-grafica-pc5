"""Números y colores del juego. Todo lo ajustable está aquí.

La lógica trabaja en el plano (x, z), en METROS. La altura (y) solo existe al dibujar.
Ángulo `yaw` en grados: 0 = hacia +x, 90 = hacia +z, -90 = hacia -z.
"""

# Ventana
ANCHO = 960
ALTO = 640
FPS = 60
CAMPO_VISION = 70.0          # grados, para gluPerspective
SENSIBILIDAD_RATON = 0.15    # grados por píxel

# Mundo
CASILLA = 2.0                # metros por casilla del mapa
ALTURA_PARED = 3.0
ALTURA_OJOS = 1.6

# Colores (R, G, B) de 0 a 255
FONDO = (27, 16, 53)
PARED = (74, 52, 122)
PISO_BANCO = (45, 31, 82)
CALLE = (35, 28, 48)
BLANCO = (240, 238, 250)
NEGRO = (10, 8, 16)
AMARILLO = (255, 198, 92)
ROSA = (255, 79, 163)
TURQUESA = (46, 230, 214)
AZUL_POLICIA = (61, 123, 255)
ROJO_ALERTA = (255, 59, 59)
NARANJA_TIGRE = (255, 138, 31)

# Reglas
TIEMPO_PARTIDA = 180.0
BALAS_POR_LADRON = 3
VIDA_LADRON = 3              # disparos que aguanta
LADRONES = (
    {"nombre": "jason", "titulo": "Jason", "color": AMARILLO},
    {"nombre": "lucia", "titulo": "Lucia", "color": ROSA},
    {"nombre": "cj", "titulo": "CJ", "color": TURQUESA},
)

# Jugador
RADIO_JUGADOR = 0.4
VELOCIDAD_JUGADOR = 4.0      # metros por segundo

# Policías
VIDA_POLICIA = 2             # disparos al cuerpo; a la cabeza basta 1
RADIO_POLICIA = 0.5
ALTURA_CABEZA = 1.7          # la cabeza va de aquí a ALTURA_POLICIA
ALTURA_POLICIA = 2.05
VELOCIDAD_POLICIA = 1.5
VISION_DISTANCIA = 12.0    # a 14 m el policía del salón veía la entrada al empezar
VISION_ANGULO = 90.0         # grados en total
SEGUNDOS_PARA_REACCIONAR = 1.0
SEGUNDOS_ENTRE_DISPAROS = 1.5
PRECISION_POLICIA = 0.7      # probabilidad de acertar

# Usados por la escena del zoológico
NOMBRES_VERSION = {"lancha": "lancha", "moto": "moto", "helicoptero": "helicóptero"}

# Cámara en tercera persona (render/camera.py y game/shooting.py)
ALTURA_PIVOTE = 1.55         # punto sobre el jugador alrededor del cual orbita la cámara
DISTANCIA_CAMARA = 3.2       # metros detrás del ladrón
LADO_CAMARA = 0.55           # metros a la derecha (hombro derecho)
DISTANCIA_APUNTANDO = 1.6    # al apuntar la cámara se acerca...
LADO_APUNTANDO = 0.7         # ...y se pega más al hombro
MARGEN_CAMARA = 0.2          # distancia mínima a paredes, suelo y techo

# Tigre del zoológico (segundo escenario)
TIGRE_VIDA = 4                 # disparos al cuerpo (a la cabeza cuentan doble)
TIGRE_VELOCIDAD = 3.4          # algo más lento que el jugador: se puede escapar
TIGRE_VELOCIDAD_RONDAR = 1.2
TIGRE_VISION = 14.0
TIGRE_ALCANCE = 1.6
TIGRE_SEGUNDOS_ENTRE_ZARPAZOS = 1.2
TIGRE_RADIO = 0.6              # para el disparo: cilindro del cuerpo
TIGRE_ALTURA = 1.65             # generoso: un disparo recto desde el hombro (1.55 m) le da
TIGRE_ALTURA_CABEZA = 1.3

# Salto (barra espaciadora)
SALTO_VELOCIDAD = 5.0          # m/s hacia arriba al despegar
GRAVEDAD = 14.0                # m/s²: sube unos 0,9 m y vuelve al suelo en ~0,7 s

# Giro del cuerpo como en GTA: el ladrón mira hacia donde camina (grados por segundo)
GIRO_CUERPO = 600.0
