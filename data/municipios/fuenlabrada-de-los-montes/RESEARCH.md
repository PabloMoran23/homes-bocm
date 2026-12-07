# Fuenlabrada de los Montes: fuentes oficiales

## Anuncios

- Fuente principal: [tablón electrónico de la sede municipal Gestiona](https://fuenlabradadelosmontes.sedelectronica.es/board/). La sede enlaza este tablón desde su [página de inicio](https://fuenlabradadelosmontes.sedelectronica.es/). Se configura el lector compartido Gestiona (`anuncios.enabled: true`); no hay filtros por tema.
- Captura pública de 2026-12-06 mediante `municipio.anuncios_runner.update`: 6 anuncios, 1 página inicial, 0 clics de «Más publicaciones», `truncated=false` y `complete=true`. Los seis registros tenían título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa; no había fecha de fin ni campos adicionales en `celdas`.
- Categorías originales: 5 «Empleo Público» y 1 «Anuncios». Procedimientos: 5 «Selecciones de Personal y Provisiones de Puestos» y 1 «Contrataciones». Hay anuncios de empleo y contratación; el lector recoge todas las filas visibles sin filtrar. Fechas explícitas capturadas: 2026-12-03, 2026-12-01, 2026-11-24, 2026-11-18, 2026-11-10 y 2026-11-09. El detalle de filas, UUID, metadatos y URLs está preservado en `evidence/anuncios.jsonl`; estado de lectura en `evidence/anuncios_state.json`.
- La interfaz observada muestra publicaciones vigentes y el mecanismo de «Más publicaciones» de Gestiona; en esta lectura no se ofrecieron más páginas ni un archivo histórico separado. La fuente es accesible y la respuesta fue reconocida como tablón Gestiona completo. No se halló un espejo municipal oficial adicional. El BOP de Badajoz es un boletín provincial general y queda fuera de esta captura municipal; no se encontró un archivo de ediciones dedicado exclusivamente a este Ayuntamiento. El perfil de contratante u otros portales independientes tampoco son tablones municipales.

## Planeamiento / proyectos

- Fuente oficial verificada: [Sistema de Información Territorial de Extremadura (SITEX), ficha del Plan General Municipal](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37059) y su [consulta de planeamiento](https://sitex.juntaex.es/SITEX/planeamiento). La ficha indica estado vigente, referencia PGM, depósito BA/011/2019 y publicación definitiva en DOE de 2019-05-27. También ofrece documentos municipales del plan.
- El adaptador consulta cuatro fichas identificadas del municipio y guarda el inventario como salida normal de proyectos. Captura verificada en `evidence/proyectos.jsonl`: Plan General Municipal (PGM, vigente); dos estudios de detalle vigentes (PGM.ED-001 y PGM.ED-002); y revisión histórica de Normas Subsidiarias (NNSS.R-001, no vigente). La ficha del PGM incluye documentos oficiales SITEX; las fichas de estudios de detalle aportaron metadatos de estado, referencia y trámites. Las fechas de trámite se conservan como metadatos ISO; no se asigna una fecha genérica de publicación.
- Cobertura parcial del inventario de planeamiento: las cuatro fichas fueron verificadas directamente, pero no se ha demostrado que sean la totalidad de instrumentos municipales indexados por SITEX. La cobertura de anuncios no depende de este inventario.

## Configuración y validación

- INE `06051`, provincia Badajoz, comunidad autónoma `extremadura`.
- Licencias, agenda y jitter de geocodificación desactivados según alcance; geometría de proyectos no disponible.
- Prueba determinista: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_fuenlabrada_de_los_montes` (2 pruebas correctas). Comprueba parseo SITEX y una lectura de tablón con paginación y un aviso no urbanístico.
