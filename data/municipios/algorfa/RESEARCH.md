# Algorfa: fuentes oficiales y cobertura

## Tablón municipal

- Fuente principal: [Tablón de la Sede Electrónica de Algorfa](https://algorfa.sedelectronica.es/board/), servido por Gestiona. Se leyó con `municipio.gestiona_board.read_board`, sin filtros de categoría, palabras o fecha. La portada de la sede ([inicio](https://algorfa.sedelectronica.es/)) ofrece el tablón y su control «Más publicaciones»; este mecanismo carga más resultados del mismo listado, no una sección temática distinta.
- El [Portal de Transparencia de Algorfa, desarrollado por la Diputación de Alicante](https://transparencia.algorfa.es/informacion-general/tablon-de-anuncios/) declara que el tablón oficial es el de la sede electrónica y enlaza a `algorfa.sedelectronica.es`. No expone un segundo archivo municipal independiente. Se usa como enlace oficial de referencia y no como otro feed duplicado.
- Se comprobaron también sus páginas de [documentos expuestos a información pública](https://transparencia.algorfa.es/informacion-de-relevancia-juridica/documentos-expuestos-a-informacion-publica/), [urbanismo y medio ambiente](https://transparencia.algorfa.es/informacion-de-relevancia-juridica/urbanismo-y-medio-ambiente/) y [planes y otros instrumentos jurídicos](https://transparencia.algorfa.es/planes-y-otros-instrumentos-juridicos/): respondieron públicamente, pero no mostraron avisos ni documentos enlazados. La página de [ordenanzas y reglamentos](https://transparencia.algorfa.es/informacion-de-relevancia-juridica/ordenanzas-municipales-y-reglamentos/) sí contiene documentos de normas ya aprobadas, como archivo informativo; no se presenta como un tablón o archivo de anuncios y las publicaciones de ese tipo visibles actualmente en el tablón Gestiona ya están capturadas allí. No se halló un archivo histórico de avisos en esas páginas.
- La sede del Ayuntamiento ofrece el catálogo de trámites y el acceso al perfil del contratante. No se incorporan como avisos del tablón los resultados del servicio separado de contratación. Tampoco se importa el BOP de Alicante general: no es un archivo específico de Algorfa. La contratación y el boletín son enlaces útiles para consulta, pero están fuera de la captura definida.
- No se encontró un archivo público histórico independiente del tablón ni una réplica municipal distinta del listado Gestiona. La lectura cubre los anuncios actualmente expuestos por el tablón; no reconstruye avisos ya retirados.

## Captura en vivo

Captura realizada el 2026-12-07 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`.

- URL leída: `https://algorfa.sedelectronica.es/board/`.
- Páginas: página inicial y una carga adicional («Más publicaciones»), 1 clic, 2 respuestas de página; el lector llegó al final sin truncamiento.
- Resultado: 32 avisos únicos; estado `complete: true`. Se guardaron los registros originales y el estado en [evidence/anuncios.jsonl](../../../evidence/anuncios.jsonl) y [evidence/anuncios_state.json](../../../evidence/anuncios_state.json).
- Todos los 32 registros exponen fecha de publicación, título, URL de documento/preview, categoría y procedimiento originales y expediente. Las fechas publicadas abarcan de `2025-02-14` a `2026-11-30`. El lector no encontró fecha de fin explícita en las filas. Los registros incluyen descripción cuando la sede la muestra; no se detectaron enlaces separados de adjuntos en las filas.
- Categorías publicadas: Ayudas y Subvenciones (20), Ordenanzas y reglamentos (4), Anuncios (3), Presupuesto (2), Empleo Público (2) y Urbanismo (1). Procedimientos: Elaboración y Aprobación del Presupuesto (10), Concesión de Subvenciones (8), Aprobación o Modificación de Ordenanza Fiscal Reguladora (4), Modificaciones Presupuestarias (2), Convenios (2), y seis procedimientos con un aviso cada uno (Actividades o Cursos; Selecciones de Personal y Provisiones de Puestos; Actuaciones Urbanísticas; Subvenciones Solicitadas a Otra Administración; Acceso a la Información Pública; Actuaciones Judiciales). Un aviso de Urbanismo está incluido, igual que los avisos de empleo, presupuesto, subvenciones y ordenanzas.
- El endpoint de inicio `/info.0` dio un bucle de redirección al solicitarlo directamente con el cliente HTTP usado en la investigación; la portada `/` y el tablón `/board/` sí respondieron públicamente. La captura se basa en el tablón directo y no depende de esa ruta.

## Planeamiento y proyectos

- El [Portal de Transparencia: Urbanismo y medio ambiente](https://transparencia.algorfa.es/informacion-de-relevancia-juridica/urbanismo-y-medio-ambiente/) y sus páginas de documentos expuestos a información pública/planes son divulgación temática, pero no se verificó un feed estructurado de expedientes de planeamiento que permita capturar proyectos municipales corrientes.
- El [MIVAU publica su base estatal de planeamiento general municipal](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Comunidad%20Valenciana.pdf), que identifica para Algorfa (INE `03012`) Normas Subsidiarias, año 2002. Sirve como referencia del instrumento vigente, pero no ofrece un feed de proyectos/expedientes municipales. Por eso `proyectos.enabled: false`; no se inventa un proyecto a partir de una ficha estadística. El portal autonómico de planificación que lista documentos forestales/sectoriales tampoco constituye un feed de proyectos urbanísticos municipales.
- La [sede electrónica](https://algorfa.sedelectronica.es/) incluye Urbanismo y Vivienda como categoría de trámites y la página de transparencia enlaza apartados de ordenanzas y planes, pero no se halló un archivo especializado de anuncios de urbanismo separado del tablón general. Los avisos del tablón, también los urbanísticos, sí se capturan completos.

## Pruebas y límites

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_algorfa` pasó con 2 pruebas. La prueba determinista recorre dos páginas, conserva un aviso no urbanístico de Presupuesto y valida fecha, categoría e identidad Gestiona.

Cobertura completa del listado público actual según el propio paginador de Gestiona; no cubre avisos retirados anteriormente, el BOP provincial general ni el servicio independiente de contratación. La sede puede modificar o retirar los avisos después de esta captura.
