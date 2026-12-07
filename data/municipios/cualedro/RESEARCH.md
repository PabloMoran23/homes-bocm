# Cualedro: fontes oficiais e cobertura

## Anuncios

- Fonte principal e taboleiro municipal oficial: [Taboleiro de anuncios da sede electrónica](https://cualedro.sedelectronica.es/board/). A ligazón desde a web municipal identifica esta sede como o taboleiro. É unha sede Gestiona (`cualedro.sedelectronica.es`), polo que o manifest activa o lector compartido en vez dun parser local.
- Páxina de entrada da sede: [Inicio](https://cualedro.sedelectronica.es/info.0). Mostra os tres avisos máis recentes do taboleiro; coinciden cos tres primeiros rexistros da páxina completa do taboleiro. Non se contabilizan dúas veces.
- A lectura en directo do 2026-12-06 visitou 1 páxina de taboleiro e non atopou control «Mostrar máis». Devolveu 6 anuncios, 0 clics, `truncated=false` e `complete=true`. Non se aplicaron filtros por categoría, tema ou data. Hai seis anuncios expostos: dous de adxudicación, un padrón tributario da auga e tres edictos/procedementos xenéricos. O expediente, a categoría e o procedemento orixinais están presentes nos datos da sede. As datas de publicación explícitas son 2026-11-26 (2), 2026-11-24 (1), 2026-11-18 (2) e 2026-11-11 (1); non se asignaron datas de fin que a fonte non mostra.
- A captura persistida en `evidence/anuncios.jsonl` contén os seis rexistros e `evidence/anuncios_state.json` confirma a lectura completa.

## Planeamento

- A Xunta ofrece o [Inventario municipal SIOTUGA](https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=32028). A consulta oficial enumera planeamento xeral e de desenvolvemento, histórico e delimitacións; o lector consulta as catro clases que expón a aplicación (`idclase=14, 13, 16, 18`) e segue cada resultado ata os compoñentes documentais. Na lectura en directo visitouse a páxina do inventario, consultáronse os catro endpoints de clase e abriuse 1 ficha detallada (6 solicitudes en total).
- A lectura en directo atopou 1 rexistro: **Plan Xeral de Ordenación Municipal**, aprobado o 2010-11-22, publicado no DOG o 2010-12-02 e no BOP o 2011-01-07. A ficha ofrece 1.122 ligazóns a compoñentes/documentos. Non hai xeometría de expediente verificada. O rexistro queda con `publication_ready=false`.
- O [índice urbanístico SIOTUGA](https://siotuga.xunta.gal/siotuga/urb) confirma o código INE 32028, Cualedro, e o PXOM coa data de aprobación 2010-11-22. Esta é unha fonte de planeamento verificada, polo que `proyectos.enabled=true`.

## Outras páxinas oficiais consultadas

- A web municipal describe unha sección de «avisos, bandos e noticias» en [Servizos](https://www.cualedro.gal/servizos/) e presenta noticias na [portada](https://www.cualedro.gal/). Non se identificou unha lista separada de anuncios oficiais distinta do taboleiro da sede; as rutas da web e os posibles feeds (`/feed/`, `/wp-json/wp/v2/posts`) devolveron HTTP 503 durante a comprobación directa. A sede accesible é a alternativa oficial verificada para os avisos formais. A captura automática segue o taboleiro, non as novas xerais do sitio.
- A [Hemeroteca de Cualedro](https://hemeroteca.cualedro.gal/) está accesible, pero é un fondo histórico en catalogación: a páxina consultada enumeraba 48 recortes/documentos dos anos 2000–2009, incluíndo prensa xeral. Non é un arquivo do taboleiro nin unha gaceta de actos municipais. O [Boletín de información municipal](https://www.cualedro.gal/boletins-municipais/) identifícase como revista municipal histórica e lista catro números de 2008–2010; non é un boletín de anuncios oficiais.
- O [Perfil do contratante municipal](https://www.cualedro.gal/perfil-do-contratante/) remite á Plataforma de Contratación do Sector Público. É un servizo de contratación independente, non unha réplica do taboleiro. O [BOP de Ourense](https://bop.depourense.es/) é un boletín provincial xeral. Ningunha destas fontes se contabiliza como parte do taboleiro municipal; cando un anuncio de contratación tamén aparece no taboleiro da sede, si queda capturado alí.

## Validación

- `python -m unittest municipio.test_cualedro`: 3 probas correctas. Inclúen un aviso non urbanístico, percorrido de dúas páxinas simulado no formato de paginación Gestiona e datas/ligazóns explícitas de SIOTUGA.
- A captura de planeamento de comprobación escribiuse en `evidence/proyectos.jsonl` (1 rexistro, 1.122 documentos enlazados). A captura en directo do taboleiro non está bloqueada.
