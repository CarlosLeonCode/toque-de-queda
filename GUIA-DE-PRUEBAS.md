# Guía de pruebas

Modo de prueba: http://localhost:5173/game?dev (antes, `npm --prefix prototype run dev`).
Usa una partida aparte: no toca la partida normal. No sale en la versión publicada.

## El panel
Se ve al abrir el juego y al pausar con **Esc**.

| Botón | Qué hace |
|---|---|
| **0** | Empieza desde el principio, con el Día 0 |
| **23 a 32** | Empieza ese día, con linterna, machete, revólver, vendas y comida |
| **Antes de elegir el final** | Al lado del avión, para ver los dos finales |
| **Ir a una zona** | Viaja aunque el mapa de la historia la tenga cerrada |
| **Infectados quietos** | Para mirar los mapas con calma |
| **Caminar rápido** | Tres veces más rápido |
| **Lo que pide el día** | Entrega los objetos que faltan ese día |
| **Curarme** | Quita las heridas |
| **Tarde, Atardecer, Noche** | Cambia la hora del día |
| **Atuendos y morrales** | Pone y quita prendas, y cambia el tamaño del morral |
| **Linterna y luces** | Da la linterna, velas, fósforos y pilas |
| **Radio y casetes** | Da la radio y hace sonar cada casete |
| **Todo el botín** | Da cualquier objeto del juego |

**P**, mientras se juega, marca una falla: guarda el día, la zona y el punto exacto. En el panel, **Copiar todas** las deja listas para pegar en el chat.
**F3** muestra los cuadros por segundo. **V** cambia de cámara. **T**, en la calle de La Candelaria, cambia entre el Día 0 y la invasión, solo en este modo.

## Ver los mapas desde arriba

En `?dev`, oprime **Cámara libre** o la tecla **G** mientras juegas. El mundo espera y nadie te ataca.

| Tecla | Qué hace |
|---|---|
| **WASD**, Espacio y **C** | Moverte, subir y bajar. Mayús va más rápido y la rueda cambia la velocidad |
| **1** | El mapa entero desde arriba |
| **2** | El mapa entero desde una esquina. Cada vez que la oprimes pasa a la siguiente |
| **3** | A la altura del papá |
| **Q / E** | Quitar o poner techos |
| **K / B** | Más luz / sin bruma |
| **Esc** | Elegir otro mapa en «Ir a una zona», sin importar la historia |
| **G** | Volver al papá |

## Para qué sirve cada cosa
En el morral (**Tab**), cada objeto dice para qué sirve y **R** lo usa.

| Objeto | Cómo se usa |
|---|---|
| **Vendas** | **H**, quieto: cura una herida |
| **Alcohol** | Desde el morral, con una venda: cura todas las heridas |
| **Botella, lata** | Desde el morral, **R** la pone en la mano y clic o **X** la lanza. Los infectados van al ruido. La botella se rompe; la lata se puede recoger |
| **Fósforos, velas** | **F**, si no hay linterna. Un fósforo dura unos segundos; con una vela, dos minutos |
| **Comida que se come fría, agua** | Para la mesa de la casa. Comer o beber en la calle devuelve el aire |
| **Comida cruda** | No se come: sirve de aporte en el refugio |
| **Cinta** | Repara un arma gastada |
| **Sedante** | Para Lucía, en su puerta |
| **Gasolina** | **E** junto a una moto o un carro sin tanque |
| **Pilas** | Las piden el doctor y otra gente |

## 1. Los mapas
Con infectados quietos y caminar rápido, en cada una de las siete zonas:
- [ ] Nada flota, parpadea ni se cruza con otra cosa.
- [ ] Se entra a los edificios con puerta y se puede salir.
- [ ] No hay dónde quedarse trabado ni por dónde caerse.
- [ ] Los letreros se leen bien.
- [ ] No se ve vacío al fondo.

## 2. La historia
Un día por vez, con los infectados activos:
- [ ] La nota (**J**) deja claro qué hacer.
- [ ] El día se puede terminar.
- [ ] Al dormir, llega el día siguiente.
- [ ] Día 27: la entrada al refugio con la maleta.
- [ ] Día 31: la dosis, la alarma y la puerta de atrás.
- [ ] Día 32: el aeropuerto con Lucía de la mano.
- [ ] Los dos finales.

## 3. Una vez de corrido
Sin `?dev`, desde **Empezar de nuevo**, como si fuera la primera vez.

## Los acertijos de la torre

Se resuelven en cualquier día, desde el 23. Lo que se lee queda anotado en la nota (**J**).

1. **Portería:** la minuta del escritorio, el buzón 704 y el cuarto de aseo, donde están los fusibles.
2. **Piso 2:** la caja de fusibles. De izquierda a derecha: 20, 10, 30. El ascensor empieza a andar entre el 5 y el 1.
3. **Piso 3:** el reloj cucú a las 9. La hora está en el decreto pegado dentro del ascensor.
4. **Piso 4:** el candado del 401 es 2709, la fecha de la foto del altar. Adentro está la tarjeta del teleférico.

La radio se prueba con el modo `?dev`: empieza en el morral, con pilas y un casete de salsa.

## Monserrate

Con la tarjeta del 401 aparece en el mapa de la ciudad (**M**). Arriba: **E** en el mirador para ver las tres luces, en el puesto de fotos para llevarse la de la familia y en la torre para tocar la campana, una sola vez. Se baja desde la cabina, eligiendo a dónde ir en el mapa.
