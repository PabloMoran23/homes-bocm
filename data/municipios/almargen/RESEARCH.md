# Almargen: fuentes oficiales y cobertura

## Fuente de anuncios

- Tablón oficial municipal (Gestiona): <https://almargen.sedelectronica.es/board/>
- Sede electrónica y página de inicio, que también muestra una selección de avisos recientes: <https://almargen.sedelectronica.es/info.0>
- Portal de transparencia enlazado desde la sede: <https://almargen.sedelectronica.es/transparency>
- Boletín Oficial de la Provincia de Málaga (archivo general): <https://www.bopmalaga.es/bopma.php>
- Perfil de contratante enlazado desde la sede: <https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=eUEyYFpzTMo%3D>

La sede identifica expresamente el tablón de anuncios en su navegación. Se comprobó el tablón completo, no solo el resumen de Inicio. En la lectura del 2026-12-06, la tabla devolvió ocho filas en una página; el lector Gestiona terminó sin paginación pendiente (`clicks: 0`, `truncated: false`, `complete: true`). El resumen de Inicio expone tres anuncios recientes, todos presentes también en el tablón. La página del tablón tiene un campo de búsqueda, pero no ofrece un enlace o pestaña de archivo histórico ni un control de paginación adicional.

Se visitaron `info.0`, `/board/` y `/transparency` en la sede; las tres devolvieron HTTP 200. La portada mostró tres anuncios recientes, todos presentes en el listado de ocho del tablón. El portal de transparencia es un catálogo independiente con categorías y recuentos (incluye Normativa, Contratación y Urbanismo); no se presenta como tablón ni como archivo de anuncios y no fue usado como feed de avisos. En esa consulta, la sección Urbanismo, Obras Públicas y Medio Ambiente indicaba cero documentos. El acceso a Órganos colegiados desde la navegación redirigió a una pantalla de identificación electrónica, por lo que no se pudo verificar contenido público allí. El perfil de contratante es un servicio independiente de contratación, fuera de esta captura. No se halló un tablón municipal dedicado adicional alojado por la Diputación.

El BOP de Málaga es el boletín general de ámbito provincial, no un archivo dedicado a Almargen, y queda fuera de esta captura. Puede ser útil para localizar publicaciones legales: <https://www.bopmalaga.es/bopma.php>. La Diputación indica que el sitio contiene sus boletines y edictos desde 2001. Tampoco se incorporaron los anuncios del BOJA general ni anuncios del BOE. La referencia de una publicación en estos boletines no convierte sus archivos generales en un espejo municipal dedicado.

## Resultado de la captura en vivo

Comando ejecutado con el Python del lote:

```text
python -m unittest municipio.test_almargen
municipio.anuncios_runner.update(manifest)
```

Al `MunicipioManifest` se le asignó `_output_dir` al directorio `evidence/` solicitado. La captura terminó con `status: ok`, 8 avisos y 8 clases `pendiente`; se conservó el HTML original del tablón en `evidence/almargen-board-source.html`, junto con `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Campos aportados por el tablón: título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa del documento. Los ocho enlaces de documento son URLs HTTPS absolutas de la sede. No se registró fecha de fin en la tabla. El lector devuelve la vista previa oficial como URL de documento; el HTML de fila no proporciona enlaces de adjuntos separados.

| Fecha de publicación | Categoría original | Título |
| --- | --- | --- |
| 2026-12-02 | Anuncios | Anuncio Bases Concurso Belenes Navideños 2026 |
| 2026-12-02 | Anuncios | Anuncio Bases Concursos fachadas y escaparates2026 |
| 2026-12-02 | Anuncios | Anuncio Bases Concursos Tarjetas Navideñas 2026 |
| 2026-11-10 | Anuncios | Anuncio Cobranza en Voluntaria Tasas Entrada de Vehículos y Vados 2026 |
| 2026-04-23 | Ayudas y Subvenciones | ANEXO I. Líneas de ayudas y tipologías op |
| 2026-04-23 | Ayudas y Subvenciones | ANEXO VIII. Criterios de selección |
| 2026-03-06 | Anuncios | DECRETO 2026-0257 [Decreto de Alcaldia ampliacion horaria 2026] |
| 2025-01-01 | Anuncios | LISTADO CANDIDATOS A JURADO |

Se incluyen anuncios fiscales, de subvenciones, seguridad pública y participación ciudadana sin filtro temático. Los identificadores son estables y se derivan de la identidad Gestiona y el UUID del documento. La cobertura completa indicada por el estado se refiere a todas las filas visibles de esta lectura del tablón. No se afirma cobertura de avisos retirados o de un archivo histórico que la sede no expone en la página pública revisada.

## Planeamiento y otros flujos

No se verificó un feed público fiable de proyectos de planeamiento: el área pública de Urbanismo en Transparencia indicaba cero documentos y no se encontró un inventario municipal consultable dedicado. Por ello `proyectos.enabled: false`. Las publicaciones urbanísticas que aparezcan en el tablón siguen incluidas automáticamente en la captura general de anuncios. Licencias y calendario quedan desactivados; no se ha verificado un registro público de licencias concedidas ni un feed público de calendario. `geocode.jitter_missing` permanece en `false`.

## Prueba

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_almargen` ejecutó dos pruebas correctamente. Las pruebas cubren una notificación fiscal ajena a urbanismo, el parseo de los metadatos de origen y la lectura de más de una página mediante el contrato del lector Gestiona.
