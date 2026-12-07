# Piles (46195): fuentes y cobertura

## Tablón municipal

- Fuente capturada: [Tauler d'anuncis de la Seu Electrònica de Piles](https://piles.sedelectronica.es/board/).
- Página institucional de inicio y acceso visible al tablón: [Seu Electrònica Piles](https://piles.sedelectronica.es/info.0). La sede presenta el tablón bajo “Tauler d'anuncis” e incluye categorías de trámites de contratación, empleo, subvenciones y urbanismo; esas categorías no se usan como filtros.
- La sede es Gestiona (`piles.sedelectronica.es`); se activa el lector común mediante `anuncios.enabled: true` y `anuncios.board_url`.
- Captura local ejecutada mediante `municipio.anuncios_runner.update` el 2026-12-05 UTC (fecha local: 2026-12-06): 8 avisos, 0 clics de paginación, `truncated: false`, `complete: true`. Se guardó la evidencia en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- La lista del tablón entregó 8 filas en la página inicial y no presentó botón «Mostrar más» ni otra paginación; la captura incluyó las 8 filas. No se observó un archivo histórico independiente en la página del tablón. El listado refleja los avisos visibles/expuestos a la fecha de consulta, no un histórico de avisos retirados.
- Datos publicados y preservados en los registros: identificador de documento UUID y URL de previsualización, título, expediente, procedimiento, categoría original, descripción y fecha de publicación. La respuesta del tablón no publicó fecha de fin ni enlaces adjuntos separados en las filas; se conserva el enlace oficial `preview-document` de cada anuncio. Fechas acreditadas: 2026-11-24, 2026-11-23 (3 anuncios), 2026-09-01, 2026-08-11 y 2025-01-21. Procedimientos/categorías presentes incluyen selecciones de personal / ocupación pública, concesión de subvenciones / ayudas y subvenciones, y otros / anuncios. Todos quedan como `pendiente` para clasificación posterior.
- La portada de la sede muestra una selección de avisos recientes, pero no se configuró como otro feed: el tablón enlazado es el listado oficial dedicado y evita duplicar esa vista resumida.
- El BOP de Valencia y el DOGV pueden publicar edictos municipales, pero son boletines generales y no se incorporan como fuentes del tablón municipal. Los servicios generales de contratación también quedan fuera, conforme al alcance del adaptador.

## Planeamiento y proyectos

- No se verificó un feed municipal fiable y consultable de inventario de planeamiento/proyectos; por eso `proyectos.enabled: false`. Las publicaciones urbanísticas que aparezcan en el tablón sí se capturan sin filtros como anuncios.
- La sede enlaza trámites de «Urbanisme i habitatge» y formularios de obras, pero no son un inventario de expedientes de planeamiento aprobado o en tramitación.
- Como referencia urbanística oficial, el DOGV publicó el [inicio de consulta de la modificación de la ordenación pormenorizada de la playa de Piles (DOGV 21-07-2025)](https://dogv.gva.es/datos/2025/07/21/pdf/2025_25374_es.pdf). Es una publicación del boletín autonómico, no un feed municipal de proyectos ni un archivo dedicado del tablón, por lo que se documenta y no se trata como cobertura completa de planeamiento.

## Límites

- La captura es de los avisos expuestos actualmente en el tablón; no recupera anuncios retirados que no tenga archivados la sede.
- No se descubrió una réplica oficial dedicada alojada por la Diputación ni un archivo histórico navegable del tablón durante esta revisión. La fuente oficial accesible y verificada es la sede Gestiona indicada arriba.
