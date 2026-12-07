# Navaconcejo: fuentes y captura

## Anuncios municipales

- Fuente oficial: [tablón de anuncios de la sede electrónica](https://navaconcejo.sedelectronica.es/board/). La sede identifica a Gestiona y enlaza el mismo tablón desde su [página de inicio](https://navaconcejo.sedelectronica.es/info.0).
- Canal municipal adicional: [Navaconcejo Informa](https://www.bandomovil.com/web.php?municipio=navaconcejo), el servicio de bandos del Ayuntamiento. Tiene entradas públicas paginadas, categorías y adjuntos, así que se captura como espejo municipal junto al tablón legal.
- Lector: el adaptador combina `municipio.gestiona_board.read_board` con las páginas públicas de Bandomovil, deduplicando por ID estable de fuente. El manifest mantiene `anuncios.enabled: true` y el `anuncios.board_url` oficial de Gestiona.
- Lectura en vivo del 2026-12-06: 3 avisos de Gestiona y 43 entradas únicas de Bandomovil; total 46, `truncated=false`. Se visitó una página del tablón Gestiona (0 clics de paginación) y cinco páginas Bandomovil: la portada, `pag=0`, `pag=1`, `pag=2` y la página final vacía `pag=3`. La última respuesta conservó el contenedor de archivo y confirmó que no había más entradas.
- Gestiona publica las fechas 2026-11-30, 2026-11-23 y 2026-10-14, además de título, expediente, procedimiento, categoría y descripción; no expone fechas de fin. Bandomovil aporta título, descripción, categoría y enlaces de adjuntos en las entradas disponibles; 42 de sus 43 entradas dan fecha explícita, entre 2023-11-21 y 2026-12-04. Una entrada relativa («Publicado ayer») no se transformó en fecha.
- La sede no expone archivo histórico. El archivo público de Bandomovil aporta entradas previas hasta las páginas visitadas. No se encontró una réplica municipal del tablón alojada por la Diputación.
- El [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/) publica anuncios municipales que conviene consultar como referencia. Es el boletín provincial general, no un espejo dedicado al tablón de Navaconcejo, por lo que queda fuera de esta captura. También queda fuera el servicio independiente de contratación.

## Planeamiento (salida de proyectos independiente)

- Fuente: [Registro Administrativo de Instrumentos de Planeamiento Urbanístico y Ordenación Territorial de SITEX](https://sitex.juntaex.es/SITEX/ptofiguras/ripu), Junta de Extremadura. Sus fichas de detalle se enlazan desde el registro bajo `https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=...`.
- La tabla oficial contiene 13 instrumentos que incluyen Navaconcejo: un PGM vigente, instrumentos municipales anteriores no vigentes y el plan territorial vigente del Valle del Jerte que también incluye el municipio. El adaptador conserva referencia registral, municipios, estado y fecha del registro; no trata esa fecha como publicación del plan. Las fechas registrales visibles van de 2007-06-01 a 2021-10-25.
- La fuente acredita instrumentos de planeamiento, pero no es un feed de expedientes municipales, licencias, geometrías de proyectos ni todos los trámites urbanísticos. Por ello la salida `proyectos` es un inventario de planeamiento con `publication_ready: false`; no se infieren coordenadas ni fechas de publicación.

## Verificación y límites

- `python -m unittest municipio.test_navaconcejo`: 3 pruebas correctas. Cubren un aviso ajeno al urbanismo, lectura de una segunda página Wicket y el filtro de instrumentos SITEX por municipio.
- Captura en vivo ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: 46 avisos, completa. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- La captura representa los anuncios que la sede publica actualmente en su tablón; no reconstruye avisos retirados del tablón ni sustituye las publicaciones legales del BOP, DOE u otros diarios oficiales.
