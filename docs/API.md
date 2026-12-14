# API HTTP de Visor Urbano Lavalleja

La [especificación OpenAPI 3.0.3](openapi.json) enumera 49 operaciones en 41 rutas y describe los cuerpos, respuestas y límites. Por defecto, el navegador accede al frontend y a la API por el mismo origen. Los orígenes externos requieren autorización expresa en [la configuración](COOLIFY.md). Anteponer `/api/v1` a las rutas de esta guía. Salvo archivos y cargas multipart, el formato es JSON en UTF-8.

## Consulta del centro de Minas

En ensayo, `GET /capas` indica con `muestra_minas` si está disponible la [muestra de datos abiertos](minas.md). Usá `?datos=ide` al consultar el catálogo, buscar, identificar, obtener la ficha y descargar la geometría o el PDF. Una búsqueda por dígitos compara el número exacto. El campo opcional `minas` de la ficha incluye manzana, régimen, direcciones, geositios y categoría de suelo. El identificador interno se obtiene del resultado de búsqueda. En el ensayo, `POST /expedientes` recibe `padron_id` y `version_padron` de la ficha seleccionada. El servidor determina el parcelario con la identidad del padrón y comprueba la versión. La foto de fondo no interviene en la selección. En producción la muestra queda excluida.

```powershell
$base = 'http://127.0.0.1:8189/api/v1'
$resultado = Invoke-RestMethod "$base/padrones?datos=ide&q=4063"
$id = $resultado.items[0].id
(Invoke-RestMethod "$base/padrones/$($id)?datos=ide").minas
```

## Ensayo reproducible

Ejemplo en PowerShell con la configuración local predeterminada y las capas sintéticas iniciales. Si se cambió el puerto, ajustar la variable. Los identificadores se obtienen de las respuestas.

```powershell
$base = 'http://127.0.0.1:8189/api/v1'
$salud = Invoke-RestMethod "$base/ready"
if (-not $salud.ensayo) { throw 'Se requiere ensayo local' }
$capas = Invoke-RestMethod "$base/capas"
$lista = Invoke-RestMethod "$base/padrones?q=1234"
$lista.items | Select-Object id,numero,localidad,version
$padron = $lista.items | Where-Object { $_.localidad -eq 'Minas' } | Select-Object -First 1
$ficha = Invoke-RestMethod "$base/padrones/$($padron.id)?actividad=Taller"
$ficha.normativa | Select-Object articulo,actividad,area_m2,version
$geom = Invoke-RestMethod "$base/padrones/$($padron.id)/geometria"
$punto = $geom.coordinates[0][0][0]
$lon = $punto[0].ToString([cultureinfo]::InvariantCulture)
$lat = $punto[1].ToString([cultureinfo]::InvariantCulture)
Invoke-RestMethod "$base/padrones/identificar?lon=$lon&lat=$lat"
$ventana = Invoke-RestMethod "$base/capas/padrones/elementos?bbox=-55.241,-34.381,-55.230,-34.372&zoom=17"
$ventana.features.Count
```

El lote inicial contiene el número 1234 en Minas y José Pedro Varela. Con el caso de Minas, Taller devuelve dos normas sintéticas y revisión técnica. La ventana de ejemplo contiene 288 elementos en la edición inicial. Estos conteos cambian si se publican datos de rendimiento o de otra fuente.

## Acceso público

| Método y ruta | Contrato |
|---|---|
| GET /live · GET /ready | La primera sonda indica vida del proceso. La segunda comprueba PostGIS y la versión de esquema antes de devolver el modo de ensayo. |
| GET /capas | Devuelve `items`, `localidades` y `ensayo`. Filtros exactos opcionales `value` por ID y `order` por orden de 0 a 1000. La lista de localidades se incluye cuando el resultado contiene la capa de padrones. |
| GET /capas/{capa} | Descriptor con estilo, orden, visibilidad inicial, escala mínima, atribución, fecha, versión, vigencia y tipo. Requiere una versión publicada y habilitada. |
| GET /capas/{capa}/elementos | `bbox=o,s,e,n`, `zoom=0…23`, `version` opcional. GeoJSON FeatureCollection con ID y nombre. La escala y la extensión se comprueban antes de consultar. Al superar 1.500 entidades o 150.000 vértices se debe acercar el mapa. Revalidar con `If-None-Match` y el ETag previo. |
| GET /capas/{capa}/xyz/{version}/{z}/{x}/{y}.png | Solo para ráster activo. PNG de pirámide local. Zoom hasta 21 y coordenadas dentro de la cuadrícula XYZ. Sin cobertura devuelve 404. |
| GET /padrones | `q` opcional de hasta 120 caracteres para número, referencia, dirección o alias. `localidad` coincide por nombre, incluido el valor Área rural. Prioridad al número exacto, luego localidad, número textual e ID. |
| GET /padrones/identificar | `lon` entre −180 y 180 y `lat` entre −90 y 90. Se devuelven todos los candidatos que cubren el punto. Ambos buscadores admiten `pagina` desde 1 y `limite` de 1 a 100 con valor inicial 10. Responden `items`, `total`, `pagina`, `limite`. |
| GET /padrones/{id} | Ficha, fuente, edición, superficie calculada y oficial cuando exista. `actividad` opcional de hasta 100 caracteres. Las normas indican área, artículo, vigencia y contacto de borde. Se conserva la indicación de revisión si falta clasificación, hay excepciones o criterios incompatibles. |
| GET /padrones/{id}/geometria | MultiPolygon íntegro sin recorte. Límite de 50.000 vértices. Las coordenadas GeoJSON se entregan en EPSG:4326, longitud antes de latitud. |
| GET /padrones/{id}/ficha.pdf | Descarga una ficha **informativa**. Se conserva la evidencia de emisión y se reutiliza el PDF de idéntica evidencia el mismo día local. La ficha PDF no toma un parámetro de actividad. |
| GET /informes/{codigo} · GET /verificar/{codigo} | El primero es para fichas con prefijo F-. El segundo permite contrastar una constancia o un resultado. Ambos entregan tipo, código, fecha y SHA-256. La verificación no descarga documentos privados ni certifica una firma. |
| GET /tramites | Lista de versiones actuales activas con área habilitada y vigencia local. Incluye formulario en `campos`, requisitos, pasos, fechas, plazo y costo en UYU si se configuraron. |
| GET /tramites/{id}/requisitos.pdf | Guía informativa de los requisitos, preguntas, obligatoriedad, adjuntos relacionados y pasos de la versión consultada. No contiene respuestas privadas. Usar el ID de la respuesta anterior. Si deja de estar vigente o habilitada devuelve 404. |

## Identidad y escrituras

* `POST /registro` recibe nombre, email y contraseña de 12 a 256 caracteres. Crea una cuenta solicitante. `POST /sesion` recibe email, contraseña y `otp` de seis dígitos si corresponde. `POST /recuperar` canjea el token de un solo uso emitido por CLI y una nueva contraseña. Estas operaciones públicas exigen JSON. El navegador debe usar un origen autorizado. Las cuentas con rol `admin` ingresan exclusivamente por `/admin/login` con contraseña, suma y segundo factor. Esta ruta HTML está fuera de `/api/v1`. El control de intentos se comparte en PostgreSQL.
* El registro y el ingreso devuelven `usuario` y `csrf`. La cookie opaca `vu_id` dura dos horas, usa HttpOnly, SameSite=Lax, alcance `/` para compartirla entre `/admin` y `/api`, y Secure con HTTPS. `GET /sesion` devuelve el estado vigente o usuario nulo y token vacío. Incluir la cookie y la cabecera `X-CSRF-Token` en **todas** las escrituras autenticadas, incluso multipart y `DELETE /sesion`. Nunca incluir códigos de sesión en un enlace.
* `GET /perfil` consulta la propia cuenta, incluidos ámbitos y el indicador `segundo_factor`. Para cambiar la contraseña enviar `actual`, `nueva` y el código `otp` cuando corresponda a `POST /perfil/contrasena`. La clave nueva debe diferir de la actual y medir de 12 a 256 caracteres. El éxito devuelve `ok` y un `csrf` vacío, revoca todas las sesiones de la cuenta y elimina la cookie. Volver a ingresar con la clave nueva.
* Los instantes se entregan en ISO 8601 con zona. Los filtros diarios son inclusivos, según la fecha local de Uruguay. Las fechas sin hora usan AAAA-MM-DD. Un número de padrón puede contener ceros iniciales. El ID interno positivo es la clave de consulta.

## Solicitudes

Ejemplo para una **cuenta solicitante de ensayo**. Ejecutar después del primer bloque con un usuario creado desde la interfaz. El siguiente código crea y presenta una solicitud local, por lo que no debe ejecutarse en una instalación real. Los nombres JSON de las claves se conservan en inglés cuando así lo requiere el contrato.

```powershell
if (-not (Invoke-RestMethod "$base/ready").ensayo) { throw 'Solo ensayo' }
$credencial = Get-Credential -Message 'Cuenta solicitante de ensayo'
$ingreso = @{email=$credencial.UserName; password=$credencial.GetNetworkCredential().Password} | ConvertTo-Json
$sesion = Invoke-RestMethod "$base/sesion" -Method Post -ContentType 'application/json; charset=utf-8' -Body $ingreso -SessionVariable cookies
$opciones = @{
    WebSession = $cookies
    Headers = @{ 'X-CSRF-Token' = $sesion.csrf }
    ContentType = 'application/json; charset=utf-8'
}
$tipo = Invoke-RestMethod "$base/tramites" | ForEach-Object { $_ } | Where-Object { $_.nombre -eq 'Consulta de viabilidad' } | Select-Object -First 1
$datos = @{tramite_id=$tipo.id; padron_id=$padron.id; version_padron=$padron.version; detalle='Consulta de ensayo'} | ConvertTo-Json
$borrador = Invoke-RestMethod "$base/expedientes" @opciones -Method Post -Body $datos
$url = "$base/expedientes/$($borrador.id)/acciones"
$presentado = Invoke-RestMethod $url @opciones -Method Post -Body '{"accion":"presentar"}'
$presentado | Select-Object numero,estado,documentos
Invoke-RestMethod "$base/sesion" @opciones -Method Delete
Remove-Variable ingreso,credencial,sesion,cookies,opciones
```

| Método y ruta | Permiso y comportamiento |
|---|---|
| POST /expedientes | Cada llamada crea un borrador. Requiere `tramite_id`, `padron_id`, `version_padron`. Opcionales `detalle`, `representado` y `respuestas`. Para ventanilla agregar `titular_email` de otra cuenta solicitante activa. Se exige correspondencia de oficina y localidad. |
| GET /expedientes | Bandeja autorizada, 20 elementos por página desde 1, ID descendente. Devuelve `items`, `total` y `pagina`. |
| GET o PATCH /expedientes/{id} | El detalle incluye `tramite.campos`, `respuestas`, `acciones`, bloqueo, versiones, historial visible, adjuntos y documentos. Solo el ingreso autorizado en borrador u observado permite cambiar `detalle`, `representado` o `respuestas`. El estado no es editable por PATCH. |
| POST /expedientes/{id}/acciones | `accion` según el grafo y `motivo` salvo presentar, recibir, revisar, emitir y cerrar. Agregar `area` al derivar, `asignado_id` al asignar o `requisito` para observar un archivo. Ante cambios normativos o territoriales, dirección debe revisar la versión antes de confirmar con `aceptar_cambios`. El reintento de presentar el mismo ID conserva número y constancia. Una derivación que revoca acceso devuelve solo ID y `derivado`. |
| POST /expedientes/{id}/adjuntos | Multipart con `archivo` y `requisito` o Anexo. Máximo 8 MiB. PDF sin cifrado ni formularios de 1 a 200 páginas, PNG o JPEG de hasta 24 megapíxeles. Devuelve 201 al versionar o 200 si coincide con la última huella del requisito. |
| GET /adjuntos/{id} · GET /documentos/{id} | Descarga autorizada por el expediente correspondiente. Se comprueba la integridad en el servidor y se entrega como archivo sin caché pública. |
| GET /notificaciones | Los últimos 100 avisos propios de expedientes que aún pueda leer el usuario. |

Los filtros compartidos de bandejas y reportes son `q` para número o padrón, `estado`, `area`, `canal`, `localidad`, `tipo` para ID de trámite, `asignado` para ID de revisor, `desde` y `hasta` por creación, `pendientes=1` para estados en curso y `vencidos=1` para plazos superados todavía en curso. La paginación solo se aplica a la bandeja.

Usar `canal=web` para el ingreso en línea y `canal=ventanilla` o `canal=presencial` para la atención asistida. Los resultados conservan el valor `ventanilla` cuando se usa el alias. Con `emitidos=1` se incluyen tanto los expedientes emitidos como los ya cerrados. Omitirlo o usar `emitidos=0` deja el estado sin esa restricción. Ambos parámetros se admiten una sola vez por consulta. Un valor desconocido o repetido devuelve 400.

Para conciliar el mismo conjunto, usar `GET /reportes?canal=presencial&emitidos=1`, `GET /expedientes?canal=presencial&emitidos=1` y las descargas `GET /reportes.csv?canal=presencial&emitidos=1` y `GET /reportes.xlsx?canal=presencial&emitidos=1`. Comparar con el mismo perfil de oficina y dentro de su ámbito. El resumen devuelve `canales` con los conteos de `web` y `ventanilla`, incluidos los ceros.

El filtro `mes_emision` usa el mes local del evento de emisión en formato AAAA-MM. Para consultar los expedientes de un total mensual se puede usar `GET /expedientes?mes_emision=2026-12&localidad=Minas`. Cuando la localidad está vacía, usar `localidad=__rural__`. Los filtros de fecha de creación se aplican además del mes de emisión.

## Formularios por versión

En `POST /admin/tramites`, enviar hasta 30 definiciones en `campos`. Al iniciar una serie, omitir el arreglo crea una lista vacía. Al editar una versión, omitirlo conserva sus definiciones. Enviar una lista sustituye el conjunto completo, por lo que `[]` retira todos los campos de la nueva versión. Cada clave debe ser única en el formulario y respetar `^[a-z][a-z0-9_]{0,39}$`. Las claves `constructor` y `prototype` están reservadas. La etiqueta ocupa entre 1 y 120 caracteres imprimibles de texto plano. El atributo `requisito` contiene una cadena vacía o el nombre de un requisito documental de esa versión, tal como aparece en `requisitos`. La vinculación permite identificar el respaldo documental de la respuesta.

Este ejemplo de alta utiliza un área del ensayo local y crea una nueva serie. Los cuatro procedimientos iniciales de prueba no traen preguntas configuradas.

```json
{
  "nombre": "Consulta de obra de ensayo",
  "origen": "Formulario de prueba",
  "area": "Urbanismo",
  "activo": true,
  "motivo": "Validación de campos y adjuntos",
  "requisitos": ["Plano de ensayo"],
  "campos": [
    {"clave": "actividad", "etiqueta": "Actividad solicitada", "tipo": "texto", "obligatorio": true, "requisito": ""},
    {"clave": "superficie_m2", "etiqueta": "Superficie solicitada en m²", "tipo": "numero", "obligatorio": true, "requisito": "Plano de ensayo"},
    {"clave": "fecha_plano", "etiqueta": "Fecha del plano", "tipo": "fecha", "obligatorio": false, "requisito": ""},
    {"clave": "reforma", "etiqueta": "¿Incluye reforma?", "tipo": "si_no", "obligatorio": true, "requisito": ""}
  ]
}
```

Con el ID devuelto como `tramite_id`, crear el expediente desde un padrón de ensayo. En `POST /expedientes` y `PATCH /expedientes/{id}` cada respuesta es una cadena. Las claves pertenecen a la versión vinculada al expediente.

| Tipo | Valor de la respuesta |
|---|---|
| `texto` | Hasta 500 caracteres. |
| `numero` | Decimal no negativo. De 1 a 10 cifras enteras. Parte decimal opcional con punto y 1 o 2 cifras. |
| `fecha` | Fecha de calendario válida en formato AAAA-MM-DD. |
| `si_no` | Únicamente `"si"` o `"no"`. |

**En PATCH, omitir `respuestas` conserva los datos, incluirlo reemplaza todo el objeto.** Para cambiar un solo valor, partir de las respuestas leídas en el detalle y enviar el conjunto actualizado. Con `{}` como valor de `respuestas` se vacía el formulario. Este cuerpo de PATCH completa las cuatro preguntas del ejemplo.

```json
{
  "respuestas": {
    "actividad": "Taller de ensayo",
    "superficie_m2": "48.25",
    "fecha_plano": "2026-11-30",
    "reforma": "si"
  }
}
```

Se admiten respuestas parciales al guardar. Una cadena vacía equivale a dejar el campo sin contestar. El servidor devuelve 400 ante una clave ajena a la versión, un tipo incorrecto o una definición inválida. Al presentar o subsanar exige el detalle, las respuestas obligatorias y todos los adjuntos requeridos. Si falta alguno, devuelve 409. El archivo se carga por separado en `POST /expedientes/{id}/adjuntos`. Para interpretar un expediente histórico, usar su propio `tramite.campos`, pues el catálogo público puede tener una edición posterior. Ver [gestión de solicitudes](TRAMITES.md).

## Administración

| Método y ruta | Permiso y comportamiento |
|---|---|
| GET /roles · GET /usuarios · GET /usuarios/{id} | Administración. Lista ordenada de roles, listado de cuentas o consulta individual auditada. El parámetro opcional `rol` en el listado filtra cuentas que tengan ese rol, incluso si poseen otros. |
| PATCH /usuarios/{id} | Administración. Reemplazar roles, área, localidad y estado con motivo. Puede editarse el nombre. Invalida las sesiones de la cuenta modificada. Los roles internos exigen TOTP previo. Se excluyen la cuenta propia y todas las cuentas administrativas. No se pueden otorgar privilegios de administración por API. |
| GET /auditoria | Solo superadministración. Últimas 200 entradas, con identificador de solicitud y cambios auditados. |
| GET y POST /areas · GET /equipos | Las áreas se consultan por ventanilla, revisión, dirección o administración. Solo administración crea o cambia su habilitación. Ventanilla, dirección y administración consultan revisores en su ámbito. |
| GET y POST /admin/tramites | Administración. GET incluye inactivos actuales. POST crea una serie o reemplaza la versión cuyo ID se indica. Requiere nombre, origen, área, activo y motivo. La publicación obsoleta devuelve 409. |
| GET /admin/capas · PATCH /admin/capas/{capa} | Permiso departamental sin localidad restringida. Rol normativa para zonas, capas para el resto o administración. PATCH requiere motivo y al menos un cambio de nombre, color, opacidad, orden, zoom mínimo, visibilidad o habilitación. |
| POST /admin/capas | Si la lista administrativa devuelve `puede_crear`, enviar `id`, `nombre` y `motivo`. Se admiten identificadores de hasta 48 caracteres como `tema-espacios-verdes`. Crear la capa no publica datos. |
| POST /admin/capas/{capa}/importar | Multipart con archivo, fuente, fecha, hasta opcional y SRID si no consta en el origen. GeoJSON, GeoPackage, SHP en ZIP, CSV con WKT, KML o KMZ, máximo 32 MiB y 120.000 elementos. Una respuesta 200 puede informar `valida=false`. Comprobar errores y cambios antes de publicar. |
| POST /admin/capas/{capa}/publicar | Activa la versión indicada con motivo. Para revertir se publica de nuevo una versión válida anterior. |
| GET /reportes · GET /reportes.csv · GET /reportes.xlsx | Dirección o administración. Conteos por estado, equipo, tipo, localidad, hitos y emitidos por localidad. `emisiones_mensuales` contiene mes, localidad y cantidad de emisiones. Exportaciones de hasta 5.000 filas. CSV UTF-8 con BOM, comillas y punto y coma como delimitador. |

## Errores y comprobación

Flask responde con `error`, `solicitud` y cabecera `X-Request-Id`. Un rechazo del proxy puede contener solo `error`. El límite total de la petición es 40 MiB, además de los límites por archivo.

| HTTP | Qué hacer |
|---|---|
| 400, 405, 413, 415 | Corregir entrada, método, tamaño o formato. |
| 401 | Credenciales inválidas en el ingreso. |
| 403 | Revisar origen, token CSRF o permisos de la sesión. |
| 404 | Ruta desconocida, recurso fuera de alcance o acceso a un recurso privado sin sesión. La consulta privada evita confirmar su existencia. |
| 409 | Volver a consultar estado, requisitos o versiones antes de decidir. |
| 422 | Reducir ventana, ajustar escala o acotar exportación. |
| 429 | Esperar antes de volver a intentar el acceso. |
| 500, 503 | Guardar el identificador de solicitud cuando exista y revisar disponibilidad e integridad. |

Desde la raíz, con el mismo Compose y las capas iniciales de prueba, se ejecutaron los controles siguientes en el host.

```powershell
uvx openapi-spec-validator@0.9.0 docs/openapi.json
docker compose exec -T backend flask routes | python scripts/contrato.py
uv run --no-project --with openapi-schema-validator==0.9.0 --with pytest==9.2.0 --with pypdf==7.3.1 pytest -q scripts/prueba_contrato.py --junitxml=docs/pruebas/contrato.xml
```

El [informe de contrato](pruebas/contrato.xml) recoge 23 pruebas HTTP por Nginx. Se comprobaron esquemas públicos JSON, validación de ventana y ETag, identificación, generación y verificación de la ficha PDF, guía PDF de requisitos vigente y denegación sin sesión de 17 lecturas privadas. La suite se conecta solo a 127.0.0.1, toma HTTP_PORT o 8189 y exige ensayo. La correspondencia de rutas no comprueba por sí sola los cuerpos de todas las escrituras. Consultar también [pruebas del backend](pruebas/pytest.xml) y [paridad](PARIDAD.md).
