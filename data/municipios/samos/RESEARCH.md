# Samos — INE 27055

Verificación en vivo: 6 de diciembre de 2026. Captura pública, sin autenticación.

## Tablón municipal

- [Taboleiro de anuncios de la sede electrónica](https://concellosamos.sedelectronica.gal/board/) — HTTP 200; sede oficial del Concello, plataforma esPublico Gestiona. Se usa el lector compartido `municipio.gestiona_board` con URL explícita en el manifest.
- [Inicio de la sede](https://concellosamos.sedelectronica.gal/info.0) enlaza el tablón y muestra el mismo contenido. El tablón contiene una tabla con las columnas Documento, Expediente, Procedemento, Categoría, Descrición y Data de Publicación. No muestra control de archivo, filtros ni paginador «Mostrar máis» en esta lectura. El lector comprobó la primera página y no tuvo que hacer clics adicionales; no hay una página de archivo público enlazada desde el tablón inspeccionado. La navegación general incluye «Arquivo», pero no se presenta como histórico de avisos del tablón.
- La captura real mediante `municipio.anuncios_runner.update` guardó **3 anuncios**, `clicks: 0`, `complete: true`, `truncated: false`. Todos tienen URL oficial de preview-document, expediente, procedimiento `Procedemento Xenérico`, categoría original, descripción y fecha explícita. Los registros conservan IDs estables derivados por el lector del host y UUID de documento y quedan `clase: pendiente`.

| Fecha de publicación | Título | Categoría | Expediente |
| --- | --- | --- | --- |
| 2026-12-02 | DECRETO 2026-0236 [Resolución PR/2026/35 - Actuación xenérica] | Emprego Público | 495/2026 |
| 2026-12-01 | Fd-1-ANUNCIO_DE_COBRANZA.report_(2) | Anuncios | 15/2026 |
| 2026-11-26 | Anuncio Doga 26-11 | Anuncios | 489/2026 |

El segundo registro es un aviso tributario no urbanístico; el primero es empleo público. No se filtran categorías o temas. La interfaz observada publica los avisos presentes en el tablón; no ofrece un archivo público de retirados. No se detectó una réplica municipal dedicada en Diputación. El [BOP de Lugo](https://www.deputacionlugo.gal/gl/temas/bop) es un boletín provincial general y queda fuera de esta captura municipal. La sede enlaza también el [Perfil do contratante de Contratos de Galicia](https://www.contratosdegalicia.gal/consultaOrganismo.jsp?lang=es&ID=800&N=303&OR=303), que es un servicio de contratación separado, no otro tablón municipal.

## Planeamiento

- [Inventario de Urbanismo SIOTUGA](https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES) — inventario oficial de la Xunta; la fila INE 27055 indica «Delimitación do solo urbano», aprobación **1995-09-29** y estado «Sen planeamento xeral».
- [Inventario municipal de Samos](https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27055) es la ficha oficial enlazada desde esa fila. El adaptador devuelve la entrada de planeamiento publicada, con fecha semántica `fecha_aprobacion`, sin geometría ni `publication_ready`.
- SIOTUGA indica que Samos carece de planeamiento xeral; aun así mantiene un instrumento municipal concreto con delimitación urbana. Se conserva ese elemento en `proyectos` como cobertura verificable. La salida representa el inventario urbanístico, no expedientes/licencias municipales ni una fuente de geometría.
- Otra referencia oficial útil para la tramitación de planeamiento en curso es el [portal de información pública urbanística de la Xunta](https://vivendaeinfraestruturas.xunta.gal/transparencia/procedementos-informacion-publica/urbanismo-territorio), que incluye el Plan básico municipal de Samos. No se incorpora como aviso municipal: la captura de anuncios sigue limitada al tablón municipal dedicado.

## Validación

- `python -m unittest municipio.test_samos`: 3 pruebas correctas. Cubren un anuncio no urbanístico y la preservación de categoría/procedimiento/fecha; paginación simulada del lector compartido y unión de páginas; y selección del registro SIOTUGA de Samos sin mezclar otro municipio.
- Captura en vivo de `anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 3 registros, tablón completo. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Extracción directa en vivo de planeamiento: 1 entrada SIOTUGA, fecha de aprobación explícita 1995-09-29, geometría no disponible. Evidencia local: `evidence/proyectos.jsonl`.
- `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` están desactivados. No se identificó un feed municipal fiable y consultable de licencias concedidas ni una agenda oficial de obras.
