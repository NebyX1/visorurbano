# Arquitectura de Visor Urbano Lavalleja

## Despliegue

```mermaid
flowchart LR
  C["Navegador"] -->|HTTPS| T["Proxy institucional existente"]
  T -->|8080| F["frontend · Nginx + SPA"]
  F -->|"/api y /admin"| B["backend · Gunicorn + Flask"]
  B -->|SQL parametrizado| D["database · PostgreSQL + PostGIS"]
  B --- V[("Volumen privado")]
  D --- P[("pgdata")]
  B -. opcional .-> M["SMTP institucional"]
```

El [Compose](../compose.yaml) crea únicamente frontend, backend y database, sin perfiles, réplicas o socket de Docker. En el ensayo se accede directamente al loopback de Nginx. Node compila la SPA y no integra la imagen de servicio. Nginx comprime GeoJSON, sirve los recursos de la SPA, limita el acceso público a la SPA a `/` y `/verificar`, consulta a Flask para abrir el panel en `/admin/dashboard` y consulta DNS interno al cambiar una instancia. La red privada de PostgreSQL carece de publicación. Los documentos nunca se montan en frontend.

La [factoría](../backend/app/__init__.py) registra Blueprints, límites de carga, errores JSON con identificador de solicitud y las sondas. Antes de atender el tráfico normal verifica PostGIS y la [revisión 0003](../backend/migrations/versions/0003_administradores.py). Al introducir una revisión nueva actualizar el control de compatibilidad del esquema. Alembic usa el rol de migración. El rol de aplicación dispone de DML sobre tablas creadas por ese rol. El arranque retira las variables de migración del entorno de Gunicorn. La consola del contenedor mantiene acceso a esas credenciales para Alembic.

## Consulta de una parcela

```mermaid
sequenceDiagram
  participant U as Ciudadanía
  participant R as React y Leaflet
  participant A as Flask
  participant P as PostGIS
  U->>R: Número o dirección y localidad
  R->>A: GET /padrones
  A->>P: Búsqueda en versión activa y orden estable
  P-->>R: Lista pública vía Flask
  U->>R: Elige una coincidencia
  R->>A: Ficha y geometría por ID
  A->>P: Cruces con todas las normas y áreas
  P-->>R: Parámetros y fuentes vía Flask
  R->>A: Ventana tras moveend
  A->>P: Intersección exacta con envolvente
  A-->>R: GeoJSON por capa y versión
```

El catálogo incluye visibilidad inicial, color y escala. El cliente solicita solo capas visibles, descarta la respuesta anterior al mover la vista y desduplica por ID dentro de cada capa. PostGIS simplifica para representación a escalas pequeñas. Identificación, cruces y cálculos utilizan geometrías originales. El fondo usa extractos de calles ODbL de dos ciudades. No se requiere un proveedor en línea. La cobertura urbana del ensayo y el límite departamental son aproximaciones, sin pretensión catastral. Los clientes WMS/WFS no están homologados. Ver [análisis de GeoServer](GEOSERVER.md).

## Modelo principal

```mermaid
erDiagram
    GEO_CAPA ||--o{ GEO_VERSION : ediciones
    GEO_VERSION ||--o{ GEO_ELEMENTO : contiene
    GEO_IDENTIDAD ||--o{ GEO_ELEMENTO : persiste
    GEO_VERSION ||--o{ GEO_PUBLICACION : historial
    GEO_IDENTIDAD ||--o{ G_EXPEDIENTE : padron
    GEO_VERSION ||--o{ G_EXPEDIENTE : referencia
    G_USUARIO ||--o{ G_SESION : autentica
    G_USUARIO ||--o{ G_EXPEDIENTE : solicita
    G_AREA ||--o{ G_EXPEDIENTE : recibe
    G_TRAMITE ||--o{ G_EXPEDIENTE : define
    G_EXPEDIENTE ||--o{ G_EVENTO : transiciones
    G_EXPEDIENTE ||--o{ G_ADJUNTO : versiones
    G_EXPEDIENTE ||--o{ G_DOCUMENTO : genera
    G_EVENTO ||--o{ G_AVISO : notifica
```

La [migración inicial](../backend/migrations/versions/0001_version_inicial.py) define claves, índices y restricciones. División, localidad, sección, unidad y normativa son atributos de elementos versionados. La identidad histórica se concilia por claves de origen. La representación declarada aún requiere control documental. G_AUDITORIA separa la vista administrativa de eventos públicos. INFORME guarda evidencia, código y PDF de ficha. Los documentos del expediente se guardan en base y los archivos aportados en disco con claves opacas y SHA-256. Los eventos, estados, avisos y permisos se describen en [Trámites](TRAMITES.md).

La [revisión 0002](../backend/migrations/versions/0002_formularios.py) incorpora campos a cada versión de G_TRAMITE y respuestas privadas a G_EXPEDIENTE. El detalle de la solicitud usa la versión asignada al iniciar el expediente. Las preguntas de la versión vigente están disponibles antes de iniciar sesión.

### Decisiones y límites

Se usaron sesiones revocables en la base y segundo factor TOTP para perfiles internos. El acceso de administración también admite un código al correo cuando la cuenta no tiene TOTP. La autorización se resuelve en el servidor. Las consultas por expediente y las descargas comparten el control del servidor. Formularios administrativos parametrizan requisitos y capas. El flujo autorizado es explícito y no evalúa expresiones arbitrarias. El envío de avisos se puede reintentar por CLI fuera de la transacción de presentación. Un proveedor SMTP puede aceptar un correo antes de un corte de conexión, por lo que no se garantiza entrega única en el extremo receptor. Los límites de entrada y permisos se deben revisar con infraestructura y criterios de IDL. La seguridad de una puesta pública no se ha auditado.

