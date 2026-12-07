# Sallent de Gállego: fuentes municipales

## Anuncios oficiales

- Tablón oficial vigente de la sede electrónica (Gestiona): <https://sallentdegallego.sedelectronica.es/board/>
- Portada que enlaza el tablón: <https://sallentdegallego.sedelectronica.es/info.0>
- Tablón del sitio municipal: <https://www.xn--sallentdegllego-wjb.es/tabl%C3%B3n-de-anuncios>. En la consulta comprobada indicaba que no había registros actuales; la sede electrónica sí mostraba anuncios, así que la captura principal usa el tablón oficial de la sede.

La sede oficial remite al lector Gestiona compartido. Se captura el listado completo visible, sin filtrar por materias: el lector sigue «Mostrar más» con la sesión/cookie cuando hay más páginas. En la captura local del 2026-12-06 se visitó una página inicial y no fue necesario paginar (`clicks=0`); se recogieron 8 anuncios únicos y el estado fue completo. No se observó en la sede un archivo público de anuncios retirados ni un listado de archivo adicional. No se incluyó el BOP de Huesca general ni el perfil de contratación, que son feeds separados.

En la lectura del 2026-12-06 se registraron 8 anuncios: categorías originales «Empleo Público» (1), «Anuncios» (2), «Ordenanzas y reglamentos» (2), «Urbanismo» (1) y «Ayudas y Subvenciones» (2). Los procedimientos originales visibles fueron «Selecciones de Personal y Provisiones de Puestos» (1), «Pagos» (1), «Aprobación o Modificación de Ordenanza Fiscal Reguladora» (2), «Licencias de Actividad» (1) y «Subvenciones Solicitadas a Otra Administración» (3). Las fechas de publicación documentadas fueron 2026-06-04, 2026-06-05, 2026-09-30, 2026-11-05, 2026-11-06, 2026-11-13, 2026-11-23 y 2026-12-04. Cada fila exponía título, URL de previsualización documental con UUID, expediente, procedimiento, categoría, descripción y fecha de publicación. No se añadieron fechas de fin ni adjuntos que no aparecieran en los datos del listado.

## Planeamiento y licencias

No se encontró un inventario oficial municipal fiable de proyectos o instrumentos urbanísticos: la web municipal ofrece un tablón de actualidad, y la sede ofrece catálogo de trámites y anuncios generales, pero no una relación separada de planeamiento. Por ello `proyectos.enabled` y `licencias.enabled` están desactivados. La sede y el tablón siguen siendo la captura integral de anuncios, incluidos los que puedan tratar de urbanismo.

## Evidencia de captura

La lectura en vivo con `municipio.anuncios_runner.update` escribió `anuncios.jsonl` y `anuncios_state.json` en el directorio `evidence/` indicado para este trabajo. Los valores exactos de filas, fechas y metadatos están preservados en esos archivos; la sede Gestiona documenta las fechas de publicación en formato local, normalizadas a ISO por el lector compartido. No se observaron páginas fallidas ni límite de paginación en esta lectura.
