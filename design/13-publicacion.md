# Publicación

Estado: revisión del 28 de diciembre de 2026. **No se ha publicado nada.** Las decisiones marcadas con **[P]** esperan al autor.

## Qué se publica

`npm --prefix prototype run build` deja el juego en `prototype/dist`: 231 archivos, 84 MB. Para abrirlo se bajan 17,5 MB, y cada zona suma entre 4 y 12 la primera vez que se visita. Funciona dentro de una subcarpeta. Si una descarga se corta, se intenta de nuevo hasta tres veces.

El modo de prueba (`?dev`) no sale en esa versión.

## Dónde

**Netlify**, decidido por el autor el 28 de diciembre de 2026. Lo sube él mismo.

1. Construir: `npm --prefix prototype run build`.
2. Entrar a la cuenta antes de subir. Sin sesión, el sitio queda con una contraseña temporal.
3. Arrastrar la carpeta `prototype/dist` a https://app.netlify.com/drop. Para actualizar, arrastrarla en la sección *Deploys* del sitio.
4. Si la subida se traba, usar su programa de terminal: Netlify recomienda menos de 50 MB para arrastrar, y el juego pesa 84. Ningún archivo pasa de 10 MB.

**Límite del plan gratis** (consultado el 28 de diciembre de 2026):

| Cuenta | Límite al mes | Alcanza para |
|---|---|---|
| Creada desde el 4 de septiembre de 2025 | 300 créditos: 15 por cada subida y 20 por GB | Unas 180 descargas completas, o unas 470 personas que solo lleguen a la primera calle |
| Creada antes, con el plan gratis anterior | 100 GB | Unas 1.280 descargas completas |

Al agotarse los créditos, Netlify pausa **todos los sitios de la cuenta** hasta el ciclo siguiente. Conviene usar una cuenta sin otros sitios importantes y subir solo cuando haya un cambio que valga la pena.

Fuentes: [créditos](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/), [plan anterior](https://docs.netlify.com/manage/billing/billing-for-legacy-plans/legacy-pricing-plans/) y [arrastrar la carpeta](https://docs.netlify.com/start/quickstarts/netlify-drop-quickstart/).

Si se queda corto, itch.io acepta el juego sin cambios: hasta 500 MB en total y 200 MB por archivo.

## Licencias

**Aprobadas por el autor el 28 de diciembre de 2026: uso no comercial.** El resumen está en [LICENCIA.md](../LICENCIA.md) y los textos oficiales, en `licencias/`. Salen con el juego y se nombran en Créditos.

El autor firma como **CarlosLeonCode** (decidido el 28 de diciembre de 2026), sin correo ni enlaces. El nombre va en la línea «Required Notice» de `LICENCIA.md` y en los créditos del juego.

| Parte | Licencia |
|---|---|
| Código | PolyForm Noncommercial 1.0.0 |
| Modelos, historia, textos e imágenes propias | CC BY-NC-SA 4.0 |
| Grabaciones de otros | La de cada una, en `CREDITS.md` |

- La grabación de la Plaza de Bolívar es CC BY-NC: **el juego tampoco lo puede monetizar el autor** mientras la use.
- La música del juego y de la radio (tema principal, cumbia, salsa, vallenato y carranga) fue creada por el autor con Suno para uso no comercial y aparece en los créditos del juego.
- three.js es MIT: su aviso va en `LICENCIA-three.txt`. posthog-js, que envía las estadísticas, es Apache 2.0 y MIT: el suyo va en `LICENCIA-posthog.txt`.
- La letra del juego es propia (`art/src/letra.py`).
- El centro comercial, el aeropuerto y otros lugares aparecen con su nombre real. Las marcas de productos están parodiadas. Esto no lo revisó un abogado.

## El código, abierto a colaborar

Decidido por el autor el 28 de diciembre de 2026. La presentación está en [README.md](../README.md) y la guía, en [CONTRIBUTING.md](../CONTRIBUTING.md). Con la condición de no ganar dinero, el nombre correcto es **código disponible**, no *open source*.

**Reglas de colaboración aprobadas por el autor el 28 de diciembre de 2026:** qué cambios se admiten y cuáles no, el uso de inteligencia artificial, la revisión sin plazos y la licencia de lo que se aporta. Están en [CONTRIBUTING.md](../CONTRIBUTING.md) y salen de las decisiones firmes de `AGENTS.md`: si cambia una, se cambia la otra el mismo día.

Al crear el repositorio en GitHub hay que activar:

1. **Avisos privados de seguridad** (*Private vulnerability reporting*): `SECURITY.md` depende de eso.
2. **Protección de `main`:** nada entra sin *pull request*, sin la revisión del autor y sin que pase «Reglas y compilación».
3. **Unir cada *pull request* en un solo commit** (*squash*).

No deben subirse:

- `archivo/`: tiene rutas del computador del autor.
- `design/referencias/`: fotos de otras personas.
- `concept/` y `art/previews/`: pruebas viejas, menos la imagen que usa `01-historia.md`.
- `art/models/*.blend`: guardan por dentro el nombre de usuario. Se vuelven a crear con los scripts de `art/src/`.

El archivo `.gitignore` de la raíz ya los deja afuera.

## Navegadores

| Navegador | Resultado |
|---|---|
| Chrome | Todas las zonas, a 60 cuadros. Día 23 completo |
| Safari | Recorrió las zonas sin errores, a 30 cuadros con la Mac en bajo consumo, que es el tope de Safari en ese modo. Falta jugarlo con teclado y ratón |
| Firefox | Sin probar: no está instalado |

Falta probar en un computador más lento. En teléfonos no funciona: se juega con teclado y ratón.
