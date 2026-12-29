# De la ciudad real al juego

Estado: el 27 de diciembre de 2026 se aclaró que **los modelos son la base** de los edificios que salgan del mapa real: si un edificio se ve de cierta manera por fuera, por dentro se arma con el modelo base de ese tipo. Lo marcado con **[P]** es propuesta.

## Quién decide qué

| El mapa real (OpenStreetMap y Catastro) | Nuestros modelos |
|---|---|
| Por dónde van las calles | Cómo se ve cada fachada |
| Dónde queda cada edificio, su ancho y su fondo | Cómo es por dentro |
| Hacia qué calle mira | Muebles, colores, objetos y quién vivía ahí |
| Lugares con nombre | Los lugares de la historia, hechos a mano |

## Lo que trae el mapa de La Candelaria

Medido el 27 de diciembre de 2026 en un rectángulo de unos 940 por 720 m ([imagen](planos/candelaria-real.png)):

- 945 edificios en OpenStreetMap. El 82 % toca a un vecino: son cuadras continuas.
- Solo 21 dicen cuántos pisos tienen. **Los pisos salen del catastro de la ciudad**, que los tiene todos (ver la revisión de abajo).
- Según el tamaño: 364 casas angostas, 335 casas anchas, 150 edificios grandes, 47 con nombre propio y 49 anexos. El reparto es una estimación por medidas: el mapa no dice si hay patio ni de qué material son.

## Revisión con Google Maps

Hecha el 27 de diciembre de 2026, zona por zona. Google Maps solo se miró: los planos se dibujan con datos abiertos.

**Lo que estaba bien:** las calles. Los datos de OpenStreetMap son del 27 y 28 de diciembre de 2026, y coinciden con Google en las siete zonas.

**Lo que faltaba:** los edificios. OpenStreetMap tiene pocos contornos fuera de La Candelaria, y las manzanas quedaban en blanco. El [catastro de Bogotá](https://datosabiertos.bogota.gov.co/dataset/construccion) publica cada construcción con su número de pisos (actualizado el 7 de diciembre de 2026, licencia CC BY 4.0). Los planos reales se volvieron a dibujar con esos datos.

| Zona | Edificios antes | Construcciones ahora | Predios de 1 y 2 pisos | De 3 y 4 | De 5 a 9 | De 10 o más |
|---|---|---|---|---|---|---|
| [La Candelaria](planos/candelaria-real.png) | 945 | 2.535 | 59 % | 24 % | 11 % | 6 % |
| [El Centro](planos/centro-real.png) | 299 | 2.159 | 34 % | 28 % | 25 % | 13 % |
| [El cementerio](planos/cementerio-real.png) | 52 | 1.816 | 52 % | 41 % | 6 % | 0 % |
| [La plaza de mercado](planos/paloquemao-real.png) | 69 | 662 | 70 % | 25 % | 4 % | 1 % |
| [La universidad](planos/universidad-real.png) | 89 | 331 | 54 % | 32 % | 10 % | 5 % |
| [El instituto](planos/instituto-real.png) | 34 | 137 | 59 % | 14 % | 18 % | 9 % |
| [Hayuelos](planos/hayuelos-real.png) | 69 | 700 | 69 % | 8 % | 22 % | 2 % |

Una construcción es una parte de un edificio con la misma altura, así que un edificio puede tener varias. Los porcentajes cuentan predios, por su parte más alta.

**Lo que se corrige en el juego:**

- **El instituto** queda al norte de la Calle 26, del mismo lado que la universidad, en la Carrera 50. Lo teníamos al sur y unos 450 metros más al occidente.
- **El Metro** pasa por encima de la Calle 26 en la Avenida Caracas, sobre un puente propio de 215 metros [terminado en 2026](https://www.canalcapital.gov.co/actualidad/linea-1-metro-bogota-puente-ferroviario-avenida-caracas-calle-26/). Las fotos de Google todavía no lo muestran.
- **San Victorino** queda al occidente de la Carrera Décima, y en el plano del juego está al oriente. Se decide cuando la zona ya se pueda caminar.
- **Detrás del cementerio** hay casas y talleres bajos, pared con pared, y no terreno vacío.

## Las familias [P]

Una familia es una fachada y un interior que se corresponden: la ventana de afuera es la ventana de adentro.

| Familia | Cuándo se usa | Interior | Estado |
|---|---|---|---|
| **Casa angosta** | Hasta 9 m de ancho | Zaguán, sala, cocina, patio, alcobas arriba | Las seis casas aprobadas |
| **Casona con patio** | De 9 a 16 m | Cuartos alrededor de un patio central | Por modelar |
| **Edificio de ladrillo** | Más de 16 m, barrios de ladrillo | Local abajo y apartamentos arriba, con el plano de una, dos o tres habitaciones | Por modelar, con los apartamentos de la torre |
| **Torre** | A mano, donde la historia la pide | Portería, pasillos y los mismos apartamentos | En marcha |
| **Lugar especial** | A mano | Único | Según la historia |

## Cómo se adapta un modelo a un terreno real [P]

- **No se estira:** una puerta estirada se nota. Las fachadas y los cuartos se arman por módulos (puerta, ventana, balcón, local) y se suman hasta llenar el ancho.
- **Lo que varía en cada edificio:** color, zócalo, balcón, módulos en espejo, muebles, estado del desastre y objetos. Sale siempre igual para el mismo edificio, para que al volver nada haya cambiado de lugar.
- **El interior se carga al acercarse** y se descarga al alejarse. Lo saqueado se recuerda.
- **La historia manda:** la casa de los abuelos, la tienda de doña Rosa y los demás lugares con historia se ponen a mano, no por sorteo.
- **No se copia quién vive de verdad en cada casa:** números, nombres e historias son inventados.

## Por dónde empezar [P]

**Decidido el orden:** primero se cierra la torre, con los apartamentos 501, 502 y 503. La ciudad real viene después.

Una prueba con una cuadra real antes de hacer la zona completa: calles del mapa, unas veinte casas con las seis que ya existen y todas las puertas abiertas. Si se ve bien y corre fluido, se modelan la casona y el edificio de ladrillo.

## Fuentes

- Mapa: [OpenStreetMap](https://www.openstreetmap.org/copyright), licencia ODbL. Hay que dar crédito a sus colaboradores, también dentro del juego.
- Edificios y número de pisos: [Construcción, Bogotá D.C.](https://datosabiertos.bogota.gov.co/dataset/construccion), Unidad Administrativa Especial de Catastro Distrital, licencia CC BY 4.0.
