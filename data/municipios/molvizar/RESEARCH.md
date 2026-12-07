# Molvízar — fuentes y cobertura

## Tablón municipal

- Captura principal: [Tablón de anuncios de la sede electrónica](https://molvizar.sedelectronica.es/board/), una sede Gestiona.
- Espejo municipal: [Tablón de anuncios del Ayuntamiento](https://www.molvizar.es/actualidad/tablon), que ofrece los avisos públicos recientes y enlaces a los mismos documentos Gestiona. La portada municipal también enlaza a este espejo y expone tres avisos recientes. No presenta una paginación o archivo separado; el tablón de la sede es la lista completa consultada.
- El sitio municipal promociona además [Empleo público](https://www.molvizar.es/empleo) y el [Perfil del contratante](https://molvizar.sedelectronica.es/contractor-profile). Se anotan como enlaces útiles, pero no son tableros municipales completos de avisos; el lector captura avisos de empleo y contratación que aparezcan en el tablón. La plataforma independiente de contratación queda fuera.
- No se incluye el BOP de Granada general: no es un tablón municipal dedicado. Un aviso individual del Ayuntamiento publicado en el BOP no convierte el boletín entero en una fuente del capture.

La sede Gestiona devuelve una lista inicial y una acción AJAX «Mostrar más». Se utiliza el lector compartido `municipio.gestiona_board`, que mantiene la sesión, sigue las páginas y conserva categoría y procedimiento originales. No se aplican filtros de materias o fechas. El lector devuelve un ID estable ligado al host y al UUID del documento, enlaces al documento, título, descripción, expediente, categoría, procedimiento y fechas explícitas.

## Planeamiento y proyectos

No se encontró un inventario municipal actual o un feed fiable de expedientes de planeamiento/proyectos que pueda alimentar la salida normal de proyectos. Por ello `proyectos.enabled` queda en `false`; los anuncios urbanísticos publicados en el tablón sí se capturan en anuncios. Como contexto oficial, el [BOJA de 19-06-1993](https://www.juntadeandalucia.es/boja/1993/65/66) publica el acuerdo de aprobación definitiva de la revisión de las Normas Subsidiarias de Molvízar. Es un documento histórico, no un feed de planeamiento vigente. El portal del Ayuntamiento no ofrece un índice actual enlazado desde su sección de urbanismo.

`licencias.enabled` y `schedule.enabled` están desactivados. No se verificó un registro público municipal de licencias concedidas ni un calendario oficial de expedientes. `geocode.jitter_missing` permanece en `false`.

## Captura y cobertura observada

Captura en vivo realizada con `municipio.anuncios_runner.update` el 2026-12-06. El resultado actual aparece en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; se conservaron las respuestas del tablón en `evidence/sources/`.

- Fuente consultada: `https://molvizar.sedelectronica.es/board/`.
- Páginas: 1 HTML inicial y 1 respuesta AJAX de «Mostrar más»; el servidor ocultó el control al final.
- Resultado de la captura: 10 avisos, lectura completa, sin límite ni fallos de página.
- Metadatos: los 10 avisos presentan fecha de publicación, expediente, procedimiento, categoría, descripción y enlace absoluto de vista previa del documento. La fecha más antigua fue `2026-11-13` y la más reciente `2026-12-04`. No se encontró una fecha final expuesta en las filas consultadas.
- Categorías originales: `Anuncios` (8), `Ordenanzas y reglamentos` (1) y `Bandos` (1). Procedimientos: `Contrataciones` (4), `Modificaciones Presupuestarias` (2), `Aprobación o Modificación de Ordenanza Fiscal Reguladora` (1), `Padrón Fiscal` (1), `Genérico por Concurrencia Competitiva` (1) y `Quema de Rastrojos` (1).
- El espejo `https://www.molvizar.es/actualidad/tablon` muestra los avisos recientes con los mismos enlaces de documento y no revela páginas históricas adicionales. No se observó otro archivo dedicado fuera de la sede.

El número de avisos y sus fechas cambian con el tablón. La captura es una instantánea pública y no incorpora publicaciones del BOP general, licitaciones del servicio de contratación ni solicitudes de trámites.
