# Verificación local

Fecha de referencia 13 de diciembre de 2026. Host Windows, PowerShell, Docker Desktop Linux 29.7.2, Compose 5.5.1, Node 22.15.1 y Python 3.11 en el host. En Docker, Python 3.12 y PostgreSQL 17.5 con PostGIS 3.5.2. No se ejecutaron trámites de producción ni pruebas contra la instalación de Guadalajara.

## Resultado del 13 de diciembre

| Control | Resultado | Alcance |
|---|---:|---|
| pytest en Docker | [57 de 57](pruebas/pytest.xml) | PostgreSQL y PostGIS, usuarios, altas administrativas interactivas y por argumentos, ingreso, permisos, CORS, documentos, concurrencia y borradores |
| pytest desde el host | [23 de 23](pruebas/contrato.xml) | Respuestas HTTP a través de Nginx, incluidas consultas a la muestra, denegaciones y PDF |
| Vitest y Testing Library | 8 de 8 | Componentes de gestión y administración de capas |
| Playwright antes de la muestra | 12 de 12 | Chromium de escritorio y emulación de celular, 48,0 segundos para la suite |
| Playwright con panel lateral IDE 2025 | [23 de 23](pruebas/mapa-ide.xml) | 10 recorridos del mapa original, 5 de la muestra y 8 de los paneles. Se verifica que el fondo conserve los datos y acciones de los padrones 1514, 1238 y 4063. Incluyen encuadre del mosaico, exportación de 5.497 padrones sin duplicados, numeración de puertas, teclado, celular, opacidad y estabilidad de la foto al plegar el buscador. |
| Playwright de acceso | [2 de 2](pruebas/acceso-coolify.xml) | Ingreso administrativo, 404 sin redirección, vista móvil, dominio, CORS y configuración web pública. |
| Repetición del recorrido [en celular](pruebas/minas-celular.xml) | 1 de 1 | Selección de Calles, búsqueda del padrón 5053 e ingreso al trámite en una pantalla de 390 × 844. |
| Playwright de gestión | [2 de 2](pruebas/gestion-coolify.xml) | Inicio de trámite en el padrón 4063 desde el callejero, guardado del borrador y regreso a la ortofoto. Acceso con TOTP en la nueva ruta, administración de usuarios y catálogo, trámites web y presenciales. |
| OPS-01 | [1 de 1](pruebas/ops.xml) | Reinicio, verificación de archivos y restauración en destino temporal |

Ruff, ESLint, TypeScript estricto, compilación de Vite y construcción de las imágenes pasaron. Se validó la especificación OpenAPI y la comparación con Flask devolvió 49 operaciones. Alembic no detectó cambios adicionales de esquema. Compose devolvió solo frontend, backend y database y ningún perfil. Las tres sondas quedaron saludables.

Se probó [la configuración de Coolify](COOLIFY.md) con un proyecto aislado y `DEMO=0`. Los tres contenedores arrancaron sin publicar puertos del host. Se comprobó que el frontend no recibiera secretos de Flask, correo o base de datos. Con el encabezado HTTPS de un proxy simulado se verificaron dominios, cookies, orígenes autorizados y rechazados, acceso administrativo y respuestas 404. El envío del código por correo se simuló en Flask. El despliegue remoto y la entrega SMTP real están pendientes.

La actualización local a 0003 conservó 49 cuentas, 16 expedientes, 30 documentos y 14 adjuntos. Ninguna cuenta se convirtió en superadministradora. La verificación de adjuntos encontró cero incidencias. En el entorno de prueba aislado se restauraron ocho expedientes, 50 eventos, cuatro adjuntos, diez documentos y dos informes. Se conservaron todos los vínculos con los padrones, incluidos los de Catastro. Se comprobó la descarga autorizada y el 404 de la descarga sin sesión.

### Antecedentes de las revisiones 0001 y 0002

También se reconstruyó el sistema en un proyecto temporal con volúmenes vacíos. Se detuvo la instalación de desarrollo antes de levantarlo. Alembic aplicó 0001 y 0002 en secuencia, y `flask db check` no detectó cambios. Tras ejecutar dos veces `flask ensayo`, el padrón 1234 devolvió dos coincidencias y el catálogo cuatro trámites. Se retiró el proyecto temporal y se volvió a iniciar la instalación anterior con sus datos. Ninguna prueba requirió levantar un cuarto servicio.

La actualización de 0001 a 0002 conservó los diez expedientes de la base anterior, inicialmente sin respuestas adicionales. Se había comprobado una copia antes de actualizar. Tras los recorridos de la nueva versión se restauraron **13 expedientes, 129 eventos, 12 adjuntos, 25 documentos y un informe**. Se conciliaron seis ediciones geográficas, 320 elementos y cero referencias de padrón sin vínculo. Las cifras crecen al repetir la suite. Se rechazó el acceso anónimo a un adjunto y se verificó su descarga autorizada.

## Repetir los controles

Partir del [arranque local](../README.md) con volúmenes nuevos y DEMO=1. Reservar 127.0.0.1:8189. La configuración inicial crea visor_test con propietario vu_migracion en la misma instancia que visor. La suite reconstruye sus tablas únicamente tras comprobar el nombre de esa base. Los recorridos integrales escriben solicitudes de prueba en visor y desactivan las cuentas aleatorias al terminar. El simulacro reinicia el proyecto local y requiere documentos del E2E. No ejecutar estos comandos sobre una instalación real.

```sh
docker compose config --services
docker compose config --profiles
docker compose ps
docker compose exec -T backend flask db check
docker compose exec -T backend python -m pytest -p no:cacheprovider -q --junitxml=/tmp/pytest.xml
docker compose cp backend:/tmp/pytest.xml docs/pruebas/pytest.xml
docker compose exec -T backend flask routes | python scripts/contrato.py
uv run --no-project --with openapi-schema-validator==0.9.0 --with pytest==9.2.0 --with pypdf==7.3.1 pytest -q scripts/prueba_contrato.py --junitxml=docs/pruebas/contrato.xml
uvx openapi-spec-validator docs/openapi.json
uvx ruff@0.17.7 check backend/app backend/tests backend/migrations scripts
cd frontend
npm ci
npm run lint
npm run check
npm run build
npm test
npx playwright install chromium
npm run e2e
cd ..
python scripts/simulacro.py
python scripts/paridad.py
python scripts/enlaces.py
python scripts/creditos.py
```

Usar npm.cmd y npx.cmd en PowerShell si se bloquean los wrappers .ps1. El archivo .npmrc mantiene el modo de resolución usado para generar el lockfile ante un error edgesOut de npm y dependencias opcionales de Vitest. En esta máquina Chromium ya estaba disponible. Se ejecutó Ruff de la misma versión en el entorno virtual de desarrollo. El cliente de carga y los planes de consulta están en [Rendimiento](RENDIMIENTO.md).

## Casos y evidencia

| Caso | Comprobación y límite |
|---|---|
| GIS-01, GIS-02 | Dos números homónimos, dirección, localidad, borde compartido, hueco, multipolígono y validación de coordenadas. |
| GIS-03 | En el navegador se retrasó una solicitud, se cambió de zoom y se comprobó el número de objetos al volver y al desactivar padrones. El conteo de la semilla completa visible es 314, con 288 padrones, 24 manzanas, una localidad y un límite. |
| GIS-04, NOR-01 | Repetición de importación, rechazo sin cambio de publicación, reversión, conflicto, unión de áreas y actividad. Se ensayaron archivos geográficos y conciliación de archivos históricos locales. |
| TRA-01, TRA-02, TRA-03 | Presentación repetida y simultánea, corrección con versiones, elevación, aprobación, verificación de documento, derivación entre áreas y rechazo. Las variantes de catálogo usan datos de ensayo. |
| ACL-01 | Identidad, TOTP, revocación, CSRF, acceso cruzado y descargas protegidas. Son pruebas del modelo de permisos y no constituyen una auditoría de seguridad. |
| UI-01, LIC-01 | Chromium a 390 × 844 con búsqueda por teclado y corte de la carga del fondo, capturas de escritorio, créditos y avisos accesibles. Sin ensayo con lector de pantalla físico ni dispositivos reales. |
| Cabecera | Se comprueban ambos logos en el ensayo a partir de 320 píxeles, sin sesión y como administrador. Se abre el crédito con Entrar y se recupera el foco con Escape. La compilación sin marcas excluye los SVG. |
| OPS-01 | Inicio con volúmenes nuevos, dos cargas consecutivas de la semilla, reinicio, migración repetida, copia y restauración en otra base y ruta de la misma instalación. Sin restauración de producción ni destino externo. |
| MAP y PDF | Puntero, enlace, filtro por localidad, leyenda, opacidad, descarga por ventana e ID, dibujo y área aproximada. Validación de PDF mediante huella. |
| MAP-06 | Antes del recorrido se genera un GeoTIFF sintético de tres bandas y se publica en el ensayo. Chromium pide teselas XYZ de la versión activa y permite ocultarlas. El ensayo deshabilita esa capa al terminar. |
| CAT-01 | Visitante sin sesión abre el catálogo y descarga el PDF de requisitos de la versión de ensayo. Luego accede al registro y a la recuperación de contraseña. |
| Formularios | Administración publica un campo numérico. En el navegador se guarda un borrador incompleto, se controla el dato obligatorio, se presenta con coma decimal y se consulta la respuesta tras desactivar el formulario. En Flask se comprueban versiones anteriores, subsanación, privacidad, fechas y datos de ingreso presencial. |
| Reportes | Se contrastan los expedientes en línea y presenciales por oficina, canal, fechas, tipo y emisión. La descarga completa de 5.000 filas y el rechazo de 5.001 se describen en [Rendimiento](RENDIMIENTO.md). |

Evidencias generadas en [pytest](pruebas/pytest.xml), [contratos HTTP](pruebas/contrato.xml), [Chromium](pruebas/e2e.xml) y [simulacro](pruebas/ops.xml). La paridad valida evidencia por caso, no por presencia de una pantalla. Las pruebas no acreditan equivalencias jurídicas ni resultados de servicios externos.

## Incidencias resueltas

Se corrigieron un terminador CRLF en el script de PostgreSQL, la ausencia de libexpat1 para Fiona y un alias de superficie de SQLAlchemy. El primer recorrido de gestión detectó claves repetidas en una lista de React. En las pruebas del mapa se corrigió el recuento esperado de localidades visibles, la capitalización del nombre de paquete en los avisos y el localizador de un selector por su rol accesible. La base y los volúmenes de desarrollo se conservaron desconectados. La última instalación usa un nombre de proyecto local separado y sigue en modo ensayo.

## Revisión del árbol de entrega

El destino inicial no tenía archivos ni historial. Se revisaron los 142 archivos nuevos que devuelve `git ls-files --others --exclude-standard --cached`. Los cuatro valores privados de configuración local no aparecen en ese conjunto. Los únicos archivos binarios detectados son las diez capturas de ensayo. La copia de recuperación, los adjuntos, el entorno virtual, las dependencias instaladas y el archivo .env quedan fuera del árbol de entrega. Se comprobaron los avisos de las dependencias de producción del frontend y las referencias locales de documentación. Este control de enlaces no valida la disponibilidad de los sitios externos.

