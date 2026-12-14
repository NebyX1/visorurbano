# Cambios

## 2026-12-13 · Ficha del padrón y fondos del mapa

- El selector IDE 2025 y el menú Mapa base conservan la selección, el encuadre y las acciones de la ficha al cambiar de fondo.
- La muestra de Minas admite trámites de ensayo y fichas PDF. El expediente conserva la identidad y la versión de Catastro. Las reglas ficticias quedan limitadas al parcelario de prueba.

## 2026-12-13 · Administración y despliegue en Coolify

- Se separaron las imágenes, redes y variables para frontend, backend y PostGIS. En [Coolify](docs/COOLIFY.md) el dominio se asigna al frontend en el puerto 8080.
- Se incorporaron las listas de orígenes y hosts, el segundo factor en `/admin/login` y la respuesta 404 sin sesión para las rutas privadas.
- La migración 0003 agrega el nombre de usuario y el indicador de superadministración. El alta por consola usa `flask create-admin`. Ninguna cuenta anterior recibió permisos adicionales.

## 2026-12-13 · Primera versión local de ensayo

- Se amplió la [cobertura de Minas](docs/minas.md) a 3,05 km² con 5.497 padrones, 10 geositios, tres categorías de suelo y nueve hojas del vuelo IDE 2025. El panel permite ver la cobertura completa, volver a la plaza y activar la numeración de puertas. La ortofoto se carga por secciones y los padrones se exportan sin repetir los que cruzan dos ventanas de consulta.

- El buscador se despliega sobre un mapa fijo. Al plegarlo, la ortofoto de Minas continúa hacia el oeste con una franja de la hoja G26D4O8 del mismo vuelo.

- El buscador y el panel IDE ahora se deslizan al abrir y cerrar. Se mantiene visible el parcelario al cambiar el tamaño del mapa y se respeta la preferencia de movimiento reducido.

- La pestaña lateral **IDE 2025** da acceso a la ortofoto del centro de Minas desde el mapa y las fichas. Incluye opacidad, centrado, control de capas y simbología.

- Se incorporó una [muestra de Minas](docs/minas.md) con 941 padrones de Catastro, direcciones, cinco geositios, categoría de suelo y la foto aérea de la IDE de diciembre de 2025. Los datos reales tienen búsqueda, selección y enlaces propios. Los trámites siguen en el catálogo ficticio.

- Se incorporaron a la cabecera de ensayo los logos de Visor Urbano y Bloomberg Philanthropies con acceso al mapa y a los créditos. Se verificó la navegación por teclado y la presentación en pantallas pequeñas.

- Se inicializó el proyecto sin modificar instalaciones previas. Se inventariaron las referencias originales y las divergencias de las fuentes publicadas.
- Se incorporaron frontend, backend y database con scripts de inicialización, migraciones, versiones geográficas y respaldo.
- Se implementaron consulta territorial, buscador accesible, normativa, ficha PDF, visualización por ventana y descargas de referencia.
- Se incorporaron usuarios y roles, atención web y presencial, eventos, correcciones, documentos, avisos, reportes y administración.
- La revisión 0002 agrega preguntas versionadas a los trámites y respuestas privadas al expediente. Los reportes permiten filtrar por canal y por resultado emitido. La guía de requisitos se descarga antes de ingresar.
- Se añadieron escenarios de ensayo reproducibles, OpenAPI y manuales. Ver [estado de las misiones](docs/ESTADO.md) y [brechas](docs/PARIDAD.md). Sin despliegue institucional.

