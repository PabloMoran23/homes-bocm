# Deltebre: fuentes y cobertura

## Tablones y boletines municipales

Fuente principal: [e-TAULER de Deltebre](https://tauler.seu.cat/inici?idEns=4390180001), enlazado desde la [seu electrònica municipal](https://seu-e.cat/ca/web/deltebre/seu-electronica) y el [portal de transparencia](https://deltebre.cat/portal-de-transparencia-2/). La sede electrónica dirige a este tablero dedicado al Ayuntamiento de Deltebre (código del ente `4390180001`). Su API pública de listado es `https://tauler.seu-e.cat/api/edictes`; se consultan todas las páginas con `state=0`, que reúne anuncios activos e históricos, sin filtros por tema ni fechas. El detalle público de cada anuncio conserva su URL y da acceso a documentos y adjuntos cuando los hay.

Espejo municipal adicional: [Tauler d'edictes de deltebre.cat](https://deltebre.cat/elementor-33715/). Su página pública presenta un anuncio con fechas de inicio y fin y enlace PDF. Se incorpora a la unión del e-TAULER cuando no coincide con un aviso del tablero.

## Captura de anuncios

Captura en vivo realizada el 2026-12-07 por `municipio.anuncios_runner.update`, con el directorio de salida fijado a `evidence/`:

- e-TAULER: 18 páginas de 100 registros o menos; 17 páginas adicionales después de la primera. El API informó 1.746 anuncios: 750 con etiqueta `ACTIU` y 996 con `HISTORIC`.
- Espejo municipal: 1 anuncio adicional, enlazado a `https://deltebre.cat/wordpress/wp-content/uploads/2025/10/anunci-consulta-ordenanca-huts.pdf`.
- Resultado deduplicado: 1.747 filas, `complete: true`, sin páginas fallidas ni límite alcanzado. El JSONL preserva IDs de aviso, título, descripción, fechas, etiquetas, URL del aviso, URL del detalle API y las clasificaciones originales.
- En el listado, las fechas de publicación observadas abarcan de `2015-11-02` a `2026-12-04`. Los seis avisos sin categoría de materia conservan su clasificación original completa. El servicio no ofrece un campo separado de procedimiento; las subcategorías de clasificación no se reinterpretan como procedimientos.
- La URL de detalle API incluida en cada fila es `https://tauler.seu-e.cat/api/edictes/{id}?ens=4390180001&locale=ca`; su respuesta expone documentos, adjuntos y referencias del expediente. Los enlaces a esos ficheros se proporcionan allí por anuncio.

Los documentos y avisos aparecen también referenciados en otros sistemas. La [BOPT](https://www.dipta.cat/bopt/) general y el [perfil de contractant](https://contractaciopublica.cat/) son feeds independientes, no tableros municipales; no se usan como sustitutos ni se marca el e-TAULER como incompleto por no agregarlos.

## Planeamiento y proyectos

El Ayuntamiento mantiene el inventario oficial [Planificació Territorial](https://deltebre.cat/planificacio-territorial/), con enlaces a documentos del POUM, sus modificaciones y el catálogo de masías. La página enlaza también el POUM en aprobación definitiva del [Registre de planejament urbanístic de Catalunya](https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/278572/documents). La lectura local verificada produjo 11 documentos con enlaces PDF municipales. El proyecto conserva título y URL; la fuente no da a todos una fecha de publicación ni geometría vinculada, por lo que no se inventan.

## Límites

La captura cubre el tablero municipal dedicado y su espejo directo. No incluye el BOPT provincial general ni el portal general de contratación, que son feeds separados. El API de e-TAULER ofrece los adjuntos en la ficha individual; la captura conserva el enlace de esa ficha y no descarga ni replica los PDF.
