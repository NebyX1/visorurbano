# Ortofotos originales de Minas · IDE Uruguay

Estas nueve hojas JPEG 2000 del vuelo del 3 y 4 de diciembre de 2025 ocupan en total 544 MB. Se conservan con Git LFS para regenerar el mosaico. El [visor](../../README.md) usa las 240 teselas ya procesadas y funciona sin descargar los originales.

## Descargar los originales

Si ya clonaste el proyecto y solo ves archivos de texto pequeños con extensión `.jp2`, instalá Git LFS y ejecutá estos comandos desde la raíz del repositorio.

~~~sh
git lfs install
git lfs pull --include="ortofotos/minas-2025/*.jp2"
git lfs fsck
~~~

El archivo [SHA256SUMS](SHA256SUMS) registra las huellas que también figuran en el [inventario de la aplicación](../../backend/datos/minas/sha256.json). Para regenerar el mosaico, consultá la [guía de insumos, fuentes y procesamiento](../../docs/minas.md).

## Fuente

IDE Uruguay e Intendencia Departamental de Lavalleja. [Vuelo fotogramétrico de Minas](https://www.gub.uy/infraestructura-datos-espaciales/comunicacion/noticias/vuelo-fotogrametrico-minas-ide-publica-nuevos-productos-informacion). [Licencia de Datos Abiertos de Uruguay](https://visualizador.ide.uy/descargas/datos/00_Licencia_de_datos_abiertos.pdf).
