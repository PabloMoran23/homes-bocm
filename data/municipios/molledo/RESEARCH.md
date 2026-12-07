# Molledo — INE 39046

Verificación en vivo: 2026-12-06. El tablón principal municipal es la sede
Gestiona oficial. La captura se realizó de forma pública y de solo lectura.

## Fuentes de anuncios y cobertura

- Tablón oficial: https://aytomolledo.sedelectronica.es/board/ — HTTP 200,
  cinco avisos en una página, cero pulsaciones de «Mostrar más», cinco IDs
  únicos y captura completa (`truncated: false`). Se conservan todas las
  categorías, sin filtro temático.
- Sede e inicio municipal: https://aytomolledo.sedelectronica.es/info.0 — HTTP
  200. Enlaza explícitamente al tablón. Su enlace «Archivo» llega a
  https://aytomolledo.sedelectronica.es/dossier.1, catálogo de trámites que ofrece
  «Solicitud de Consulta de Fondos del Archivo», no un archivo público de avisos.
  No se encontró un archivo histórico de tablón público enlazado desde la sede.
- Web municipal: https://aytomolledo.com/ — contiene noticias municipales y
  algunos bandos/noticias, pero no se identificó un tablero o archivo de anuncios
  paralelo; se deja como enlace de contexto, no como feed adicional de avisos.
- BOC: https://boc.cantabria.es/ — boletín provincial general, no un espejo
  municipal dedicado. Por tanto no se agrega como fuente de captura. Ejemplo de
  aviso de urbanismo municipal: https://boc.cantabria.es/boces/verAnuncioAction.do?idAnuBlob=420522.
- Visor autonómico útil para contexto urbanístico:
  https://mapas.cantabria.es/ — publica capas como «Figura de Planeamiento Vigente»
  y «Clasificación Urbanística del Suelo», pero no se verificó un feed de
  expedientes/proyectos municipales con registros y fechas de publicación.

## Captura observada

Se usó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a
`evidence/`. Estado: `ok`, **5 avisos**, 0 clics, `complete: true`; los cinco
quedaron con `clase: pendiente` para clasificación posterior. Evidencia local:
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

| Fecha de publicación | Título | Categoría | Procedimiento | Expediente |
| --- | --- | --- | --- | --- |
| 2026-01-08 | A Carta aytos recogida voluminosos 2026 | Anuncios | Procedimiento Genérico | 764/2025 |
| 2026-01-08 | AYTO DE MOLLEDO-Calendario de voluminosos 2026 | Anuncios | Procedimiento Genérico | 764/2025 |
| 2025-12-04 | PROPUESTA CALENDARIO TRIBUTARIO 2026 MOLLEDO-2 | Bandos | Colaboración y Delegación de la Gestión Recaudatoria | 735/2025 |
| 2024-12-18 | RESULTADO LISTA DEFINITIVA DE CANDIDATOS A JURADOS 2024. | Anuncios | Procedimiento Genérico | 585/2024 |
| 2023-06-30 | ACTA OFICIAL FALLO DEL JURADO IX CONCURSO DE RELATO CORTO 2023 | Anuncios | Procedimiento Genérico | 53/2023 |

Cada fila mostró título, procedimiento, categoría, descripción, expediente,
fecha de publicación y enlace de vista del documento en la sede. No se mostró
fecha de fin de exposición ni adjuntos individualizados en la tabla capturada;
no se inventan. IDs estables incorporan el host Gestiona y UUID del documento.

## Alcance urbanístico

No se verificó una lista pública municipal de proyectos urbanísticos con
expedientes y estado consultables para captura normal; por eso
`proyectos.enabled: false`. El visor oficial autonómico aporta capas de
planeamiento, no un feed de proyectos publicables. La existencia de anuncios de
Molledo en el BOC o de cartografía de planeamiento no convierte al BOC general ni
al visor en un registro fiable de proyectos. Licencias y calendario programado
están desactivados; `geocode.jitter_missing: false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_molledo -v`:
2 pruebas correctas. Cubren la conservación de un aviso de categoría Bandos (no
urbanismo) y paginación Wicket con avisos en dos páginas; se comprueba que ambos
IDs sobreviven y que la lectura termina completa.
