# Sarrión — INE 44210

Verificado el 2026-12-06. La captura primaria recoge todos los avisos que
aparecen en el tablón oficial de la sede electrónica, sin filtrar por materia.

## Fuentes oficiales y alcance

- [Sede electrónica de Sarrión](https://sarrion.sedelectronica.es/) — portal
  Gestiona oficial. La página de inicio enlaza el tablón y transparencia.
- [Tablón municipal](https://sarrion.sedelectronica.es/board/) — lista oficial
  consultada con el lector compartido `municipio.gestiona_board.read_board`.
  El lector recorre las páginas «Mostrar más» cuando las haya y no aplica
  filtros de categoría, palabras o fechas.
- [Portal de transparencia](https://sarrion.sedelectronica.es/transparency) —
  revisado como lista pública adicional; su sección «Urbanismo, obras públicas
  y medio ambiente» mostraba 0 entradas en la fecha de consulta. No se halló un
  archivo del tablón ni otra lista de avisos municipales independiente. La
  página del tablón tenía siete filas, sin paginador, archivo o control de más
  resultados.
- [Web municipal](https://www.sarrion.es/) — enlaza la sede electrónica; no se
  verificó un tablón municipal separado en el sitio web.

Se excluyen el [Boletín Oficial de la Provincia de Teruel](https://boletin.dpteruel.es/)
general y el perfil de contratante, ya que son feeds separados y no un espejo
municipal dedicado. La sede enlaza el perfil de contratante, pero no se incorporó
su feed separado. Las publicaciones del tablón que mencionan boletines o
contratación sí permanecen incluidas.

## Captura en directo

Ejecutado `municipio.anuncios_runner.update` con `manifest._output_dir` en
`evidence/`. HTTP 200 para tablón, inicio y transparencia. Resultado: 7 anuncios,
0 clics de paginación, `truncated: false`, `complete: true`; los siete quedaron
marcados `pendiente` para clasificación posterior. No hubo error ni brecha de
lectura observada. La sede no expuso una sección de archivo en las páginas
revisadas; por ello la completitud corresponde al tablón activo accesible, no a
un histórico no ofrecido.

La lista capturada, con las fechas de publicación explícitas que daba la sede:

| Fecha | Título | Expediente | Procedimiento | Categoría | URL oficial |
|---|---|---|---|---|---|
| 2026-12-01 | Anuncio exposición pública presupuestos 2027 | 450/2026 | Elaboración y Aprobación del Presupuesto | Anuncios | https://sarrion.sedelectronica.es/preview-document/64951718-f352-48a1-8182-25b787e5ac3c |
| 2026-12-01 | BOPT 1 de diciembre de 2026. - Exposición pública presupuesto general, sus bases de ejecución y de plantilla de personal 2027 | 450/2026 | Elaboración y Aprobación del Presupuesto | Anuncios | https://sarrion.sedelectronica.es/preview-document/41b4bc1b-29b6-4cc7-bf37-a06c9692a003 |
| 2026-12-01 | BOPT 1 de diciembre de 2026. -aprobación inicial desafectación bien dominio público | 542/2026 | Alteraciones de Bienes | Anuncios | https://sarrion.sedelectronica.es/preview-document/9c86dc3a-4713-4ff8-83f9-ce4a48b11aa0 |
| 2026-11-24 | BOPT 24 de noviembre de 2026. - aprobación definitiva expedientes modificación de créditos nº 7 transferencia de créditos y nº 8 crédito extraordinario | 414/2026 | Modificaciones Presupuestarias | Anuncios | https://sarrion.sedelectronica.es/preview-document/daf8c7f5-13e5-4129-a653-1fe24e7313b2 |
| 2026-11-11 | BOP de 11 de noviembre de 2026- aprobación modificación RPT- conserje | 475/2026 | Planificación y Ordenación de Personal | Anuncios | https://sarrion.sedelectronica.es/preview-document/023e4413-03be-436f-a291-629995849830 |
| 2026-10-14 | Nota de prensa | 217/2026 | Subvenciones Solicitadas a Otra Administración | Ayudas y Subvenciones | https://sarrion.sedelectronica.es/preview-document/9c7ee8f1-4dc4-4437-b6d4-ad1c7782917e |
| 2025-01-10 | lista definitiva de candidatos a jurado bienio 2025-2026 | 479/2024 | Procedimiento Genérico | Anuncios | https://sarrion.sedelectronica.es/preview-document/e35e62db-b19e-41ba-9594-e7ecd9d1b4c5 |

Cada fila también conserva en `evidence/anuncios.jsonl` la descripción,
documento Gestiona, ID estable y categoría/procedimiento originales cuando
estaban disponibles. La sede publicó enlaces de vista previa de documentos;
no se sustituyeron por fechas o documentos deducidos. Los HTML originales del
tablón, inicio y transparencia y el estado del runner están guardados en
`evidence/`.

## Proyectos, licencias y calendario

No se verificó un feed fiable de planeamiento con inventario propio: la sección
de urbanismo de transparencia daba 0 entradas y la sede solo expone sus avisos
generales en el tablón. Por eso `proyectos.enabled: false`; los anuncios de
planeamiento que se publiquen en el tablón quedan dentro de la captura general.
No se infiere geometría ni fechas de concesión. `licencias.enabled: false`,
`schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación reproducible

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sarrion`
— 1 prueba pasó. El test usa páginas Wicket simuladas deterministas y comprueba
que el lector sigue una segunda página y conserva un aviso no urbanístico con
su fecha ISO. La captura en directo se ejecutó con el mismo intérprete mediante
`municipio.anuncios_runner.update`; produjo 7 filas y estado completo.
