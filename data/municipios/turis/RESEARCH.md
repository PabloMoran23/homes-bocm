# Turís: fuentes de anuncios y planeamiento

## Tablón oficial

- Fuente capturada: [tablón de anuncios de la sede electrónica de Turís](https://turis.sedelectronica.es/board/).
- Plataforma: Gestiona de esPublico. Se configura `anuncios.enabled: true` y la URL oficial en `anuncios.board_url`; `TurisAyuntamientoAdapter` delega en el lector compartido `municipio.gestiona_board.read_board`.
- En la lectura del 2026-12-07 se visitó una página del tablón. La página ofreció cuatro filas y no el control «Mostrar más»; el lector hizo 0 peticiones de paginación, obtuvo 4 anuncios y marcó `complete: true`, `truncated: false`.
- Los cuatro registros conservaron ID Gestiona, título, URL de previsualización, expediente, procedimiento, categoría, descripción y fecha de publicación cuando figuraba. Fechas explícitas: 2026-12-04, 2026-12-02, 2026-11-25 y 2025-01-21. Las cuatro capturas quedaron como `pendiente` para clasificación posterior.
- La captura incluye asuntos distintos: convocatoria de bolsa de empleo, edicto sobre rectificación de finca registral, lista provisional de proceso selectivo y lista definitiva de candidatos a jurado. No se aplican filtros de materias o fechas. Las filas del tablón exponen la previsualización oficial del documento; no se detectó una columna de adjuntos independiente.
- Evidencia preservada por `municipio.anuncios_runner.update`: [anuncios.jsonl](/home/pablo/.local/state/homes-luna-municipios/jobs/turis/1/workspace/evidence/anuncios.jsonl) y [anuncios_state.json](/home/pablo/.local/state/homes-luna-municipios/jobs/turis/1/workspace/evidence/anuncios_state.json).

## Otras fuentes oficiales revisadas

- [Inicio de la sede electrónica](https://turis.sedelectronica.es/) enlaza «Tauler d'anuncis» al tablón anterior y el [portal de transparencia](https://turis.sedelectronica.es/transparency/a7654897-d41c-4915-8b8d-18cfba0672f1/) como funcionalidad separada. La página de transparencia revisada muestra apartados de información y servicios, pero no un archivo dedicado de publicaciones municipales que complemente el tablón. El listado de tablón es, por tanto, la fuente municipal de avisos capturada.
- El [BOP de València](https://bop.dival.es/) es el boletín provincial general, no una réplica dedicada al municipio; queda fuera del alcance de captura municipal. La sede ya publica avisos que remiten a anuncios del BOP. El perfil de contratante también es una plataforma diferente y no se considera un tablón municipal adicional.

## Planeamiento y otros conjuntos

- No se verificó un inventario municipal actual, navegable y completo de expedientes de planeamiento que sirva como feed de proyectos. Por eso `proyectos.enabled: false`; la captura de anuncios sigue activa y separada.
- La [resolución oficial de la Generalitat sobre el plan especial de la EDAR de Turís](https://mediambient.gva.es/documents/163005665/377660343/20231221_Resolucion_PE_EDAR%2BTuris_DOGV.pdf/34970e42-fcd3-9f2c-5257-54202ba459f2?t=1704892329706) documenta las Normas Subsidiarias vigentes y antecedentes de propuestas de Plan General, pero es una resolución puntual, no un feed actual de proyectos municipales.
- No se verificó un registro público fiable de licencias concedidas (`licencias.enabled: false`). No se activa agenda de eventos (`schedule.enabled: false`).

## Validación

- Tests deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_turis` (3 tests, OK). Incluyen una fila de empleo no urbanística y una respuesta Wicket de tres páginas con deduplicación y detección de fin.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 4 anuncios, 0 clics, completa y sin truncamiento.
