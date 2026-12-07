# Alegia — INE 20005

Comprobación de fuentes y captura en vivo: 2026-12-06. La salida local de anuncios se conserva en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Fuentes oficiales de anuncios

- [Tablón municipal “UDAL IRAGARKI TAULA”](https://www.alegia.eus/es/udal-iragarki-taula) — HTTP 200. Página oficial del Ayuntamiento enlazada desde la navegación municipal. Tiene dos avisos vigentes de consulta pública de ordenanzas; ambos conservan título, procedimiento, tema/categoría, estado y enlace al PDF. La página no muestra fechas de publicación, expediente, archivo histórico, paginación ni un estado vacío. No se asignan fechas no publicadas.
- [Ofertas de empleo](https://www.alegia.eus/es/ofertas-empleo) — HTTP 200. Lista oficial con cuatro procesos, incluidos puestos administrativos, operario y biblioteca. Se extraen las fechas y descripciones tal como aparecen en la lista, y se visitan las cuatro fichas para recoger los enlaces documentales públicos. La lista no tiene paginación activa.
- [Urbanismo](https://www.alegia.eus/es/urbanismo) y [PGOU/HAPO](https://www.alegia.eus/es/hapo) — páginas oficiales consultadas. Publican instrumentos aprobados y documentos de planeamiento; no se encontró un inventario fiable de proyectos urbanísticos activos, así que `proyectos.enabled` queda en `false`. Licencias y calendario quedan desactivados.

El municipio remite a su tablón web de anuncios. El [Boletín Oficial de Gipuzkoa](https://egoitza.gipuzkoa.eus/gao-bog/castell/) es un boletín provincial general, no una réplica dedicada al tablón municipal; queda fuera del conjunto. El perfil de contratación tampoco se considera un tablón municipal general. No se descubrió un archivo histórico expuesto en el tablón web. Las fichas públicas de empleo sí conservan documentos de procesos anteriores, que se capturan como adjuntos de los anuncios de empleo.

## Captura y cobertura

`AlegiaAyuntamientoAdapter.read_anuncios` consultó el tablón, la lista de empleo y las cuatro fichas individuales: **6 páginas HTTP, 6 anuncios únicos, `truncated=false`**. Resultado del `municipio.anuncios_runner.update` guardado en `evidence/`: `status=ok`, 6 filas y estado `complete=true`. Dos avisos son consultas públicas de ordenanzas; cuatro son ofertas/procesos de empleo. IDs deterministas derivados de fuente y URL/documento; no se fabrican expedientes ni coordenadas.

Fechas de publicación presentes en la lista de empleo: 2026-06-20 (dos anuncios), 2026-06-26 y 2024-10-21. Los avisos del tablón no exhiben fecha. Metadatos de empleo: título, descripción, categoría “Empleo público”, procedimiento “Oferta de empleo”, fecha y enlaces a documentos disponibles en la ficha. Metadatos del tablón: título, procedimiento “Consulta previa publica”, tema/categoría y PDF adjunto.

La cobertura incluye los listados oficiales municipales hallados y los enlaces de detalle/documentos ofrecidos. No se incluyen boletines provinciales generales ni servicios independientes de contratación. La limitación observada es que el tablón no ofrece archivo histórico ni fechas para sus dos entradas actuales.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alegia -v`: 3 pruebas correctas (aviso no urbanístico, metadatos/adjuntos, fechas ISO y recorrido paginado simulado de una lista con varias páginas).
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: 6 registros, completa, sin servicios de escritura externos.
