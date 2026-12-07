# Investigación municipal: Aguadulce (41001)

## Fuentes oficiales revisadas

- Tablón oficial de la sede electrónica (Gestiona): https://aguadulce.sedelectronica.es/board/
- Portada de la sede enlazada por el Ayuntamiento: https://aguadulce.sedelectronica.es/info.0
- Página municipal de Urbanismo y Medio Ambiente: https://www.aguadulce.es/es/ayuntamiento/delegaciones/detalle/Urbanismo-y-Medio-Ambiente-00005/
- Portal municipal de transparencia: https://transparencia.aguadulce.es/es/
- Sistema provincial Tablón-e de INPRO, descrito por Diputación como servicio para publicar en sedes electrónicas municipales: https://inpro.dipusevilla.es/productos-y-servicios/eadministracion/tablon-e/

La sede enlazada desde la web municipal aloja el tablón de Aguadulce en Gestiona. Se usa el lector común `municipio.gestiona_board.read_board`; no se halló un tablero municipal adicional o espejo dedicado verificable en Diputación. El portal provincial describe Tablón-e como producto general, pero no se encontró una página o archivo municipal de Aguadulce que constituya una segunda fuente capturable. El BOP de Sevilla y Licyt@l son publicaciones/servicios generales provinciales, por lo que no se incorporan a esta captura municipal.

La página de urbanismo presenta información general sobre el PGOU y actuaciones, pero no proporciona una fuente documental actualizada, fechada y verificable que funcione como registro o feed fiable de planeamiento. La transparencia tiene indicadores/documentos de rendición de cuentas; no se encontró un archivo de avisos municipales independiente. Por ello `proyectos.enabled` queda en `false`; esto describe la falta de una fuente de planeamiento verificable y no una ausencia de actividad urbanística.

## Captura de avisos

Captura en vivo de `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`, realizada el 2026-12-06. Resultado: `status=ok`, 9 filas, 0 clics AJAX, `truncated=false`, estado `complete=true`. Se leyó la página inicial completa del tablón y no había botón «Mostrar más» ni una página siguiente. El lector compartido considera completos los 9 registros expuestos por el tablero actual.

Campos poblados por el sitio cuando estaban disponibles: ID estable basado en host y UUID del documento, enlace al documento/preview, título, número de expediente, categoría original, procedimiento original, descripción y fecha explícita de publicación. En esta lectura las 9 filas tienen fecha de publicación entre 2026-04-20 y 2026-12-04; ninguna ofrece fecha de fin. Los datos completos y el estado reproducible se conservan en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Categorías originales capturadas: Anuncios (5), Bandos (2), Órganos de gobierno (1), Empleo Público (1). Los procedimientos originales disponibles incluyen Selecciones de Personal y Provisiones de Puestos (4), Calidad Ambiental, Convocatoria de El Pleno, Subvenciones Solicitadas a Otra Administración, Certificados o Informes y Mancomunidades y otras Entidades Locales (1 cada uno). Se conservan todas las categorías, sin filtro temático o por fecha. Entre los ejemplos no urbanísticos figuran el bando de medidas preventivas por gripe aviar (publicado 2026-12-04), convocatorias de empleo y un acta del Pleno.

| Publicación | Fecha de publicación | Expediente | Categoría | Procedimiento |
|---|---|---|---|---|
| bando Alcaldia Medidas preventivas GRIPE AVIAR | 2026-12-04 | 1887/2026 | Bandos | Calidad Ambiental |
| Anuncio oferta exposición al público EMPLEO E. 16 diciembre 2026 (2) | 2026-12-01 | 1867/2026 | Anuncios | Selecciones de Personal y Provisiones de Puestos |
| Anuncio oferta exposición al público EMPLEO E. 16 DICIEMBRE 2026 | 2026-11-30 | 1858/2026 | Anuncios | Selecciones de Personal y Provisiones de Puestos |
| Anuncio oferta exposición al público GR 2025 - 16 diciembre 2026 | 2026-11-30 | 1857/2026 | Anuncios | Selecciones de Personal y Provisiones de Puestos |
| ACTA DEL PLENO 2026-0007 [Acta sesion extraordinaria Pleno 29 de octubre 2026] | 2026-11-27 | PLN/2026/9 | Órganos de gobierno | Convocatoria de El Pleno |
| ANUNCIO RESOLUCION DEFINITIVA DE PERSONAS ADMITIDAS Y EXCLUIDAS DEL PROGRAMA | 2026-11-09 | 789/2026 | Anuncios | Subvenciones Solicitadas a Otra Administración |
| Edicto fiestas locales 2027 | 2026-09-08 | 424/2022 | Bandos | Certificados o Informes |
| Bolsa Monitor/Dinamizador Deportivo .-Anuncio del orden de prelación definitivo y constitutivo de la Bolsa de Trabajo [Sede/Tablón] | 2026-06-23 | 648/2026 | Empleo Público | Selecciones de Personal y Provisiones de Puestos |
| TEXTO PARA PUBLICAR | 2026-04-20 | 960/2023 | Anuncios | Mancomunidades y otras Entidades Locales |

## Cobertura y límites

La lectura completa se refiere a los anuncios accesibles desde el tablón actual en la fecha de captura. No se encontró una opción pública de archivo histórico dentro del tablón; por tanto, no se afirma cobertura de avisos retirados del tablero ni se mezclan edictos del BOP general. No hubo errores de página ni topes de lectura en la captura en vivo. La página de información general de sede respondió con un bucle de redirección durante la comprobación directa, pero el tablón oficial `/board/` sí respondió con HTTP 200 y entregó los registros; la incidencia no bloqueó la captura.

Pruebas deterministas: `python -m unittest municipio.test_aguadulce` pasa; cubre un aviso de Bandos fuera de urbanismo y recorrido de una segunda página mediante la paginación Gestiona.
