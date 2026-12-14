# Ortofotos originales de Minas · IDE Uruguay

Estas nueve hojas JPEG 2000 del vuelo del 3 y 4 de diciembre de 2025 ocupan en total 544 MB. Se conservan con Git LFS para poder regenerar el mosaico del visor. La [rama principal](https://github.com/NebyX1/visorurbano/tree/main) incluye las 240 teselas listas para usar, por lo que podés ejecutar la aplicación sin descargar estos originales.

## Descargar los originales

Instalá Git LFS y ejecutá estos comandos desde la carpeta donde querés guardar la copia.

~~~sh
git lfs install
git clone --single-branch --branch codex/ortofotos-minas-2025 https://github.com/NebyX1/visorurbano.git ortofotos-minas-2025
cd ortofotos-minas-2025
git lfs pull
git lfs fsck
~~~

El archivo [SHA256SUMS](SHA256SUMS) registra las huellas que también figuran en el [inventario de la aplicación](https://github.com/NebyX1/visorurbano/blob/main/backend/datos/minas/sha256.json). Para regenerar el mosaico, consultá la [guía de insumos, fuentes y procesamiento](https://github.com/NebyX1/visorurbano/blob/main/docs/minas.md).

## Fuente

IDE Uruguay e Intendencia Departamental de Lavalleja. [Vuelo fotogramétrico de Minas](https://www.gub.uy/infraestructura-datos-espaciales/comunicacion/noticias/vuelo-fotogrametrico-minas-ide-publica-nuevos-productos-informacion). [Licencia de Datos Abiertos de Uruguay](https://visualizador.ide.uy/descargas/datos/00_Licencia_de_datos_abiertos.pdf).
