# O Pereiro de Aguiar — fontes e cobertura

## Tablóns e publicacións oficiais

- **Taboleiro da sede electrónica Xestióna esPúblico:** <https://concellopereiro.sedelectronica.gal/board/>. O taboleiro responde e a lectura compartida Gestiona completa a paginación Wicket. A ruta de inicio `https://concellopereiro.sedelectronica.gal/info.0` redirixiu repetidamente a si mesma durante a comprobación, polo que se usa a ruta directa e oficial do taboleiro.
- **Arquivo municipal dedicado de resolucións e avisos:** <https://pereiro.gal/resolucions-e-avisos/>. A web municipal mostra aquí o arquivo de publicacións da categoría de resolucións e avisos. A páxina devolveu 224 entradas; o reconto coincide coa categoría oficial `resoluciones-bandos` da API pública de WordPress (<https://pereiro.gal/wp-json/wp/v2/categories?slug=resoluciones-bandos>). A API de publicacións devolve o contido completo e os anexos en cinco páxinas de 50 entradas ou menos. A captura une este arquivo co taboleiro e conserva categorías, ligazóns aos avisos, descricións e ligazóns a documentos cando existen.
- A portada municipal (<https://pereiro.gal/>) e a sección específica de resolucións e avisos apuntan á mesma publicación municipal; non se tratou a portada de noticias xerais nin as noticias doutras áreas como un segundo tablón.
- O BOP de Ourense é unha publicación provincial xeral e o perfil de contratación é un servizo independente; non se incorporan como fontes. Os avisos municipais que o taboleiro publica tamén se capturan desde as fontes municipais anteriores.

## Captura en directo

Executouse `municipio.anuncios_runner.update` co `manifest._output_dir` apuntando a `evidence/`. O resultado foi `status: ok`, `complete: true`, `truncated: false` e 245 rexistros pendentes de clasificación, con 245 IDs únicos.

Páxinas/respostas visitadas: 10 no total — a páxina inicial do taboleiro, dous XML de continuación Wicket, a páxina de arquivo municipal, a resposta de categoría da API e cinco páxinas de publicacións da API. O estado rexistrou 9 visitas posteriores á inicial. As respostas públicas conserváronse en `evidence/source-pages/`; a saída estruturada e o estado están en `evidence/anuncios.jsonl` e `evidence/anuncios_state.json`.

Os 245 rexistros teñen título, categoría, URL HTTPS e data publicada, con datas entre `2024-12-05` e `2026-12-04`. Hai descrición en 245, expediente en 85 e procedemento en 87. As publicacións da web municipal achegan 367 ligazóns de anexos en 211 rexistros; o taboleiro Gestiona ofrece ligazón ao documento de vista previa. Ningunha fonte documentou unha data de fin, polo que non se inventou ningunha. Non se observaron erros, límites nin páxinas fallidas nesta lectura.

## Planeamento, licenzas e tarefas

- SIOTUGA da Xunta (<https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES>) identifica o PXOM de O Pereiro de Aguiar, aprobado o `2000-05-13`, e permite consultar a documentación urbanística. É un inventario/documentación do planeamento vixente, non un fluxo municipal de novos proxectos ou expedientes. A páxina municipal de Urbanismo (<https://pereiro.gal/servizos/urbanismo/>) ofrece servizos, descargas e noticias de área, pero non un rexistro completo de proxectos. Por iso `proyectos.enabled` queda en `false`; mantense a referencia ao planeamento para investigación posterior, sen xerar proxectos incompletos a partir de noticias.
- Non se verificou un rexistro público fiable de licenzas concedidas: `licencias.enabled: false`.
- Non se verificou unha fonte municipal de calendario: `schedule.enabled: false`.
- `geocode.jitter_missing: false` para non inventar coordenadas.
