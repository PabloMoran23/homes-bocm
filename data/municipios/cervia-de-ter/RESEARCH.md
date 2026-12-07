# Cervià de Ter: fuentes oficiales y cobertura

## Anuncios

La web municipal enlaza el tablón electrónico AOC desde su acceso «eTauler». El lector consulta el [e-TAULER de Cervià de Ter](https://tauler.seu-e.cat/inici?idEns=1705020002) mediante su API pública de listado y detalle. La API devolvió 30 anuncios en dos páginas (`page=0` y `page=1`, 25 por página); se consultaron además los 30 detalles y sus 30 evidencias firmadas. Los 30 constaban como `HISTORIC`, con fechas de publicación del **2024-11-12** al **2026-07-23** y fechas de retirada del **2024-12-09** al **2026-08-23**. Las 30 fichas expusieron categoría/clasificaciones, fecha de publicación y retirada, expediente y nombre de archivo; se conservaron también el procedimiento de procedencia, las clasificaciones originales y enlaces públicos a edicto y diligencia.

La página municipal de [Edictes](https://cerviadeter.cat/seu-electronica/edictes/) es otro listado oficial dedicado y enlaza PDFs del BOP de Girona. Expuso diez entradas (ejercicios 2026, números de BOP 134–233); no ofrece control de páginas ni un archivo. Ocho entradas agregaron avisos distintos y dos coincidieron con registros del e-TAULER. Se incluyeron los enlaces PDF directos y los metadatos de ejercicio, número y edicto. Esa página no documenta fechas de publicación, por lo que se dejaron vacías. La lista incluye publicaciones de empleo, presupuesto, patrimonio, normas y otras materias sin filtro temático.

La unión guardada tiene **38 anuncios únicos**: 30 del e-TAULER y ocho entradas BOP adicionales; todos tienen IDs estables y clasificación pendiente. La captura está marcada `truncated=true` porque el listado municipal de diez PDFs no ofrece archivo o paginación y puede ser un recorte de su feed. Por ese motivo el estado local queda `complete=false`. No se recorrió el BOP provincial general ni servicios de contratación independientes; no son el tablón municipal ni un archivo municipal dedicado.

Captura local mediante `municipio.anuncios_runner.update`, con `manifest._output_dir=Path("evidence")`:

- [evidence/anuncios.jsonl](../../../evidence/anuncios.jsonl): 38 registros, todos con URL absoluta HTTPS, título y clase `pendiente`.
- [evidence/anuncios_state.json](../../../evidence/anuncios_state.json): dos páginas del e-TAULER y `complete: false` por la limitación indicada.

## Planeamiento y proyectos

La página municipal de [Urbanisme](https://cerviadeter.cat/seu-electronica/urbanisme/) ofrece una lista documental oficial de proyectos, modificaciones del POUM, un plan parcial, convenios y otros documentos urbanísticos. El adaptador puede producir **17 registros** del catálogo con sus enlaces de documento. No documenta fechas de publicación o aprobación ni geometrías de proyecto, así que esos valores permanecen vacíos; `publication_ready` queda en `false`. El [Registre de planejament urbanístic de Catalunya](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/) es un recurso oficial de consulta de instrumentos vigentes, pero no se verificó un identificador de expediente local utilizable para añadir una captura distinta.

No se encontró un registro fiable de licencias concedidas; licencias quedan desactivadas. No se configuró agenda.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cervia_de_ter` ejecutó tres pruebas y terminó en `OK`. Cubren fechas, una convocatoria de empleo no urbanística, extracción de metadatos de la lista municipal y lectura de más de una página del e-TAULER.
