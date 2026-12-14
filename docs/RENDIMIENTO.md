# Rendimiento de la consulta territorial

El 13 de diciembre de 2026 se midió la ruta HTTP interna de Gunicorn con PostgreSQL y PostGIS reales. Para una ventana de 289 polígonos simples, el percentil 95 fue de **92,7 ms con 100.000 padrones**. Una ventana excesiva devolvió 422 sin geometrías parciales. La muestra no permite inferir tiempos para geometrías oficiales, red pública, fotos aéreas ni capas externas.

## Resultados en milisegundos

Cada fila resume 100 solicitudes posteriores a 10 de calentamiento, con un máximo de diez concurrentes. El primer tiempo corresponde a una petición sin concurrencia antes del calentamiento de ese caso. La búsqueda tiene una consulta de preparación previa para obtener el ID de la ficha. No se purgaron cachés de PostgreSQL ni del sistema operativo. Por ello, el primer tiempo no mide una caché fría controlada.

| Padrones | Consulta | Primera | p50 | p95 | Bytes JSON | Bytes gzip estimados |
|---:|---|---:|---:|---:|---:|---:|
| 10.000 | Buscar 600123 | 5,4 | 23,8 | 32,3 | 238 | 189 |
| 10.000 | Ficha sin normas intersectadas | 21,8 | 26,3 | 40,9 | 514 | 325 |
| 10.000 | Ventana | 13,1 | 40,0 | 88,6 | 69.227 | 6.346 |
| 10.000 | Vacía | 5,0 | 20,9 | 30,5 | 55 | 68 |
| 10.000 | Excesiva | 14,8 | 28,8 | 50,2 | 102 | 116 |
| 100.000 | Buscar 600123 | 5,7 | 23,0 | 35,1 | 238 | 189 |
| 100.000 | Ficha sin normas intersectadas | 7,0 | 26,3 | 40,4 | 514 | 326 |
| 100.000 | Ventana | 10,2 | 42,4 | 92,7 | 69.227 | 6.346 |
| 100.000 | Vacía | 5,2 | 21,5 | 31,3 | 55 | 68 |
| 100.000 | Excesiva | 23,8 | 40,0 | 66,2 | 102 | 115 |

Las 1.000 solicitudes medidas devolvieron el estado esperado. Las dos consultas preparatorias de búsqueda tardaron 6,6 y 4,6 ms. El tamaño gzip se calculó sobre el cuerpo con Python a nivel 6. El generador de carga accedió por loopback a Gunicorn en el contenedor backend. Nginx, TLS y el navegador quedan fuera de estos tiempos. El primer intento, previo a esta medición, encontró un error 500 al leer el área por nombre. Se corrigió el alias SQL de la proyección y se reinició el backend antes de repetir ambos escenarios.

### Compresión y revalidación a través de Nginx

En una medición separada mediante el puerto local 8189, la ventana de Minas con los 288 polígonos urbanos de la semilla devolvió HTTP 200, **11.503 bytes con gzip** y 74.622 bytes sin comprimir. Respondió con `Cache-Control: public, no-cache` y HTTP 304 al repetir la solicitud con el ETag recibido. Para repetir, enviar `Accept-Encoding: gzip` a `/api/v1/capas/padrones/elementos?bbox=-55.241,-34.381,-55.230,-34.372&zoom=17&version=1` y agregar `If-None-Match` en el segundo pedido. Ajustar la versión a la de la semilla vigente.

### Diez minutos de desplazamientos en Chromium

El [ensayo reproducible con Playwright](../scripts/panear.mjs) ejecutó 300 movimientos de teclado sobre el mapa de Minas, uno cada dos segundos. La secuencia arriba, derecha, abajo e izquierda recorrió cuatro ventanas en una pantalla de 1440 × 900, con el fondo local de calles y la semilla activa. Chromium 145.0.7632.6 se ejecutó sin ventana. Sólo se contaron las solicitudes de elementos vectoriales al propio origen.

| Indicador | Inicio | 5 min | 10 min |
|---|---:|---:|---:|
| Solicitudes acumuladas | 4 | 604 | 1.204 |
| Respuestas correctas, incluidas 304 | 4 | 604 | 1.196 |
| Solicitudes canceladas por el navegador | 0 | 0 | 8 |
| Fallos HTTP o de red distintos de cancelación | 0 | 0 | 0 |
| Errores JavaScript sin capturar | 0 | 0 | 0 |
| Memoria JavaScript tras recolección, MiB | 5,41 | 5,90 | 6,08 |
| Nodos / escuchas de eventos / elementos Canvas | 383 / 251 / 2 | 383 / 251 / 2 | 383 / 251 / 2 |

El visor inició cuatro solicitudes por movimiento. Ocho se cancelaron en el último minuto. El contador no permite atribuir su causa exacta. La memoria usada por JavaScript creció 0,67 MiB. Los conteos de nodos, escuchas y lienzos permanecieron constantes en las once muestras. Se forzó la recolección antes de cada lectura. La prueba no mide la memoria de todo el proceso, ni descarta pérdidas pequeñas en recorridos más extensos. Los datos completos quedan en el [registro por minuto](pruebas/desplazamientos.jsonl).

Para repetir, con las dependencias de desarrollo del frontend y Chromium de Playwright disponibles, abrir la instalación local de ensayo en el puerto 8189 y ejecutar desde la raíz `node scripts/panear.mjs`. El script verifica que el entorno declare ensayo antes de comenzar.

## Entorno y alcance

- Docker Desktop Linux, 12 CPU lógicas y 7,689 GiB asignados. Python 3.12, Gunicorn con dos procesos y cuatro hilos por proceso, PostgreSQL 17 y PostGIS 3.5. Dependencias fijadas en [requirements.txt](../backend/requirements.txt).
- La [semilla de carga](../backend/app/geo/demo.py) genera rectángulos de cinco posiciones con cierre, separados por huecos, sin agujeros ni superposiciones. Las versiones eran 6 y 7 en esta ejecución. La base conserva otras ediciones inactivas. Se restauró la versión 1 con 290 padrones ficticios al finalizar.
- Se tomó una muestra puntual de `docker compose stats --no-stream` durante cada corrida. Para 10.000 elementos se observaron backend 76,44 % de CPU y 309,6 MiB, base 37,51 % y 167 MiB. Para 100.000 elementos se observaron backend 169,19 % y 307 MiB, base 6,80 % y 225,7 MiB. El backend incluye el cliente de prueba. Los valores de CPU se suman entre núcleos y las muestras son instantáneas. El tamaño informado por `docker compose images` era 187 MB para backend y 218 MB para database antes de la compilación final.
- En esta prueba se cumplieron los objetivos internos de p95 de 500 ms en búsqueda y ficha, 900 ms en ventana y 500 KiB por cuerpo comprimido. Faltan pruebas comparables sobre datos autorizados, exportaciones con expedientes de volumen representativo, caché fría controlada y medición equivalente de la implementación original. No se estimó ningún porcentaje de mejora. No se justifica incorporar teselas vectoriales con esta muestra.

## Exportación de expedientes

El [control de exportación](../backend/tests/test_exportaciones.py) insertó 5.000 solicitudes sintéticas de una misma oficina en visor_test. Con una sesión de dirección se cronometró el cliente de pruebas de Flask, incluida la lectura de la respuesta. El tiempo abarca autorización, consulta a PostgreSQL, serialización del archivo y registro de auditoría. Quedan fuera el ingreso, la preparación de registros, la lectura del archivo con el programa de planillas y la transferencia por la red del usuario.

| Formato | Primera en ms | Mediana en ms | p95 en ms | Bytes de la última descarga |
|---|---:|---:|---:|---:|
| CSV | 208,8 | 85,6 | 160,1 | 615.090 |
| XLSX | 511,6 | 570,3 | 810,9 | 161.307 |

Cada serie incluye una primera petición y otras veinte consecutivas, sin descargas en paralelo ni purga de caché. El p95 usa la posición 19 de las veinte observaciones ordenadas. La consulta proyecta ocho campos y omite el contenido de las fichas. Se abrieron ambos archivos y se compararon los 5.000 números en orden. Al agregar un registro, las dos rutas devolvieron 422. El presupuesto de 500 KiB para ventanas de mapa no se aplica a las planillas. Las mediciones quedan en las propiedades del caso en [JUnit](pruebas/pytest.xml). La representatividad de los datos administrativos reales queda por evaluar.

Para repetir solo esta medición, en un entorno de ensayo ya inicializado ejecutar `docker compose exec -T backend python -m pytest -p no:cacheprovider -q tests/test_exportaciones.py --junitxml=/tmp/exportaciones.xml`. El comando reconstruye exclusivamente el esquema de visor_test. Leer el XML con `docker compose exec -T backend cat /tmp/exportaciones.xml`. Conservar la salida completa del conjunto en docs/pruebas/pytest.xml.

La medición de exportación coincidió con actividad de compilación en la misma máquina. El tiempo de cada ejecución puede variar. En una muestra posterior a los recorridos, sin carga generada, se obtuvieron estos valores. La columna de imagen corresponde al tamaño comunicado por `docker compose images`. La memoria y la CPU son una lectura de `docker compose stats --no-stream` y no representan máximos.

| Servicio | Imagen | Memoria | CPU |
|---|---:|---:|---:|
| frontend | 26 MB | 11,11 MiB | 0,00 % |
| backend | 187 MB | 228,7 MiB | 0,03 % |
| database | 218 MB | 123,8 MiB | 0,07 % |

## Repetición de carga cartográfica

Usar únicamente una instalación aislada con `DEMO=1` y el ensayo inicial ya cargado. El comando cambia temporalmente la versión de padrones para todos los usuarios de ese entorno. Guardar el valor `anterior` de la primera salida y sustituir `ID_PREVIO` por ese número al terminar, incluso si se interrumpe la medición.

```sh
docker compose exec -T backend flask geo benchmark 10000
docker compose exec -T backend python tests/medir_geo.py
docker compose exec -T backend flask geo benchmark 100000
docker compose exec -T backend python tests/medir_geo.py
docker compose exec -T backend flask geo publicar padrones ID_PREVIO --motivo "Fin del ensayo"
```

El [cliente HTTP](../backend/tests/medir_geo.py) define ventanas, número de repeticiones y estados esperados. En otra terminal se puede ejecutar `docker compose stats --no-stream` durante la carga.

## Planes de acceso

Se midió la selección de IDs en el servidor de base de datos. Estas sentencias aíslan los índices y dejan fuera la serialización del GeoJSON. Sustituir `7` por la versión de ensayo.

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT identidad FROM geo_elemento
WHERE version=7 AND ST_Intersects(geom, ST_MakeEnvelope(-55.299,-34.299,-55.297,-34.297,4326))
ORDER BY identidad LIMIT 1501;

EXPLAIN (ANALYZE, BUFFERS)
SELECT identidad FROM geo_elemento WHERE version=7 AND busqueda LIKE '%600123%';
```

En ambas ediciones, el plan de ventana usó `Bitmap Index Scan` sobre `ix_geo_gist` y filtró por edición e intersección. En la versión 7, 579 candidatas dieron 289 coincidencias, con 8,429 ms de planificación y 1,147 ms de ejecución. La búsqueda usó `ix_geo_busqueda` y revisó dos filas, con 0,325 ms de planificación y 0,160 ms de ejecución. La proporción de candidatas de otras versiones debe volver a evaluarse al crecer el historial.
