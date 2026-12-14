# Matriz de paridad

La [matriz completa](paridad.csv) contiene una fila por operación, ruta, filtro o escenario inventariado. Incluye actor, entrada, reglas, salida, efectos, equivalente IDL, pantalla, endpoint, dependencia, caso y resultado. Ver [revisiones](FUENTES.md) y [operaciones cartográficas](GEOSERVER.md).

## Alcance

| Procedencia | pendiente | implementada sin verificar | verificada | bloqueada | diferencia a aprobar | Total |
|---|---:|---:|---:|---:|---:|---:|
| original | 74 | 0 | 154 | 125 | 58 | 411 |
| portal municipal | 0 | 0 | 0 | 19 | 0 | 19 |
| variante secundaria | 0 | 0 | 0 | 0 | 3 | 3 |
| mejora local | 0 | 0 | 81 | 0 | 0 | 81 |
| Total | 74 | 0 | 235 | 144 | 61 | 514 |

El denominador incluye controles locales, contrastes y distintas vistas de una misma capacidad. No es un porcentaje de funcionalidades terminadas. Una ruta declarada puede no estar disponible en un despliegue. En particular la consulta pública del portal fue parcial. Queda pendiente contrastar instalaciones y datos autorizados.

Una fila verificada acredita el resultado local indicado en el caso vinculado. La prueba de API de una búsqueda no acredita su pantalla. La navegación, las variantes jurídicas y los proveedores se evalúan por separado. SMTP se ensayó con un sustituto de prueba. No hubo pagos, firmas, homologación ni actos oficiales.

En las filas no verificadas, pantalla y endpoint indican el destino propuesto o la pieza más cercana. No garantizan la existencia del contrato. Para las operaciones disponibles consultar la [API](API.md). Una diferencia necesita decisión de IDL aunque la adaptación técnica exista. Los números de BE hasta 360 coinciden con la línea del enrutador. Las demás rutas indican su archivo y línea en el CSV.

## Reconciliación

En pruebas se sustituyen folio por número de expediente, prevención por observación y solventación por subsanación. Se comparan roles, transiciones, cantidades y hashes del ensayo, sin exigir coincidencia de identificadores, horas o campos exclusivos de México. Las opiniones de dependencias simultáneas, la numeración histórica y la equivalencia de categorías y territorios siguen abiertas.

Los hitos de BE en ReporteController.php:21-48 cuentan consultas sin trámite, filas sin envío a revisores, enviadas sin PDF y licencias relacionadas por folio. Algunas categorías se superponen. Las líneas 50-93 agrupan emisiones por mes y decisiones por rol y estado. Las 141-207 agrupan por municipio, mes y rango y exponen detalle. El resumen IDL cuenta eventos y expedientes en el ámbito del actor. Falta reconciliar series y exportaciones históricas, con especial atención a bajas lógicas y fechas.

Para FE-091 a FE-093 y DOC-028 se contrasta el filtro por fecha de creación local, versión del procedimiento y canal de ingreso. El mes de emisión se calcula por separado sobre el evento de emisión. El estado cerrado se incluye al elegir expedientes con resultado. La equivalencia entre municipio y localidad queda abierta. Ver [parámetros y exportaciones](API.md).

Los casos de LC sobre escrituras anónimas solo acreditan la denegación sobre el recurso local indicado. El ensayo de impacto y actividades protege parámetros de la zona, sin acreditar un catálogo municipal independiente ni su modelo jurídico.

## Control reproducible

Ejecutar `python scripts/paridad.py`. Para cotejar las copias fijadas añadir `--fuentes RUTA` apuntando a la carpeta padre de los repositorios. Para añadir evidencia, registrar en el CSV el nombre exacto y único del testcase JUnit, su archivo relativo en docs/pruebas y el resultado observado. Después ejecutar `python scripts/paridad.py --escribir`. La verificación falla si falta un destino, si se elimina una fila, si la prueba no pasó o si este resumen queda desactualizado. Para casos verificados también coteja el método y la ruta con OpenAPI o la existencia del archivo web, cuando corresponde. Al actualizar el inventario revisar sus cambios antes de sustituir la huella BASE.

## Original

| ID | Acción de origen o control | Destino | Estado | Caso aprobado |
|---|---|---|---|---|
| BE-013 | Comprobar disponibilidad | Servicio | verificada | [`test_salud_y_catalogo`](pruebas/contrato.xml) |
| BE-018 | Listar roles | Roles | verificada | [`test_perfiles_admin`](pruebas/pytest.xml) |
| BE-019 | Listar roles del municipio con asignación propia, 20 por página | Roles | diferencia a aprobar | — |
| BE-020 | Listar roles del municipio con asignación propia, 1000 por página | Roles | diferencia a aprobar | — |
| BE-021 | Consultar rol municipal | Roles | pendiente | — |
| BE-022 | Consultar rol | Roles | pendiente | — |
| BE-023 | Crear rol personalizado | Roles | bloqueada | — |
| BE-024 | Modificar rol personalizado | Roles | bloqueada | — |
| BE-025 | Retirar rol personalizado | Roles | bloqueada | — |
| BE-029 | Listar usuarios | Usuarios | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| BE-030 | Obtener listado alternativo | Usuarios | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| BE-031 | Consultar usuario | Usuarios | verificada | [`test_perfiles_admin`](pruebas/pytest.xml) |
| BE-032 | Crear usuario | Usuarios | pendiente | — |
| BE-033 | Modificar usuario | Usuarios | verificada | [`test_perfiles_admin`](pruebas/pytest.xml) |
| BE-034 | Cambiar ámbito territorial | Usuarios | verificada | [`test_perfiles_admin`](pruebas/pytest.xml) |
| BE-035 | Desactivar usuario | Usuarios | verificada | [`test_identidad_csrf_revocacion_recuperacion`](pruebas/pytest.xml) |
| BE-036 | Asignar rol vía GET | Usuarios | diferencia a aprobar | — |
| BE-037 | Retirar rol vía GET | Usuarios | diferencia a aprobar | — |
| BE-041 | Asignar rol | Usuarios | verificada | [`test_perfiles_admin`](pruebas/pytest.xml) |
| BE-042 | Retirar rol | Usuarios | verificada | [`test_perfiles_admin`](pruebas/pytest.xml) |
| BE-046 | Listar municipios | Áreas | pendiente | — |
| BE-047 | Consultar municipio propio | Áreas | pendiente | — |
| BE-048 | Consultar giros administrativos | Áreas | pendiente | — |
| BE-049 | Consultar firmantes | Áreas | bloqueada | — |
| BE-050 | Asignar firmante por orden | Áreas | bloqueada | — |
| BE-051 | Quitar firmante | Áreas | bloqueada | — |
| BE-052 | Consultar municipio por ID | Áreas | pendiente | — |
| BE-053 | Crear municipio | Áreas | pendiente | — |
| BE-054 | Cargar imagen institucional | Áreas | bloqueada | — |
| BE-055 | Cargar firma | Áreas | bloqueada | — |
| BE-056 | Editar datos municipales | Áreas | pendiente | — |
| BE-057 | Retirar municipio | Áreas | pendiente | — |
| BE-061 | Listar campos | Formularios | verificada | [`test_formulario_renovacion_versionado`](pruebas/pytest.xml) |
| BE-062 | Consultar campos por folio | Formularios | verificada | [`test_formulario_renovacion_versionado`](pruebas/pytest.xml) |
| BE-063 | Consultar campos por folio y variante | Formularios | verificada | [`test_formulario_renovacion_versionado`](pruebas/pytest.xml) |
| BE-064 | Consultar campos de renovación | Formularios | verificada | [`test_formulario_renovacion_versionado`](pruebas/pytest.xml) |
| BE-065 | Consultar campo | Formularios | verificada | [`test_formulario_renovacion_versionado`](pruebas/pytest.xml) |
| BE-066 | Crear campo | Formularios | verificada | [`test_definiciones_y_respuestas_invalidas`](pruebas/pytest.xml) |
| BE-067 | Modificar campo | Formularios | verificada | [`test_formulario_renovacion_versionado`](pruebas/pytest.xml) |
| BE-068 | Retirar campo | Formularios | verificada | [`test_formulario_renovacion_versionado`](pruebas/pytest.xml) |
| BE-069 | Asociar requisito | Formularios | verificada | [`test_formulario_renovacion_versionado`](pruebas/pytest.xml) |
| BE-070 | Listar requisitos por campo | Formularios | verificada | [`test_formulario_renovacion_versionado`](pruebas/pytest.xml) |
| BE-074 | Deshabilitar giro | Actividades | bloqueada | — |
| BE-075 | Cambiar estado de giros por lote | Actividades | bloqueada | — |
| BE-076 | Configurar cédulas por estado | Actividades | bloqueada | — |
| BE-077 | Reactivar giro | Actividades | bloqueada | — |
| BE-078 | Consultar giros activos | Actividades | bloqueada | — |
| BE-079 | Consultar todos los giros | Actividades | bloqueada | — |
| BE-080 | Consultar giros desactivados | Actividades | bloqueada | — |
| BE-084 | Habilitar cédula por giro | Cédulas | bloqueada | — |
| BE-085 | Deshabilitar cédula por giro | Cédulas | bloqueada | — |
| BE-089 | Definir impacto del giro | Impacto | bloqueada | — |
| BE-090 | Cambiar impacto | Impacto | bloqueada | — |
| BE-094 | Consultar actividades habilitadas | Mapa | bloqueada | — |
| BE-095 | Consultar actividades del mapa | Mapa | bloqueada | — |
| BE-100 | Consultar boletín | Boletín | pendiente | — |
| BE-104 | Consultar archivos solicitados | Requisitos | verificada | [`test_variantes_con_requisitos[habilitacion]`](pruebas/pytest.xml) |
| BE-105 | Consultar requisitos del trámite | Requisitos | verificada | [`test_variantes_con_requisitos[construccion]`](pruebas/pytest.xml) |
| BE-109 | Descargar PDF de requisitos | Requisitos | verificada | [`test_requisitos_pdf_publico`](pruebas/pytest.xml) |
| BE-110 | Consultar requisitos | Requisitos | verificada | [`test_variantes_con_requisitos[renovacion]`](pruebas/pytest.xml) |
| BE-114 | Habilitar requisito | Catálogo | verificada | [`test_version_requisitos_adjuntos_incorrectos`](pruebas/pytest.xml) |
| BE-115 | Quitar requisito | Catálogo | verificada | [`test_bandeja_retiro_requisito_con_historia`](pruebas/pytest.xml) |
| BE-116 | Consultar catálogo de requisitos | Catálogo | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| BE-117 | Consultar un requisito | Catálogo | verificada | [`test_bandeja_retiro_requisito_con_historia`](pruebas/pytest.xml) |
| BE-121 | Verificar folio | Ingreso | pendiente | — |
| BE-122 | Actualizar consulta previa | Ingreso | pendiente | — |
| BE-126 | Consultar expediente | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| BE-127 | Consultar tipo de trámite | Detalle | verificada | [`test_bandeja_filtros_y_representacion`](pruebas/pytest.xml) |
| BE-128 | Consultar renovación | Detalle | verificada | [`test_bandeja_renovacion_y_ambito`](pruebas/pytest.xml) |
| BE-132 | Ingresar solicitud | Ingreso | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| BE-133 | Ingresar renovación | Ingreso | verificada | [`test_variantes_con_requisitos[renovacion]`](pruebas/pytest.xml) |
| BE-134 | Subir orden de pago | Ingreso | bloqueada | — |
| BE-138 | Agregar corrección | Subsanación | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| BE-139 | Comentar subsanación | Subsanación | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| BE-140 | Consultar prevención | Subsanación | verificada | [`test_bandeja_filtros_y_representacion`](pruebas/pytest.xml) |
| BE-141 | Consultar archivos de subsanación | Subsanación | verificada | [`test_bandeja_renovacion_y_ambito`](pruebas/pytest.xml) |
| BE-142 | Versionar archivo corregido | Subsanación | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| BE-146 | Consultar solicitudes propias | Bandejas | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| BE-147 | Abrir bandeja de revisión o dirección | Bandejas | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| BE-148 | Abrir bandeja de ventanilla | Bandejas | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| BE-149 | Filtrar pendientes de subsanar | Bandejas | verificada | [`test_bandeja_filtros_y_representacion`](pruebas/pytest.xml) |
| BE-150 | Listar licencias emitidas | Bandejas | verificada | [`test_bandeja_renovacion_y_ambito`](pruebas/pytest.xml) |
| BE-151 | Continuar sin firma electrónica | Solicitud | bloqueada | — |
| BE-152 | Reanudar solicitud | Solicitud | verificada | [`test_bandeja_filtros_y_representacion`](pruebas/pytest.xml) |
| BE-153 | Adjuntar archivo | Solicitud | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| BE-154 | Adjuntar por campo | Solicitud | verificada | [`test_bandeja_renovacion_y_ambito`](pruebas/pytest.xml) |
| BE-155 | Guardar datos de solicitud | Solicitud | verificada | [`test_bandeja_filtros_y_representacion`](pruebas/pytest.xml) |
| BE-156 | Guardar datos de renovación | Solicitud | verificada | [`test_bandeja_renovacion_y_ambito`](pruebas/pytest.xml) |
| BE-157 | Guardar renovación histórica | Solicitud | bloqueada | — |
| BE-158 | Cambiar estado de licencia | Solicitud | pendiente | — |
| BE-159 | Cambiar estado de licencia histórica | Solicitud | bloqueada | — |
| BE-160 | Copiar solicitud previa | Solicitud | pendiente | — |
| BE-161 | Copiar solicitud histórica | Solicitud | bloqueada | — |
| BE-162 | Consultar licencia | Solicitud | pendiente | — |
| BE-163 | Actualizar horarios y superficie | Solicitud | pendiente | — |
| BE-167 | Validar firma electrónica | Identidad | bloqueada | — |
| BE-171 | Agregar nota de revisión | Notas internas | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| BE-172 | Leer conversación de revisores | Notas internas | pendiente | — |
| BE-176 | Consultar resolución | Revisión | verificada | [`test_bandeja_renovacion_y_ambito`](pruebas/pytest.xml) |
| BE-177 | Consultar resolución de renovación | Revisión | verificada | [`test_bandeja_renovacion_y_ambito`](pruebas/pytest.xml) |
| BE-178 | Registrar dictamen | Revisión | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| BE-179 | Resolver como dirección | Revisión | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| BE-180 | Adjuntar respaldo de dictamen | Revisión | pendiente | — |
| BE-181 | Adjuntar respaldo histórico | Revisión | bloqueada | — |
| BE-182 | Emitir licencia | Revisión | diferencia a aprobar | — |
| BE-186 | Asignar rol por municipio | Usuarios | bloqueada | — |
| BE-187 | Ejecutar prueba de administración | Usuarios | diferencia a aprobar | — |
| BE-191 | Buscar usuario | Usuarios | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| BE-194 | Iniciar sesión | Identidad | verificada | [`test_identidad_csrf_revocacion_recuperacion`](pruebas/pytest.xml) |
| BE-195 | Comprobar servicio de identidad | Identidad | diferencia a aprobar | — |
| BE-196 | Registrar solicitante | Identidad | verificada | [`test_identidad_csrf_revocacion_recuperacion`](pruebas/pytest.xml) |
| BE-198 | Generar informe comercial | Análisis comercial | bloqueada | — |
| BE-200 | Consultar acuse sin firma | Documentos | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| BE-201 | Consultar acuse firmado | Documentos | bloqueada | — |
| BE-202 | Generar carta responsiva | Documentos | bloqueada | — |
| BE-203 | Generar cédula provisional | Documentos | bloqueada | — |
| BE-204 | Descargar acuse de ventanilla | Documentos | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| BE-205 | Consultar licencia renovada | Documentos | pendiente | — |
| BE-206 | Consultar renovación por ID plural | Documentos | pendiente | — |
| BE-207 | Consultar renovación por ID singular | Documentos | pendiente | — |
| BE-208 | Consultar licencia anual | Documentos | pendiente | — |
| BE-209 | Consultar licencia histórica | Documentos | bloqueada | — |
| BE-211 | Buscar licencias | Consulta pública | bloqueada | — |
| BE-212 | Consultar detalle de licencia por folio | Consulta pública | bloqueada | — |
| BE-215 | Cambiar contraseña actual | Perfil | verificada | [`test_perfil_y_cambio_clave`](pruebas/pytest.xml) |
| BE-219 | Consultar avisos | Bandeja | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| BE-220 | Marcar notificación | Bandeja | diferencia a aprobar | — |
| BE-221 | Consultar archivo por tipo | Bandeja | pendiente | — |
| BE-225 | Importar hoja Excel histórica | Histórico | bloqueada | — |
| BE-226 | Exportar histórico | Histórico | bloqueada | — |
| BE-227 | Exportar licencias del visor | Histórico | diferencia a aprobar | — |
| BE-228 | Importar histórico alternativo | Histórico | bloqueada | — |
| BE-229 | Eliminar lote histórico | Histórico | diferencia a aprobar | — |
| BE-230 | Quitar archivo histórico | Histórico | diferencia a aprobar | — |
| BE-231 | Editar registro histórico | Histórico | bloqueada | — |
| BE-232 | Eliminar registro histórico | Histórico | diferencia a aprobar | — |
| BE-233 | Listar licencias históricas | Histórico | bloqueada | — |
| BE-234 | Consultar registro histórico | Histórico | bloqueada | — |
| BE-235 | Consultar información histórica | Histórico | bloqueada | — |
| BE-236 | Listar anexos históricos | Histórico | bloqueada | — |
| BE-237 | Descargar archivo histórico | Histórico | bloqueada | — |
| BE-240 | Solicitar correo de recuperación | Identidad | bloqueada | — |
| BE-241 | Restablecer con código | Identidad | verificada | [`test_identidad_csrf_revocacion_recuperacion`](pruebas/pytest.xml) |
| BE-243 | Notificar asignación de rol | Identidad | bloqueada | — |
| BE-244 | Canjear invitación de rol | Identidad | bloqueada | — |
| BE-247 | Generar licencia | Emisión | diferencia a aprobar | — |
| BE-249 | Confirmar pago | Emisión | bloqueada | — |
| BE-250 | Confirmar pago histórico | Emisión | bloqueada | — |
| BE-251 | Dar de baja licencia | Emisión | pendiente | — |
| BE-252 | Adjuntar PDF firmado | Emisión | bloqueada | — |
| BE-253 | Adjuntar PDF firmado histórico | Emisión | bloqueada | — |
| BE-257 | Emitir renovación | Renovación | verificada | [`test_variantes_con_requisitos[renovacion]`](pruebas/pytest.xml) |
| BE-258 | Emitir renovación del histórico | Renovación | bloqueada | — |
| BE-262 | Contar cuatro hitos locales | Reportes | diferencia a aprobar | — |
| BE-263 | Contar hitos globales | Reportes | diferencia a aprobar | — |
| BE-264 | Agrupar emisiones por mes del año actual | Reportes | verificada | [`test_emisiones_por_mes`](pruebas/pytest.xml) |
| BE-265 | Consultar detalle de emisiones por mes | Reportes | verificada | [`test_emisiones_por_mes`](pruebas/pytest.xml) |
| BE-266 | Contar dictámenes por estado | Reportes | diferencia a aprobar | — |
| BE-267 | Agrupar emisiones por municipio | Reportes | diferencia a aprobar | — |
| BE-268 | Agrupar emisiones mensuales de un municipio | Reportes | verificada | [`test_emisiones_por_mes`](pruebas/pytest.xml) |
| BE-272 | Continuar emisión interrumpida | Emisión | pendiente | — |
| BE-275 | Consolidar nuevas, renovadas e históricas | Reportes | bloqueada | — |
| BE-276 | Analizar descargas de fichas | Reportes | bloqueada | — |
| BE-278 | Crear ficha con identificador | Ficha | verificada | [`test_ficha_impresa_y_hash_publico`](pruebas/contrato.xml) |
| BE-279 | Encuestar a quien descarga la ficha | Ficha | bloqueada | — |
| BE-280 | Obtener ficha PDF por identificador | Ficha | diferencia a aprobar | — |
| BE-285 | Consultar bitácora por tipo | Auditoría | pendiente | — |
| BE-290 | Listar publicaciones | Publicaciones | pendiente | — |
| BE-291 | Publicar artículo | Publicaciones | pendiente | — |
| BE-292 | Consultar artículo | Publicaciones | pendiente | — |
| BE-293 | Editar artículo | Publicaciones | pendiente | — |
| BE-294 | Eliminar artículo | Publicaciones | diferencia a aprobar | — |
| BE-295 | Listar artículos por autor | Publicaciones | pendiente | — |
| BE-298 | Agrupar fichas por día | Reportes | bloqueada | — |
| BE-312 | Agrupar fichas por municipio | Reportes | bloqueada | — |
| BE-326 | Filtrar serie diaria por municipio | Reportes | bloqueada | — |
| BE-343 | Solicitar clave aleatoria | Servicio | diferencia a aprobar | — |
| BE-347 | Obtener novedad del visor | Novedades | pendiente | — |
| BE-359 | Buscar por dirección | Mapa | diferencia a aprobar | — |
| BE-360 | Geocodificar un punto en sentido inverso | Mapa | diferencia a aprobar | — |
| LC-001 | Listar municipios | Mapa | diferencia a aprobar | — |
| LC-002 | Obtener municipios | Mapa | diferencia a aprobar | — |
| LC-003 | Filtrar municipios por nombre | Mapa | diferencia a aprobar | — |
| LC-004 | Filtrar municipios por tiene_zonificacion | Mapa | diferencia a aprobar | — |
| LC-005 | Impedir escritura anónima en municipios | Mapa | verificada | [`test_limites_sin_sesion`](pruebas/pytest.xml) |
| LC-006 | Listar municipios-geom | Mapa | diferencia a aprobar | — |
| LC-007 | Obtener municipios-geom | Mapa | diferencia a aprobar | — |
| LC-008 | Filtrar municipios-geom por nombre | Mapa | diferencia a aprobar | — |
| LC-009 | Filtrar municipios-geom por tiene_zonificacion | Mapa | diferencia a aprobar | — |
| LC-010 | Impedir escritura anónima en municipios-geom | Mapa | verificada | [`test_limites_sin_sesion`](pruebas/pytest.xml) |
| LC-011 | Listar registros-tramite | Expedientes privados | diferencia a aprobar | — |
| LC-012 | Obtener registros-tramite | Expedientes privados | diferencia a aprobar | — |
| LC-013 | Crear registros-tramite | Expedientes privados | diferencia a aprobar | — |
| LC-014 | Reemplazar registros-tramite | Expedientes privados | diferencia a aprobar | — |
| LC-015 | Editar registros-tramite | Expedientes privados | diferencia a aprobar | — |
| LC-016 | Eliminar registros-tramite | Expedientes privados | diferencia a aprobar | — |
| LC-017 | Filtrar registros-tramite por municipio | Expedientes privados | diferencia a aprobar | — |
| LC-018 | Filtrar registros-tramite por giro | Expedientes privados | diferencia a aprobar | — |
| LC-019 | Filtrar registros-tramite por folio | Expedientes privados | diferencia a aprobar | — |
| LC-020 | Impedir escritura anónima en registros-tramite | Expedientes privados | verificada | [`test_expediente_georreferenciado_sin_sesion`](pruebas/pytest.xml) |
| LC-021 | Listar registros-tramite-geom | Expedientes privados | diferencia a aprobar | — |
| LC-022 | Obtener registros-tramite-geom | Expedientes privados | diferencia a aprobar | — |
| LC-023 | Crear registros-tramite-geom | Expedientes privados | diferencia a aprobar | — |
| LC-024 | Reemplazar registros-tramite-geom | Expedientes privados | diferencia a aprobar | — |
| LC-025 | Editar registros-tramite-geom | Expedientes privados | diferencia a aprobar | — |
| LC-026 | Eliminar registros-tramite-geom | Expedientes privados | diferencia a aprobar | — |
| LC-027 | Filtrar registros-tramite-geom por municipio | Expedientes privados | diferencia a aprobar | — |
| LC-028 | Filtrar registros-tramite-geom por giro | Expedientes privados | diferencia a aprobar | — |
| LC-029 | Filtrar registros-tramite-geom por folio | Expedientes privados | diferencia a aprobar | — |
| LC-030 | Impedir escritura anónima en registros-tramite-geom | Expedientes privados | verificada | [`test_expediente_georreferenciado_sin_sesion`](pruebas/pytest.xml) |
| LC-031 | Listar nivel-impacto | Impacto | bloqueada | — |
| LC-032 | Obtener nivel-impacto | Impacto | bloqueada | — |
| LC-033 | Crear nivel-impacto | Impacto | bloqueada | — |
| LC-034 | Reemplazar nivel-impacto | Impacto | bloqueada | — |
| LC-035 | Editar nivel-impacto | Impacto | bloqueada | — |
| LC-036 | Eliminar nivel-impacto | Impacto | bloqueada | — |
| LC-037 | Filtrar nivel-impacto por municipio | Impacto | bloqueada | — |
| LC-038 | Impedir escritura anónima en nivel-impacto | Impacto | verificada | [`test_normativa_y_actividad_sin_sesion`](pruebas/pytest.xml) |
| LC-039 | Listar nivel-impacto-geom | Impacto | bloqueada | — |
| LC-040 | Obtener nivel-impacto-geom | Impacto | bloqueada | — |
| LC-041 | Crear nivel-impacto-geom | Impacto | bloqueada | — |
| LC-042 | Reemplazar nivel-impacto-geom | Impacto | bloqueada | — |
| LC-043 | Editar nivel-impacto-geom | Impacto | bloqueada | — |
| LC-044 | Eliminar nivel-impacto-geom | Impacto | bloqueada | — |
| LC-045 | Filtrar nivel-impacto-geom por municipio | Impacto | bloqueada | — |
| LC-046 | Impedir escritura anónima en nivel-impacto-geom | Impacto | verificada | [`test_normativa_y_actividad_sin_sesion`](pruebas/pytest.xml) |
| LC-047 | Listar norma-control-edificacion | Ficha | bloqueada | — |
| LC-048 | Obtener norma-control-edificacion | Ficha | bloqueada | — |
| LC-049 | Filtrar norma-control-edificacion por municipio | Ficha | bloqueada | — |
| LC-050 | Filtrar norma-control-edificacion por distrito | Ficha | bloqueada | — |
| LC-051 | Filtrar norma-control-edificacion por clave | Ficha | bloqueada | — |
| LC-052 | Impedir escritura anónima en norma-control-edificacion | Ficha | verificada | [`test_normativa_y_actividad_sin_sesion`](pruebas/pytest.xml) |
| LC-053 | Listar actividades-economicas | Ficha | bloqueada | — |
| LC-054 | Obtener actividades-economicas | Ficha | bloqueada | — |
| LC-055 | Filtrar actividades-economicas por id | Ficha | bloqueada | — |
| LC-056 | Impedir escritura anónima en actividades-economicas | Ficha | verificada | [`test_normativa_y_actividad_sin_sesion`](pruebas/pytest.xml) |
| LC-057 | Listar actividades-economicas-sector | Ficha | bloqueada | — |
| LC-058 | Obtener actividades-economicas-sector | Ficha | bloqueada | — |
| LC-059 | Filtrar actividades-economicas-sector por id | Ficha | bloqueada | — |
| LC-060 | Impedir escritura anónima en actividades-economicas-sector | Ficha | pendiente | — |
| LC-061 | Listar capas-mapa | Capas | verificada | [`test_ventana_version_escala_y_cache`](pruebas/pytest.xml) |
| LC-062 | Obtener capas-mapa | Capas | verificada | [`test_capas_tematicas_alta_filtros_estilo_retiro`](pruebas/pytest.xml) |
| LC-063 | Crear capas-mapa | Capas | verificada | [`test_capas_tematicas_alta_filtros_estilo_retiro`](pruebas/pytest.xml) |
| LC-064 | Reemplazar capas-mapa | Capas | pendiente | — |
| LC-065 | Editar capas-mapa | Capas | verificada | [`test_administrar_publicacion_y_permisos`](pruebas/pytest.xml) |
| LC-066 | Eliminar capas-mapa | Capas | diferencia a aprobar | — |
| LC-067 | Filtrar capas-mapa por value | Capas | verificada | [`test_capas_tematicas_alta_filtros_estilo_retiro`](pruebas/pytest.xml) |
| LC-068 | Filtrar capas-mapa por municipality | Capas | diferencia a aprobar | — |
| LC-069 | Filtrar capas-mapa por order | Capas | verificada | [`test_capas_tematicas_alta_filtros_estilo_retiro`](pruebas/pytest.xml) |
| LC-070 | Impedir escritura anónima en capas-mapa | Capas | verificada | [`test_denegar_escrituras_anonimas`](pruebas/pytest.xml) |
| LC-071 | Listar mapas-base | Mapa | diferencia a aprobar | — |
| LC-072 | Obtener mapas-base | Mapa | diferencia a aprobar | — |
| LC-073 | Filtrar mapas-base por nombre | Mapa | diferencia a aprobar | — |
| LC-074 | Filtrar mapas-base por tiene_zonificacion | Mapa | diferencia a aprobar | — |
| LC-075 | Impedir escritura anónima en mapas-base | Mapa | verificada | [`test_limites_sin_sesion`](pruebas/pytest.xml) |
| FE-001 | Abrir /administrador/usuarios | Gestión | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-002 | Abrir /administrador/roles | Gestión | pendiente | — |
| FE-003 | Abrir /administrador/giros | Gestión | pendiente | — |
| FE-004 | Abrir /administrador/municipios | Gestión | pendiente | — |
| FE-005 | Abrir /administrador/mi-municipio | Gestión | pendiente | — |
| FE-006 | Abrir /administrador/municipio/:id | Gestión | pendiente | — |
| FE-007 | Abrir /administrador/requisitos | Gestión | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-008 | Abrir /administrador/capas-municipio | Gestión | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-009 | Abrir /administrador/impacto | Gestión | pendiente | — |
| FE-010 | Abrir /ingresar | Identidad | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-011 | Abrir /registrar | Identidad | verificada | [`CAT-01 · consultar requisitos sin sesión y abrir registro y recuperación`](pruebas/e2e.xml) |
| FE-012 | Abrir /recuperar | Identidad | verificada | [`CAT-01 · consultar requisitos sin sesión y abrir registro y recuperación`](pruebas/e2e.xml) |
| FE-013 | Abrir /changePassword | Identidad | verificada | [`CAT-01 · consultar requisitos sin sesión y abrir registro y recuperación`](pruebas/e2e.xml) |
| FE-014 | Abrir /CambiarContrasena | Identidad | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-015 | Abrir /historico | Histórico | pendiente | — |
| FE-016 | Abrir /tramite/nuevo-tramite/:folio | Solicitud | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-017 | Abrir /tramite/nuevo-tramites/:folio/:id | Solicitud | pendiente | — |
| FE-018 | Abrir /tramite/editar-licencia/:folio | Solicitud | pendiente | — |
| FE-019 | Abrir /tramite/iniciar-tramite | Solicitud | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-020 | Abrir /tramite/iniciar-tramite/:folio | Solicitud | pendiente | — |
| FE-021 | Abrir /tramite/lista | Solicitud | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-022 | Abrir /tramite/resumen/:folio | Solicitud | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-023 | Abrir /licencias-emitidas | Emisiones | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-024 | Abrir /logs/log | Auditoría | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-025 | Abrir /mapa | Mapa | verificada | [`GIS-01 · elegir padrón homónimo, revisar norma y volver al listado`](pruebas/e2e.xml) |
| FE-026 | Abrir /mapa/:id | Mapa | verificada | [`PDF-01 · archivo informativo, verificación pública y hash`](pruebas/e2e.xml) |
| FE-027 | Abrir /notificaciones/list | Avisos | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-028 | Abrir /notificaciones/detalle/:folio/:type/:id | Avisos | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-029 | Abrir /refrendo/:folio | Renovación | pendiente | — |
| FE-030 | Abrir /refrendo/historico-refrendo/:folio/:tipo | Renovación | pendiente | — |
| FE-031 | Abrir /refrendo/detalle/:folio | Renovación | pendiente | — |
| FE-032 | Abrir /reportes | Reportes | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-033 | Abrir /tramites | Expedientes | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-034 | Abrir /tramites/revision/:folio | Expedientes | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-035 | Abrir /tramites/detalle/:folio | Expedientes | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-036 | Abrir /tramites/detalle/:folio/:tipo | Expedientes | pendiente | — |
| FE-037 | Buscar por dirección | Buscador | verificada | [`UI-01 · celular y teclado con callejero fuera de servicio`](pruebas/e2e.xml) |
| FE-038 | Buscar por clave | Buscador | verificada | [`GIS-01 · elegir padrón homónimo, revisar norma y volver al listado`](pruebas/e2e.xml) |
| FE-039 | Centrar el mapa en el padrón | Buscador | verificada | [`MAP-02 · puntero, selección, volver y enlace de ventana`](pruebas/e2e.xml) |
| FE-040 | Limpiar selección territorial | Buscador | verificada | [`MAP-05 · localidad y callejero local, limpiar y volver a buscar`](pruebas/e2e.xml) |
| FE-041 | Seleccionar ámbito territorial | Buscador | verificada | [`MAP-05 · localidad y callejero local, limpiar y volver a buscar`](pruebas/e2e.xml) |
| FE-042 | Seleccionar por clic | Mapa | verificada | [`MAP-02 · puntero, selección, volver y enlace de ventana`](pruebas/e2e.xml) |
| FE-043 | Consultar predio por punto | Mapa | verificada | [`test_gis_02_borde_hueco_y_multipoligono`](pruebas/pytest.xml) |
| FE-044 | Consultar localidad espacial | Mapa | pendiente | — |
| FE-045 | Consultar colonia | Mapa | pendiente | — |
| FE-046 | Descargar por extensión | Mapa | verificada | [`MAP-03 · fuente, opacidad, leyenda y descarga por extensión e ID`](pruebas/e2e.xml) |
| FE-047 | Descargar por ID | Mapa | verificada | [`MAP-03 · fuente, opacidad, leyenda y descarga por extensión e ID`](pruebas/e2e.xml) |
| FE-048 | Descargar entorno del dibujo | Mapa | pendiente | — |
| FE-049 | Mostrar ubicación del puntero | Herramientas | verificada | [`MAP-02 · puntero, selección, volver y enlace de ventana`](pruebas/e2e.xml) |
| FE-050 | Limpiar mediciones | Herramientas | verificada | [`MAP-04 · medir longitud, superficie, descargar polígono y limpiar`](pruebas/e2e.xml) |
| FE-051 | Medir superficie | Herramientas | verificada | [`MAP-04 · medir longitud, superficie, descargar polígono y limpiar`](pruebas/e2e.xml) |
| FE-052 | Medir longitud | Herramientas | verificada | [`MAP-04 · medir longitud, superficie, descargar polígono y limpiar`](pruebas/e2e.xml) |
| FE-053 | Desplegar capas | Herramientas | verificada | [`MAP-03 · fuente, opacidad, leyenda y descarga por extensión e ID`](pruebas/e2e.xml) |
| FE-054 | Consultar información temática | Herramientas | pendiente | — |
| FE-055 | Activar o desactivar una capa | Capas | verificada | [`GIS-03 · cancelar respuestas obsoletas al cambiar de ventana y zoom`](pruebas/e2e.xml) |
| FE-056 | Cambiar opacidad | Capas | verificada | [`MAP-03 · fuente, opacidad, leyenda y descarga por extensión e ID`](pruebas/e2e.xml) |
| FE-057 | Consultar leyenda | Capas | verificada | [`MAP-03 · fuente, opacidad, leyenda y descarga por extensión e ID`](pruebas/e2e.xml) |
| FE-058 | Dibujar mapa base | Mapa | verificada | [`MAP-05 · localidad y callejero local, limpiar y volver a buscar`](pruebas/e2e.xml) |
| FE-059 | Dibujar capas temáticas | Mapa | verificada | [`GIS-03 · cancelar respuestas obsoletas al cambiar de ventana y zoom`](pruebas/e2e.xml) |
| FE-060 | Mostrar XYZ de base | Mapa | verificada | [`MAP-06 · activar fondo XYZ local, recibir teselas y ocultarlo`](pruebas/e2e.xml) |
| FE-061 | Comparar vuelo de 2020 | Mapa | bloqueada | — |
| FE-062 | Analizar radio comercial | Comercial | bloqueada | — |
| FE-063 | Analizar caja comercial | Comercial | bloqueada | — |
| FE-064 | Analizar polígono comercial | Comercial | bloqueada | — |
| FE-065 | Abrir selector de actividades | Comercial | bloqueada | — |
| FE-066 | Elegir una actividad | Comercial | bloqueada | — |
| FE-067 | Agregar actividad | Comercial | bloqueada | — |
| FE-068 | Quitar actividad | Comercial | bloqueada | — |
| FE-069 | Imprimir croquis de área | Comercial | bloqueada | — |
| FE-070 | Imprimir croquis por radio | Comercial | bloqueada | — |
| FE-071 | Iniciar desde el mapa | Ingreso | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-072 | Guardar polígono libre | Ingreso | pendiente | — |
| FE-073 | Rechazar archivo inválido | Ingreso | pendiente | — |
| FE-074 | Guardar polígono de archivo | Ingreso | pendiente | — |
| FE-075 | Elegir polígono cargado | Ingreso | pendiente | — |
| FE-076 | Cerrar dibujo de predio | Ingreso | pendiente | — |
| FE-077 | Seleccionar geometría de KML | Ingreso | bloqueada | — |
| FE-078 | Seleccionar geometría de KMZ | Ingreso | bloqueada | — |
| FE-079 | Seleccionar geometría de GeoJSON | Ingreso | bloqueada | — |
| FE-080 | Seleccionar geometría de GeoPackage | Ingreso | bloqueada | — |
| FE-081 | Seleccionar geometría de Shapefile ZIP | Ingreso | bloqueada | — |
| FE-082 | Seleccionar geometría de SHZ | Ingreso | bloqueada | — |
| FE-083 | Importar niveles | Impacto | bloqueada | — |
| FE-084 | Eliminar zona | Impacto | bloqueada | — |
| FE-085 | Dibujar zona | Impacto | bloqueada | — |
| FE-086 | Modificar zona | Impacto | bloqueada | — |
| FE-087 | Validar proyección WMS 1.1.1 | Capas | bloqueada | — |
| FE-088 | Validar proyección WMS 1.3.0 | Capas | bloqueada | — |
| FE-089 | Descubrir capacidades | Capas | bloqueada | — |
| FE-090 | Seleccionar formato de imagen | Capas | bloqueada | — |
| FE-091 | Filtrar desde fecha | Reportes | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-092 | Filtrar hasta fecha | Reportes | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-093 | Filtrar tipo de licencia | Reportes | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-094 | Buscar en histórico | Histórico | bloqueada | — |
| BE-401 | Denegar revisión de renovación ajena | Revisión | verificada | [`test_bandeja_renovacion_y_ambito`](pruebas/pytest.xml) |
| BE-402 | Denegar decisión fuera del municipio | Revisión | verificada | [`test_bandeja_renovacion_y_ambito`](pruebas/pytest.xml) |
| BE-403 | Abrir plazo de subsanación | Revisión | pendiente | — |
| BE-404 | Impedir emisión sin dirección | Revisión | verificada | [`test_bandeja_renovacion_y_ambito`](pruebas/pytest.xml) |
| BE-405 | Consultar zonas por cruce | Normativa | verificada | [`test_nor_01_conflicto_union_y_actividad`](pruebas/pytest.xml) |
| BE-406 | Consultar zona por código | Normativa | pendiente | — |
| BE-407 | Mostrar ficha sin zonificación | Normativa | verificada | [`test_ficha_sin_zonificacion`](pruebas/pytest.xml) |
| BE-408 | Consultar normas de edificación | Normativa | verificada | [`test_nor_01_conflicto_union_y_actividad`](pruebas/pytest.xml) |
| BE-409 | Contar descargas por sector | Reportes | bloqueada | — |
| BE-410 | Contar usos | Reportes | bloqueada | — |
| BE-411 | Calcular porcentajes | Reportes | bloqueada | — |
| BE-412 | Agrupar por edades | Reportes | bloqueada | — |
| BE-413 | Ordenar ciudades | Reportes | bloqueada | — |
| BE-414 | Contar usuarios por municipio | Reportes | bloqueada | — |
| DOC-001 | Iniciar en nombre de otra persona | Atención presencial | verificada | [`test_tra_03_presencial_y_acl_01`](pruebas/pytest.xml) |
| DOC-002 | Precargar inmueble | Atención presencial | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| DOC-003 | Indicar actividad | Atención presencial | verificada | [`test_formulario_por_ventanilla`](pruebas/pytest.xml) |
| DOC-004 | Indicar superficie solicitada | Atención presencial | verificada | [`test_formulario_por_ventanilla`](pruebas/pytest.xml) |
| DOC-005 | Declarar calidad de ocupación | Atención presencial | verificada | [`test_formulario_por_ventanilla`](pruebas/pytest.xml) |
| DOC-006 | Registrar representación | Atención presencial | verificada | [`test_bandeja_filtros_y_representacion`](pruebas/pytest.xml) |
| DOC-007 | Aceptar aviso de privacidad | Atención presencial | pendiente | — |
| DOC-008 | Completar titular | Atención presencial | pendiente | — |
| DOC-009 | Describir establecimiento | Atención presencial | verificada | [`test_formulario_por_ventanilla`](pruebas/pytest.xml) |
| DOC-010 | Dar seguimiento por folio | Atención presencial | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| DOC-011 | Ingresar como ventanilla | Revisión | verificada | [`test_doc_011_ingreso_por_revisor_con_doble_rol`](pruebas/pytest.xml) |
| DOC-012 | Ver trámite del municipio | Revisión | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| DOC-013 | Recomendar aprobación | Revisión | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| DOC-014 | Prevenir al titular | Revisión | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| DOC-015 | Proponer descarte | Revisión | pendiente | — |
| DOC-016 | Explicar dictamen | Revisión | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| DOC-017 | Adjuntar respaldo de decisión | Revisión | pendiente | — |
| DOC-018 | Subsanar observación | Revisión | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| DOC-019 | Definir contacto de la oficina | Parámetros | bloqueada | — |
| DOC-020 | Personalizar color del PDF | Parámetros | bloqueada | — |
| DOC-021 | Ordenar hasta cuatro firmantes | Parámetros | bloqueada | — |
| DOC-022 | Habilitar ingreso en línea | Parámetros | bloqueada | — |
| DOC-023 | Autorizar apertura provisional | Parámetros | bloqueada | — |
| DOC-024 | Configurar plazo de corrección | Parámetros | bloqueada | — |
| DOC-025 | Configurar folio inicial | Parámetros | bloqueada | — |
| DOC-026 | Definir costo de licencia | Parámetros | bloqueada | — |
| DOC-027 | Modificar leyenda de licencia | Parámetros | bloqueada | — |
| DOC-028 | Filtrar emisiones por origen | Reportes | verificada | [`test_canales_y_emitidos_en_bandeja_reportes_y_exportaciones`](pruebas/pytest.xml) |
| DOC-029 | Ordenar actividades más solicitadas | Reportes | pendiente | — |
| DOC-030 | Designar responsable territorial | Usuarios | bloqueada | — |
| FE-095 | Abrir /inicio | Ayuda y contenidos | pendiente | — |
| FE-096 | Abrir /vu | Ayuda y contenidos | pendiente | — |
| FE-097 | Abrir /boletin | Ayuda y contenidos | pendiente | — |
| FE-098 | Abrir /sare | Ayuda y contenidos | pendiente | — |
| FE-099 | Abrir /tutoriales | Ayuda y contenidos | pendiente | — |
| FE-100 | Abrir /blog/:id | Ayuda y contenidos | pendiente | — |
| FE-101 | Abrir /manager | Ayuda y contenidos | pendiente | — |
| FE-102 | Abrir /aviso | Ayuda y contenidos | pendiente | — |
| FE-103 | Mostrar menú de solicitante | Gestión | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-104 | Mostrar menú de ventanilla | Gestión | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-105 | Mostrar menú de revisor | Gestión | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-106 | Mostrar menú de director | Gestión | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-107 | Mostrar menú de administración | Gestión | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| FE-108 | Mostrar menú de técnico | Gestión | pendiente | — |
| FE-109 | Bloquear registro incompleto | Identidad | diferencia a aprobar | — |
| FE-110 | Validar datos de identidad mexicanos | Identidad | diferencia a aprobar | — |
| FE-111 | Validar correo de registro | Identidad | diferencia a aprobar | — |
| FE-112 | Confirmar contraseña de registro | Identidad | diferencia a aprobar | — |

## Portal municipal

| ID | Acción de origen o control | Destino | Estado | Caso aprobado |
|---|---|---|---|---|
| WEB-001 | Consultar viabilidad del uso de suelo | Trámites | bloqueada | — |
| WEB-002 | Abrir negocio tipo A | Trámites | bloqueada | — |
| WEB-003 | Abrir negocio tipo B | Trámites | bloqueada | — |
| WEB-004 | Comunicar obra sin licencia a Ciudapp | Trámites | bloqueada | — |
| WEB-005 | Comunicar negocio sin licencia a Ciudapp | Trámites | bloqueada | — |
| WEB-006 | Consultar requisitos de giro tipo C | Trámites | bloqueada | — |
| WEB-007 | Consultar requisitos de giro tipo D | Trámites | bloqueada | — |
| WEB-008 | Consultar construcción hasta 500 m² | Trámites | bloqueada | — |
| WEB-009 | Consultar maqueta 3D | Información territorial | bloqueada | — |
| WEB-010 | Consultar redes hidráulicas | Información territorial | bloqueada | — |
| WEB-011 | Consultar arbolado | Información territorial | bloqueada | — |
| WEB-012 | Consultar licencia de obra vigente | Información territorial | bloqueada | — |
| WEB-013 | Consultar licencia de negocio vigente | Información territorial | bloqueada | — |
| WEB-014 | Abrir tutorial de mapa y capas | Ayuda | bloqueada | — |
| WEB-015 | Abrir manual de licencias | Ayuda | bloqueada | — |
| WEB-016 | Abrir tutorial de uso del suelo | Ayuda | bloqueada | — |
| WEB-017 | Abrir análisis del proceso | Ayuda | bloqueada | — |
| WEB-018 | Consultar seguimiento de licencia | Ayuda | bloqueada | — |
| WEB-019 | Consultar tecnología LiDAR | Ayuda | bloqueada | — |

## Variante secundaria

| ID | Acción de origen o control | Destino | Estado | Caso aprobado |
|---|---|---|---|---|
| CH-001 | Buscar con indicación fija de clave | Mapa | diferencia a aprobar | — |
| CH-002 | Activar base de Carto | Mapa | diferencia a aprobar | — |
| CH-003 | Filtrar capa ppdu-jal de forma especial | Mapa | diferencia a aprobar | — |

## Mejora local

| ID | Acción de origen o control | Destino | Estado | Caso aprobado |
|---|---|---|---|---|
| GIS-01 | Distinguir padrones homónimos | Buscar | verificada | [`GIS-01 · elegir padrón homónimo, revisar norma y volver al listado`](pruebas/e2e.xml) |
| GIS-02 | Resolver borde, hueco y multipolígono | Mapa | verificada | [`test_gis_02_borde_hueco_y_multipoligono`](pruebas/pytest.xml) |
| GIS-03 | Descartar respuestas obsoletas | Mapa | verificada | [`GIS-03 · cancelar respuestas obsoletas al cambiar de ventana y zoom`](pruebas/e2e.xml) |
| GIS-04 | Revertir versión sin duplicar | Cartografía | verificada | [`test_gis_04_repeticion_fallos_version_reversion`](pruebas/pytest.xml) |
| GIS-05 | Validar GPKG, SHP y CSV | Cartografía | verificada | [`test_gpkg_shp_csv_y_rechazos`](pruebas/pytest.xml) |
| GIS-06 | Validar escala, caché y versión | Mapa | verificada | [`test_ventana_version_escala_y_cache`](pruebas/pytest.xml) |
| GIS-07 | Rechazar cambios de normas con permiso solo de capas | Cartografía | verificada | [`test_administrar_publicacion_y_permisos`](pruebas/pytest.xml) |
| GIS-08 | Publicar una capa con previsualización | Cartografía | verificada | [`test_administrar_publicacion_y_permisos`](pruebas/pytest.xml) |
| NOR-01 | Unir áreas afectadas y derivar conflictos | Normativa | verificada | [`test_nor_01_conflicto_union_y_actividad`](pruebas/pytest.xml) |
| TRA-01 | Reintentar y presentar simultáneamente | Solicitud | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| TRA-02 | Observar, subsanar, aprobar y verificar | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| TRA-03 | Derivar y rechazar con motivo | Detalle | verificada | [`test_tra_03_presencial_y_acl_01`](pruebas/pytest.xml) |
| TRA-04 | Reintentar notificación tras fallo SMTP | Operación | verificada | [`test_smtp_indisponible_y_reintento`](pruebas/pytest.xml) |
| TRA-05 | Versionar requisitos y reabrir | Catálogo | verificada | [`test_version_requisitos_adjuntos_incorrectos`](pruebas/pytest.xml) |
| TRA-06 | Evitar dos decisiones simultáneas | Revisión | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| TRA-07 | Bloquear resolución mediante edición | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| ACL-01 | Denegar acceso de otra oficina | Bandeja | verificada | [`test_tra_03_presencial_y_acl_01`](pruebas/pytest.xml) |
| ACL-02 | Rechazar descarga de terceros y tras cierre de sesión | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| ACL-03 | Revocar sesión tras desactivar cuenta | Usuarios | verificada | [`test_identidad_csrf_revocacion_recuperacion`](pruebas/pytest.xml) |
| ACL-04 | Denegar reutilización de recuperación | Acceso | verificada | [`test_identidad_csrf_revocacion_recuperacion`](pruebas/pytest.xml) |
| ACL-05 | Bloquear archivos con tipo falso | Solicitud | verificada | [`test_version_requisitos_adjuntos_incorrectos`](pruebas/pytest.xml) |
| REP-01 | Exportar CSV filtrado | Reportes | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| REP-02 | Exportar XLSX | Reportes | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| REP-03 | Neutralizar fórmulas | Reportes | verificada | [`test_version_requisitos_adjuntos_incorrectos`](pruebas/pytest.xml) |
| OPS-01 | Probar reinicio y restauración | Operación | verificada | [`OPS-01`](pruebas/ops.xml) |
| UI-01 | Llegar a la ficha en móvil con teclado y base caída | Mapa | verificada | [`UI-01 · celular y teclado con callejero fuera de servicio`](pruebas/e2e.xml) |
| LIC-01 | Abrir créditos y avisos | Acerca de | verificada | [`LIC-01 · reconocimiento, avisos y licencia del callejero accesibles`](pruebas/e2e.xml) |
| BAN-01 | Filtrar expedientes por número o padrón | Bandeja | verificada | [`TRA-02 y TRA-03 · expediente web observado y presencial derivado`](pruebas/e2e.xml) |
| BAN-02 | Filtrar por estado | Bandeja | verificada | [`test_bandeja_filtros_y_representacion`](pruebas/pytest.xml) |
| BAN-03 | Filtrar por área | Bandeja | verificada | [`test_bandeja_filtros_y_representacion`](pruebas/pytest.xml) |
| BAN-04 | Filtrar por trámite | Bandeja | verificada | [`test_bandeja_renovacion_y_ambito`](pruebas/pytest.xml) |
| BAN-05 | Filtrar por responsable | Bandeja | verificada | [`test_bandeja_filtros_y_representacion`](pruebas/pytest.xml) |
| BAN-06 | Filtrar por canal | Bandeja | verificada | [`test_bandeja_filtros_y_representacion`](pruebas/pytest.xml) |
| BAN-07 | Filtrar por vencimiento | Bandeja | verificada | [`test_bandeja_vencimiento_y_reapertura`](pruebas/pytest.xml) |
| BAN-08 | Acotar por fecha inicial | Bandeja | verificada | [`test_bandeja_fechas_y_paginacion`](pruebas/pytest.xml) |
| BAN-09 | Acotar por fecha final | Bandeja | verificada | [`test_bandeja_fechas_y_paginacion`](pruebas/pytest.xml) |
| BAN-10 | Pasar de página | Bandeja | verificada | [`test_bandeja_fechas_y_paginacion`](pruebas/pytest.xml) |
| FLU-01 | Presentar borrador | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| FLU-02 | Recibir solicitud | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| FLU-03 | Derivar a otra área | Detalle | verificada | [`test_tra_03_presencial_y_acl_01`](pruebas/pytest.xml) |
| FLU-04 | Asignar revisor | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| FLU-05 | Comenzar revisión | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| FLU-06 | Pedir corrección | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| FLU-07 | Subsanar | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| FLU-08 | Elevar dictamen | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| FLU-09 | Devolver a revisión | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| FLU-10 | Aprobar | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| FLU-11 | Rechazar con motivo | Detalle | verificada | [`test_tra_03_presencial_y_acl_01`](pruebas/pytest.xml) |
| FLU-12 | Emitir documento de ensayo | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| FLU-13 | Cerrar expediente | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| FLU-14 | Desistir | Detalle | verificada | [`test_version_requisitos_adjuntos_incorrectos`](pruebas/pytest.xml) |
| FLU-15 | Declarar vencimiento | Detalle | verificada | [`test_bandeja_vencimiento_y_reapertura`](pruebas/pytest.xml) |
| FLU-16 | Reabrir | Detalle | verificada | [`test_version_requisitos_adjuntos_incorrectos`](pruebas/pytest.xml) |
| FLU-17 | Guardar nota reservada | Detalle | verificada | [`test_tra_01_02_concurrencia_y_subsanacion`](pruebas/pytest.xml) |
| PUB-01 | Denegar lectura anónima de /adjuntos/{id} | Autorización | verificada | [`test_lectura_sin_sesion[/adjuntos/{id}]`](pruebas/contrato.xml) |
| PUB-02 | Denegar lectura anónima de /admin/capas | Autorización | verificada | [`test_lectura_sin_sesion[/admin/capas]`](pruebas/contrato.xml) |
| PUB-03 | Denegar lectura anónima de /admin/tramites | Autorización | verificada | [`test_lectura_sin_sesion[/admin/tramites]`](pruebas/contrato.xml) |
| PUB-04 | Denegar lectura anónima de /areas | Autorización | verificada | [`test_lectura_sin_sesion[/areas]`](pruebas/contrato.xml) |
| PUB-05 | Denegar lectura anónima de /auditoria | Autorización | verificada | [`test_lectura_sin_sesion[/auditoria]`](pruebas/contrato.xml) |
| PUB-06 | Denegar lectura anónima de /documentos/{id} | Autorización | verificada | [`test_lectura_sin_sesion[/documentos/{id}]`](pruebas/contrato.xml) |
| PUB-07 | Denegar lectura anónima de /equipos | Autorización | verificada | [`test_lectura_sin_sesion[/equipos]`](pruebas/contrato.xml) |
| PUB-08 | Denegar lectura anónima de /expedientes | Autorización | verificada | [`test_lectura_sin_sesion[/expedientes]`](pruebas/contrato.xml) |
| PUB-09 | Denegar lectura anónima de /expedientes/{id} | Autorización | verificada | [`test_lectura_sin_sesion[/expedientes/{id}]`](pruebas/contrato.xml) |
| PUB-10 | Denegar lectura anónima de /notificaciones | Autorización | verificada | [`test_lectura_sin_sesion[/notificaciones]`](pruebas/contrato.xml) |
| PUB-11 | Denegar lectura anónima de /reportes | Autorización | verificada | [`test_lectura_sin_sesion[/reportes]`](pruebas/contrato.xml) |
| PUB-12 | Denegar lectura anónima de /reportes.csv | Autorización | verificada | [`test_lectura_sin_sesion[/reportes.csv]`](pruebas/contrato.xml) |
| PUB-13 | Denegar lectura anónima de /reportes.xlsx | Autorización | verificada | [`test_lectura_sin_sesion[/reportes.xlsx]`](pruebas/contrato.xml) |
| PUB-14 | Denegar lectura anónima de /usuarios | Autorización | verificada | [`test_lectura_sin_sesion[/usuarios]`](pruebas/contrato.xml) |
| NOR-02 | Detectar cambio de norma antes de decidir | Dirección | verificada | [`test_normativa_vinculada_al_expediente`](pruebas/pytest.xml) |
| GIS-09 | Importar KML y KMZ administrativos | Cartografía | verificada | [`test_kml_y_kmz_sin_enlaces`](pruebas/pytest.xml) |
| GIS-10 | Generar y publicar ortofoto de ensayo | Cartografía | verificada | [`test_ortofoto_xyz`](pruebas/pytest.xml) |
| GIS-11 | Retirar una capa sin borrar su historia | Cartografía | verificada | [`test_capas_tematicas_alta_filtros_estilo_retiro`](pruebas/pytest.xml) |
| MIG-01 | Conciliar un paquete anterior sin modificarlo | Migración | verificada | [`test_migracion_anterior_sin_mutar_origen_y_retiro`](pruebas/pytest.xml) |
| MIG-02 | Impedir aplicar un lote sin referencias o fuera de ensayo | Migración | verificada | [`test_migracion_mapeo_incompleto_y_produccion`](pruebas/pytest.xml) |
| TRA-08 | Recorrer habilitación comercial | Detalle | verificada | [`test_variantes_con_requisitos[habilitacion]`](pruebas/pytest.xml) |
| TRA-09 | Recorrer permiso de construcción | Detalle | verificada | [`test_variantes_con_requisitos[construccion]`](pruebas/pytest.xml) |
| TRA-10 | Recorrer renovación de habilitación | Detalle | verificada | [`test_variantes_con_requisitos[renovacion]`](pruebas/pytest.xml) |
| PDF-01 | Conservar y verificar una emisión informativa | Ficha | verificada | [`test_ficha_impresa_y_hash_publico`](pruebas/contrato.xml) |
| PUB-15 | Denegar lectura anónima de /perfil | Autorización | verificada | [`test_lectura_sin_sesion[/perfil]`](pruebas/contrato.xml) |
| PUB-16 | Denegar lectura anónima de /roles | Autorización | verificada | [`test_lectura_sin_sesion[/roles]`](pruebas/contrato.xml) |
| PUB-17 | Denegar lectura anónima de /usuarios/{id} | Autorización | verificada | [`test_lectura_sin_sesion[/usuarios/{id}]`](pruebas/contrato.xml) |
