# Visor Urbano Lavalleja

Aplicación de ensayo para consultar padrones, entender afectaciones y gestionar solicitudes en línea o por ventanilla. El [mapa de Minas con datos reales](http://127.0.0.1:8189/?datos=ide) permite consultar 5.497 padrones sobre 3,05 km² del vuelo de la IDE de diciembre de 2025. Abrí **IDE 2025 → Ver cobertura** para ver el recorte o activá **Números de puerta** para explorar una manzana. Ver [recorrido, fuentes y carga](docs/minas.md). En ambos parcelarios podés alternar entre calles y foto sin cambiar de padrón, descargar la ficha e iniciar un trámite de prueba. La normativa ficticia solo se muestra en los padrones de prueba. El callejero proviene de OpenStreetMap. No habilitar para atención pública sin resolver las brechas de la [matriz de paridad](docs/PARIDAD.md) y las decisiones de [IDL](docs/ESTADO.md).

[![Visor en Minas](docs/manuales/capturas/mapa-1440.png)](docs/manuales/ciudadania.md)

## Arranque local desde una copia nueva

Para seguir en otra computadora con el proyecto completo, instalá Git LFS y ejecutá los siguientes comandos.

```sh
git lfs install
git clone https://github.com/NebyX1/visorurbano.git
cd visorurbano
```

La rama `main` incluye los 5.497 padrones de Minas, las 240 teselas que usa el visor y las [nueve hojas originales de la IDE](ortofotos/minas-2025/README.md). Git LFS descarga los originales (544 MB) al clonar. Solo se necesitan para regenerar el mosaico y quedan fuera de las imágenes de Docker.

El archivo `.env`, la base de datos en uso y los adjuntos quedan en el equipo de origen. Para trasladar una instalación con sus datos, seguí la [guía de respaldo y recuperación](docs/RECUPERACION.md).

Para crear un entorno de ensayo necesitás Docker con contenedores Linux, Compose y Python 3.11 o posterior. Desde la raíz del repositorio, ejecutá los comandos que siguen. El script `scripts/ensayo.py` genera un `.env` privado con secretos aleatorios. Si ya tenés un `.env`, omití ese paso y verificá que la configuración sea de ensayo antes de cargar datos.

```sh
python scripts/ensayo.py
docker compose config --services
docker compose up -d --build --wait
docker compose exec -T backend flask db check
docker compose exec -T backend flask ensayo
docker compose ps
```

El backend aplica las migraciones y prepara el catálogo al arrancar. Abrir [el visor local](http://127.0.0.1:8189/) y buscar **1234** sin filtrar localidad. Elegir Minas para probar la normativa superpuesta. Probar también «Treinta y Tres 500» y «0091» rural. Desde **Trámites** se pueden consultar los requisitos vigentes. Para enviar una solicitud sintética, iniciar desde la ficha y usar **Crear cuenta**. Para administración usá `docker compose exec backend flask create-admin USUARIO CORREO` en una terminal privada. Agregá `--superuser` para el perfil de auditoría. Si no hay SMTP, configurá `docker compose exec backend flask configurar-otp CORREO` antes de entrar por [Acceso de administración](http://127.0.0.1:8189/admin/login). No hay credenciales predefinidas.

Tras un reinicio, `docker compose up -d` reutiliza los volúmenes. Para detener sin perder datos, `docker compose stop`. Nunca convertir una instalación de ensayo en una de producción cambiando DEMO en el mismo volumen. [Guía para Coolify](docs/COOLIFY.md).

## Despliegue en Coolify

Usá únicamente [compose.yaml](compose.yaml), el [ejemplo de variables](.env.example) y el [procedimiento de despliegue y migración](docs/COOLIFY.md). El dominio HTTPS corresponde a `frontend`, puerto interno `8080`. Los contenedores de Flask y PostGIS permanecen sin puertos publicados. El [archivo local](compose.override.yaml) se carga automáticamente con `docker compose` sin `-f`.

## Componentes

| Servicio | Implementación | Datos y exposición |
|---|---|---|
| frontend | TypeScript estricto, React, Fluent UI v9 y Leaflet, compilados por Vite. Nginx sirve la SPA y reenvía `/api` y `/admin` al backend. | Único punto HTTP, 127.0.0.1:8189 en local. |
| backend | Flask, Gunicorn, SQLAlchemy, GeoAlchemy2 y Alembic. Control de acceso, expedientes, importación, análisis espacial, informes y CLI. | Red de servicio. Volumen de adjuntos, archivos históricos y ortofotos. |
| database | PostgreSQL y PostGIS con índices GiST y GIN. | Red interna, datos persistentes, sin puerto publicado. |

Para trabajar sobre el backend con el árbol local, usar `docker compose -f compose.yaml -f compose.override.yaml -f compose.dev.yaml up -d --build` y reiniciar backend tras modificar Python. Para desarrollo de la interfaz, mantener Nginx local como proxy de la API. Desde frontend, ejecutar `npm ci` y `npm run dev` con Node 22.15 o compatible. La guía de [pruebas](docs/PRUEBAS.md) contiene los comandos de control y los casos verificados.

## Documentación

- [Arquitectura](docs/ARQUITECTURA.md), [sustitución de GeoServer](docs/GEOSERVER.md), [API](docs/API.md) y [OpenAPI](docs/openapi.json).
- [Datos](docs/DATOS.md), [migración](docs/MIGRACION.md), [trámites](docs/TRAMITES.md), [recuperación](docs/RECUPERACION.md) y [rendimiento](docs/RENDIMIENTO.md).
- Manuales de [ciudadanía](docs/manuales/ciudadania.md), [ventanilla](docs/manuales/ventanilla.md), [revisión](docs/manuales/revision.md), [dirección](docs/manuales/direccion.md), [administración](docs/manuales/administracion.md) y [cartografía](docs/manuales/cartografia.md).
- [Fuentes y revisiones](docs/FUENTES.md), [paridad por acción](docs/paridad.csv), [estado](docs/ESTADO.md) y [cambios](CHANGELOG.md).

## Acerca de y créditos

La cabecera de ensayo muestra los logos originales de Visor Urbano y Bloomberg Philanthropies. El segundo abre los créditos. La compilación de producción utiliza por defecto el distintivo local. Consultar [procedencia y condiciones de publicación](docs/CREDITOS.md).

Visor Urbano Lavalleja es una adaptación funcional para la Intendencia Departamental de Lavalleja, Uruguay. Toma como referencia Visor Urbano, desarrollado originalmente por el Gobierno de Guadalajara, México, con apoyo del Mayors Challenge 2016 de Bloomberg Philanthropies. El reconocimiento corresponde al proyecto original. No implica financiamiento, patrocinio ni aval de Bloomberg Philanthropies a la implementación de Lavalleja.

Ver [procedencia por componente y licencias](docs/CREDITOS.md) y [avisos de dependencias](frontend/public/avisos.txt). La marca geométrica local es provisional. No se recibió un escudo oficial autorizado. Los dos extractos de calles se distribuyen bajo [ODbL](https://opendatacommons.org/licenses/odbl/1-0/), © [OpenStreetMap y colaboradores](https://www.openstreetmap.org/copyright), a partir de [Geofabrik Uruguay](https://download.geofabrik.de/south-america/uruguay.html).

