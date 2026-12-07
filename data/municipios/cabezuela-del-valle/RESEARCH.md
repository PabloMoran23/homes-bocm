# Cabezuela del Valle — INE 10035

Verificación en vivo: 2026-12-06. La captura municipal de anuncios quedó en
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Tablón municipal

- [Tablón de anuncios de la sede electrónica](https://cabezueladelvalle.sedelectronica.es/board/)
  — HTTP 200. Es el tablón oficial de la sede Gestiona. Se leyó la lista completa
  con el lector compartido `municipio.gestiona_board`; el control visible indica
  «Mostrando: Todos». En la lectura había seis filas y no apareció control
  «Mostrar más», página siguiente ni estado de archivo separado. La respuesta se
  considera completa según el tablón: 6 anuncios, 0 clics, `truncated: false`.
- [Inicio de la sede](https://cabezueladelvalle.sedelectronica.es/info.0)
  — HTTP 200; enlaza el mismo tablón. Su enlace «Archivo» conduce a
  `/dossier.6`, catálogo de un trámite para solicitar consulta de fondos del
  archivo municipal, no a un histórico de anuncios. No se encontró una réplica
  oficial municipal adicional ni otro archivo público dedicado de anuncios.

La tabla conserva título, expediente, procedimiento, categoría original,
descripción, fecha de publicación y enlace oficial `preview-document` en cada
aviso. Los seis registros observados fueron:

| Fecha de publicación | Categoría | Título | Enlace oficial |
| --- | --- | --- | --- |
| 2026-12-03 | Presupuesto | ANUNCIO APROBACION DEFINTIVA PRESUPUESTO 2026 | [Documento](https://cabezueladelvalle.sedelectronica.es/preview-document/80194f53-2962-4294-a364-a53a6d5cc7b8) |
| 2026-12-03 | Ordenanzas y reglamentos | anuncio ordenanza administrativa | [Documento](https://cabezueladelvalle.sedelectronica.es/preview-document/276b0fdb-aaf4-4cf8-bda3-6cf4739e444c) |
| 2026-12-03 | Anuncios | anuncio ordenanza fiscal | [Documento](https://cabezueladelvalle.sedelectronica.es/preview-document/2bd7ee70-2fdc-4ab5-86f1-2bcff4a10483) |
| 2026-11-27 | Anuncios | EDICTO | [Documento](https://cabezueladelvalle.sedelectronica.es/preview-document/2f1e33b5-43e0-4ab4-89c6-34ff91292240) |
| 2025-01-07 | Anuncios | TRIBUNAL DEL JURADO | [Documento](https://cabezueladelvalle.sedelectronica.es/preview-document/803086d8-65b3-4b2c-ab3d-661cd7681f79) |
| 2024-02-20 | Empleo Público | Acta Bolsa de Empleo SAD 2024-2028 | [Documento](https://cabezueladelvalle.sedelectronica.es/preview-document/317dbc16-6a9e-4fe9-a0b2-25b6f22c33a7) |

Las celdas también publican procedimiento y expediente (por ejemplo,
`261/2026`, «Elaboración y Aprobación del Presupuesto», «Presupuesto» para el
primer aviso). Los documentos se describen como formato PDF en su página
`preview-document`; el enlace estable del registro lleva a esa página oficial,
donde la sede ofrece «Descargar una copia». No se añadieron fechas de fin que no
aparecen en el listado.

Se revisó el enlace del [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/bop/)
como fuente provincial general. No se incorpora: no es una edición/archivo
dedicado a Cabezuela del Valle. El [perfil de contratante de la sede](https://cabezueladelvalle.sedelectronica.es/contractor-profile-list)
es un servicio separado, fuera del tablón municipal capturado; anuncios que el
Ayuntamiento publique en su tablón sí se conservan sin filtrar por materia.

## Planeamiento, licencias y alcance

No se verificó un inventario oficial municipal de instrumentos de planeamiento,
proyectos urbanísticos o sus expedientes. El catálogo de trámites de la sede
ofrece gestiones de Urbanismo y Vivienda, pero no es un feed de publicaciones.
Por ello `proyectos.enabled: false`; no se generan proyectos ficticios ni se
confunde la ausencia de feed urbanístico con una captura incompleta del tablón.
No se verificó un registro público fiable de licencias concedidas
(`licencias.enabled: false`). No se programó la ejecución de proyectos
(`schedule.enabled: false`) ni se agregaron coordenadas.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cabezuela_del_valle`: 2 pruebas correctas.
  Una comprueba el aviso presupuestario no urbanístico y la preservación de la
  categoría/procedimiento/fecha; otra simula dos páginas Wicket y verifica la
  unión de ambas.
- Captura real con `municipio.anuncios_runner.update`, manifest apuntando su
  `_output_dir` a `evidence/`: `status: ok`, 6 filas pendientes de clasificación,
  0 clics, `truncated: false`, 6 IDs Gestiona estables basados en host e ID del
  documento. Fechas disponibles: 2026-12-03 (3), 2026-11-27, 2025-01-07 y
  2024-02-20. No se inventaron fechas ni ubicaciones.
