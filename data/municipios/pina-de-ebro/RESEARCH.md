# Pina de Ebro: fuentes oficiales y cobertura

## Tablón municipal

- Fuente principal: [Tablón de la sede electrónica](https://pinaebro.sedelectronica.es/board/), sede municipal Gestiona (`pinaebro.sedelectronica.es`). El manifest fija esta URL y activa `anuncios.enabled`; la captura usa el lector común `municipio.gestiona_board` sin filtros por materia, categoría ni fecha.
- Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` dirigido a `evidence/`. Resultado: 7 anuncios, 0 clics de paginación, `truncated=false` para el tablón Gestiona y 7 registros con `clase: pendiente`. El HTML leído y las salidas JSONL/estado se conservan en `evidence/`.
- Los siete anuncios exponían fecha de publicación 2026-12-04 (seis) y 2026-11-24 (uno). Se conservaron título, URL de documento, expediente, categoría y procedimiento cuando la sede los proporcionaba. No se asignó fecha de fin ausente. El listado incluye modificación presupuestaria, padrones fiscales, convocatoria de Junta de Gobierno y OEP; no se filtró la convocatoria de empleo.
- La sede mostró los siete registros y no ofreció control «Mostrar más» en la respuesta capturada. La finalización es completa respecto del tablón visible en esa lectura; no se verificó un archivo histórico de Gestiona.

## Fuentes adicionales y límites

- El sitio municipal publica una sección dedicada [Tablón de anuncios](https://pinadebro.org/tablon-anuncios/), además de entradas individuales en la web. En el momento de la investigación, la resolución DNS de `pinadebro.org` falló desde el entorno de captura. El buscador indexa una entrada de tablón fechada el 2025-10-15 y una convocatoria BOE, pero no se pudo leer de forma directa ni establecer el conjunto completo de páginas. Es una limitación de cobertura de la copia web, distinta del tablón de la sede.
- Se detectaron anuncios municipales en el [BOPZ](https://bop.dpz.es/), pero no se añadió el boletín provincial general: es un feed provincial independiente y la sede ya presenta referencias a anuncios BOPZ como avisos municipales.
- La página inicial de la sede redirigió en bucle al intentar leerla directamente; el endpoint oficial `/board/` sí respondió HTTP 200 y fue capturado.
- No se encontró un inventario municipal fiable y consultable de planeamiento; por eso `proyectos.enabled: false`. Licencias y calendario quedan desactivados. La web y la sede siguen siendo enlaces útiles para revisión manual.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pina_de_ebro` ejecuta dos pruebas: aviso ajeno a urbanismo y lectura paginada con deduplicación.
