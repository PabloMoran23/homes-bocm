# Bélmez de la Moraleda — INE 23015

Verificación y captura en vivo: 2026-12-06. La captura de anuncios devuelve dos
avisos reales; el estado del lector es completo. No se han filtrado temas ni
fechas. Ambos se conservan como `pendiente` para clasificación posterior.

## Tablón oficial y cobertura

- [Portal municipal](https://www.belmezdelamoraleda.es/) — su enlace «Tablón de
  Edictos» conduce al tablón de la sede electrónica.
- [Tablón oficial Gestiona](https://belmezdelamoraleda.sedelectronica.es/board/) —
  HTTP 200, una página con dos filas, sin control «Mostrar más» ni enlace de
  archivo. El manifest fija esta URL y activa el lector compartido Gestiona.
- [Portal de transparencia](https://belmezdelamoraleda.sedelectronica.es/transparency)
  — portal temático de información pública, no un archivo dedicado de anuncios;
  no se usa como un tablón paralelo.

El sitio municipal no expone en la navegación del tablón un archivo histórico ni
otra lista oficial municipal independiente. El [BOP de Jaén](https://bop.dipujaen.es/pagina_bop.dip)
es un boletín provincial general, no un espejo municipal dedicado, y queda fuera
de esta captura. El perfil de contratante enlazado desde la sede es un servicio
de contratación separado; también queda fuera. No se informa el tablón como
incompleto por esas fuentes ajenas al alcance.

## Captura y evidencia

La lectura del 2026-12-06 recorrió 1 página del tablón, 2 páginas de documento y
2 PDF adjuntos oficiales. La respuesta del tablón no contenía paginación adicional;
el lector informó `clicks: 0`, `truncated: false`, `rows: 2` y `complete: true`.
Los documentos y PDFs se abrieron en modo de solo lectura con la sesión pública
del sitio. El enlace PDF embebido devuelve 403 si se solicita sin la cookie de
sesión que entrega la página de documento; con la sesión pública responde HTTP
200 (`application/pdf`).

Evidencia guardada en `evidence/`: `board.html`, `notice_1.html`, `notice_2.html`,
`notice_1.pdf`, `notice_2.pdf`, `anuncios.jsonl` y `anuncios_state.json`.

Avisos registrados (fechas de publicación expresas en el tablón):

| Aviso | Publicación | Expediente | Procedimiento | Categoría | Fuente |
|---|---|---|---|---|---|
| Edicto aprobacion PRESUPUESTO 2027 | 2026-12-01 | 492/2026 | Elaboración y Aprobación del Presupuesto | Presupuesto | [Documento oficial](https://belmezdelamoraleda.sedelectronica.es/preview-document/5751bab2-fb4c-478d-b19a-e29af44dc819) |
| LISTA DEFINITIVA DE CANDIDATOS A JURADO | 2025-01-10 | 219/2024 | Elecciones | Anuncios | [Documento oficial](https://belmezdelamoraleda.sedelectronica.es/preview-document/b537f11b-f6ed-4b40-8d4b-bf5d7b34b375) |

Los dos documentos indican formato PDF y fecha de creación coincidente con la
publicación del tablón. Los registros conservan título, URL oficial del documento,
ID Gestiona estable, expediente, procedimiento, categoría, descripción y fecha.
No se inventan fecha de fin ni otros metadatos ausentes. Los enlaces de documento
permiten consultar el PDF adjunto.

## Planeamiento, licencias y configuración

No se verificó un feed municipal fiable de proyectos o instrumentos urbanísticos.
El portal de transparencia expone una categoría general de urbanismo, pero no un
inventario de planeamiento que pueda capturarse como feed; los avisos urbanísticos
que se publiquen en el tablón quedan cubiertos por la captura completa de anuncios.
Por ello `proyectos.enabled: false`. No se verificó un registro público de
licencias concedidas, así que `licencias.enabled: false`. La programación está
desactivada y `geocode.jitter_missing: false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_belmez_de_la_moraleda` — 1 test pasó. Incluye un aviso no urbanístico y recorrido de una segunda página simulada.
- Captura en vivo mediante `municipio.anuncios_runner.update` con
  `manifest._output_dir` apuntando a `evidence/` — status `ok`, 2 filas, sin
  truncamiento. Ambas filas quedaron con `clase: pendiente`.
