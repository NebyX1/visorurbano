# Dirección

## Resolver un expediente

En **Trámites → Expedientes**, filtrá por **Elevado**. Comprobá el área y el padrón, examiná los anexos y leé el dictamen del revisor en el historial.

![Expediente elevado con dos versiones de un anexo de prueba](capturas/direccion.png)

1. Si falta análisis técnico, seleccioná **Devolver**, explicá qué debe revisar el equipo y confirmá.
2. Para resolver, seleccioná **Aprobar** o **Rechazar**, fundamentá la decisión y confirmá. El fundamento aparecerá en el resultado. Evitá incluir información reservada.
3. Si cambió la normativa o la versión del padrón, contrastá la ficha actual con el expediente antes de aceptar el cambio. Ante una decisión concurrente, actualizá la ficha. No intentes sobrescribirla.
4. Elegí **Emitir** y descargá el PDF desde **Documentos emitidos**. Verificá el código en **Verificar documento**. Cerrá el expediente cuando corresponda.

El resultado del ensayo no tiene firma institucional ni valor de autorización. La dirección no puede resolver un expediente en el que figure como titular, funcionario de ingreso o revisor asignado.

## Revisar la carga de trabajo

En **Reportes**, usá **Más filtros** para elegir fechas de creación, área, canal, trámite o situación de plazo. Pulsá **Buscar**. La distribución por responsable incluye los expedientes sin asignación. CSV y XLSX contienen los registros autorizados del filtro. Acotá el período cuando supere las 5000 filas.

### Consultar resultados por canal

1. Indicá el trámite y las fechas **Desde** y **Hasta**. Se incluyen los dos días completos según la hora de Uruguay. Borrá el número de expediente si venís de consultar un caso y querés revisar todo el período.
2. Elegí **En línea**, **Presencial en ventanilla** o **Todos los canales**. Una derivación conserva el canal de ingreso.
3. Activá **Con resultado emitido** y pulsá **Buscar**. La selección incluye expedientes emitidos y cerrados, tanto aprobados como rechazados. Evitá combinarla con un estado de trámite en curso.
4. Revisá **Canal de ingreso**. Las dos cantidades suman el total accesible. Para obtener ese mismo conjunto, seleccioná **CSV** o **XLSX**. La columna Canal distingue `web` y `ventanilla`.

En **Emisiones por mes y localidad**, cada fila indica los resultados emitidos durante ese mes en la hora local de Uruguay, incluidos los rechazos. Seleccioná una fila para abrir la bandeja filtrada. En **Más filtros** podés cambiar el mes de emisión y la localidad. Las fechas de creación siguen aplicándose si las habías indicado. Para empezar otra consulta, elegí **Limpiar**.

Consultá las [fórmulas y restricciones](../TRAMITES.md).
