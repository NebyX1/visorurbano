# Estado de migración · 13 de diciembre de 2026

## Revisión 0003 · Administración y Coolify

Se probaron las tres imágenes por separado en Docker Desktop, con [configuración de Coolify](COOLIFY.md), migraciones automáticas y restricciones de host y origen. La única entrada pública de administración es `/admin/login`. El alta por consola distingue administrador y superadministrador. El mapa y los servicios públicos mantienen sus rutas. La [verificación](PRUEBAS.md) incluye una actualización sin cambios de privilegios y un simulacro de recuperación. Quedan pendientes la validación en el servidor de destino, DNS, TLS y el envío real de correo.

## Línea base y misión 00

Directorio de destino vacío, sin .git, ramas, remotos, AGENTS.md, aplicación, pruebas ni configuración previa de Coolify. No había una prueba inicial ejecutable. Se inicializó main. Referencias leídas fuera del árbol de compilación. Los dos servidores originales cubren trámites y capas respectivamente. Los números del municipio deben conciliarse entre sistemas y no representan el ID de un predio.

## Misión 01

Reescritura sin trasladar código, plantillas ni datos de expedientes. La cabecera de ensayo usa los dos logos del [proyecto original](CREDITOS.md). Queda pendiente confirmar el permiso de publicación de ambas marcas. Pendientes de IDL el escudo autorizado, cartografía oficial con SRID, equivalencias históricas, articulado aprobado, catálogo y requisitos, política de retención, validación de identidad, certificados, SMTP, APIs institucionales y entorno de homologación.

## Misiones 02 a 06

Compose local con PostgreSQL 17, PostGIS 3.5, Flask y Nginx. Se encontraron un fin de línea CRLF en el script de inicialización, una biblioteca del sistema faltante para Fiona y un alias SQL de superficie sin exponer. Corregidos antes de volver a probar. Migración 0001, 290 padrones de ensayo, búsqueda, selección por geometría, normativa e informes en funcionamiento. La [muestra de Minas](minas.md) añade 5.497 padrones reales del centro y alrededores para consulta y simulación de trámites sin aplicarles las normas ficticias. Siguen pendientes la cobertura catastral departamental validada por IDL, la interoperabilidad con terceros y las reglas jurídicas. El [migrador](MIGRACION.md) mantiene la documentación anterior aislada.

## Misiones 07 a 09

Sesiones y roles con controles de área y documentos en servidor. Se completaron en Chromium la presentación con subsanación y la atención presencial con derivación a otra área y rechazo. Administración de catálogos y capas, informes CSV y XLSX. Los cuatro trámites comparten un circuito de ensayo. No hay requisitos oficiales autorizados.

La revisión 0002 incorpora hasta 30 campos por versión, respuestas privadas y asociación con adjuntos. En la actualización se conservaron los diez expedientes previos. La prueba en Chromium creó un trámite temporal, presentó una solicitud con un campo numérico y desactivó su catálogo. Se pudo reabrir el expediente para comprobar la respuesta original. El detalle de los cambios y las limitaciones se recoge en [Trámites](TRAMITES.md).

## Misiones 10 y 11

Ensayos internos con 10.000 y 100.000 rectángulos. Se restauró una copia local en otra base de la misma instancia y una carpeta temporal del backend. Sin acceso a Coolify. La evidencia se mantiene en [pruebas](PRUEBAS.md) y la matriz de [paridad](PARIDAD.md).

## Misión 12 · Entrega local y brechas

La [guía activa](../README.md) enlaza el arranque, los seis manuales, la especificación OpenAPI, las instrucciones de operación y las mediciones. La [matriz completa](paridad.csv) tiene 514 filas. Hay 235 con evidencia aprobada, 74 pendientes, 144 bloqueadas y 61 diferencias que requieren decisión. Ninguna está marcada como implementada sin verificar. El subconjunto original tiene 154 de 411 verificadas. Los 81 controles propios del ensayo se cuentan por separado. El resultado no acredita paridad total.

| Estado | Alcance |
|---|---|
| Funciona en ensayo | Búsqueda por número y dirección, ficha y zonas, PDF verificable, capas, trámites web y presenciales, formularios, avisos internos, permisos, administración y reportes. Callejero de referencia y datos catastrales sintéticos. |
| Integración local verificada | Navegador, Nginx, Flask, PostgreSQL y PostGIS, archivos privados, migración de esquema y restauración aislada. El migrador histórico se ensayó con un lote ficticio. |
| Pendiente de integración | Contratos de pagos, firma, validación documental y Geoexpedientes sin proveedores. Correo sin entrega real. Faltan usuarios externos de cartografía, origen histórico autorizado y pruebas remotas de Coolify y respaldo. |
| Producción | Sin habilitación. Faltan validación de IDL, datos oficiales, homologación de procesos, auditoría de seguridad, accesibilidad con dispositivos reales y pruebas operativas con datos representativos. |

### Decisiones y siguientes pruebas

1. IDL debe identificar el padrón maestro, las divisiones y las fuentes aprobadas de restricciones. Con un extracto autorizado, ejecutar la [importación de prueba](DATOS.md), cotejar bordes, vigencias y códigos contra fichas conocidas y registrar las discrepancias antes de publicar.
2. Resolver qué actos tienen equivalente local, qué antecedente habilita una renovación y quién puede dar de baja una habilitación. Quedan pendientes el vínculo con la licencia previa, los períodos anuales y las bajas. Para validar el circuito completo se necesita un caso autorizado que incluya la habilitación, su renovación y la baja motivada.
3. Confirmar identidad y representación, alcance de las áreas, requisitos, plazos, tarifas, conservación y plantillas. Revisar por separado los catálogos de impacto y actividades, el boletín, los controles de dibujo e importación de polígonos y los informes específicos de origen.
4. Obtener un entorno de homologación y especificaciones de terceros. Verificar autenticidad, rechazo de duplicados, conciliación y reintentos con cada proveedor. Ensayar recuperación con almacenamiento externo y medir los objetivos acordados de recuperación.

Para retomar, ejecutar `python scripts/paridad.py` y consultar las filas pendientes por ID en el CSV. Repetir el caso de extremo a extremo después de cada cambio y mantener la evidencia vinculada. El seguimiento de brechas técnicas y las decisiones institucionales continúa abierto.
