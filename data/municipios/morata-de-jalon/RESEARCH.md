# Morata de Jalón — INE 50175

## Fuentes oficiales comprobadas

- [Tablón municipal de la sede electrónica](https://moratadejalon.sedelectronica.es/board/) — HTTP 200; lector compartido Gestiona. En la captura del 2026-12-06 devolvió seis avisos y confirmó el final del listado (sin botón de «Mostrar más»). No se ofreció un archivo público ni una segunda lista de avisos en el tablón.
- [Inicio de la sede electrónica](https://moratadejalon.sedelectronica.es/info.0) — página oficial enlazada desde el sitio municipal. La URL de inicio redirigió en bucle al leerla directamente; el tablón separado sí respondió. La sede identifica trámites de Urbanismo y Vivienda y un Archivo en su catálogo, pero no se verificó un inventario público de instrumentos o expedientes de planeamiento.
- [Sitio oficial del Ayuntamiento](https://www.moratadejalon.org/) — HTTP 200; su enlace «Sede Electrónica» apunta a la sede anterior. No se encontró un tablón municipal independiente ni un archivo de avisos en el sitio web.

El manifest captura el tablón municipal dedicado. No incorpora el BOP de Zaragoza general, el BOA, el BOE ni el perfil de contratación, que son publicaciones/servicios generales y no espejos dedicados del tablón municipal. El tablón indica categorías originales de Gestiona; no se añadió ningún feed de gaceta municipal.

## Captura y cobertura

Captura en vivo mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. Resultado: `status=ok`, 6 filas, 0 clics de paginación, `truncated=false` y `complete=true`. Se visitó la página `https://moratadejalon.sedelectronica.es/board/`; la primera página no ofrecía control de continuación. La sede Gestiona proporciona el enlace oficial `preview-document` por aviso. Los IDs estables los genera el lector común a partir del host de sede y el UUID del documento.

La sede dio fechas de publicación, título, categoría, procedimiento y expediente. No proporcionó fecha de fin en las seis filas; no se inventó. La descripción se conserva cuando la tabla la expone. Registros observados:

| Fecha | Categoría original | Procedimiento | Expediente | Título |
|---|---|---|---|---|
| 2026-12-03 | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 219/2026 | 20261203_Publicación_Anuncio del Resultado de Baremación [Sede Electrónica_Tablón] |
| 2026-12-02 | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 219/2026 | Anuncio en [la Sede electrónica/el Tablón de Anuncios] |
| 2026-12-01 | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/11 | ACTA DEL PLENO 2026-0010 [06-Acta sesión] |
| 2026-11-26 | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 219/2026 | Anuncio aspirantes y tribunal en la Sede electrónica y el Tablón de Anuncios |
| 2026-11-12 | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 219/2026 | Anuncio en la Sede electrónica |
| 2026-11-04 | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/10 | ACTA DEL PLENO 2026-0009 [06-Acta sesión] |

La captura incluye avisos no urbanísticos (empleo y órganos de gobierno), además de cualquier otra materia que publique el tablón. El único límite de cobertura detectado es que Gestiona muestra avisos expuestos actualmente; no se encontró un archivo histórico público en esta sede. Los expedientes antiguos que ya no están en el tablón actual no se pueden reconstruir desde esta captura.

## Planeamiento, licencias y tareas periódicas

No se localizó un feed oficial verificable de proyectos/instrumentos urbanísticos con registros publicables; por ello `proyectos.enabled=false`. La existencia de trámites de Urbanismo y Vivienda no acredita un inventario de planeamiento. No se verificó un registro público de licencias concedidas (`licencias.enabled=false`). No se programó la captura (`schedule.enabled=false`) y se mantiene `geocode.jitter_missing=false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_morata_de_jalon` — 2 pruebas correctas. Cubren un aviso de empleo no urbanístico con fecha/categoría y la lectura de una segunda página inyectada con dos documentos distintos.
- Captura en vivo del lector compartido: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; 6 avisos, lectura completa.
