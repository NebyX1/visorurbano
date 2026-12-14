# Gestión de solicitudes

El circuito está verificado con expedientes de ensayo. Todas las decisiones y los documentos generados son informativos. Antes de cualquier apertura pública, IDL debe validar identidad, representación, competencia territorial, normativa, requisitos, plazos, costos y valor de cada documento. Consultar [API](API.md) y [paridad](PARIDAD.md) para los contratos y las diferencias.

## Catálogo y alcance

En una instalación limpia el catálogo está vacío. En ensayo, `flask ensayo` prepara estas equivalencias. Los registros marcados como ensayo se excluyen del catálogo público de producción. Las áreas Urbanismo y Obras son ficticias.

| Nombre de ensayo | Referencia funcional | Documento de prueba para presentar |
|---|---|---|
| Consulta de viabilidad | Consulta de requisitos y compatibilidad | Ninguno |
| Habilitación comercial | Licencia de giro | Descripción de actividad |
| Permiso de construcción | Licencia de construcción | Plano de ensayo |
| Renovación de habilitación | Refrendo de licencia | Antecedente de ensayo |

Administración publica una versión por cambio de nombre, área, referencia de origen, campos del formulario, requisitos de archivo, vigencia, plazo en días corridos, importe informativo en UYU, pasos descriptivos o habilitación. Los pasos no ejecutan instrucciones. Un borrador de una versión sustituida no se puede presentar. Las solicitudes ya presentadas conservan la versión original. Presentar requiere un detalle no vacío, las respuestas obligatorias y cada adjunto requerido. El titular es una cuenta registrada. El texto de representación no prueba poderes ni identidad. El correo declarado por registro no está validado mediante identidad oficial.

## Formularios por trámite

Los cuatro procedimientos iniciales de ensayo pueden utilizarse sin preguntas adicionales. El formulario se configura por versión. Las preguntas y sus requisitos aparecen en el catálogo público y en la guía PDF vigente. Las respuestas quedan en el detalle privado del expediente. La bandeja, los reportes, la guía pública y los cambios de auditoría omiten esos valores.

### Configurar un formulario

1. En **Trámites**, abrí **Crear trámite** o **Editar**. Si corresponde adjuntar un respaldo, escribí su nombre en **Requisitos de adjuntos**, uno por línea.
2. En **Campos del formulario**, elegí **Agregar campo**. Se admiten hasta 30. Cada clave debe empezar con una letra de la a a la z y tener hasta 40 caracteres. Usá minúsculas sin tilde, cifras y guion bajo. Las claves deben ser distintas. `constructor` y `prototype` están reservadas.
3. Redactá la **Etiqueta** en texto plano de 1 a 120 caracteres. Elegí el **Tipo de respuesta** y marcá **Obligatorio al presentar** si el dato es indispensable. Un campo de texto admite hasta 500 caracteres. También se admiten números no negativos con hasta diez cifras enteras y dos decimales, fechas de calendario y respuestas de sí o no.
4. Para vincular un archivo, elegí su nombre en **Adjunto relacionado**. Por ejemplo, la pregunta «Superficie solicitada en m²» puede asociarse al plano. Esa relación identifica el respaldo. El archivo sigue siendo obligatorio aunque la pregunta sea opcional. Al retirar un requisito, corregí antes las relaciones que apunten a él.
5. Revisá los cambios, indicá su motivo y elegí **Publicar versión**. Para retirar una pregunta, usá **Quitar** en la edición siguiente. La solicitud presentada con la versión anterior retiene las preguntas, respuestas y requisitos que tenía al ingresar.

### Completar y corregir

En la ficha del padrón, iniciá la solicitud y elegí un trámite. El bloque **Formulario** muestra la versión aplicable. Podés guardar un borrador incompleto y seguir después desde la bandeja. En pantalla, la superficie admite `42,75` o `42.75`. La [API](API.md) utiliza el punto decimal. Adjuntar el plano y contestar la pregunta son operaciones independientes.

Para la atención presencial, ventanilla identifica la cuenta del titular y registra las respuestas en su nombre. La persona solicitante puede consultarlas en su propio expediente. En revisión, una observación general permite corregir el detalle o una respuesta. Si se señaló un adjunto concreto, subí otra versión de ese requisito antes de subsanar. Se vuelven a exigir las respuestas obligatorias del formulario original.

La [migración 0002](../backend/migrations/versions/0002_formularios.py) asigna formularios y respuestas vacíos a los registros anteriores. Volver a la versión 0001 se bloquea si se perderían definiciones o respuestas. Las reglas se comprueban en el [validador de campos](../backend/app/gestion/campos.py).

## Transiciones

Las cuatro configuraciones de prueba comparten el circuito definido en [workflow.py](../backend/app/gestion/workflow.py). Las variantes que requieran decisiones diferentes necesitan una definición homologada antes de su activación. El servidor verifica el permiso y el estado bajo bloqueo de fila. En una transición escribe la decisión, el evento y el aviso en una transacción. Una nota interna no genera aviso. Cada acción requiere fundamento, salvo presentar, recibir, revisar, emitir y cerrar.

| Desde | Acción | Quién puede realizarla | Resultado y condición |
|---|---|---|---|
| Ficha | Crear borrador | Solicitante o ventanilla | Guarda padrón, instantánea de ficha y versión. En presencial distingue titular y funcionario. |
| Borrador | Presentar | Titular o funcionario de ingreso | Presentado, número único y constancia. Repetir sobre ese ID devuelve el mismo expediente. Crear otro borrador tiene un ID distinto. |
| Presentado | Recibir | Ventanilla o dirección | Recibido en el área. |
| Recibido | Derivar | Ventanilla o dirección | Recibido en otra área activa. Limpia la asignación y se reevalúa el acceso. |
| Recibido, en revisión u observado | Asignar | Ventanilla o dirección | Conserva estado y registra revisor habilitado y asignación anterior. |
| Recibido | Revisar | Revisor asignado o habilitado si está libre | En revisión. La primera toma asigna el expediente. |
| En revisión | Observar | Revisor | Observado. Puede precisar el requisito a corregir. |
| Observado | Subsanar | Titular o funcionario de ingreso habilitado | En revisión con detalle o respuestas modificados o nueva versión de archivo. Si se señaló un requisito, solo una corrección de ese requisito habilita el envío. |
| En revisión | Elevar | Revisor | Elevado a dirección con dictamen interno. |
| Elevado | Devolver | Dirección | En revisión con fundamento interno. |
| Elevado | Aprobar o rechazar | Dirección | Aprobado o rechazado. Un cambio de padrón o normativa obliga a revisar y confirmar el cambio. |
| Aprobado o rechazado | Emitir | Dirección | Emitido. PDF de resultado con fundamento y código de verificación. |
| Emitido | Cerrar | Dirección | Cerrado. Se mantiene la lectura autorizada. |
| En curso | Desistir | Titular | Desistido. |
| En curso | Vencer | Dirección | Vencido, solo si se superó un plazo configurado. No se ejecuta automáticamente. |
| Desistido o vencido | Reabrir | Dirección | Recibido, con nueva asignación pendiente y plazo reiniciado si corresponde. |
| En curso | Nota interna | Equipo autorizado | Mantiene estado, sin difusión a la persona solicitante. |

En curso incluye presentado, recibido, en revisión, observado y elevado. La persona solicitante ve únicamente sus expedientes. Ventanilla y dirección tienen acceso por área y por localidad si se restringió su ámbito. El revisor ve los asignados y los recibidos disponibles en su ámbito. Quien es titular no decide en su expediente. Dirección tampoco puede resolver si figura como funcionario de ingreso o revisor asignado. Administración tiene alcance global sobre expedientes presentados, usuarios operativos, áreas y catálogo. Solo los superadministradores pueden consultar la auditoría. Gestionar cartografía y normativa requiere los permisos correspondientes o administración global. El rol administrativo por sí solo no resuelve solicitudes.

## Identidad y trazabilidad

En **Mi perfil** cualquier usuario con sesión puede consultar su nombre, correo, roles, oficina, localidad y estado del segundo factor. Para cambiar su contraseña debe revalidar la actual e ingresar una nueva de 12 a 256 caracteres, con confirmación en pantalla. Si la cuenta tiene segundo factor, se pide un código nuevo. El cambio invalida sesiones y códigos de recuperación del titular y lo devuelve al mapa. No se permite reutilizar la contraseña actual. La auditoría registra la acción sin las claves.

Administración consulta el catálogo de roles y filtra usuarios por rol, incluso si la cuenta tiene varios. Al abrir **Editar** se solicita la versión vigente del usuario. Se puede actualizar nombre, ámbito y roles con motivo. Al retirar el último rol privilegiado se conserva el segundo factor configurado. La administración por interfaz no permite cambiar la cuenta propia.

La sesión se guarda en PostgreSQL mediante la huella del token aleatorio. Dura dos horas. Las escrituras autenticadas exigen token CSRF. Las contraseñas usan scrypt. Administradores y superadministradores ingresan por `/admin/login` con una suma de control, contraseña y código de correo de cinco minutos o TOTP si ya lo tienen configurado. El resto del personal interno utiliza un código TOTP de seis dígitos de un paso de 30 segundos, con tolerancia del paso anterior y protección de reutilización. La semilla se cifra a partir de SECRET_KEY. Una rotación sin migración de semillas requiere reconfigurar los segundos factores.

El límite compartido entre procesos suma intentos exitosos y fallidos de registro, inicio y recuperación en ventanas de diez minutos. Se admiten diez por identificador y cien por IP. Ejecutar periódicamente `docker compose exec -T backend flask purgar-sesiones` para retirar contadores antiguos y sesiones vencidas. Los cambios de roles, desactivación, rotación de segundo factor y restablecimiento de contraseña invalidan sesiones. La auditoría contiene actor, roles, área, fecha UTC, acción, objeto, motivo, identificador de solicitud y cambios relevantes. El motivo de una acción no debe incluir secretos.

## Archivos, avisos y recuperación

Los adjuntos se guardan en el volumen privado, bajo `adjuntos/` con nombres aleatorios. La base relaciona cada versión con solicitante, requisito, autor, tamaño, tipo y huella SHA-256. Subir dos veces el último contenido no crea otra versión. La aplicación verifica el tipo y limita a 8 MiB por versión, PDF sin cifrado ni formularios de hasta 200 páginas e imágenes JPEG o PNG de hasta 24 megapíxeles. La validación de formato no sustituye un análisis antimalware. La descarga exige autorización vigente, coteja la huella y fuerza el guardado. Los PDF emitidos se conservan en PostgreSQL. La verificación pública devuelve tipo, fecha, código y huella, sin identidad ni acceso al contenido.

Dimensionar el volumen para la suma de todas las versiones, el crecimiento esperado y el margen de operación. Una escritura incompleta o una caída antes de confirmar la base puede dejar archivos sin referencia. Con escrituras detenidas, ejecutar `docker compose exec -T backend flask verificar-adjuntos`. Ante faltantes o huellas distintas, recuperar un respaldo coordinado. Separar los huérfanos comprobados fuera de la ruta de servicio y conservarlos hasta que IDL autorice su disposición. No hay borrado automático ni plazo de retención supuesto.

La bandeja es local. Para SMTP configurar MAIL_SERVER, MAIL_PORT, MAIL_DEFAULT_SENDER y, si aplica, MAIL_USERNAME y MAIL_PASSWORD. Solo ante autorización institucional ejecutar `docker compose exec -T backend flask enviar-avisos --limite 50`. El comando usa el cifrado definido por MAIL_USE_TLS o MAIL_USE_SSL, bloqueo por registro, espera creciente y Message-ID estable. Los avisos ya confirmados se omiten. Si el proveedor recibió el mensaje y cae el proceso antes del commit, podría repetirse el envío. Sin SMTP los avisos permanecen en la aplicación.

## Reportes y límites

La bandeja, los conteos y los archivos CSV y XLSX aplican la misma selección de expedientes autorizados. **Canal** distingue **En línea** (`web`) de **Presencial en ventanilla** (`ventanilla`). La API admite `presencial` como alias y mantiene `ventanilla` en la respuesta y en las descargas. Una derivación cambia el área responsable y conserva el canal original. Los conteos por canal incluyen ceros y suman el total visible.

**Con resultado emitido** (`emitidos=1`) incluye los estados emitido y cerrado, tanto para aprobaciones como para rechazos. Con `emitidos=0` o sin ese filtro se incluyen los demás estados autorizados. Los filtros se combinan por intersección. Al elegir simultáneamente un estado incompatible y un resultado emitido, la lista queda vacía. Omití `canal` para consultar ambos canales. Cada parámetro acepta un solo valor. Un canal desconocido, un valor de emisión distinto de 0 o 1 o la repetición de cualquiera de los dos devuelve HTTP 400.

**Emisiones por mes y localidad** cuenta los eventos de emisión de expedientes autorizados. El agrupamiento usa la fecha de emisión en America/Montevideo, en formato AAAA-MM, y la localidad del padrón guardada al iniciar el expediente. Los meses sin actividad no crean filas. El detalle aplica el mismo período de emisión y localidad sobre los filtros activos de la bandeja. Para padrones sin localidad se usa **Sin localidad**, con el valor técnico `__rural__` en la API.

Los filtros de período incluyen las fechas locales de creación. El total cuenta expedientes autorizados. Los grupos por responsable, tipo, estado y localidad cuentan filas actuales. El grupo de responsables usa el ID de asignación. Hitos cuenta eventos de creación, presentación, revisión, emisión, aprobación y rechazo de esos expedientes. Emitidos por localidad comprende emitidos y cerrados de ambos sentidos de decisión. No representa licencias otorgadas. CSV y XLSX limitan la salida a 5000 filas, omiten identidades y neutralizan posibles fórmulas. Las gráficas históricas originales sobre consultas anónimas, giros y municipios necesitan equivalencias y fuentes aprobadas.

La consulta de exportación proyecta únicamente número, creación local, padrón, localidad, área, nombre de trámite, canal y estado. Un único cruce con el catálogo recupera el nombre del trámite. Las instantáneas de ficha, detalles de solicitud y adjuntos quedan fuera de esa lectura.

Los [contratos internos](../backend/app/gestion/integrations.py) para pago, firma, validación documental y Geoexpedientes comprueban correspondencia de expediente, clave, huella y, en pagos, importe. Sin proveedor fallan explícitamente. Los simuladores viven únicamente en [pruebas](../backend/tests/test_gestion_integraciones.py). Aún faltan interfaces institucionales autenticadas, comprobación de autenticidad externa y reglas de conciliación. Ninguna acción de navegador genera un cobro, firma o ingreso externo.

## Cómo reproducir en ensayo

```powershell
docker compose exec -T backend python -m pytest -q -p no:cacheprovider tests/test_gestion.py tests/test_bandeja.py tests/test_formularios.py tests/test_gestion_integraciones.py
Set-Location frontend
npm.cmd test -- src/Gestion.test.tsx
npm.cmd run e2e -- e2e/gestion.spec.ts --workers=1
```

Pytest requiere visor_test en la misma instancia. Recrea el esquema de prueba. Playwright requiere los datos de ensayo ya cargados y el frontend en 127.0.0.1, puerto 8189. Genera siete cuentas con claves aleatorias, usa dos áreas y desactiva el grupo al finalizar. Mantiene los expedientes sintéticos y su trazabilidad. Se probaron presentación concurrente, doble decisión, acceso cruzado, versiones, derivación, rechazo, aprobación, cambio normativo, aviso de correo simulado, verificación de PDF y las tres variantes con requisitos. Las pruebas de contrato no demuestran integración real.

Las [pruebas de formularios](../backend/tests/test_formularios.py) verifican una renovación presentada con la versión 2 y subsanada después de publicar las versiones 3 y 4. También comprueban que el PDF de requisitos omite las respuestas privadas, que la cuenta ajena no ve el formulario presencial y que se rechazan definiciones o valores inválidos. Las [pruebas del cliente](../frontend/src/Gestion.test.tsx) cubren la captura parcial, la edición y la publicación de campos con sus requisitos.
