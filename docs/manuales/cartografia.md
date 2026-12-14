# Cartografía y normativa

La [muestra de Minas](../minas.md) se publica por separado con `flask geo minas`. Este circuito de administración corresponde al catálogo habitual y sus expedientes.

El perfil **capas** gestiona el catálogo cartográfico salvo zonificación. El perfil **normativa** gestiona zonas. Administración puede gestionar ambas. Se requiere alcance departamental. En **Trámites → Cartografía**, seleccioná la capa que querés revisar.

![Configuración de la capa de padrones de ensayo](capturas/cartografia.png)

Para incorporar polígonos complementarios, abrí **Nueva capa temática**. Indicá nombre público, código permanente y motivo. Usá minúsculas sin tildes, números y guiones entre palabras. La aplicación agrega el prefijo `tema-` al código. La capa se incorpora al mapa una vez publicada su primera versión. Solo la capa de zonas se utiliza para el análisis normativo.

## Cambiar la presentación

Revisá nombre, color, orden, zoom mínimo y opacidad entre cero y uno. **Visible por defecto** determina cómo se abre el mapa. **Habilitada** controla la disponibilidad de la capa. Registrá el motivo y pulsá **Guardar estilo**. Volvé al mapa para comprobar la leyenda y el comportamiento al cambiar de escala.

## Preparar, publicar y revertir una versión

1. Verificá el origen autorizado, la licencia, las fechas de vigencia y el sistema de coordenadas del archivo. Si desconocés el SRID, suspendé la importación hasta identificarlo.
2. En **Importar versión**, seleccioná un formato admitido y completá fuente, SRID y fechas. Consultá el [diccionario de datos](../DATOS.md) para atributos y formatos.
3. Pulsá **Previsualizar**. Contrastá extensión, conteos, altas, bajas, cambios, geometrías inválidas, duplicados y referencias rotas con el inventario. Si hay errores, corregí la fuente y repetí la carga. La publicación anterior sigue activa.
4. En **Publicación y reversión**, elegí la versión validada. Registrá el fundamento, responsable y referencia de aprobación si corresponde. Usá **Publicar versión** y verificá una ficha conocida y un borde compartido.
5. Para volver atrás, seleccioná la versión válida anterior y publicala con el motivo de reversión. Verificá la versión visible y la integridad de las fichas emitidas antes del cambio.

Los valores y zonas de las capturas son de ensayo. Una fuente vigente no implica por sí sola que una regla sea jurídicamente aplicable.
