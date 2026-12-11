# Tres Balas

Videojuego del curso de Computación Gráfica inspirado en el refrán **"Tres personas hacen un tigre"**.

Es un juego de disparos en 3D y en primera persona, hecho con PyGame y PyOpenGL. Tres ladrones con máscara de tigre roban un banco y tienen que escapar de tres policías con solo tres balas cada uno. Una partida dura como máximo 3 minutos.

## La historia y el refrán

Jason, Lucia y CJ entran a robar la bóveda de un banco. Suena la alarma, la policía los rodea y tienen que llegar a la furgoneta con el diamante.

El refrán chino dice que si una sola persona cuenta que hay un tigre en el mercado nadie le cree, pero si lo cuentan tres, todos lo creen. En el juego todo va de a tres: tres ladrones, tres balas, tres policías. Al escapar, tres testigos solo vieron las máscaras y juran que "fue un tigre". Como lo dicen tres, la ciudad lo cree: el final muestra el zoológico, con el único tigre de verdad junto al diamante, y el titular **"Tres testigos lo confirman: un tigre robó el banco"**.

## Requisitos

- Python 3 (probado con 3.14)
- Una computadora con OpenGL
- `pygame>=2.4` con Python 3.13 o anterior; `pygame-ce>=2.5` con Python 3.14 o posterior, porque `pygame` no publica paquetes para esa versión (`requirements.txt` elige solo)
- `PyOpenGL>=3.1.7`
- `numpy>=1.21`

## Instalar y ejecutar

Abre una terminal dentro de la carpeta del proyecto.

**Linux**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

Si falta GLU (error al llamar `gluPerspective` o `gluOrtho2D`), instálalo con el gestor de paquetes: `libglu1-mesa` en Ubuntu/Debian, `glu` en Arch.

**Windows** (PowerShell o CMD)

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Si PowerShell no deja activar el entorno, usa CMD.

## Cómo se juega

1. Pulsa `Enter` en el título y otra vez en las instrucciones.
2. Empiezas en la entrada del banco. Rodea la pared que tienes enfrente, cruza el salón y entra a la **bóveda** por el aro de neón.
3. Junto al diamante aparece "E: tomar el diamante". Pulsa `E`: suena la alarma y las luces de sirena se encienden.
4. Sal a la calle por una de las puertas de abajo y llega a la **furgoneta** (tiene un rayo turquesa que se ve desde lejos).

El objetivo actual siempre está arriba al centro y parpadea en el minimapa (arriba a la derecha).

### Reglas

| Regla | Valor |
|---|---|
| Ladrones (son tus vidas) | 3: Jason, luego Lucia, luego CJ |
| Balas por ladrón | 3, sin recarga |
| Disparos que aguanta un ladrón | 3 |
| Disparos para derribar a un policía | 1 a la cabeza o 2 al cuerpo |
| Policías | 3: uno en el salón, uno frente a la bóveda y uno en la calle |
| Visión del policía | 12 m, 90° en total, y ninguna pared en medio |
| Disparo del policía | tras verte 1 s; luego uno cada 1,5 s; acierta el 70 % |
| Tiempo | 3 minutos |

- Un policía que te ve se detiene, te apunta y muestra un **"!"** rojo; en el minimapa su punto pasa de azul a rojo. Si le das al cuerpo y no cae, se gira hacia ti.
- Cuando un ladrón cae, entra el siguiente por la puerta del banco con vida y balas llenas, y nadie le acierta durante 2 segundos. El diamante se conserva y los policías derribados no vuelven.
- Sin balas todavía puedes escapar corriendo. No hace falta derribar a nadie.
- **Ganas** si llegas a la furgoneta con el diamante.
- **Pierdes** si caen los tres ladrones o se acaba el tiempo.

### Controles

| Tecla | Acción |
|---|---|
| Mouse | Mirar (queda encerrado en la ventana durante la partida) |
| `W` `A` `S` `D` | Moverse (`A` y `D` caminan de lado) |
| Flecha arriba / abajo | Avanzar / retroceder |
| Flecha izquierda / derecha | Girar (por si el mouse no funciona) |
| Clic izquierdo | Disparar |
| `E` | Tomar el diamante |
| `Enter` | Avanzar en el título y las instrucciones; jugar otra vez en las pantallas finales |
| `R` | Reiniciar. En plena partida hay que pulsarla **dos veces** en menos de 2 segundos (está junto a la `E`); en las pantallas finales basta una |
| `Esc` | Salir del juego (en plena partida, dos veces en menos de 2 s) |

## Estructura del código

```
main.py            bucle principal (paso fijo de 1/60 s), teclado y mouse
scenes.py          título, instrucciones, juego, derrota y zoológico; une lógica y dibujo
game/              lógica: no importa pygame ni OpenGL
  config.py        números de las reglas, tamaños y colores
  level.py         mapa en rejilla, colisiones, línea de vista y rutas de patrulla
  player.py        jugador: mirar (yaw, pitch) y caminar con colisiones
  police.py        policías: patrulla, visión, disparo y vida
  shooting.py      rayo del disparo contra paredes y policías
  rules.py         balas, vida, ladrones, botín, tiempo, victoria y derrota
  transforms.py    matrices 3x3 de rotación y traslación (cola del tigre)
render/            dibujo: solo lee el estado
  canvas.py        ventana; modo 3D (perspectiva) y modo 2D (HUD y menús)
  camera.py        cámara en primera persona con gluLookAt
  world.py         banco, calle, cielo, diamante y furgoneta; texturas generadas
  lights.py        shader GLSL: luz de Lambert, sirena y niebla
  actors.py        policías animados y revólver (modelos OBJ; cubos de respaldo)
  mesh.py          cargador de mallas OBJ con texturas
  hud.py           mira, balas, vida, tiempo, objetivo y minimapa
  zoo.py           escena final del zoológico
  draw.py          formas 2D: rectángulos, círculos y sprites
  text.py          texto como textura
  textures.py      imagen a textura OpenGL
assets/sprites/    imágenes de los personajes (PNG)
assets/modelos/    modelos 3D en OBJ: policía (cuadros de animación), arma, diamante, tigre y ladrones
tests/             pruebas automáticas
tools/             scripts de Blender: sprites y conversión de modelos a OBJ
```

La lógica (`game/`) trabaja en el plano (x, z) en metros; la altura solo existe al dibujar. Como no importa PyGame ni OpenGL, se puede probar sin abrir una ventana. `render/` solo lee ese estado y lo dibuja.

## Temas del curso usados

| Tema | Para qué | Archivo |
|---|---|---|
| Proyección en perspectiva (`gluPerspective`) y ortográfica (`gluOrtho2D`) | Mundo 3D y HUD 2D en la misma ventana | `render/canvas.py` |
| Cámara con yaw, pitch y `gluLookAt` | Vista en primera persona | `game/player.py`, `render/camera.py` |
| Prueba de profundidad | Lo cercano tapa lo lejano; la pistola nunca entra en las paredes | `render/canvas.py`, `render/actors.py` |
| Modelado con cubos y quads | Paredes, pisos, furgoneta, policías y pistola | `render/world.py`, `render/actors.py` |
| Modelado jerárquico (`glPushMatrix`, `glTranslatef`, `glRotatef`) | Colocar policías, revólver y figuras de respaldo | `render/actors.py` |
| Carga de mallas OBJ (como `LoadMesh` de la semana 11) | Policía, revólver, diamante, tigre y ladrones | `render/mesh.py` |
| Animación por cuadros (cambiar de display list) | El policía camina, apunta, dispara y cae | `render/actors.py` |
| Iluminación fija de OpenGL (`GL_LIGHTING`, `GL_LIGHT0`) | Modelos que giran y zoológico 3D | `render/actors.py`, `render/zoo.py` |
| Cuádricas GLU (`gluSphere`, `gluCylinder`) | Halo del diamante, haces de luz, barrotes y árboles | `render/world.py`, `render/zoo.py` |
| Texturas y `glTexCoord` | Paredes, pisos y edificios con texturas generadas con numpy; personajes y texto | `render/world.py`, `render/textures.py`, `render/text.py` |
| Shaders GLSL e iluminación difusa (Lambert) | Luz del atardecer, sirena roja y azul, niebla | `render/lights.py` |
| Display lists | El escenario se arma una vez y se reutiliza | `render/world.py` |
| Mezcla (blending) | Transparencias y luces que se suman | `render/canvas.py`, `render/world.py` |
| `GL_TRIANGLE_FAN` y `GL_QUAD_STRIP` | Sol, cielo en degradado, círculos y el tigre | `render/world.py`, `render/draw.py`, `render/zoo.py` |
| Transformaciones (`glTranslatef`, `glRotatef`) | El tigre camina y se da la vuelta en la jaula | `render/zoo.py` |
| Rayos y vectores | Disparo, visión de los policías y colisiones | `game/shooting.py`, `game/police.py`, `game/level.py` |

## Pruebas

Con el entorno activado, desde la carpeta del proyecto:

```bash
python -m unittest discover tests
```

Son 78 pruebas: reglas, mapa y colisiones, jugador, policías, disparo, cargador OBJ y flujo de pantallas (ganar, perder, reiniciar, menús). No abren ventana.

## Sprites y modelos

Los PNG de `assets/sprites/` y los OBJ de `assets/modelos/` ya vienen incluidos: **para jugar no hace falta generar nada**. Si falta un modelo, el juego dibuja una figura de cubos en su lugar.

Volver a generarlos (`blender --background --python tools/render_sprites.py` o `tools/convertir_modelos.py`) requiere Blender y los modelos originales, que **no están en el repositorio**.

## Créditos

Modelos 3D, convertidos con Blender para este juego:

- [Jason Duval](https://sketchfab.com/3d-models/jason-duval-c9f2a54d84ac4c00a8eaf663076a9b76), de Lil Mesh, [CC-BY 4.0](http://creativecommons.org/licenses/by/4.0/).
- [Lucia Caminos GTA VI](https://sketchfab.com/3d-models/lucia-caminos-gta-vi-2243e9ee634843abbacbc6c1fb5fab18), de zeyadmohabdullah, [CC-BY 4.0](http://creativecommons.org/licenses/by/4.0/).
- [CJ_Animated Gta Character Rigged Game Ready](https://sketchfab.com/3d-models/cj-animated-gta-character-rigged-game-ready-fb56820f65cb4c79824d65ed18aad2f3), de PreciousBrow5463, [CC-BY 4.0](http://creativecommons.org/licenses/by/4.0/).

- Policía: *The Amazing Spider-Man 2* (móvil), Gameloft. Revólver Colt Python y joya azul: *Resident Evil: Deadly Silence* (DS), Capcom. Tigre: *Ōkami HD*, Capcom. Obtenidos de The Models Resource.

Proyecto fan académico, sin fines comerciales y de uso privado para el curso. Los personajes y modelos son propiedad de Rockstar Games, Gameloft/Marvel y Capcom.
