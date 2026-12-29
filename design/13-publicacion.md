# Publicación

Estado: 29 de diciembre de 2026. **Publicado en https://toque-de-queda.netlify.app.** Se probaron ahí la página de presentación y el comienzo del juego, en Chrome. Falta ver llegar las estadísticas y probar Safari, Firefox y un teléfono real. Las decisiones marcadas con **[P]** esperan al autor.

## Qué se publica

| Dirección | Qué es | Archivo |
|---|---|---|
| `/` | La página de presentación | `prototype/index.html` |
| `/game` | El juego | `prototype/game.html` |
| `/terminos` | Términos y condiciones, con lo que se cuenta. No los revisó un abogado | `prototype/terminos.html` |

`npm --prefix prototype run build` deja el sitio en `prototype/dist`: 256 archivos, 101 MB. La presentación pesa 1,5 MB, y el tráiler, entre 7 y 9, se baja solo si alguien lo abre. Para abrir el juego se bajan 17,5 MB, y cada zona suma entre 4 y 12 la primera vez que se visita. Si una descarga se corta, se intenta de nuevo hasta tres veces.

El modo de prueba (`?dev`) no sale en esa versión.

**Navegadores:** el juego necesita gráficos 3D (WebGL 2). Si el navegador no los tiene, o tiene apagada la aceleración por hardware, sale un letrero en el centro que recomienda Chrome. Pasó el 29 de diciembre de 2026 en un Opera GX con ese ajuste apagado; con el ajuste encendido, el juego abre.

## Dónde

**Netlify**, decidido por el autor el 28 de diciembre de 2026. Construye desde GitHub cada vez que cambia `main`:

1. `netlify.toml` le dice cómo construir y qué carpeta publicar, y manda sobre lo que diga el sitio de Netlify. **Sin ese archivo publica la raíz del repositorio, que no tiene página, y sale «Page not found».**
2. En *Project configuration > Environment variables* van `VITE_POSTHOG_PROJECT_TOKEN` y `VITE_POSTHOG_HOST`, con los valores de `prototype/.env`. Sin ellas el sitio funciona, pero no cuenta a nadie.
3. **No se marcan como secretas:** las dos salen en el sitio publicado, y Netlify detiene la construcción si encuentra ahí un valor marcado así.
4. Un cambio en esas variables solo se nota después de construir otra vez: *Deploys > Trigger deploy*.

También se puede arrastrar `prototype/dist` a la sección *Deploys*. Tiene que ser esa carpeta, con `index.html` en el primer nivel.

**Límite del plan gratis** (consultado el 28 de diciembre de 2026):

| Cuenta | Límite al mes | Alcanza para |
|---|---|---|
| Creada desde el 4 de septiembre de 2025 | 300 créditos: 15 por cada subida y 20 por GB | Unas 180 descargas completas, o unas 470 personas que solo lleguen a la primera calle |
| Creada antes, con el plan gratis anterior | 100 GB | Unas 1.280 descargas completas |

Al agotarse los créditos, Netlify pausa **todos los sitios de la cuenta** hasta el ciclo siguiente. Conviene usar una cuenta sin otros sitios importantes y subir solo cuando haya un cambio que valga la pena.

Fuentes: [créditos](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/), [construcción](https://docs.netlify.com/build/configure-builds/file-based-configuration/), [variables](https://docs.netlify.com/build/environment-variables/overview/), [valores secretos](https://docs.netlify.com/build/environment-variables/secrets-controller/), [plan anterior](https://docs.netlify.com/manage/billing/billing-for-legacy-plans/legacy-pricing-plans/) y [arrastrar la carpeta](https://docs.netlify.com/start/quickstarts/netlify-drop-quickstart/).

Si se queda corto, itch.io acepta hasta 500 MB en total y 200 MB por archivo. Habría que adaptar la construcción, porque ahí el juego va en una subcarpeta y las direcciones ahora empiezan en `/`.

## Licencias

**Aprobadas por el autor el 28 de diciembre de 2026: uso no comercial.** El resumen está en [LICENCIA.md](../LICENCIA.md) y los textos oficiales, en `licencias/`. Salen con el juego y se nombran en Créditos.

El autor firma como **CarlosLeonCode** (decidido el 28 de diciembre de 2026), sin correo. Desde el 29 de diciembre de 2026, en la página de presentación su nombre lleva a https://carlosleoncode.com, a pedido suyo; en el juego sigue sin enlace. El nombre va en la línea «Required Notice» de `LICENCIA.md` y en los créditos del juego.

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
