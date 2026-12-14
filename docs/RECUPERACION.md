# Respaldo y recuperación

El material de recuperación contiene datos privados. Elegir una ruta nueva en un soporte cifrado autorizado, ajeno al repositorio y con lista de acceso restringida. El simulacro de desarrollo utilizó una carpeta temporal local y datos sintéticos. Quedan pendientes destino externo, retención, monitoreo de capacidad, custodia de claves y objetivos de tiempo y pérdida aceptables de IDL.

## Captura consistente

1. Suspender presentaciones, importaciones, tareas programadas y cambios de configuración. Confirmar que terminaron las escrituras en curso y que hay espacio para la copia completa. Comprobar los adjuntos con `docker compose exec -T backend flask verificar-adjuntos`. La creación física de un archivo precede al commit. Una interrupción puede dejar un huérfano. Conciliar nombre opaco, fecha y hash con las copias antes de aislarlo. El comando no elimina archivos.
2. Desde el host de Compose usar Python 3.11 o posterior. Sustituir RUTA_NUEVA por una carpeta inexistente. En Windows configurar también las ACL de la carpeta superior.

```sh
python scripts/respaldo.py crear RUTA_NUEVA
```

El [script](../scripts/respaldo.py) mantiene una transacción con bloqueos SHARE sobre las tablas de la aplicación mientras hace [pg_dump](https://www.postgresql.org/docs/17/app-pgdump.html) en formato custom y un tar del volumen privado. Los objetos existentes se conservan inmutables. No ejecutar cambios de esquema, limpiezas ni cargas manuales en paralelo. Cada archivo se comprueba con SHA-256. El manifiesto se crea al final con fecha UTC, inventario de imágenes, versiones, conteos y vínculos. Una carpeta incompleta carece de manifiesto. Conservar por separado la configuración y las claves, especialmente SECRET_KEY y los secretos de roles. La suma de verificación detecta cambios accidentales, pero es necesario custodiar el manifiesto de forma independiente para acreditar la procedencia.

## Simulacro local

En una instalación DEMO=1, solo con copia confiable de prueba obtenida de la misma instalación, ejecutar

```sh
python scripts/respaldo.py ensayar RUTA_NUEVA
```

El simulacro verifica primero ambas huellas, crea una base con nombre aleatorio visor_restore_ en la misma instancia, restaura sin tocar visor ni visor_test y extrae solo archivos y directorios en una carpeta efímera del backend. Compara versiones, cantidades y referencias a versiones geográficas. Verifica cada PDF y adjunto, prueba readiness y comprueba que un adjunto queda bloqueado sin sesión y se descarga con la cuenta sintética titular. Para ello reactiva temporalmente la cuenta únicamente en la copia de prueba. Al salir descarta su base y carpeta efímeras. El mecanismo no sirve para probar con ciudadanos reales ni para sustituir una instalación en servicio. Si no hay adjuntos se omite esa descarga y debe repetirse con una prueba que tenga documentos.

## Recuperación operativa

En mantenimiento, mantener intacta la base dañada. Validar origen y hashes, preparar roles y extensiones compatibles y restaurar el dump mediante pg_restore con --exit-on-error en una base vacía aislada de la misma instancia. Recuperar el tar en una carpeta nueva, con permisos privados y propietario del backend. Conciliar el manifiesto, las FK de expedientes, las huellas y la disponibilidad de la clave de cifrado. En una ventana aprobada con la aplicación detenida seleccionar la base validada y el directorio de archivos del mismo instante. Invalidar las sesiones y tokens recuperados antes de admitir conexiones públicas. Revisar la bandeja de avisos para evitar reenvíos y retomar primero sin SMTP. Ejecutar sondas, verificación de adjuntos y descarga con cuentas autorizadas antes de restablecer el servicio. Cualquier diferencia obliga a conservar las dos versiones y revisar el último respaldo íntegro. Esta operación institucional sigue pendiente.

