# Operación en Coolify

La configuración de producción se probó en Docker Desktop, con volúmenes nuevos y un proxy HTTPS simulado. El despliegue remoto, el certificado, el correo real y la recuperación en infraestructura de IDL siguen pendientes. Consultá las [pruebas](PRUEBAS.md) y las [decisiones institucionales](ESTADO.md).

## Instalación nueva

1. En Coolify elegí [Docker Compose](https://coolify.io/docs/applications/builds/docker-compose), raíz del repositorio y únicamente [compose.yaml](../compose.yaml). Usá una instancia por servicio. Desactivá los despliegues simultáneos sobre la misma base. Los archivos `compose.override.yaml` y `compose.dev.yaml` son de desarrollo.
2. Asigná el dominio al servicio **frontend**, puerto interno **8080**. Por ejemplo, en Coolify escribí `https://visor.example.org:8080` y en `SITE_URL` escribí `https://visor.example.org`. Sustituí el dominio de ejemplo en todas las variables. El navegador accede por HTTPS al dominio habitual. Nginx envía `/admin` y `/api` al backend por la red web. Dejá Flask y PostGIS sin dominio ni puertos publicados en el host.
3. Cargá en Coolify las variables de la [plantilla de producción](../.env.example). Creá cuatro secretos aleatorios e independientes para `DB_ROOT_PASSWORD`, `DB_PASSWORD`, `MIGRATION_PASSWORD` y `SECRET_KEY`. Usá un gestor de secretos o generá cada valor con `python -c "import secrets; print(secrets.token_hex(32))"` en una terminal privada. Conservá `SECRET_KEY` en custodia junto con los respaldos. Protege el segundo factor y las sesiones.
4. Conservá los volúmenes `pgdata` y `documentos`, este último con escritura para UID 10001 en `/var/lib/visor`. En el primer arranque la [imagen de la base](../database/Dockerfile) ejecuta [iniciar.sh](../database/iniciar.sh) sobre un volumen vacío. No vuelvas a inicializar roles en una base existente. Usá `DEMO=0` y una base nueva para producción. Mantené `MARCAS_ORIGINALES=0` hasta confirmar las [autorizaciones](CREDITOS.md). Al cambiar las marcas hay que reconstruir el frontend.
5. Desplegá con `FLASK_CONFIG=production`, `FORCE_HTTPS=true` y `AUTO_MIGRATE=true`. Con la base disponible, el backend ejecuta `flask db upgrade` y `flask geo inicializar`. Luego quita las credenciales de migración del entorno de Gunicorn. La consola del contenedor conserva acceso de migración, restringí su uso. Nginx arranca al quedar saludable el backend. Verificá los tres servicios y ejecutá `flask db check` dentro del backend.
6. Prepará el correo y el primer acceso según las secciones siguientes. Cargá las capas conforme a [Datos](DATOS.md). En producción evitá los comandos de ensayo, las cuentas de prueba, los benchmarks y las suites de pruebas que escriben datos.

## Variables y redes

| Variable | Uso |
|---|---|
| `SITE_URL` | Origen público exacto, con HTTPS, sin ruta ni barra final. Se incluye automáticamente en los orígenes permitidos. |
| `ALLOWED_HOSTS` | Nombres de host adicionales separados por comas, sin esquema ni puerto. Nginx rechaza otros hosts. |
| `CORS_ALLOWED_ORIGINS` | Orígenes HTTPS adicionales autorizados para la API y los recursos estáticos, separados por comas, sin comodines. [CORS con credenciales](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS) exige orígenes explícitos. Se mantiene la validación CSRF en las escrituras. |
| `PUBLIC_API_BASE_URL` y `PUBLIC_ALLOWED_URLS` | Usá `/api/v1` para compartir dominio y sesión con el panel. Una URL absoluta debe terminar en `/api/v1` y su origen debe estar permitido. La configuración pública se genera al iniciar Nginx. |
| `BACKEND_URL` | Destino interno de Nginx, normalmente `http://backend:8000`. No se entrega al navegador. |
| `TRUSTED_PROXY_COUNT` | Con proxy de Coolify y Nginx, el valor previsto es `2`. Verificá la cadena real de `X-Forwarded-For` y que el proxy sobrescriba `X-Forwarded-Proto` con `https`. Ajustá la cantidad a los [proxies de confianza](https://flask.palletsprojects.com/en/stable/deploying/proxy_fix/). |
| `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_DEFAULT_SENDER` | Correo para códigos y avisos. Para STARTTLS usá `MAIL_USE_TLS=true` y `MAIL_USE_SSL=false`. Para TLS implícito invertí ambos valores y ajustá el puerto. |

El [backend](../backend/.env.example) admite `DATABASE_URI` y `MIGRATION_DATABASE_URI` para conexiones externas a PostgreSQL con PostGIS. Configurá ambas para la misma base, con roles distintos. Con la base incluida en Compose se calculan desde las credenciales de aplicación y migración. El [frontend](../frontend/.env.example) recibe únicamente configuración web. `VITE_PROXY_TARGET` selecciona el destino de desarrollo en Vite.

### Correspondencia con Tablón Cultural

| Aspecto revisado | Implementación en el visor |
|---|---|
| [Entorno de despliegue](https://github.com/NebyX1/tablon-cultural/blob/f006abab5e042971809cb2c8c96486e786d2798c/.env.example) | Se conservan los nombres de las claves de base, aplicación, URL, proxy, HTTPS y transporte de correo. El visor agrega una clave de migración separada para PostGIS. |
| [Configuración web](https://github.com/NebyX1/tablon-cultural/blob/f006abab5e042971809cb2c8c96486e786d2798c/backend/app/__init__.py) | `CORS_ALLOWED_ORIGINS` delimita los orígenes de la API. Nginx aplica la lista a los recursos estáticos. El navegador también comprueba el destino de API antes de hacer consultas. |
| [Ingreso administrativo](https://github.com/NebyX1/tablon-cultural/blob/f006abab5e042971809cb2c8c96486e786d2798c/backend/app/routes/admin/tablon_routes.py) | Tablón tiene una ruta separada para el segundo factor. En Lavalleja los dos pasos usan `/admin/login` para que `/admin/2fa` y las demás rutas de administración devuelvan 404 antes de autenticar. Se preserva el TOTP de cuentas anteriores. |
| [Servicios del backend](https://github.com/NebyX1/tablon-cultural/blob/f006abab5e042971809cb2c8c96486e786d2798c/backend/.env.example) | Sesiones e intentos se guardan en PostgreSQL y los archivos en el volumen privado. El visor no usa Redis, MinIO, IMAP ni un buzón de avisos a administradores. Las variables de esos servicios se omiten. |

## Administración

En la terminal de **backend**, ejecutá el comando que corresponda para cada cuenta. Ingresá la contraseña cuando se solicite.

```sh
flask create-admin USUARIO CORREO
flask create-admin USUARIO CORREO --superuser
```

El formato compatible con [Tablón Cultural](https://github.com/NebyX1/tablon-cultural/blob/f006abab5e042971809cb2c8c96486e786d2798c/backend/app/commands.py) es `flask create-admin USUARIO CORREO CONTRASEÑA [true|false]`. El indicador predeterminado es `false`. La modalidad interactiva evita dejar la contraseña en el historial. La instalación nueva no crea cuentas administrativas. Solo la consola permite darlas de alta. El administrador gestiona las áreas, los trámites, las capas y los usuarios operativos. La auditoría requiere un superadministrador.

Abrí `/admin/login` y completá los dos pasos en esa misma dirección. El código por correo es de un solo uso y vence a los cinco minutos. Si el titular ya configuró TOTP, se usa la aplicación autenticadora. En un ensayo sin SMTP, prepará el acceso con `flask configurar-otp CORREO` en una terminal privada. Registrá la semilla sin incluirla en capturas ni incidencias. Ver [manual de administración](manuales/administracion.md).

## Verificación en destino

- Comprobá el certificado y `/api/v1/ready` con `ensayo` en `false`. Probá el mapa en `/`, la verificación de documentos en `/verificar`, el catálogo, una búsqueda y una ficha con datos cargados.
- Sin sesión, solo `/admin/login` debe abrir el acceso administrativo. Verificá un **404 sin redirección** en `/admin`, `/admin/dashboard`, `/admin/login/`, una ruta inexistente y `/api/v1/usuarios`. El mapa, los servicios públicos y el ingreso ciudadano siguen disponibles.
- Verificá el segundo factor, la diferencia de permisos en auditoría y el cierre de sesión. Comprobá que un reinicio conserve los registros y adjuntos. Ensayá la [recuperación](RECUPERACION.md) en un destino aislado.
- Las tareas `flask enviar-avisos`, `flask purgar-sesiones` y `flask verificar-adjuntos` se ejecutan dentro del backend existente. Su programación queda a cargo del entorno de operación.

## Actualizar un ensayo local anterior

Respaldá la base y los archivos. Si el archivo privado `.env` del ensayo todavía contiene los nombres anteriores, conservá sus valores y agregá únicamente los campos faltantes.

```dotenv
DB_ROOT_PASSWORD=${POSTGRES_PASSWORD}
DB_PASSWORD=${APP_PASSWORD}
SITE_URL=http://127.0.0.1:${HTTP_PORT:-8189}
```

Ejecutá `docker compose up -d --build --wait` y `docker compose exec -T backend flask db check`. En local, Compose incorpora [el archivo de desarrollo local](../compose.override.yaml) y publica el frontend solo en la interfaz de loopback. La migración 0003 conserva cuentas y permisos existentes, inicializa `is_superuser` en falso y deja el nuevo nombre de usuario vacío en las cuentas anteriores. Para operar un ensayo nuevo seguí el [arranque local](../README.md).

## Instancia dedicada ya existente

Cuenta como database. No ejecutar la receta de tres altas contra una instalación que ya tiene esa instancia. El administrador debe preparar una base visor con las extensiones postgis y pg_trgm, accesos equivalentes a database/iniciar.sh, conexión por red privada y alias DNS database en esa red. Generar en la configuración de destino una variante de Compose que omita el servicio database, el volumen pgdata y la dependencia de arranque de backend sobre database. Marcar privada como red externa ya provisionada. Verificar conectividad, versiones y permisos antes de arrancar las otras dos instancias. Los scripts locales de copia presuponen el servicio database dentro del proyecto. Adoptar en ese caso la herramienta institucional equivalente. Esta variante no se probó.

## Versiones y capacidad

- Dos procesos Gunicorn con cuatro hilos cada uno. Pool de cinco conexiones y dos adicionales por proceso, hasta 14 entre servidores web, con margen adicional necesario para CLI, copias y mantenimiento. Medir antes de ajustar. Nginx admite 40 MiB y 105 s, Gunicorn 100 s. Subidas individuales de adjuntos hasta 8 MiB y vectores hasta 32 MiB. Usar CLI para procesos extensos.
- Verificar los parches de sistema, digest de imágenes y dependencias en la revisión previa a producción. Los digest congelan el entorno probado. Revisar especialmente la versión menor de PostgreSQL incluida en la imagen PostGIS antes de homologar.
- Antes de actualizar, suspender ingreso y tareas, registrar imágenes, crear y ensayar el [respaldo](RECUPERACION.md) y revisar migraciones. Detener frontend y backend, reconstruir y recrear secuencialmente sin réplicas. Confirmar la migración automática y verificar disponibilidad, catálogo, PDF y sesiones. No ejecutar cambios de versión mayor de PostgreSQL por reemplazo directo de imagen.
- Si falla la actualización, mantener el acceso interrumpido. Volver a las imágenes registradas si el esquema sigue siendo compatible. En otro caso recuperar el conjunto completo de archivos y base verificado, conservar el estado fallido aislado y conciliar cualquier escritura posterior. No aplicar downgrade destructivo como mecanismo de recuperación. Para una instalación anterior revisar [Migración](MIGRACION.md).

