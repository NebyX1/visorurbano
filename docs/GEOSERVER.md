# Cartografía de origen y sustitución

Las rutas se refieren a las [revisiones inspeccionadas](FUENTES.md). En este documento M equivale a `FE/src/app/routes/mapa/mapa-view/mapa-view.component.ts`, H a su plantilla HTML, A a `FE/src/app/routes/administrador`, S a `FE/src/app/services/mapa/mapa.service.ts` y B a `BE/app/Http/Controllers`. Los ensayos indicados son criterios de aceptación. La [matriz](PARIDAD.md) identifica cuáles tienen evidencia. Las rutas de destino usan el prefijo `/api/v1`.

## Trazado

El contenedor de FE carga `VU_GEOSERVER_URL` en `scripts/container/environment.prod.ts:9`. Sus parámetros incluyen proyecciones, nombres de capas, claves, estilos, filtros, formato de descarga y capas del croquis. El navegador consulta el servidor OGC directamente. Además S:37-41 obtiene de LC `capas-mapa/?municipality=`. Cada registro puede apuntar a un proveedor diferente. El modelo `LC/base/models.py:71-96` guarda URL, versión, proyección, formato, opacidad, atribución, orden, municipios, visibilidad y CQL. Las configuraciones efectivas y sus licencias no vienen en el repositorio.

LC registra recursos JSON y GeoJSON, filtros y administración de datos espaciales. Se inspeccionaron `VUJ/urls.py`, `api/urls.py`, `api/viewsets.py`, `api/serializers.py`, modelos y migraciones. La ruta observada de LC a GeoServer es indirecta, al almacenar y devolver la configuración que consume FE. En BE sí hay llamadas desde PHP construidas con `GEOSERVER_APP` y otras variables. Una instalación podría incorporar más capas o clientes fuera de estos árboles.

| Consumo observado | Fuente exacta | Sustitución o brecha IDL | Prueba prevista |
|---|---|---|---|
| WMS 1.1.1 teselado de base en GWC, OSM | H:187-199 | Referencia local y capas independientes | UI-01, interrumpir base y recuperar ficha |
| WMS por capa y proveedor, SRS/CRS, versión, CQL, atribución y opacidad | H:201-222, A/impacto/impacto.component.html:56-86 | Catálogo y `capas/{id}/elementos` por ventana. Estilos acotados. Pendiente catálogo de proveedores | GIS-03, mover y comparar versiones. Probar caída externa por separado |
| XYZ por orden, escala y vuelo 2020 | H:224-244 | Pirámides locales por fecha. Falta cobertura autorizada | Probar cambio de año, vacío, zoom y ruta fuera de límite |
| WMS GetLegendGraphic PNG, variantes con y sin interrogante | FE/src/app/routes/mapa/shared/capas/capas.component.html:40-43, A/impacto/impacto-herramientas/impacto-herramientas.component.html:46-52 | Leyenda de catálogo. Pendiente simbología temática externa | Comparar color, opacidad y clases frente al estilo aprobado |
| WMS GetCapabilities, nombres, formatos, proyecciones 1.1.1 y 1.3.0 | A/capas-municipio/capas-municipio-dialog/capas-municipio-dialog.component.ts:55-118, S:199 | Previsualización de archivos locales. Descubrimiento remoto pendiente | XML de ensayo válido, versión no admitida y URL no autorizada |
| WMS GetFeatureInfo según resolución y capa, filtro de giro no nulo | M:1232-1240, A/impacto/impacto.component.ts:337 | `padrones/identificar` en parcela. Pendiente consulta de otros temas | GIS-02, dos candidatos sobre borde. Comparar luego permisos por tema |
| WFS GetFeature 2.0.0 con CONTAINS para municipio inicial y filtro del estado | M:227,290 | Límites, localidades y catálogo departamental. Ámbitos separados | Comprobar límites y ausencia de capa |
| WFS por clave catastral, por punto, municipio, localidad y colonia | M:1091,1262-1299 | `padrones`, `padrones/identificar`, `padrones/{id}`. ST_Covers en lugar de elegir el primer resultado | GIS-01 y GIS-02. Comparar hueco, borde y homónimo |
| WFS de descarga por BBOX o ID con formato y opciones | M:658,1175,1469 | `padrones/{id}/geometria` íntegra y GeoJSON por ventana. Paquete de descarga en otros formatos pendiente | Validar SRID, límite, metadatos y campos públicos en exportación |
| WMS GetMap 1.3.0 EPSG:4326 PNG8 de 600 × 600 y 1600 × 900 con filtros y estilos | M:33-44,1467 | Dibujar el mapa desde la geometría del servidor para el informe. Falta croquis de polígono libre | Comparar orientación, escala e impresión. Reabrir versión histórica |
| WFS DENUE por municipio, intersección y radio, filtros de actividades, WMS de resumen | S:29-34, M:1336-1409, H:296-303 | Pendiente directorio comercial local, permisos y definición de distancia | Comparar polígono, caja y círculo contra conteos de muestra. El original resta 20 al radio |
| WFS de municipio y licencia al renovar histórico | FE/src/app/routes/refrendo/refrendo-historico/refrendo-historico.component.ts:329,669 | Pendiente conciliar ID de licencia y versión territorial | Renovación de origen conocido y licencia huérfana |
| WMS por municipio para editar niveles de impacto | A/impacto/impacto.component.ts:554-561 | Pendiente definición IDL de niveles, responsabilidades y áreas | Perfil autorizado edita una sola jurisdicción |
| WFS de zonificación por INTERSECTS o atributo del predio, segunda consulta REST por municipio y clave | B/FichaController.php:74-115,137-145,170-191 | Cruce PostGIS de polígonos y reglas vigentes. La variante por código necesita mapeo de origen | NOR-01, borde con área cero, solape y código ausente |
| WFS por ID histórico para BBOX y WMS de croquis de licencia histórica con filtros y estilos | B/FormatosGiroController.php:661-677 | Pendiente importar documentos y reconstruir croquis históricos | Fixture con BBOX y sin geometría. Conservar el comprobante original |

La ordenación de una BBOX de GetMap 1.3.0 con EPSG:4326 en M es latitud, longitud. El GeoJSON de destino usa longitud, latitud. Leaflet invierte el orden al construir pares LatLng. El cliente nuevo no necesita enviar filtros CQL, nombres de tabla ni URL de destino al backend.

## Contratos por comprobar

[El despliegue documentado](https://gitlab.com/visorurbano/docs/-/blob/c87e567bbd523b699a62e1bb20084d76ce02d02c/docs/instalacion/instalacion.md) requiere un dominio y un almacén geográfico. Esto acredita que FE y BE consumen servicios OGC. Para determinar si existen terceros habría que cotejar el inventario de clientes, registros anonimizados, capacidades, estilos, formatos, versiones, límites, proyecciones y condiciones de uso de cada instalación. No se consultaron servidores productivos de mapas. El material revisado no acredita un contrato externo concreto ni permite descartar consumidores.

La API local no implementa un servidor WMS/WFS general. Si un cliente externo resulta obligatorio, debe definirse una prueba del contrato preciso dentro de Flask, con capas de lista cerrada, eje y escala comprobados y los mismos permisos de publicación. El acceso remoto requiere verificar autorización, atribución y CORS. Se excluyen proxies abiertos.
