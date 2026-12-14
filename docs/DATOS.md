# Datos territoriales y normativa

El parcelario de prueba y sus normas son ficticios. La [muestra de Minas](minas.md) usa datos reales de Catastro e IDE. Las dos fuentes admiten trámites de ensayo sin validez oficial. No deben usarse para liquidar tributos, autorizar obras ni resolver una consulta urbanística. La grilla de Minas se orientó aproximadamente con las calles de [OpenStreetMap](https://www.openstreetmap.org/copyright), © colaboradores de OpenStreetMap, ODbL. Las normas simuladas corresponden únicamente a esa grilla.

## Modelo

| Tabla | Contenido y restricción |
|---|---|
| `geo_capa` | ID del catálogo, nombre, orden, estilo, visibilidad inicial, disponibilidad, escala mínima, revisión de estilo y marca ráster. Una capa oculta al inicio puede seguir siendo pública. Al deshabilitarla se interrumpe su consulta pública. |
| `geo_identidad` | ID entero interno y equivalencia única por capa y referencia de la fuente. La referencia estable debe provenir de un padrón canónico de IDL. |
| `geo_version` | Edición completa de una capa, origen, vigencia, SRID, huella de contenido y parámetros, informe, fecha de publicación y entorno. El índice parcial limita a una edición activa por capa. |
| `geo_elemento` | Una identidad por edición, MultiPolygon 2D EPSG:4326, nombre o número, localidad, campos tipados en la importación, texto normalizado de búsqueda y huella de cambios. Índices GiST espacial, GIN de trigramas y B-tree de listado. |
| `geo_publicacion` | Activación o reactivación con fecha UTC, actor y motivo. La edición anterior sigue accesible al código que necesita reconstruir evidencias. |
| `g_expediente` | Relación con identidad y edición del padrón. La instantánea de la ficha incluye versión de zonas y resultados. |

La división administrativa, la localidad catastral y la sección se registran por separado. El número no es único a escala departamental. En propiedad horizontal cada unidad requiere una referencia estable, aunque comparta el polígono del padrón matriz. En campo se admite localidad vacía y la API la presenta como «Área rural». La búsqueda normaliza mayúsculas y diacríticos, conserva ceros iniciales y trata los caracteres comodín como texto.

Una renumeración puede conservar la referencia si se trata de la misma entidad. El número antiguo puede registrarse en `alias`. Para fraccionamientos o fusiones se deben asignar nuevas referencias y preservar las ediciones previas. IDL aún debe aportar los vínculos oficiales de antecedente y sucesor. No se deducen a partir de intersecciones. El tratamiento de claves del sistema anterior se detalla en [Migración histórica](MIGRACION.md).

## Preparar el lote

Se espera una capa completa por archivo y una fila por identidad. La vista previa informa las bajas implícitas. La publicación reemplaza la edición completa. Para añadir un elemento, incluir los que deban permanecer en la misma edición.

| Formato | Requisitos |
|---|---|
| GeoJSON o JSON | `FeatureCollection`, `properties` y `geometry` por elemento. Declarar `--srid` si no existe CRS explícito reconocido. El perfil admite EPSG numérico declarado mediante `EPSG:4326` o URN EPSG, y CRS84 de OGC. |
| GeoPackage | Una capa vectorial con CRS identificable. Se abre la primera capa del paquete mediante Fiona. Exportar cada capa por separado. |
| Shapefile | Un ZIP con SHP, SHX, DBF y opcionalmente PRJ y CPG. Igual nombre base, sin subcarpetas. Sin PRJ se exige SRID declarado. Los campos cortos `oficial` y `actividad` se admiten como alternativas. |
| CSV | UTF-8, comas, encabezados, columna `wkt` con Polygon o MultiPolygon y SRID explícito. Encerrar entre comillas el WKT con comas y los objetos JSON. |
| KML o KMZ | KML 2.2 UTF-8, Polygon o MultiGeometry poligonal, coordenadas longitud y latitud. Se tolera una tercera ordenada igual a cero. EPSG:4326. Los atributos se leen de ExtendedData. Se admite el ID del Placemark como referencia y su name como nombre. KMZ debe tener un único KML. Sin enlaces, DTD, modelos ni recursos externos. |

El límite por archivo vectorial es 32 MiB y por ZIP descomprimido otros 32 MiB. El KML está limitado a 8 MiB descomprimidos. No se aceptan relaciones de compresión superiores a 100 en esos archivos. Se procesan hasta 120.000 elementos con 50.000 vértices por geometría. No se cierran anillos abiertos de GeoJSON ni se aplican reparaciones automáticas. El sistema rechaza archivos sin SRID identificable o si el código declarado contradice al del archivo.

### Atributos de entrada

| Capa | Obligatorios | Opcionales |
|---|---|---|
| Todas | `referencia` estable única en su capa, hasta 120 caracteres | Usar solo atributos aprobados para publicación |
| `padrones` | `numero`, `division`, `seccion`, `zona` con valor Urbana o Rural. `localidad` obligatoria en zona urbana | `unidad`, `direccion`, `alias`, `superficie_oficial_m2` positiva |
| `limites`, `localidades`, `manzanas` y capas temáticas `tema-*` | `nombre` | Sin requisitos adicionales |
| `zonas` | `nombre`, `articulo` | `desde`, `hasta`, `prioridad` entera entre 0 y 10.000, `documento` HTTPS, `parametros`, `actividades`, `excepcion` |

En `zonas` la fuente se declara para la edición. Separar por edición el alcance y la vigencia de las reglas. El responsable de la activación queda en el registro de publicación. `parametros` admite hasta 50 pares de nombre y valor numérico o texto. `actividades` asocia una denominación con Permitida, Condicionada o Prohibida. Los campos aceptan objetos JSON o su representación textual. El sistema no interpreta fórmulas. Por ejemplo, estos valores pertenecen sólo al ensayo.

```json
{
  "referencia": "Z-01",
  "nombre": "Zona de ensayo",
  "articulo": "Art. A",
  "prioridad": 1,
  "parametros": {"Altura": "8 m", "FOS": "60 %"},
  "actividades": {"Taller": "Condicionada", "Vivienda": "Permitida"}
}
```

Los atributos ajenos al esquema no se copian a la ficha. La API pública proyecta una lista explícita y las ventanas incluyen sólo ID y nombre por elemento. Evitar nombres de titulares, teléfonos y documentos en cualquier campo, también en textos libres, nombres de capa, fuentes, referencias y nombres de calles. La revisión humana del contenido precede a la publicación.

### Geometría y cálculo

PROJ transforma las coordenadas originales al sistema de almacenamiento EPSG:4326 con orden XY y sin aceptar transformaciones aproximadas de tipo ballpark. El control regional de plausibilidad admite longitudes de −59 a −53 y latitudes de −36 a −30. No sustituye la validación de pertenencia al departamento. Una extensión de mapa ya llega en ese SRID y se usa sin transformar la columna indexada. GeoJSON ordena longitud y latitud. Leaflet usa latitud y longitud en el centrado y hace la conversión al procesar GeoJSON.

El informe de cada edición vectorial incluye `srid_origen`, `srid_destino`, `ejes` y la descripción de la transformación. En la prueba de conversión se proyectó un rectángulo sintético a [WGS 84 / UTM 21S](https://epsg.io/32721), en metros, antes de importarlo con SRID 32721. Se comprobó la correspondencia de la extensión con la original y el rechazo de los mismos valores declarados como grados. El sistema de referencia de cada lote institucional se debe confirmar con IDL.

Las áreas se calculan en m² con `ST_Area` sobre geografía elipsoidal y se presentan aparte del dato oficial. La identificación usa `ST_Covers` sobre la geometría original, con todos los candidatos paginados en un borde. En la consulta de normativa se extraen las intersecciones poligonales y se identifican contactos sin superficie. La unión de recortes vigentes evita duplicar la superficie cubierta. El orden de prioridad organiza las reglas y no descarta conflictos. Una regla vencida o que sólo toca un borde no aporta parámetros. Los casos con excepciones, condiciones, conflictos o clasificación insuficiente requieren revisión. La expresión «sin afectaciones en la capa consultada» se limita al conjunto disponible, sin garantía de cobertura oficial.

Por debajo de zoom 15 el servidor puede simplificar para representación. Una ventana devuelve como máximo 1.500 elementos y 150.000 posiciones de origen. Si el límite se supera se responde con 422 para pedir un acercamiento. Las geometrías completas siguen en la consulta individual. La edición se puede indicar en la URL de ventana para detectar un cambio concurrente mediante 409 y recargar el catálogo. ETag permite revalidación HTTP.

## Operación desde el backend

En una base nueva, después de las migraciones, `docker compose exec -T backend flask geo inicializar` registra las capas iniciales vacías. La importación por CLI y la semilla también inicializan el catálogo. Para probar con [un solo padrón sintético](../backend/tests/datos/padrones.geojson) conservar la edición anterior y usar un entorno con `DEMO=1`.

```sh
docker compose exec -T backend flask geo importar padrones tests/datos/padrones.geojson --fuente Ensayo --fecha 2026-01-01 --srid 4326 --dry-run
```

En la ejecución de referencia se informó un cambio y 289 bajas respecto de la semilla. El modo de simulación revierte la transacción. Las secuencias de PostgreSQL pueden dejar saltos de ID. Para una importación autorizada, sustituir archivo, fuente, fecha y SRID por los valores documentados del lote, quitar `--dry-run` y, cuando corresponda, agregar `--hasta AAAA-MM-DD`. Inspeccionar `version`, `total`, `validas`, `extension`, `duplicados`, `invalidas`, `referencias_rotas`, `altas`, `bajas`, `cambios` y las primeras incidencias. Corregir en origen cualquier error y repetir la importación.

Los lotes se insertan de a 750 elementos bajo una edición inactiva. Un error de calidad revierte esos elementos y sus nuevas equivalencias. La misma huella de archivo y parámetros devuelve la misma versión dentro de la capa y el entorno. Con los identificadores confirmados se puede publicar o volver a una edición anterior.

```sh
docker compose exec -T backend flask geo publicar padrones ID_NUEVO --responsable RESPONSABLE --motivo "Revisión documentada"
docker compose exec -T backend flask geo publicar padrones ID_PREVIO --responsable RESPONSABLE --motivo "Reversión documentada"
```

La activación toma un bloqueo de fila sobre la capa y confirma el cambio en una transacción. Consultar el catálogo y una ficha antes y después. En producción la CLI exige identificar al responsable con `--responsable`. La vía HTTP exige el permiso departamental de capas, normativa para zonas o administración, y un motivo. La edición de estilos registra valores anteriores y posteriores. Desactivar una capa conserva sus versiones y no borra documentos.

## Capas temáticas

En Cartografía, abrir **Nueva capa temática** e indicar nombre, código permanente y motivo. El código admite letras minúsculas sin tildes, números y guiones entre palabras. Por ejemplo, `espacios-verdes` produce el ID `tema-espacios-verdes`. Preparar el archivo completo con polígonos, nombre y referencia. Elegir **Previsualizar**, comprobar la extensión y los recuentos y publicar la versión con motivo. Estas capas representan información complementaria. Sólo la capa `zonas` interviene en las reglas urbanísticas.

La capa nueva parte sin versión publicada y con la visibilidad inicial desactivada. Al publicar aparece en el catálogo público. Para que esté encendida al abrir el mapa marcar **Visible por defecto** y guardar el estilo. Para retirarla de la consulta pública, desmarcar **Habilitada** y registrar el motivo. Las dos opciones son independientes.

La consulta `GET /api/v1/capas/tema-espacios-verdes` devuelve su descriptor cuando está disponible. `GET /api/v1/capas?value=tema-espacios-verdes&order=6` filtra por coincidencia exacta de identificador y orden. Se puede omitir uno de los dos filtros.

## Ortofotos propias

Usar un GeoTIFF RGB de ocho bits, con EPSG conocido y permiso de publicación. Colocar el archivo en una ruta privada de lectura del backend. Cada vuelo lleva un ID distinto. Estos valores son ilustrativos.

```sh
docker compose exec -T backend flask geo ortofoto /var/lib/visor/importaciones/vuelo.tif --capa orto-2018 --nombre "Vuelo de ensayo" --fuente Ensayo --fecha 2018-02-02 --minimo 11 --maximo 16
docker compose exec -T backend flask geo publicar orto-2018 ID_NUEVO --responsable RESPONSABLE --motivo "Cobertura revisada"
```

El comando genera como máximo 20.000 PNG de 256 × 256 por edición con proyección de teselas EPSG:3857. Para lotes mayores, partir en zonas o reducir niveles de zoom. Las carpetas `xyz` del volumen privado se respaldan junto con la base. Flask sólo sirve coordenadas enteras de una edición activa de tipo ráster. Una tesela ausente devuelve 404. La CLI prepara el conjunto en un directorio temporal, lo renombra y confirma la versión. Tras una interrupción, cotejar los nombres de directorio con `geo_version` antes de gestionar posibles huérfanos. No hay colección de ortofotos oficiales en el repositorio.

## Casos cubiertos y pendientes

- [Consultas y publicaciones](../backend/tests/test_geo.py) comprueban homónimos, hueco, borde, multipolígono, conflicto de normas, historial, archivos inválidos y permisos.
- [Formatos](../backend/tests/test_geo_formatos.py) genera un GeoTIFF en memoria de prueba, verifica el PNG solicitado y controla acceso antes de publicación. También cubre KML y KMZ.
- La referencia y el identificador de sección están definidos por el origen. Falta un padrón maestro homologado de divisiones, localidades, unidades y relaciones históricas para validar semánticamente los textos. En esta versión se validan presencia, consistencia de referencias del lote y equivalencias históricas explícitas.
- [Rendimiento](RENDIMIENTO.md) informa tamaños y latencias sintéticas. [Sustitución de GeoServer](GEOSERVER.md) describe límites de interoperabilidad y contratos pendientes.
