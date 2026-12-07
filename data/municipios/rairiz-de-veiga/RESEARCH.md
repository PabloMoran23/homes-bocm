# Rairiz de Veiga: fuentes municipales

## Tablón oficial de anuncios

- Tablón y archivo público consultado: <https://rairizdeveiga.sedelectronica.gal/board/>.
- Sede electrónica y listado resumido de portada: <https://rairizdeveiga.sedelectronica.gal/info.0>.
- La sede identifica el portal como esPublico Gestiona. El listado de `/board/` expone las columnas Documento, Expediente, Procedemento, Categoría, Descrición y Data de Publicación. Se configura ese archivo como `anuncios.board_url` y se usa `municipio.gestiona_board`, que conserva identificador, URL de vista previa y los metadatos visibles sin filtrar por materia.
- La portada solo muestra una parte de los avisos y ofrece «Máis publicacións» mediante Wicket AJAX. Se verificó la carga adicional: una página inicial de tres avisos más una petición AJAX devolvió cinco avisos únicos, los mismos cinco del archivo `/board/`. El archivo completo no mostró un control de paginación y la captura oficial en vivo lo leyó en una página, sin truncamiento.
- Captura en vivo: cinco anuncios, `clicks: 0`, `complete: true`; evidencia de salida en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. No se encontró una URL de adjunto separada en las páginas públicas de vista previa; se conserva el enlace oficial `preview-document` de cada expediente.

### Registros visibles en la captura

Todas las filas llevan categoría original «Anuncios». Las fechas siguientes son las que la sede publica explícitamente:

| Fecha de publicación | Título | Expediente | Procedimiento | Descripción |
|---|---|---|---|---|
| 2026-11-14 | 067-RAIRIZ DE VEIGA | 82/2026 | Eleccións | Número de electores nacionais residentes no municipio (inscritos no censo electoral maiores de idade) |
| 2026-11-11 | BOE-N-2026-0083679c51f26c0a0a2d6ca967ea078a53b4b3d7 | 399/2026 | Xenérico por Concorrencia Competitiva | Anuncio de notificación de 15 de outubro de 2026 de notificación a titulares descoñecidos para recordar o cumprimento da obriga de xestión da biomasa vexetal e de retirada de especies arbóreas |
| 2025-09-10 | Publicación do acordo de remodelación da Xunta de Goberno Local | 182/2023 | Órganos Colexiados | Membros da Xunta de Goberno Local |
| 2025-03-12 | Ordenanza Fiscal Reguladora do Prezo Público por Abastecemento de Auga e Dereitos de Enganche | 277/2023 | Aprobación ou Modificación de Ordenanza Fiscal Reguladora | Ordenanza fiscal reguladora do prezo polo abastecemento de augas e dereitos de enganche |
| 2023-09-28 | Delegación de competencias do Pleno na Xunta de Goberno Local e na Alcaldía | 199/2023 | Delegacións e Avocaciones de Competencias | Delegación de competencias do Pleno na Xunta de Goberno Local e na Alcaldía |

La captura incluye avisos no urbanísticos (elecciones, notificación, órganos colegiados y ordenanza) además de cualquier otro contenido del tablón. Las fechas son metadatos publicados por la sede, no fechas inferidas del título.

## Otras fuentes oficiales y límites

- La página municipal es <https://rairizdeveiga.es/>. Enlaza la sede; no se identificó un segundo archivo municipal de anuncios separado.
- La ficha de EidoLocal para la entidad <https://www.eidolocal.gal/guialocal/fichaguia?codigoEELL=32067> ofrece información municipal y referencias a otras publicaciones. No se halló un tablón municipal archivado distinto del archivo de la sede.
- La sede enlaza servicios de perfil de contratante y transparencia. No son tablones municipales de avisos generales; el perfil de contratación separado queda fuera de esta captura. El BOP de Ourense es un boletín provincial general, no un espejo municipal dedicado, y también queda fuera.
- EidoLocal consigna un Plan Xeral de Ordenación Municipal, con aprobación 2010-09-23 y publicación 2010-10-05. Es una referencia a un plan vigente, no un feed fiable de expedientes de planeamiento en curso. Por ello `proyectos.enabled: false`; la falta de feed se explica en el manifest. `licencias.enabled` y `schedule.enabled` están desactivados, y `geocode.jitter_missing` es `false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_rairiz_de_veiga` pasa dos pruebas: extracción de un aviso electoral no urbanístico con categoría/procedimiento/fecha originales y paginación Wicket con deduplicación. La lectura en vivo usó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`.
