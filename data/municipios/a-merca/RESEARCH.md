# A Merca — investigación de fuentes

## Tablón municipal

El sitio oficial del [Concello de A Merca](https://www.amerca.gal/) enlaza la sede electrónica y el portal de transparencia. La sede identifica el **Taboleiro de anuncios** en [https://amerca.sedelectronica.gal/board/](https://amerca.sedelectronica.gal/board/). Es una sede Gestiona (`amerca.sedelectronica.gal`), así que el manifest activa `anuncios.enabled: true`, fija esa URL oficial y usa `municipio.gestiona_board.read_board`.

La lectura pública ejecutada el 6 de diciembre de 2026 recibió HTTP 200 y recorrió el botón «Máis» una vez. Devolvió **10 anuncios, sin truncamiento** (`complete: true`). El HTML inicial expone búsqueda y «Máis»; no presenta control, enlace ni lista de archivo histórico separado. La lista cargada incluye anuncios con fechas desde 2025-01-02 hasta 2026-12-02. El lector conserva todos los registros del tablón sin filtrar por tema, incluidas publicaciones de empleo, bandos y órganos de gobierno. Se preservan categoría, procedimiento, expediente, título, descripción, fecha de publicación e URL individual del documento cuando la sede los ofrece; no apareció fecha de fin en estas filas. Los tres documentos del expediente `155/2025` son registros distintos, con UUID de documento distintos, y se conservan por separado.

Resumen de los 10 registros capturados:

| Categoría publicada | Registros | Procedimientos publicados |
| --- | ---: | --- |
| Órganos de goberno | 1 | Convocatoria de A Xunta de Goberno Local |
| Anuncios | 6 | Certificados ou Informes sobre Subvencións (3); Procedemento Xenérico (1); Seleccións de Persoal e Provisións de Postos (1); Certificados ou Informes (1) |
| Bandos | 1 | Eleccións |
| Emprego Público | 2 | Planificación e Ordenación de Persoal (2) |

No se encontró una lista municipal adicional de anuncios distinta del tablón Gestiona ni una réplica municipal archivada. El [portal de transparencia de urbanismo](https://amerca.sedelectronica.gal/transparency/d5c20452-d894-42ee-aece-481d1abd71f5/) publica documentación del planeamiento, no otro tablón de anuncios. El [BOP de Ourense](https://bop.depourense.es/) y el [Perfil do Contratante](https://www.amerca.gal/perfil-do-contratante/) son enlaces oficiales útiles, pero el BOP general y la contratación independiente no son el tablón municipal ni un archivo dedicado a este municipio; no se mezclan en la captura. La portada municipal y su sección [Novas](https://www.amerca.gal/novas/) son actualidad institucional, no una lista oficial de anuncios.

## Planeamiento y proyectos

El inventario oficial de la Xunta [SIOTUGA — planeamiento urbanístico](https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES) incluye la fila INE `32047`: Plan xeral de ordenación municipal, aprobación `2003-06-30`, estado «Planeamento xeral non adaptado á LOUG». Se conserva ese instrumento verificado como salida normal de proyectos, separado del tablón. El portal de transparencia municipal enlaza además documentos del PXOM; el [visor SIOTUGA](https://siotuga.xunta.gal/siotuga/carto) permite consultar la cartografía. No se asignan coordenadas ni geometría porque no se verificó una geometría de proyecto municipal. Esta cobertura documenta el instrumento vigente y no constituye un inventario de obras o actuaciones municipales.

## Captura y evidencia

- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: captura real mediante `municipio.anuncios_runner.update`; 10 filas, 1 clic, completa.
- `evidence/a-merca-board.html`: página inicial del tablón preservada durante la investigación.
- `evidence/a-merca-siotuga-urbanismo.html` y `evidence/proyectos.jsonl`: inventario oficial y registro de planeamiento capturado.
- `evidence/a-merca-siotuga-inventario.html` y `evidence/a-merca-planning-transparency.html`: páginas públicas revisadas como evidencia adicional del inventario y los documentos del PXOM.

Las URLs solicitadas y los enlaces de documentos son HTTP(S) absolutos; las fechas se normalizan a ISO `YYYY-MM-DD` cuando la fuente las publica. El lector compartido declara la lectura completa porque la respuesta AJAX final quitó el botón «Máis»; no se observó un límite ni un fallo de página. Licencias y calendario quedan desactivados; `geocode.jitter_missing` queda en `false`.
