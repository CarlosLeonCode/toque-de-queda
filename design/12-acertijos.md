# Acertijos y Monserrate

Estado: escrita el 28 de diciembre de 2026 a pedido del autor. Ese día **aprobó empezar por la torre**: los cuatro acertijos de los pisos y la tarjeta. Monserrate entró después, el mismo día. Los acertijos de los otros mapas siguen como propuesta **[P]**.

## Reglas

- Se resuelven mirando el lugar: la pista y la solución están a la vista, en el mismo piso o en el mismo mapa.
- **Nunca frenan la historia.** Dan algo útil, abren un atajo o cuentan algo.
- La libreta (tecla J) guarda la pista leída, para no tener que volver.
- Cada uno usa algo propio del lugar. Ninguno se repite.

## La torre: un acertijo por piso

Los cuatro forman una cadena. Al final está la tarjeta del teleférico. Al construirla se ajustó a lo que ya había en cada piso: el reloj quedó en el 3, donde acampaban los vecinos, y el altar en el 4, frente a la puerta sellada del 401.

| Piso | Qué se ve | Cómo se resuelve | Qué da |
|---|---|---|---|
| **1. Portería** | La minuta de don Álvaro: le dejó la llave del aseo a doña Nubia, la del 704 | Abrir el buzón 704 y, con la llave, el cuarto de aseo | Tres fusibles |
| **2. El ascensor** | La caja de fusibles y una etiqueta medio quemada | El más grueso para el motor, el más delgado para la luz y el que sobra para las puertas | El ascensor anda entre el 5 y el 1. Se oye a 30 metros |
| **3. El reloj cucú** | Un cucú parado y una nota: "sale a la hora en que nos encerraron" | Poner las 9. La hora está en el decreto del toque de queda, pegado dentro del ascensor | La llave de un cajón con comida, cinta y una carta |
| **4. El 401** | Un candado de cuatro números y un altar con una foto | La carta dice que la clave es la fecha de su primer día de trabajo; la foto la tiene: 27 de septiembre, 2709 | El apartamento de don Efraín, que manejaba el teleférico, y la **tarjeta** |

- Lo que se lee queda anotado en la nota de la tecla J.
- El candado se puede abrir sin haber leído la carta: quien mire bien la foto no tiene que devolverse.
- Detrás del baño del 401 alguien golpea. Esa puerta no se abre.
- La tarjeta abre Monserrate en el mapa de la ciudad.
- Código en `prototype/src/riddles/`; las piezas, en `art/src/torre.py` y `art/src/apto_401.py`.

## Uno por mapa

| Mapa | Acertijo | Qué da |
|---|---|---|
| **El Centro** | En la iglesia hay cuatro velas apagadas; el orden está en el vitral | La sacristía, con sedantes |
| **El cementerio** | La lista del jardinero nombra una tumba con una letra borrada | Lo que él escondió ahí |
| **Hayuelos** | El directorio del centro comercial tiene tres locales marcados; juntos dan la clave de la bodega | Munición y una prenda |
| **El instituto** | Doce frascos numerados y uno fuera de lugar | El archivo: por qué hubo una sola dosis |
| **El aeropuerto** | Un recibo de equipaje y una banda con maletas iguales | Un atajo que se salta parte de la oleada |

## Monserrate, el mapa oculto

**Cómo se llega.** Con la tarjeta, Monserrate se enciende en el mapa de la ciudad. Se sube en la cabina, y durante el viaje se ve toda Bogotá a oscuras. Nadie en la historia lo menciona.

**Qué hay arriba.** La estación, las escaleras, el santuario blanco, el mirador y los puestos de comida cerrados. Casi no hay infectados: es el único lugar en silencio del juego.

**Qué aporta a la historia**

1. **La vista.** En toda la ciudad quedan tres luces: Hayuelos, el instituto y el aeropuerto. Quien sube sabe a dónde ir antes de que se lo digan.
2. **La foto.** En el puesto del fotógrafo está la de la familia, del año pasado, con el perro. Si se la pasa a Lucía por debajo de la puerta, esa noche no golpea, sin gastar sedante. En los dos finales la tiene en la mano.
3. **La campana.** Se puede tocar una sola vez. Los infectados de La Candelaria y El Centro caminan hacia el cerro y esas calles quedan casi vacías por un día. Y toda la ciudad sabe que queda alguien vivo: el final lo recuerda.

**Desde cuándo.** Se puede conseguir desde el Día 23. Es opcional y dura unos 15 minutos.

## Cómo quedó Monserrate

- En el juego desde el 28 de diciembre de 2026: cabina, estación, plaza, mirador, puestos, santuario y torre de la campana, con doce objetos y tres infectados.
- Arriba también está el libro de viajes de don Efraín, que cuenta qué pasó con los que subieron.
- La ciudad que se ve abajo tiene calles, manzanas y torres. Está a oscuras: solo brillan las tres luces de la historia. Su trazado es inventado **[P]**.
- **Falta comparar el santuario con fotos reales.**
- Los textos son propuestas **[P]**.

## Qué falta para hacerlo

- **Los mapas:** son objetos y puertas que se suman a lo que ya está.
