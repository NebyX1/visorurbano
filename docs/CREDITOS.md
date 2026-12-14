# Procedencia y créditos

Visor Urbano Lavalleja es una adaptación funcional para la Intendencia Departamental de Lavalleja, Uruguay. Toma como referencia Visor Urbano, desarrollado originalmente por el Gobierno de Guadalajara, México, con apoyo del Mayors Challenge 2016 de Bloomberg Philanthropies. El reconocimiento corresponde al proyecto original. No implica financiamiento, patrocinio ni aval de Bloomberg Philanthropies a la implementación de Lavalleja.

La atribución histórica procede del [README del proyecto original](https://gitlab.com/visorurbano/frontend/-/blob/1b033236c197bb2b1465ff52dd420fb452ee4b51/README.md). Ver [fuentes y revisiones](FUENTES.md).

| Componente | Procedencia y decisión |
|---|---|
| SPA, formularios, autenticación, permisos, administración y catálogo | Reimplementación desde los requisitos y el comportamiento observado. No se incorporaron fuentes de Angular, Fuse, Lumen ni de la biblioteca de ejemplo de IDL. |
| Mapa, consultas, normativa y migraciones | Reimplementación sobre Leaflet, Flask y PostGIS. Se consultaron los contratos históricos de capas. Ningún volcado ni credencial del original es parte del producto. |
| Informes, documentos, textos de ayuda y guías | Redacción propia. Las capturas muestran la aplicación de ensayo. No se trasladaron archivos Blade, plantillas Jekyll, capturas originales, fotografías, escudos, firmas ni actos administrativos. Se requiere autorización de IDL para incorporar identidad y documentos oficiales. |
| Cabecera de ensayo | Dos SVG del [encabezado cartográfico original](https://gitlab.com/visorurbano/frontend/-/blob/1b033236c197bb2b1465ff52dd420fb452ee4b51/src/app/routes/mapa/shared/header/header.component.html), sin modificar sus colores ni trazados. El nombre Lavalleja se muestra como texto independiente. |
| Padrones, reglas y cuentas de ensayo | Datos sintéticos. Los resultados no acreditan la situación real de un inmueble. |
| [Muestra del centro de Minas](minas.md) | Intendencia de Lavalleja, IDE Uruguay y Dirección Nacional de Catastro. Parcelario urbano, categoría de suelo, geositios, direcciones y ortoimagen de diciembre de 2025 bajo la [Licencia de Datos Abiertos de Uruguay](https://visualizador.ide.uy/descargas/datos/00_Licencia_de_datos_abiertos.pdf). |
| Referencia geográfica local | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), extracto de [Uruguay de Geofabrik](https://download.geofabrik.de/south-america/uruguay.html) consultado el 13 de diciembre de 2026. La referencia vectorial derivada conserva [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Debe mantenerse separada de las capas catastrales. Conservar la atribución visible, el acceso a los datos derivados y la licencia al distribuir. Si se imprime esa base, incluir también la URL de atribución en el papel. |

## Identidad visual del proyecto original

Las marcas se muestran juntas en el orden de la [portada de Guadalajara](https://visorurbano.guadalajara.gob.mx/inicio). Se usan las versiones para fondo blanco de la cabecera del mapa. Al elegir Visor Urbano se vuelve al mapa inicial. Al elegir Bloomberg Philanthropies se abre la atribución histórica con enlaces a ambas instituciones.

| Marca | Archivo de origen en la revisión de FE | Identificador Git del archivo |
|---|---|---|
| [Visor Urbano](../frontend/src/marcas/visor-urbano.svg) | [src/assets/images/logo.svg](https://gitlab.com/visorurbano/frontend/-/blob/1b033236c197bb2b1465ff52dd420fb452ee4b51/src/assets/images/logo.svg) | `a150db277322a8927c9191d1a3c32814070fc9ba` |
| [Bloomberg Philanthropies](../frontend/src/marcas/bloomberg-philanthropies.svg) | [src/assets/icons/visor/bloomberg_logo.svg](https://gitlab.com/visorurbano/frontend/-/blob/1b033236c197bb2b1465ff52dd420fb452ee4b51/src/assets/icons/visor/bloomberg_logo.svg) | `0027d9fb9079051851fc3059272d3845ca6dd770` |

No se identificó en la documentación revisada una obligación de reproducir esa composición en Lavalleja ni una autorización específica para su uso público. Mantener los SVG y las capturas de ensayo fuera de la distribución pública hasta confirmar el alcance con los titulares. Los créditos escritos permanecen disponibles en ambas configuraciones.

En Compose, `MARCAS_ORIGINALES` hereda `DEMO` si se deja vacío. Con 1 incluye ambos SVG en la interfaz y con 0 los excluye del resultado compilado y usa la marca local provisional. Después de cambiar el valor, reconstruir el frontend. El servidor local de Vite usa por defecto las marcas de ensayo. Para una compilación directa con npm la variable equivalente es `VITE_MARCAS_ORIGINALES`, deshabilitada por defecto en la compilación de distribución.

## Licencias históricas

* [FE](https://gitlab.com/visorurbano/frontend/-/blob/1b033236c197bb2b1465ff52dd420fb452ee4b51/LICENSE.txt), [BE](https://gitlab.com/visorurbano/backend/-/blob/b0e97045051ea5d04534fc3ec2c0fa611adedbb4/LICENSE.txt), [LC](https://gitlab.com/visorurbano/layer-backend/-/blob/cc996908c4aaac2c69d25060308c354e49bfeb6d/LICENSE.txt), [DOC](https://gitlab.com/visorurbano/docs/-/blob/c87e567bbd523b699a62e1bb20084d76ce02d02c/LICENSE) y [CH](https://github.com/IMPLAN-Chihuahua/visor-urbano-frontend/blob/8ebfc5a5110234571c74981c4496945ec6aa5a41/LICENSE.txt) contienen el texto de GNU AGPL versión 3. La inspección de archivos de licencia, encabezados de aplicación y manifiestos no basta para atribuir una licencia común a cada recurso.
* FE y CH consignan en `package.json` una [licencia regular de ThemeForest](https://themeforest.net/licenses/terms/regular). FE incluye Fuse y un [inventario de imágenes y vectores](https://gitlab.com/visorurbano/frontend/-/blob/1b033236c197bb2b1465ff52dd420fb452ee4b51/CREDITS) con UI Faces, FamFamFam, Freepik y autores de Unsplash. BE declara MIT en `composer.json`. El proyecto de ejemplo de IDL carece de LICENSE de raíz. Se mantienen fuera del árbol local los recursos con alcance ambiguo. Tampoco se extrapolan licencias a datos municipales, a los PDF públicos ni a servicios de terceros.
* Esta entrega se construyó de forma independiente y no publica un enlace a una supuesta versión desplegada. Antes de publicar, IDL debe revisar la procedencia final y definir la licencia de sus aportes. Si se incorpora o modifica material cubierto, evaluar [AGPLv3, en particular la sección 13](https://www.gnu.org/licenses/agpl-3.0.html#section13), el alcance del conjunto y la compatibilidad de los componentes. Para una versión modificada sujeta a esa sección se debe ofrecer de forma destacada a quienes interactúan por red acceso gratuito al código correspondiente de esa versión. Conservar licencia, avisos, fechas y descripción de cambios, dependencias y scripts de construcción. Preparar el paquete desde archivos expresamente seleccionados, sin secretos, datos personales, respaldos ni volúmenes. Antes de habilitar el servicio, verificar el enlace sin sesión, comparar el identificador del despliegue y reconstruir el paquete. Un enlace al repositorio histórico no sustituye ese acceso.

## Dependencias incorporadas

La SPA utiliza React y React DOM de Meta y Fluent UI de Microsoft bajo MIT, Inter de The Inter Project Authors bajo SIL OFL 1.1, Leaflet de Volodymyr Agafonkin y CloudMade bajo BSD-2-Clause y Lucide bajo ISC, con una parte de Feather de Cole Bemis bajo MIT. [Avisos distribuidos con la SPA](../frontend/public/avisos.txt) contiene los textos de producción del [lockfile](../frontend/package-lock.json), incluidos auxiliares de SWC bajo Apache-2.0 y tslib bajo 0BSD.

Tras `npm ci` en frontend, ejecutar desde la raíz `python scripts/creditos.py` para comprobarlos o `python scripts/creditos.py --escribir` para regenerarlos tras revisar un cambio. Cuatro paquetes no incluían el texto en su raíz instalada. Se conservaron únicamente los avisos de sus repositorios según el gitHead de npm de [Fluent System Icons](https://github.com/microsoft/fluentui-system-icons/blob/953b27cf2619d09f10a700ab48f11f423140e1aa/LICENSE) y [Embla Carousel, autoplay y fade](https://github.com/davidjerleke/embla-carousel/blob/0fe65834136f1aa35e4c1a4a477e5ccb4bb5ee54/LICENSE).

Clasificación de los metadatos de las distribuciones Python instaladas frente a [requirements.txt](../backend/requirements.txt). Conservar las licencias incluidas en las ruedas y sus bibliotecas nativas.

| Familia declarada | Distribuciones |
|---|---|
| MIT y variantes | Alembic, attrs, blinker, charset-normalizer, et-xmlfile, Flask-Migrate, GeoAlchemy2, gunicorn, iniconfig, Mako, openpyxl, pluggy, PyOTP, pytest, Ruff, SQLAlchemy. CFFI usa MIT-0 y Pillow MIT-CMU |
| BSD de dos o tres cláusulas o metadato BSD | affine, Click, click-plugins, cligj, Fiona, Flask, Flask-SQLAlchemy, itsdangerous, Jinja2, MarkupSafe, pycparser, Pygments, pypdf, rasterio, ReportLab, Shapely y Werkzeug |
| Licencias específicas o combinadas | certifi MPL-2.0, cryptography Apache-2.0 o BSD-3-Clause, packaging Apache-2.0 o BSD-2-Clause, greenlet MIT y PSF-2.0, typing-extensions PSF-2.0, NumPy BSD-3-Clause, 0BSD, MIT, Zlib y CC0, psycopg y psycopg-binary LGPL-3.0-only, pyproj MIT, pyparsing MIT, tzdata Apache-2.0 |

Para reproducir el extracto con el [script cartográfico](../scripts/mapa_base.py) se usa también la distribución Python osmium, bajo BSD-2-Clause. Las dos referencias locales se entregan con el cliente como [Minas](../frontend/public/minas.json) y [José Pedro Varela](../frontend/public/varela.json).

Esta revisión de las distribuciones del host no certifica el contenido de cada imagen Linux. Antes de redistribuir imágenes, revisar en particular GDAL, GEOS, PROJ, libpq, las fuentes integradas de ReportLab, los paquetes del sistema y [PostGIS](https://postgis.net/). Conservar sus avisos y atender las obligaciones que correspondan al modo de distribución.
