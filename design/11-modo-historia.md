# Modo historia: días, encargos y vida en cada zona

Estado: pedido por el autor el 28 de diciembre de 2026: los mapas se sienten solos y no hay nada que hacer. Lo marcado con **[P]** es propuesta sin aprobar y se ajusta jugando. La base es [01-historia.md](01-historia.md).

**En el juego desde el 28 de diciembre de 2026:** los días 23 a 32 completos, con los dos finales, el refugio de Hayuelos con nueve personas, el perro de la cuadra, la madre en el 502, las palomas de la plaza y de San Victorino, la gente de la iglesia con sus dos intercambios, y un encargo corto en el cementerio, El Centro, Hayuelos, el instituto y el aeropuerto. Los textos están en `prototype/src/story/script.ts` y `prototype/src/folk/lines.ts`.

## La idea

Cada día hay **una razón para salir** y cada zona tiene **vida y algo que hacer**. El jugador siempre puede saber qué hace falta en casa, pero nadie lo obliga a ir en orden ni hay reloj en pantalla.

## Cómo es un día

1. **Despertar** en el 502. Letrero con el número del día.
2. **Mirar qué falta.** La madre lo dice en una o dos frases. La alacena lo muestra.
3. **Salir**, buscar y volver.
4. **Repartir la comida** en la cocina: tres platos, para Lucía, la madre y el padre, y un agua **[P]**. Si no alcanza, el jugador decide quién come. Todavía no se cocina: solo cuenta lo que se come frío.
5. **Llevarle el plato a Lucía** y dejarlo en la puerta. Si se queda un momento, ella se calma.
6. **Dormir.** Pasa el día y se guarda la partida.

- **Lo que falta se lee** con la tecla **J**, en una nota escrita a mano: dos o tres líneas, nunca una lista larga **[P]**.
- **Hambre sin barras**, como está en [03-objetos.md](03-objetos.md): se nota en la respiración, en la carrera y en lo que se oye en la casa. Nadie muere solo por hambre.
- **El padre no miente, pero calla.** Hasta Hayuelos solo dice que Lucía está enferma. Hay pistas: el candado por fuera, el plato que vuelve arañado, los golpes de noche.

## Los primeros días

**Aprobado por el autor el 28 de diciembre de 2026:** estos cuatro días, en este orden, empezando por el 23. Los textos y los detalles de cada uno siguen siendo propuesta **[P]**.

| Día | Qué hace falta | A dónde lleva | Qué cambia |
|---|---|---|---|
| **23. La alacena** | Comida para tres y agua | La Candelaria | Se aprende el día completo. De noche se oye el primer golpe en la puerta |
| **24. El perro** | Enterrarlo y conseguir herramientas | El cementerio | Hay una tumba. La madre pregunta por qué lo dejaron entrar |
| **25. Que duerma** | Sedantes; los golpes atraen infectados a la torre | El Centro | Con el sedante hay silencio. Con cada dosis dura menos |
| **26. Irse** | Llave, gasolina y lo que quepa | El Centro y La Candelaria | La alacena no da más. Salen hacia Hayuelos |

## Etapa 2: los días en Hayuelos

**Aprobado por el autor el 28 de diciembre de 2026:** estos cuatro días, en este orden, empezando por el 27, y que los echen si descubren a Lucía. Los textos y los detalles siguen siendo propuesta **[P]**. Usa lugares que ya existen: la inspección, el cuarto de escondite, la enfermería, la radio, el tablero de aportes, el barrio, el Yumbo, el CAI y la bomba. No hace falta agrandar el mapa.

**La idea:** en la torre el peligro estaba afuera. Aquí también está adentro, porque la gente que ayuda a la familia es la misma que la echaría si supiera la verdad.

| Día | Qué hace falta | A dónde lleva | Qué cambia |
|---|---|---|---|
| **27. La regla** | Entrar con Lucía escondida: un sedante para que duerma dentro de la maleta grande, y un aporte de comida | La inspección y el cuarto de escondite | La centinela revisa brazos, no maletas. La madre la distrae. Desde esa noche hay un secreto |
| **28. Ganarse el puesto** | Traer lo que pide el tablero y cerrar un paso por donde entran infectados | El Yumbo y el barrio | El grupo empieza a confiar. Hay que llevarle el plato a Lucía sin que nadie lo siga |
| **29. El doctor** | Medicinas para Rincón, que ya sabe la verdad | La droguería y el CAI | Cuenta lo de la única dosis. Explica que a Lucía no la calma el plato, sino que él se quede en la puerta |
| **30. El último vuelo** | Salir del refugio con Lucía | La radio, y de ahí al instituto | El sedante ya no hace efecto. La radio anuncia el vuelo y van a revisar los cuartos |

### El secreto

- **Sin barras.** Se nota en la gente: dejan de hablar cuando él entra, la centinela lo sigue con la mirada, el de la libreta pregunta por qué lleva dos platos.
- **Lo que delata:** entrar al cuarto cuando alguien mira, dejar a Lucía sin sedante de noche y no aportar.
- **Lo que protege:** esperar a que nadie mire, agacharse, aportar y hacer favores.
- **Si lo descubren, no se pierde la partida:** los echan antes de tiempo. Se quedan sin cama, sin cocina y sin los favores, y la historia sigue en el instituto con menos cosas.
- **Si llega al Día 30 sin que lo descubran,** quienes recibieron ayuda abren la puerta y le dan algo para el camino.

### La madre

Cada noche dice algo distinto sobre quedarse o irse. El Día 29 pide contarle la verdad al grupo, por el bebé que duerme al lado. No tiene razón ni se equivoca: el juego no lo resuelve.

## Etapa 3: el tramo final

**Aprobado por el autor el 28 de diciembre de 2026:** los días 31 y 32, en ese orden, con los dos finales y la madre herida, no infectada. Los textos y los detalles siguen siendo propuesta **[P]**. Son dos días sin saqueo libre: se entra con lo que se guardó. Usa lugares que ya existen: la caseta, el laboratorio, la salida trasera, el control de síntomas, las cinco entradas de la oleada, la puerta 34 y la escalera del avión.

**La idea:** el padre siempre cuidó a Lucía al otro lado de una puerta. Aquí la lleva de la mano.

| Día | Qué hace falta | A dónde lleva | Qué cambia |
|---|---|---|---|
| **31. Una sola** | Entrar por la dosis y salir con ella | El instituto | Queda una sola dosis en la nevera. La madre sostiene la reja para que él salga y queda herida |
| **32. El último vuelo** | Cruzar el terminal con las dos y llegar al avión | El aeropuerto | El ejército no deja subir a nadie con síntomas. Rincón está en la fila. Hay que elegir |

### Día 31: el instituto

1. **Entra solo.** La madre se queda en la caseta con Lucía. Es el edificio con más infectados del juego.
2. **Dos maneras de hacerlo.** Con gasolina en la planta vuelve la luz: se ve bien, pero el ruido los despierta. A oscuras y agachado se tarda más y casi no se gastan balas.
3. **La dosis.** Al sacarla de la nevera suena la alarma.
4. **La huida.** Sin tiempo para pelear, hasta la salida trasera. La madre sostiene la reja. **Queda herida, no infectada:** desde ahí camina despacio y no puede correr.

### Día 32: el aeropuerto

1. **Lucía sale de la maleta.** Es la primera vez que se la ve desde el Día 0. Ya no hay sedante que sirva.
2. **De la mano.** Si él está cerca, ella camina tranquila; si se aleja, se queda quieta y golpea lo que tenga al lado, y eso atrae infectados. Es lo que se aprendió en su puerta. Los infectados no la atacan.
3. **La oleada** entra por cinco lados del terminal. No se gana: se atraviesa.
4. **Las luces de la pista.** Si el jugador las reparó antes, el avión espera más y la última parte es menos dura.
5. **El control.** "Sin síntomas." Lucía no pasa.

### La decisión

Sin menú y sin letrero: hay dos personas, y él camina hacia una con la dosis en la mano.

| | **Arrodillarse frente a Lucía** | **Entregársela a Rincón** |
|---|---|---|
| Lo que pasa | La dosis funciona despacio. El avión se va sin ellos | El doctor sube con la muestra. La madre no sube: se queda |
| La última imagen | Los tres en una carretera al amanecer. Lucía dice su primera palabra | El padre se sienta al lado de Lucía, sin puerta en medio. El avión se hace pequeño |
| Lo que queda abierto | El doctor, sin muestra, da un nombre: el lugar donde se hizo la dosis | Un radio, tiempo después: "Funciona. Vengan" |
| Continuará | En otra ciudad de Colombia | En otra ciudad de Colombia |

### Lo que el final recuerda

Pequeñas cosas en la última escena, sin explicarlas: quiénes de los 43 subieron, según a cuántos ayudó; si la vela del cementerio sigue encendida; si la señora de la iglesia supo la noticia; si el perro de la cuadra espera en la puerta de la torre.

## Vida en cada zona [P]

Nada de esto toca los niveles ya calculados: son piezas aparte que se mueven.

| Zona | Lo que se mueve | Algo que hacer |
|---|---|---|
| **La Candelaria** | Palomas que se espantan y delatan, ropa tendida, periódicos, el perro de la cuadra | Darle comida al perro: acompaña un rato y gruñe si hay infectados cerca |
| **El Centro** | Palomas en San Victorino, plásticos de los puestos, un helicóptero que pasa | La señora de la iglesia cambia velas por sedantes |
| **El cementerio** | Gallinazos, hojas, velas encendidas | Enterrar al perro; prender una vela por alguien |
| **Hayuelos** | Sobrevivientes que cocinan, vigilan y duermen; humo | Llevar aportes al tablero y ganarse la entrada a la bodega |
| **El instituto** | Luces que fallan, papeles, goteo | Devolver la luz para abrir la puerta de tarjeta |
| **El aeropuerto** | Sirenas de luz, bolsas, maletas, el avión con sus luces | Encender las luces de la pista |

- **Las palomas no son adorno:** si se espantan, los infectados cercanos miran hacia allá. Se pueden espantar a propósito para despistar.
- **Gente de verdad, poca:** cada sobreviviente tiene nombre, una frase propia y una razón para estar ahí.
- Los personajes vivos son modelos propios, del mismo estilo que los vecinos del Día 0.

## Los 43 de la iglesia

**Aprobado por el autor el 28 de diciembre de 2026.** El bus que salió de la iglesia de El Centro hacia Tunja, el día 9, **no pasó de Hayuelos**. Casi toda la gente del refugio viene de esa iglesia. Por eso los dos carteles dicen "SOMOS 43": cuarenta se fueron, tres se quedaron y otros tres se sumaron en el camino.

- **Nadie lo explica.** Alguien en Hayuelos lo menciona de paso, y el jugador une las dos cosas.
- **Un encargo sin objetos:** volver a la iglesia y contarle a la señora de las velas que llegaron.
- Ningún otro lugar usa el número 43.

**Los refugios son seguros:** los infectados no viven en la iglesia ni entran a ella. Quien persigue se queda en la puerta. El refugio de Hayuelos funciona igual **[P]**.

## Orden de construcción

1. El Día 23 completo, de despertar a dormir.
2. La vida de cada zona, a medida que funcione.
3. Los sobrevivientes y sus encargos.
4. Los días 24, 25 y 26, en ese orden.
