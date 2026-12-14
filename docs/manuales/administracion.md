# Administración

## Preparar el acceso

En el contenedor backend, ejecutá `flask create-admin USUARIO CORREO` y escribí una contraseña de al menos doce caracteres cuando la terminal la solicite. Para un superadministrador agregá `--superuser`. La variante compatible con Tablón acepta `flask create-admin USUARIO CORREO CONTRASEÑA [true|false]`. El cuarto argumento vale `false` por defecto. La entrada interactiva evita guardar la contraseña en el historial.

Entrá por [administración local](http://127.0.0.1:8189/admin/login) o la misma ruta en el dominio del visor. Resolvé la suma de control e ingresá el código enviado al correo, válido durante cinco minutos. Si ya tenés una aplicación autenticadora configurada, usá su código. En un entorno sin SMTP, ejecutá `flask configurar-otp CORREO` en el backend y guardá el segundo factor en la aplicación. No guardes el URI en capturas o incidencias.

![Formulario de administración](capturas/acceso-admin.png)

1. Ingresá con la cuenta de administración. En **Áreas**, creá las oficinas autorizadas con el nombre vigente y registrá el motivo. Desactivar un área impide nuevos ingresos por catálogo. Antes de hacerlo, revisá los expedientes en curso.
2. Las cuentas se registran desde **Ingresar → Crear cuenta**. Antes de otorgar un rol interno, el operador debe validar la identidad y ejecutar `docker compose exec backend flask configurar-otp CORREO` en consola privada. Entregá la semilla exclusivamente al titular por un canal seguro.
3. En **Usuarios**, usá **Filtrar por rol** y buscá nombre o correo. Elegí **Editar** para consultar el registro vigente. Podés corregir el nombre, otorgar o retirar roles y definir el área y la localidad. Cada usuario debe mantener al menos un rol. Una localidad vacía permite todas las localidades del área. Los permisos de cartografía son departamentales. Guardar un cambio revoca sesiones. Las cuentas administrativas se crean por consola y no se pueden editar desde el panel.
4. Para desactivar una cuenta, desmarcá **Cuenta activa** y justificá el cambio. Para recuperación, validá primero la identidad. El operador genera un código con `docker compose exec backend flask recuperar-cuenta CORREO`. Se usa en **Recuperar contraseña**, una sola vez dentro de quince minutos.

## Revisar la cuenta propia

En **Mi perfil**, verificá la cuenta, roles, ámbito y segundo factor. Para cambiar tu contraseña, escribí la actual y dos veces la nueva, de 12 a 256 caracteres. Si tenés TOTP configurado, ingresá un código nuevo de la aplicación autenticadora. Elegí **Guardar contraseña**. La pantalla vuelve al mapa y se cierran todas las sesiones de esa cuenta. Ingresá de nuevo con la contraseña actualizada y un código nuevo.

## Publicar requisitos

En el menú lateral **Trámites**, elegí **Crear trámite** o **Editar**. En pantallas angostas usá el selector de sección.

![Catálogo de demostración con los cuatro trámites](capturas/administracion.png)

Indicá nombre local, referencia original y área. Cada línea de requisitos exige un adjunto. Los pasos son explicativos. Dejá costo y plazo vacíos cuando no estén aprobados. Verificá fechas y habilitación antes de **Publicar versión**. Explicá el motivo. Un cambio reemplaza la versión actual y conserva los expedientes presentados. Si alguien publicó otra edición mientras trabajabas, volvé al catálogo y revisá sus cambios.

### Definir preguntas del formulario

1. En **Campos del formulario**, elegí **Agregar campo**. Podés definir hasta 30 preguntas por versión o dejar el trámite sin preguntas adicionales.
2. Indicá una **Clave** única de hasta 40 caracteres. Debe empezar por una letra de la a a la z y admite minúsculas sin tildes, números y guiones bajos. Por ejemplo, `uso_previsto`. Las claves `constructor` y `prototype` están reservadas.
3. En **Etiqueta**, escribí la pregunta en lenguaje claro, hasta 120 caracteres de texto plano. Elegí **Texto**, **Número**, **Fecha** o **Sí o no** en **Tipo de respuesta**. Si pedís una medida, indicá la unidad en la pregunta.
4. Marcá **Obligatorio al presentar** solo cuando corresponda. La persona puede guardar un borrador incompleto. Si la pregunta se relaciona con un documento, elegilo en **Adjunto relacionado**. La lista usa los requisitos de esta misma versión. La asociación explica qué documento respalda la respuesta y no crea un requisito adicional.
5. Revisá las preguntas antes de publicar. Para retirar una, usá **Quitar**. Si eliminaste o cambiaste el nombre de un requisito, actualizá los campos relacionados. Seleccioná otro documento o **Sin relación**.

Al revisar una solicitud ya presentada, buscá **Respuestas del formulario**. El detalle conserva las etiquetas, los datos y la versión que correspondían al expediente. El perfil de gestión solo puede ver las respuestas de las solicitudes que tiene autorización para consultar.

Con una cuenta de superadministración, en **Auditoría** expandí la acción para consultar actor, ámbito, motivo, cambios e identificador de solicitud. La pantalla muestra los últimos 200 eventos. Consultá [gestión de cartografía](cartografia.md) y [política de permisos](../TRAMITES.md).
