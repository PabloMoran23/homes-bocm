# Brea de Aragón — INE 50057

Investigación y captura: 6 de diciembre de 2026.

## Tablón municipal

Fuente oficial consultada: https://breadearagon.sedelectronica.es/board/ (sede municipal Gestiona). Se usa el lector compartido, configurado en el manifest con `anuncios.enabled: true` y esa URL oficial.

La captura en `evidence/anuncios.jsonl` visitó la portada del tablón y obtuvo 2 anuncios, 0 peticiones de paginación; el estado quedó `complete: true`, `truncated: false`. Ambos contienen título, URL de documento/preview de Gestiona, expediente, procedimiento, categoría, descripción y fecha explícita de publicación. Fechas capturadas: 2026-10-22 y 2026-10-06. Los registros conservan los ID estables basados en la sede y el UUID del documento y quedan como `pendiente` para clasificación posterior.

Los dos avisos vigentes observados fueron “Anuncio BOP Aprobación definitiva modificación nº2 Presupuesto 2026” (expediente 467/2026; procedimiento Modificaciones Presupuestarias; categoría Presupuesto; publicación 2026-10-22) y la comunicación de la Oficina del Censo Electoral sobre censo de extranjeros para elecciones municipales de 2027 (expediente 516/2026; procedimiento Elecciones; categoría Anuncios; publicación 2026-10-06). Se incluyó el aviso electoral aunque no es urbanístico.

La sede muestra un enlace al tablón actual, sin control “Mostrar más” en la respuesta recibida ni enlace a archivo histórico público. Se examinó también la portada de la sede (`https://breadearagon.sedelectronica.es/info.0`); enlaza el mismo tablón y no presenta archivo separado. La mención al BOP en el título del aviso presupuestario no se trata como un feed del BOP general, ni se incorpora la plataforma de contratación independiente. No se encontró una réplica municipal oficial adicional. La cobertura es el contenido público actual del tablón, no una colección histórica.

## Planeamiento / proyectos

La página municipal oficial https://breadearagon.es/oficina-virtual/plan-general-urbano/ ofrece dos documentos activos del PGOU: `https://breadearagon.es/download/85/` (PGOU Planos Ordenación de Brea de Aragón) y `https://breadearagon.es/download/84/` (PGOU Normas Urbanísticas de Brea de Aragón). El adaptador publica ambos como registros documentales de planeamiento; la página no documenta fechas de aprobación/publicación para estos enlaces, por lo que no se asignan fechas ni coordenadas.

Como referencias oficiales complementarias para consultar el planeamiento aragonés: [SIUa](https://www.aragon.es/urbanismo/siua), [visor SIUa](https://idearagon.aragon.es/SIUa/visor) y [Plataforma Urbanística de Aragón](https://idearagon.aragon.es/PUA/). No se identificó un feed municipal de expedientes de planeamiento más amplio que el inventario documental anterior. Licencias y calendario desactivados; `geocode.jitter_missing` queda desactivado.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_brea_de_aragon`: 5 tests correctos. Incluyen documentos de planeamiento, rechazo de inventario vacío/no reconocido, aviso no urbanístico y recorrido de una página adicional sintética en el lector Gestiona. La captura real tuvo una sola página, por eso no requirió paginación.
