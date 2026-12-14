# Minas con datos reales

[Muestra de consulta local](http://127.0.0.1:8189/?datos=ide) · [Vista en celular](manuales/capturas/minas-movil.png) · [Ficha del Teatro Lavalleja](manuales/capturas/minas-teatro.png)

![Parcelas del centro de Minas sobre la ortofoto de la IDE](manuales/capturas/minas-ide.png)

## Recorrido para una presentación

1. En el borde derecho del mapa, abrí la pestaña verde **IDE 2025** y elegí **Ortofoto IDE 2025**. La vista arranca en la plaza Libertad. El acceso **Ver Minas con datos reales** de la portada también lleva a esta vista.
2. Seleccioná [Teatro Lavalleja](http://127.0.0.1:8189/?datos=ide&numero=4063) para ver el contorno real del padrón 4063, manzana 43. Compará los 1.212 m² que figuran en Catastro con el área calculada a partir de la geometría.
3. Volvé a la búsqueda e ingresá **Lavalleja 572**. Abrí la [Casa de la Cultura](http://127.0.0.1:8189/?datos=ide&numero=5342), padrón 5342. La búsqueda también acepta números exactos de padrón, nombres de lugares y fragmentos de calle.
4. Probá con [5053](http://127.0.0.1:8189/?datos=ide&numero=5053). El punto de la Catedral cae dentro del padrón y hay tres puntos de dirección. **Compartir** copia un enlace al número dentro de la muestra. La descarga GeoJSON contiene la geometría del terreno.
5. Pulsá **Vista inicial** y elegí la plaza. Su marcador identifica un geositio sin padrón asociado en la muestra. **Ver padrones de prueba** abre el otro parcelario.
6. Abrí **Ver todos (7)** junto a **Explorá el centro**. Elegí el [Museo Stelio Belloni](http://127.0.0.1:8189/?datos=ide&numero=5880) para consultar la manzana 128 y los 627 m² registrados por Catastro. También podés probar la búsqueda **Sarandí 780 BIS**.

## Ficha y trámites de prueba

Al cambiar de **Foto aérea** a **Calles**, **Gris** o **Sin fondo**, se conservan el padrón, sus datos y las acciones. Podés usar **Iniciar trámite** y descargar la ficha PDF o la geometría GeoJSON en cualquiera de los dos parcelarios. Para cambiar de parcelario usá **Ver Minas con datos reales** o **Ver padrones de prueba**. La foto y los límites sintéticos pueden no coincidir.

## Panel lateral IDE 2025

La pestaña verde sigue disponible con una ficha abierta, en pantalla completa y con el buscador plegado. En **Capas** podés alternar entre la foto y las calles sin perder la selección, ajustar la opacidad y ocultar los límites catastrales. **Ver cobertura** encuadra la [zona ampliada](manuales/capturas/minas-ampliada.png) en el espacio disponible. **Centrar** activa el vuelo y vuelve a la plaza Libertad. **Simbología** explica los colores y los marcadores.

Activá **Números de puerta** en cualquiera de los dos paneles. Desde el nivel de zoom 18 se ve la [numeración de la IDE](manuales/capturas/minas-puertas.png). Acercate a la manzana para separar los números próximos. La numeración se descarga al activarla por primera vez con suficiente zoom. La ficha de cada padrón conserva la lista de direcciones aun cuando algunas etiquetas no caben en el mapa.

Usá las flechas para pasar de una pestaña a otra y Escape para cerrar. En celular el panel se cierra al cambiar de fondo para dejar visible el mapa.

La flecha del borde del buscador permite plegarlo y volver a abrirlo sin perder lo que escribiste. El panel se desliza sobre el mapa y mantiene fijos la foto, las calles y los padrones. En celular, la flecha de la parte superior del buscador permite ampliarlo o reducirlo. Si activás la opción de reducir movimiento de tu dispositivo, ambos paneles cambian de posición sin animación.

[Video de los paneles, la cobertura y la numeración](manuales/capturas/paneles-minas.mp4) · [Panel en escritorio](manuales/capturas/minas-panel-ide.png) · [Panel en celular](manuales/capturas/minas-panel-movil.png)

## Alcance de la carga del 13 de diciembre de 2026

La muestra es una copia local de datos abiertos. Funciona sin consultar servicios externos durante la presentación. El recorte del centro de Minas y sus alrededores mide unos 2,02 × 1,51 km y abarca 3,05 km². Las direcciones y geositios se asocian por posición, sin establecer domicilio oficial, titularidad, deslindes ni permisos. No se importaron datos de titulares. La categoría territorial es informativa. El PDF y el expediente de ensayo usan el padrón real y su versión, sin trasladar normas de prueba ni emitir autorizaciones oficiales.

| Origen | Qué se usó |
|---|---|
| [Proyecto de la Intendencia de Lavalleja en la IDE](https://visualizador.ide.uy/ideuy/core/load_public_project/intendencialavalleja/) | Geositios de Turismo del 15/05/2026 y categorización del suelo de las directrices departamentales del 25/03/2026. Hay 10 geositios, siete de ellos con una ficha vinculada. Se conservaron tres polígonos completos de suelo que intersectan el recorte, uno urbano y dos de actividades múltiples en suelo suburbano. |
| [Vuelo fotogramétrico de Minas](https://www.gub.uy/infraestructura-datos-espaciales/comunicacion/noticias/vuelo-fotogrametrico-minas-ide-publica-nuevos-productos-informacion) | Vuelo del 3 y 4 de diciembre de 2025. Se combinaron nueve hojas de EPSG 32721 en una grilla de 10.240 × 7.680 píxeles en EPSG 3857. El visor pide las teselas necesarias del mosaico local. |
| [Dirección Nacional de Catastro](https://catalogodatos.gub.uy/dataset/direccion-nacional-de-catastro-shapes-del-parcelario-rural-y-urbano) | Parcelario urbano del 11/12/2026. Se conservaron 5.497 padrones completos de Minas, incluidos los 941 de la primera muestra. Se distinguen el campo AREA del archivo y la superficie geodésica calculada en PostGIS. |
| [Direcciones geográficas de Lavalleja](https://catalogodatos.gub.uy/dataset/ide-direcciones-geograficas-del-uruguay/resource/0d5a007d-d01b-4fa6-9bdd-7fd08c68fb3d) | Del archivo del 01/10/2026 se tomaron 7.230 puntos con numeración. En las fichas hay 6.825 direcciones al agrupar por padrón, calle, número y complemento. Hay 4.697 padrones con dirección y 800 sin una coincidencia interior inequívoca. |

Se incluyeron solo padrones cuyas partes están todas dentro del recorte. Las partes con el mismo número y los mismos atributos se unieron en una ficha. El padrón 461 cruza el límite. Se excluyeron el 5648 por geometría inválida y el 5725 por datos catastrales incompletos. Los puntos de dirección y los geositios se vincularon solo cuando están en el interior de un único padrón. Se conservaron los complementos BIS y se descartó el registro sin número.

La foto se sirve en 48 teselas de nivel 17 y 192 de nivel 18. El borde sur evita una franja sin imagen en el suroeste. La foto aparece desde el nivel 12 y los padrones desde el 15. En un celular, después de **Ver cobertura**, puede ser necesario acercar el mapa para ver los límites de los terrenos. Las consultas del parcelario y la descarga GeoJSON se dividen en hasta nueve ventanas para respetar el límite de 1.500 elementos por pedido. El visor elimina las coincidencias repetidas por identificador.

La ventana de la ortofoto abarca tres categorías de suelo. Las dos suburbanas aparecen apenas en el borde. Los 5.497 padrones completos de esta muestra quedan en suelo urbano.

Atribución de los insumos a la Intendencia Departamental de Lavalleja, IDE Uruguay y Dirección Nacional de Catastro, bajo la [Licencia de Datos Abiertos de Uruguay](https://visualizador.ide.uy/descargas/datos/00_Licencia_de_datos_abiertos.pdf). El callejero de referencia sigue siendo de [OpenStreetMap y sus colaboradores](https://www.openstreetmap.org/copyright).

## Carga en una instalación de ensayo

El [arranque local](../README.md) carga las dos vistas con `flask ensayo`. En una instalación existente con las imágenes actualizadas y DEMO=1 se puede publicar solo la muestra con el siguiente comando.

```sh
docker compose exec -T backend flask geo minas
```

El comando valida y publica en la misma transacción los archivos [padrones.geojson](../backend/datos/minas/padrones.geojson) y [suelo.geojson](../backend/datos/minas/suelo.geojson). Repetir la carga con el mismo contenido conserva las versiones. Las capas reservadas `ide-minas` e `ide-suelo` están separadas del catálogo de gestión y sus versiones solo se consultan en ensayo. La foto y los puntos se sirven localmente con el frontend.

## Cómo reproducir el recorte

La rama principal incluye las 240 teselas que usa el visor y las [nueve hojas originales del vuelo de Minas](../ortofotos/minas-2025/README.md). Para regenerar el mosaico, usá los archivos de `ortofotos/minas-2025` descargados con Git LFS (544 MB) o los enlaces de la IDE que figuran abajo.

Los enlaces de origen pueden cambiar de edición. Compará las [huellas SHA-256 del corte](../backend/datos/minas/sha256.json) antes de repetir el proceso. Para una nueva edición revisá fechas, condiciones, proyección, controles de cobertura, ejemplos y atribuciones antes de volver a publicar.

En una carpeta de trabajo externa reuní estos insumos públicos.

- [paisurbano_shp.zip](https://catalogodatos.gub.uy/dataset/9e0dc092-a669-4697-b3ba-88808165c902/resource/3d211675-14a6-4e69-bc0b-6cc549060633/download/paisurbano_shp.zip) y su contenido descomprimido, incluido PaisUrbano.shp con sus archivos auxiliares.
- [lavalleja.csv](https://catalogodatos.gub.uy/dataset/85ca8574-3bb3-4329-b005-aed19883e19a/resource/0d5a007d-d01b-4fa6-9bdd-7fd08c68fb3d/download/lavalleja.csv) del catálogo de direcciones.
- [uyla_geositios.json](https://mapas.ide.uy/geoserver-vectorial/ideuy/wfs?service=WFS&version=1.0.0&request=GetFeature&typeName=ideuy%3Auyla_geositios&outputFormat=application%2Fjson&srsName=EPSG%3A4326&maxFeatures=250) y [uyla_dir_categsuelo.json](https://mapas.ide.uy/geoserver-vectorial/ideuy/wfs?service=WFS&version=1.0.0&request=GetFeature&typeName=ideuy%3Auyla_dir_categsuelo&outputFormat=application%2Fjson&srsName=EPSG%3A4326&maxFeatures=250) del WFS público. Este corte descargó 49 y 117 elementos respectivamente.
- Nueve hojas en JPEG 2000 de la grilla de descarga de la IDE. Usá los nombres de archivo originales de [G26D4O5](https://visualizador.ide.uy/descargas/datos/Vuelo_Minas_2025/Ortoimagenes/JPG2000/JPG_Minas_2025_G26D4O5.jp2), [G26D4O6](https://visualizador.ide.uy/descargas/datos/Vuelo_Minas_2025/Ortoimagenes/JPG2000/JPG_Minas_2025_G26D4O6.jp2), [G26D4P4](https://visualizador.ide.uy/descargas/datos/Vuelo_Minas_2025/Ortoimagenes/JPG2000/JPG_Minas_2025_G26D4P4.jp2), [G26D4O8](https://visualizador.ide.uy/descargas/datos/Vuelo_Minas_2025/Ortoimagenes/JPG2000/JPG_Minas_2025_G26D4O8.jp2), [G26D4O9](https://visualizador.ide.uy/descargas/datos/Vuelo_Minas_2025/Ortoimagenes/JPG2000/JPG_Minas_2025_G26D4O9.jp2), [G26D4P7](https://visualizador.ide.uy/descargas/datos/Vuelo_Minas_2025/Ortoimagenes/JPG2000/JPG_Minas_2025_G26D4P7.jp2), [G27B1M2](https://visualizador.ide.uy/descargas/datos/Vuelo_Minas_2025/Ortoimagenes/JPG2000/JPG_Minas_2025_G27B1M2.jp2), [G27B1M3](https://visualizador.ide.uy/descargas/datos/Vuelo_Minas_2025/Ortoimagenes/JPG2000/JPG_Minas_2025_G27B1M3.jp2) y [G27B1N1](https://visualizador.ide.uy/descargas/datos/Vuelo_Minas_2025/Ortoimagenes/JPG2000/JPG_Minas_2025_G27B1N1.jp2).

Con las dependencias geográficas de [backend](../backend/requirements.txt) y soporte JP2OpenJPEG, ejecutá `python scripts/muestra_minas.py RUTA_DE_INSUMOS` desde la raíz. El [extractor](../scripts/muestra_minas.py) transforma de EPSG 5381 a 4326, agrupa el parcelario por número en la localidad y comprueba la validez y cobertura de todas sus partes. Genera los dos GeoJSON, las huellas, [los marcadores y límites](../frontend/src/minas.json), [la numeración](../frontend/public/minas/puertas.json) y [las teselas de la ortofoto](../frontend/public/minas/vuelo-2025). Actualizá ambas imágenes de la aplicación antes de ejecutar la carga.

Las pruebas [PostGIS](../backend/tests/test_minas.py), [HTTP](../scripts/prueba_contrato.py) y [del navegador](../frontend/e2e/minas.spec.ts) cubren la selección, la separación del ensayo y la visualización. Ver [comandos de prueba](PRUEBAS.md).
