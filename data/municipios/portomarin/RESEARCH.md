# Portomarín — INE 27049

## Fuentes oficiales verificadas

- [Taboleiro de anuncios de la sede electrónica](https://portomarin.sedelectronica.gal/board/) — tablón municipal oficial, servido por Gestiona. HTTP 200 en lectura anónima. La página muestra el listado actual y el botón «Máis» carga resultados mediante AJAX de Wicket. Se capturaron todas las páginas accesibles del listado.
- [Inicio de la sede electrónica](https://portomarin.sedelectronica.gal/info.0) — portal municipal; enlaza el tablón y muestra una selección reciente, no el archivo completo.
- [Web oficial del Concello](https://concellodeportomarin.es/) — confirma el uso de la sede electrónica y del tablón municipal para anuncios sucesivos. No se encontró en la web una segunda lista oficial ni un archivo municipal separado que ampliar.
- Páginas municipales temáticas [Procedementos abertos](https://concellodeportomarin.es/procedementos-abertos/), [Adxudicacións provisionais](https://concellodeportomarin.es/adxudicacions-provisionais/), [Adxudicacións definitivas](https://concellodeportomarin.es/adxudicacions-definitivas/) y [Ordenanzas](https://concellodeportomarin.es/ordenanzas/) contienen información de trámites y normativa. Son páginas temáticas de la web municipal, no un listado general alternativo de anuncios ni un archivo paginado del tablón; se dejan como referencias útiles y no se usan como sustituto del tablero completo.
- [SIOTUGA — consulta de planeamiento](https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES) — el registro oficial de la Xunta identifica para el código 27049 las Normas subsidiarias de planeamento, con fecha 1983-10-24. Es una referencia del instrumento vigente, no un listado público de expedientes municipales en curso. No se verificó un feed de proyectos fiable, por lo que `proyectos.enabled` permanece en `false`.

No se incorporó el BOP de Lugo general ni el perfil de contratación independiente: son publicaciones provinciales/servicios generales fuera de este alcance municipal. Se conservaron las publicaciones que la sede municipal sí muestra, incluidas las categorías generales «Anuncios» y los trámites de empleo, servicios sociales, subvenciones y otros asuntos, sin aplicar filtros por tema, fecha o categoría.

## Captura y cobertura

Captura anónima en vivo ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` en `evidence/`. Resultado: `status=ok`, 18 avisos, 1 clic de «Máis», 2 páginas visitadas en total (página inicial y respuesta AJAX) y `truncated=false` / `complete=true`. El listado inicial contiene 10 filas; la página AJAX añadió las 8 restantes. No hubo errores de página ni topes de lectura. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Las 18 filas incluyen título, URL oficial de vista previa y UUID documental, categoría, procedimiento, descripción, expediente y fecha explícita de publicación. Todas las filas tienen estos campos; categoría publicada: `Anuncios` (18); procedimientos: `Servizos Sociais` (11), `Outros` (4), `Seleccións de Persoal e Provisións de Postos` (2) y `Subvencións Solicitadas a Outra Administración` (1). Fechas documentadas: 2024-08-20 a 2026-12-02. El tablón no ofrece fecha de fin en estas filas y no se añadió ninguna. Los IDs Gestiona son estables y se derivan de la sede y del ID del documento. Los registros nuevos quedan `clase=pendiente` para clasificación posterior.

La sede muestra los anuncios publicados actualmente y no ofrece un archivo histórico separado desde el listado verificado. La cobertura, por tanto, es completa para las 18 filas expuestas en la lectura, no una recuperación histórica de avisos ya retirados del tablón. No se verificó una réplica municipal adicional en la web del Concello.

## Configuración y validación

- `portal.adapter`: `municipio.adapters.portomarin:PortomarinAyuntamientoAdapter`; la clase delega en el lector Gestiona compartido.
- `anuncios.enabled=true`; `anuncios.board_url=https://portomarin.sedelectronica.gal/board/`.
- Licencias, agenda y proyectos están desactivados; `geocode.jitter_missing=false`.
- `python -m unittest municipio.test_portomarin`: 3 pruebas pasaron. Incluyen un aviso no urbanístico y la lectura paginada de una segunda página.
- Captura en vivo: 18 avisos escritos, estado completo.
