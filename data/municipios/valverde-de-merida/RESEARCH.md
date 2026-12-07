# Valverde de Mérida: fuentes municipales

## Anuncios

La captura combina los tres listados oficiales que pude verificar:

1. [Tablón de anuncios de la sede electrónica](https://valverdedemerida.sedelectronica.es/board/), plataforma Gestiona. Se leyó la tabla inicial y se siguió el botón Wicket «Mostrar más» una vez: 21 anuncios en total, en dos páginas de respuesta. El lector compartido confirmó el final del listado (`truncated: false`). Se conservan el título, fechas de publicación cuando aparecen, expediente, categoría, procedimiento, descripción y enlace de vista previa del documento.
2. [Archivo del tablón del Ayuntamiento](https://valverdedemerida.es/plantilla.php?enlace=TabloDeAnuncios), servido por la Diputación de Badajoz. Una página contiene 40 avisos con documento enlazado, desde convocatorias y resultados de empleo hasta subvenciones, ordenanzas e información de pagos. La página no documenta fechas para estos elementos; no se derivaron fechas de los nombres de archivo. Se conservan los títulos, enlaces PDF y URL de la página fuente.
3. [RSS Atom municipal del tablón](https://valverdedemerida.es/atomtablon.php). Expone un aviso histórico adicional, «Punto de Información Catastral», con página oficial, PDF y fecha impresa `2018-10-03`.

La página de consulta [tablon.php](https://valverdedemerida.es/tablon.php) ofrece búsqueda por texto y fechas, pero su respuesta sin filtros no muestra filas; el RSS y el archivo anterior sí exponen entradas enlazadas. Las 62 filas de la captura son la unión de 21 anuncios Gestiona, 40 entradas de archivo y una entrada RSS. No se hallaron duplicados por los identificadores y documentos expuestos. Todas las filas conservan enlaces públicos HTTP(S) absolutos. La captura está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; el estado confirma 62 filas y lectura completa. Las 62 quedan `pendiente` para clasificación posterior.

En los 21 anuncios Gestiona hay 21 títulos, categorías, procedimientos, expedientes y descripciones; 21 fechas de publicación y ninguna fecha de fin. Categorías originales: Empleo Público (9), Anuncios (7), Presupuesto (2), Ayudas y Subvenciones (2) y Ordenanzas y reglamentos (1). El aviso RSS añade la fecha `2018-10-03`; los avisos del archivo no incluyen fecha documentada. En conjunto, 22 registros tienen fecha y 40 no.

El [BOP de Badajoz](https://www.dip-badajoz.es/bop/) y el perfil general de contratación son servicios provinciales independientes, no espejos dedicados del tablón municipal, por lo que no se incorporan a esta captura.

## Planeamiento y resto de servicios

El sistema oficial [SITEX de la Junta de Extremadura](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/40777) documenta como vigente la modificación NNSS.M-012, aprobada definitivamente por el Ayuntamiento el `2024-11-27` y publicada en DOE el `2025-04-09`. El adaptador conserva su salida normal de proyecto con la fecha de publicación documentada. SITEX también da acceso al inventario y a expedientes anteriores; la salida local configurada es la figura vigente verificada, no una descarga histórica integral.

No se verificó un registro público municipal de licencias concedidas ni un feed oficial de agenda. Por eso `licencias.enabled` y `schedule.enabled` están desactivados y `geocode.jitter_missing` permanece en `false`.

## Validación

- `python -m unittest municipio.test_valverde_de_merida`: 4 pruebas correctas. Incluye una subvención no urbanística, unión de fuentes, extracción RSS y dos páginas Wicket simuladas.
- Captura real mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`: `status=ok`, 62 filas, una petición de paginación, `truncated=false`.
