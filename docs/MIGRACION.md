# Conciliación de una instalación anterior

El migrador de ensayo recibe una **exportación local de sólo lectura**, preparada por quien administra el origen. Valida relaciones, estados y checksums y guarda una copia histórica privada. No crea cuentas, no envía correos, no reabre expedientes ni publica la cartografía. No se ha conectado a una instalación real y no autoriza transferir datos personales ni datos de Guadalajara a la producción de IDL.

## Qué se comprobó en las referencias

Las revisiones están en [Fuentes](FUENTES.md). La [guía histórica de instalación](https://gitlab.com/visorurbano/docs/-/blob/c87e567bbd523b699a62e1bb20084d76ce02d02c/docs/instalacion/index.md) requiere que el ID numérico de municipio de la cartografía coincida con el del servidor de capas. La [guía de mantenimiento](https://gitlab.com/visorurbano/docs/-/blob/c87e567bbd523b699a62e1bb20084d76ce02d02c/docs/mantenimiento-del-servidor/bases-de-datos.md) relaciona predios y zonificación con municipios mediante `municipio_id`. El predio tiene un ID propio. El [modelo territorial](https://gitlab.com/visorurbano/layer-backend/-/blob/cc996908c4aaac2c69d25060308c354e49bfeb6d/base/models.py) mantiene localidades y municipios separados.

La [migración de trámite](https://gitlab.com/visorurbano/backend/-/blob/b0e97045051ea5d04534fc3ec2c0fa611adedbb4/database/migrations/2021_01_11_185325_create_tramite_table.php) incluye folio, titular, usuario de ventanilla y estados. El [repositorio de consultas](https://gitlab.com/visorurbano/backend/-/blob/b0e97045051ea5d04534fc3ec2c0fa611adedbb4/app/Repositories/TramiteRepository.php) cruza tablas por folio. Para extraer un trámite completo hay que conciliar los vínculos y recuperar sus archivos, incluida la variante de [refrendo](https://gitlab.com/visorurbano/backend/-/blob/b0e97045051ea5d04534fc3ec2c0fa611adedbb4/database/migrations/2021_10_21_210441_create_refrendo_archivos_table.php) cuando corresponda. El archivo de intercambio hace explícitos los vínculos ya resueltos. No se presume que una sola tabla contenga esos campos.

## Preparar la exportación autorizada

Partir de una instantánea consistente. Montar la carpeta de intercambio con permiso de lectura para el proceso del backend. Mantenerla separada del volumen de documentos y fuera del repositorio. Los [datos de origen sintéticos](../backend/tests/datos/legado/origen.json) y las [equivalencias de ejemplo](../backend/tests/datos/legado/equivalencias.json) especifican el formato 1, con IDs y estados inventados que sólo sirven para probar el programa.

1. En `origen.json` incluir `fuente`, `fecha`, un `srid` numérico y las cinco listas del ejemplo. Exportar cada municipio con su ID y cada predio con su propio ID, el municipio correspondiente y `geom` en el SRID declarado. Usar sólo lotes autorizados para ensayo dentro del ámbito geográfico admitido. La exportación debe evitar datos identificatorios directos.
2. Relacionar cada trámite con un único predio, municipio, usuario y tipo. Incluir el ID del operador cuando el canal sea presencial. El folio identifica la solicitud en el origen. Los eventos llevan ID de trámite, estado y fecha ISO con zona horaria, en orden cronológico por trámite. Los estados numéricos originales se preservan.
3. Registrar cada adjunto con `id`, `tramite_id` y `sha256`. Guardar sus bytes sin transformación en `adjuntos/HUELLA`, donde HUELLA son los 64 caracteres hexadecimales en minúscula. Las revisiones de un documento deben conservar IDs diferentes. Una misma huella puede servir a más de una referencia. Se comprueban SHA-256, tamaño y tipo mediante el mismo validador de PDF, JPEG y PNG de gestión. Los archivos rechazados requieren revisión separada en origen.
4. En `equivalencias.json`, mapear cada municipio a la división administrativa de destino. Declarar para cada predio sus propios campos de localidad, sección, zona, número, unidad si corresponde y referencia estable. El sistema comprueba la división indicada. Ningún municipio se utiliza directamente como localidad catastral. En la sección de usuarios utilizar referencias opacas, sin importar contraseñas ni secretos. Cada estado y tipo necesita una correspondencia explícita aprobada. No se infieren equivalencias jurídicas.

Los dos JSON tienen un máximo de 32 MiB cada uno. El tamaño máximo individual de los adjuntos es de 8 MiB. Dimensionar el espacio del volumen antes de iniciar. Sin un volcado autorizado y una definición institucional de equivalencias queda pendiente la extracción real, la reconciliación de los demás campos de cada variante y la habilitación de trámites en el sistema activo.

## Ensayar, archivar y verificar

Sólo en un entorno aislado `DEMO=1` se pueden ejecutar los comandos siguientes. La primera variante se ejecutó en la instalación de ensayo, con dos municipios, dos predios, dos trámites y tres eventos conciliados, sin incidencias. La muestra estática no tiene adjuntos. Las [pruebas integradas](../backend/tests/test_geo_legado.py) añaden un PNG sintético, alteran su contenido y comprueban el rechazo.

```sh
docker compose exec -T backend flask geo legado tests/datos/legado --dry-run
docker compose exec -T backend flask geo legado tests/datos/legado --aplicar
docker compose exec -T backend flask geo conciliar ID_VERSION
docker compose exec -T backend flask geo conciliar ID_VERSION --retirar "Ensayo concluido"
```

La simulación es el comportamiento predeterminado. Comparar `origen` y `conciliados`, cantidades por estado, trámites sin historial y relación de descartes. Las primeras 50 incidencias indican la sección y fila o el ID del trámite. Ante un estado distinto del último evento, una geometría inválida, claves incompatibles o un archivo dañado, la aplicación rechaza el lote completo. Corregir en una nueva exportación y repetir.

La aplicación satisfactoria informa `version` y `lote`. Reemplazar `ID_VERSION` por el valor devuelto. El lote se identifica por SHA-256 del origen y las equivalencias normalizadas. Se guarda una edición inactiva de padrones excluida de publicación y una carpeta en `PRIVATE_DIR/legado/LOTE`. Contiene el origen, las equivalencias, los archivos y `destino.json`, que vincula el ID original de cada predio con su identidad interna y los estados originales con sus destinos. Repetir el mismo lote verifica los datos existentes y conserva el identificador. La conciliación vuelve a calcular las huellas y coteja el manifiesto con las referencias en PostGIS.

## Reversión y contingencias

El retiro lógico registra momento y motivo en la edición histórica. La versión activa y las bandejas permanecen intactas durante todo el proceso. Se mantiene constancia de lo recibido y se impide volver a aplicar el lote retirado sin una nueva conciliación. La eliminación física queda sujeta a una política de retención aprobada.

Si el proceso se interrumpe después de renombrar el directorio temporal y antes del commit, puede quedar un depósito sin edición confirmada. Comparar el ID de lote con `geo_version.informe` y con el informe de simulación. Respaldar y aislar el directorio huérfano antes de repetir la carga. La CLI no sobreescribe un directorio existente. Los respaldos deben incluir simultáneamente la base y el volumen privado. Evitar ejecutar el migrador y las copias durante la misma ventana.
