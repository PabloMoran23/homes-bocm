# Dos Torres: fuentes y captura municipal

## Tablón oficial de edictos

- Portal municipal: <https://dostorres.es/>. Su enlace de sede `/sede` redirige a la sede Eprinsa.
- Tablón oficial de Dos Torres: <https://sede.eprinsa.es/dostorre/tablon-de-edictos>.
- La sede indica que la sección publica los anuncios del tablón y ofrece los filtros «Vigentes» y «Caducados». Se consultaron ambas listas sin filtros de texto, categoría o fecha.
- La aplicación pública de la sede carga los registros desde el API oficial de la Diputación/Eprinsa en `https://dostorres-ofvirtual.e-admin.es/apisolicitador/secureApp/tablon/anuncios`, usando páginas de 8 filas (`pVigentes=S` y `pVigentes=N`). El API requiere un token público de lectura que la sede obtiene mediante `https://apis.dipucordoba.es/apitokenv3/create-hash` y `https://apis.dipucordoba.es/apitokenv3/api/sessions?jsonapi=1`.
- Los detalles públicos están en el patrón `https://sede.eprinsa.es/dostorre/tablon-de-edictos/edicto/{id}`. El API incluye identificador y nombre de los documentos; los enlaces de descarga siguen el patrón oficial `https://dostorres-ofvirtual.e-admin.es/apisolicitador/secureApp/tablon/documento/{documento_id}`.
- La ordenanza municipal publicada en el BOP de Córdoba identifica la sede del Ayuntamiento y su tablón electrónico: <https://bop.dipucordoba.es/visor-pdf/05-06-2014/BOP-A-2014-3646.pdf#page=8>.

## Captura de anuncios

Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`. Resultado: 266 filas, 266 IDs únicos y `truncated: false` (`complete: true`). El lector visitó 34 páginas API: una página vigente con 8 anuncios y 33 páginas caducadas con 258 anuncios. Las 34 respuestas se procesaron hasta el `meta.totalCount` declarado por la fuente. El tablón HTML y el API respondieron; no se observaron páginas fallidas, límites ni ciclos.

Las 266 filas tienen fecha de publicación documentada por la fuente, normalizada a ISO entre `2014-06-18` y `2026-10-22`. El API proporcionó título, descripción, emisor y categoría original en los registros. Se conservaron los 280 documentos adjuntos con sus nombres e identificadores, además de su URL de descarga oficial. El API no proporciona un campo de procedimiento. Entre las categorías de origen figuran 196 `AVISO`, 26 de selección y condiciones de trabajo, 17 de presupuestos, 11 de servicios básicos, 11 de actividad económico-financiera, 2 de medio ambiente, y avisos de contratación, organización municipal y seguridad. No se filtraron anuncios por estos valores.

La captura de esta ejecución está preservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Todos los avisos se dejan con `clase: pendiente` para la clasificación posterior compartida.

## Fuentes adicionales y alcance

- La web municipal publica el <https://dostorres.es/wp-content/uploads/2021/12/PLAN-MUNICIPAL-VIVIENDA-DOS-TORRES-2021-2026.pdf>, que describe el planeamiento general y la adaptación del PGOU aprobada en 2008. Es un documento de planificación de vivienda, no un registro actualizado y verificable de expedientes urbanísticos. No se localizó un feed municipal fiable de proyectos de planeamiento; por eso `proyectos.enabled` permanece en `false`.
- No se verificó un registro público municipal de licencias; `licencias.enabled` permanece en `false`.
- El BOP Córdoba general y el servicio de contratación son fuentes provinciales o sectoriales separadas, no tablones municipales dedicados, y no forman parte de esta captura. El tablón sí incorpora anuncios municipales que también puedan tener documentos publicados en el BOP.
- No se encontró una réplica municipal oficial adicional del tablón. La web municipal enlaza a la sede Eprinsa como sede electrónica.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_dos_torres` ejecutó 3 pruebas con resultado OK. Incluyen un anuncio de empleo no urbanístico, fechas/metadatos y adjuntos, la recolección de más de una página con deduplicación, e identidad sin fecha inventada.
