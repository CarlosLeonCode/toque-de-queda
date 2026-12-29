# Guías externas que usamos

Revisado el 27 de diciembre de 2026: [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills), de Abhishek Barali y colaboradores, licencia Apache 2.0. Son 82 guías para varios motores. Se leyeron las que tocan a este juego. **No se instaló nada ni se copió código:** solo se anotó lo que aplica. Todo lo de abajo es **[P]** hasta probarlo.

| Qué | Qué cambia en el juego | Cuándo |
|---|---|---|
| [Enemigos](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/HEAD/skills/disciplines/game-ai/SKILL.md) | Reglas para que el infectado sea justo y no se trabe ([04-infectados.md](04-infectados.md)) | Primer infectado |
| [Supervivencia](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/HEAD/skills/genres/survival-crafting/SKILL.md) | Dos pruebas automáticas: que cada receta se pueda completar con lo que hay en el mapa, y que la comida alcance | Cocina y hambre |
| [Diálogos](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/HEAD/skills/disciplines/dialogue-systems/SKILL.md) | Conversaciones como datos, cada línea con su código, y una prueba que recorre todos los caminos. Permite traducir el juego sin rehacerlo | Día 0 |
| [Modelos](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/HEAD/skills/web-engines/threejs-gltf-loading/SKILL.md) | Comprimir los modelos sin perder las piezas con nombre, como puertas y cajones | Antes de publicar |
| [Cámara](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/HEAD/skills/disciplines/camera-systems/SKILL.md) | Suavizado que se siente igual en cualquier computador, para los tirones en tercera persona | Después del salto |
| [Pruebas](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/HEAD/skills/web-engines/web-game-playtest/SKILL.md) | Probar también en una pantalla chica, con la tecla sostenida y al reiniciar | Cada entrega |

## La comida tiene que alcanzar

En este juego lo saqueado **no vuelve a aparecer**, y cada día se gasta comida para dos. La guía avisa que un mapa vaciado sin reposición hace que la gente abandone. La decisión se mantiene, porque la historia es corta y empuja a ir más lejos, pero hay que **contar**: la comida de cada zona debe cubrir los días que la historia pasa ahí, con margen para quien no encuentra todo.

## Peso de la descarga

Medido el 27 de diciembre de 2026: los archivos del nivel pesan 18,8 MB, o 6,8 MB con la compresión normal de un servidor web (gzip). Falta probar la compresión propia de los modelos.
