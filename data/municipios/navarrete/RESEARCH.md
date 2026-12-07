# Navarrete: fuentes municipales

## Tablón de anuncios

Fuente oficial principal: [Tablón de anuncios de la Sede Electrónica de Navarrete](https://navarrete.sedelectronica.es/board/), una sede Gestiona (`espublico gestiona`). El manifest fija esta URL y `anuncios.enabled: true`; el proceso usa el lector compartido `municipio.gestiona_board`, que conserva todas las categorías y no filtra por tema.

La captura de 2026-12-06 recibió la página inicial del tablón y no encontró un botón «Mostrar más» ni otra página expuesta. Resultado: 5 anuncios, 0 clics de paginación, `truncated: false` y `complete: true`. Se guardaron la página HTML de origen, `anuncios.jsonl` y `anuncios_state.json` en `evidence/`. Las cinco filas cubren dos anuncios de padrón, uno de órganos de gobierno, unas bases de concurso y una lista electoral. La categoría original aparece como «Anuncios» en cuatro filas y «Órganos de gobierno» en una; los procedimientos originales son «Padrón Municipal de Habitantes (Extranjeros)» (2), «Procedimiento Genérico» (2) y «Elecciones» (1). Todos mantienen clase `pendiente`.

Fechas de publicación expresas capturadas (ISO 8601): `2026-12-04` (1), `2026-12-03` (2), `2026-10-29` (1) y `2024-12-30` (1). El tablón proporciona documento, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa del documento. No se asignaron fechas no mostradas.

La [página municipal titulada «Tablón de anuncios»](https://www.navarrete.es/tablon-de-anuncios) fue comprobada por separado. Muestra el encabezado del tablón y accesos generales, pero no filas de edictos ni enlaces a páginas de archivo; sus «Más noticias» son actualidad municipal, no edictos. Se conserva su HTML en `evidence/navarrete_municipal_tablon.html`. No se encontró una opción pública de archivo en la sede Gestiona. Por ello, la captura acredita todos los registros expuestos en el tablón vigente, pero no afirma un histórico que la fuente no ofrezca.

El [Boletín Oficial de La Rioja](https://web.larioja.org/bor-portada/) es un boletín provincial general, no un espejo municipal dedicado. La propia sede de Navarrete muestra un enlace de perfil de contratante a la plataforma estatal, que es un servicio de contratación separado. No se mezclan esas fuentes con el tablón municipal.

## Planeamiento y proyectos

Se verificaron dos páginas oficiales municipales con enlaces documentales de contenido urbanístico:

- [Plan General Municipal](https://www.navarrete.es/ayuntamiento/ayuntamiento/plan-general-municipal): enlace de acceso al [Sistema de Información Urbanística de La Rioja](https://siu.larioja.org/) y dos PDFs de la Modificación Puntual nº 7 (reajuste de alineaciones en calle Huertas, 44; segregación del Sector Carretera de Burgos).
- [Urbanismo](https://www.navarrete.es/servicios/urbanismo): un PDF del proyecto de reparcelación «Unidad de ejecución Camino de la Mora».
- La ficha oficial del [SIU de La Rioja](https://www.larioja.org/territorio/es/ordenacion-territorio-urbanismo/siu-sistema-informacion-urbanistica) declara cobertura de planeamientos municipales vigentes, modificaciones, desarrollos, expedientes y documentos normativos/cartográficos.

El adaptador municipal recoge los tres documentos enlazados desde las páginas municipales, con URL estable y sin inventar fechas ni geometría. La captura local produjo 3 proyectos. Las páginas no dan fechas explícitas de publicación para estos enlaces. `proyectos.enabled: true`; geometría no verificada y `publication_ready: false`. Las páginas consultadas y el JSONL producido se conservan en `evidence/`.

No se encontró un registro fiable y público de licencias concedidas; por eso `licencias.enabled: false`. `schedule.enabled: false` porque no se verificó un calendario oficial de ejecución de proyectos. `geocode.jitter_missing: false`.

## Evidencia y validación

Capturas guardadas: `evidence/navarrete_board.html` (tablón), `evidence/navarrete_municipal_tablon.html` (página municipal vacía), `evidence/navarrete_plan_general.html`, `evidence/navarrete_urbanismo.html`, `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/proyectos.jsonl`.

La prueba `municipio.test_navarrete` verifica estabilidad de IDs del inventario de planeamiento y una lectura de tablón con paginación y un aviso no urbanístico. Comando comprobado: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_navarrete`.
