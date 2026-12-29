# Los infectados

Estado: en definición desde el 27 de diciembre de 2026. Lo marcado con **[P]** es una propuesta que se ajusta jugando. La historia está en [01-historia.md](01-historia.md) y los objetos en [03-objetos.md](03-objetos.md).

**En el juego desde el 27 de diciembre de 2026:** tres infectados en la calle del Día 23. Ven, oyen, persiguen, pierden el rastro y agarran. Las heridas, las vendas y la muerte también están: con una herida corre a 4,0 m/s, con dos cojea a 1,6 y a la tercera vuelve al último guardado. Las vendas se usan desde el morral, toman tres segundos quieto y curan una herida. La pelea también está: golpear, derribar, rematar manteniendo E, desgaste y cinta, y las cuatro armas de fuego. Valores que se eligieron al programarlo **[P]**: la linterna prendida se ve desde 20 m; en la oscuridad ven hasta un 60 % de la distancia; un salto se oye a 3 m y una puerta a 6 m.

El primero es el **vendedor de arepas**, el de la ruana. El jugador lo conoció el Día 0.

## Si te agarra

**Decidido:** hay un **forcejeo**. Al soltarte quedas **herido**. **A la tercera herida sin curarte, mueres** y vuelves al último guardado.

| Heridas | Cómo se nota **[P]** | Qué cambia **[P]** |
|---|---|---|
| **Una** | Se agarra el brazo y respira fuerte | Corre un poco menos |
| **Dos** | Cojea y la ropa está rota | No puede correr |
| **Tres** | Cae | Último guardado |

- **Forcejeo [P]:** se aprieta **E** rápido durante un segundo y medio. Al soltarte lo empujas y queda aturdido unos tres segundos.
- **Curarse [P]:** las vendas quitan una herida; el vendaje limpio quita dos. Toma unos segundos quieto.
- Las heridas no se curan solas ni empeoran con el tiempo **[P]**.
- **Son rasguños, no mordidas [P].** Una mordida infecta, y el padre no se infecta en esta historia.
- Sin barra de vida: se ve en el cuerpo, en las manos y en la forma de caminar.

## Cómo te encuentra [P]

| | De pie | Corriendo | Agachado |
|---|---|---|---|
| **Te ve de frente** hasta | 14 m | 14 m | 7 m |
| **Te oye** hasta | 4 m | 12 m | 1 m |

- No ve a través de paredes ni de carros, y casi no ve de lado.
- Una botella rota se oye a 18 m. El ascensor se oye en toda la torre.
- La luz de la linterna o del farol se ve desde más lejos que el padre.

## Cómo se comporta [P]

1. **Vaga** despacio por una zona corta, y a veces se queda quieto.
2. **Sospecha:** oyó o vio algo, se detiene y va a mirar.
3. **Persigue:** más rápido que caminar, más lento que correr. Se le puede ganar, pero correr hace ruido y cansa.
4. **Te pierde:** llega al último lugar donde te vio, busca unos segundos y vuelve a vagar.

En cada estado suena y se mueve distinto, para que se entienda sin iconos en pantalla.

## Para que sea justo [P]

- **No reacciona al instante:** sospecha entre dos y cinco décimas de segundo antes de perseguir, y menos si está muy cerca.
- **No duda en el borde:** empieza a perseguir a una distancia y abandona a otra mayor. Con un solo número, cambiaría de idea a cada paso.
- **Mira la cabeza y el pecho,** no los pies: así un muro bajo tapa a quien se agacha, pero no a quien está de pie.
- **No adivina:** al perderte va al último lugar donde te vio, nunca a donde estás de verdad.
- **No se queda trabado:** si no avanza durante dos segundos, busca otro camino; si falla dos veces, desiste y vuelve a vagar.

## Si le ganas

**Decidido:** el jugador elige entre dos cosas distintas.

| | Derribarlo | Rematarlo |
|---|---|---|
| **Qué pasa** | Queda en el piso y **se levanta más tarde** | **Cae para siempre** |
| **Qué cuesta** | Poco | **Ruido, cansancio y filo del arma** |
| **Qué deja** | La zona sigue siendo peligrosa | La zona queda más tranquila, y la historia lo recuerda |

Cómo funcionaría **[P]**:

- Se derriba con golpes, con un empujón al soltarse o por la espalda. Se levanta después de uno o dos minutos.
- Rematar es una acción aparte: hay que acercarse al que está en el piso y mantener la tecla. Nunca ocurre por accidente.
- El remate se oye como una carrera, a unos 12 m, y baja el desgaste del arma más que un golpe normal.
- Los rematados siguen en el mismo lugar los días siguientes.
- **La historia:** cuando el doctor explica que hay una cura, habla distinto según cuántos remató el jugador. No cambia el final ni la ciudad siguiente.

## Cuántos y qué tan distintos

Estado, 28 de diciembre de 2026: en el juego.

- **No son copias:** la ropa, la estatura, el paso y la voz cambian en cada uno, y siguen iguales al volver a cargar. Los tres de la calle de La Candelaria quedan como se modelaron.
- **Cuántos por zona [P]:** seis en Hayuelos, diez en El Centro, cuatro en el cementerio y ocho en el instituto. Como máximo doce por zona, para que el juego siga a 60 cuadros por segundo.
- **Rematar con un arma de fuego en la mano** usa la culata: no gasta balas ni daña el arma.
- **Por modelar [P]:** un estudiante con morral, un oficinista de traje.
