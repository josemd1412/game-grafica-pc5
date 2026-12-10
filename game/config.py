"""Números y colores del juego. Todo lo ajustable está aquí."""

# Ventana y mapa
ANCHO = 960
ALTO = 640
CASILLA = 32
COLUMNAS = 30
FILAS = 20
ALTO_HUD = 64          # la barra de estado tapa las 2 primeras filas del mapa
FPS = 60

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
NARANJA_TIGRE = (255, 138, 31)     # solo para el rumor y el tigre

# Reglas
TIEMPO_PARTIDA = 180.0             # segundos
SOSPECHA_MAXIMA = 100.0
SOSPECHA_POR_SEGUNDO_VISTO = 30.0
SOSPECHA_BAJA_POR_SEGUNDO = 2.0
CASTIGO_REPETIR = 20.0
CASTIGO_CONTRADECIR = 25.0
VERSIONES = ("lancha", "moto", "helicoptero")
NOMBRES_VERSION = {"lancha": "lancha", "moto": "moto", "helicoptero": "helicóptero"}

# Ladrones, en el orden de las teclas 1, 2, 3
LADRONES = (
    {"nombre": "jason", "titulo": "Jason, La Voz", "fuente": "telefono", "color": AMARILLO},
    {"nombre": "lucia", "titulo": "Lucia, La Sombra", "fuente": "vehiculo", "color": ROSA},
    {"nombre": "cj", "titulo": "CJ, El Hacker", "fuente": "computadora", "color": TURQUESA},
)
NOMBRES_FUENTE = {"telefono": "Teléfono", "vehiculo": "Vehículo", "computadora": "Computadora"}
SEGUNDOS_PARA_MENTIR = {"telefono": 0.5, "vehiculo": 1.5, "computadora": 3.0}

# Movimiento
RADIO_PERSONAJE = 12
VELOCIDAD_LADRON = 140.0           # píxeles por segundo
VELOCIDAD_POLICIA = 60.0

# Visión de los policías
CONO_RADIO = 160.0
CONO_ANGULO = 60.0                 # grados en total
CONO_RAYOS = 20
