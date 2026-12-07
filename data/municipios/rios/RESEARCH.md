# Riós (32071): fontes e cobertura

## Anuncios e edictos municipais

O taboleiro principal é o da [Sede Electrónica do Concello de Riós](https://concelloderios.sedelectronica.gal/board). Tamén se consultan os arquivos públicos da web municipal: [Bandos](https://concelloderios.gal/category/bandos-gl/) e [Edictos](https://concelloderios.gal/category/edictos-gl/). Son publicacións municipais; non se incorporan o BOP provincial xeral nin a plataforma xeral de contratación. A sede enlaza o perfil de contratante externo, pero non é un espello do taboleiro.

Na captura do 2026-12-06 visitáronse 72 páxinas: o taboleiro, as 7 páxinas do arquivo de Bandos, o arquivo de Edictos e as 63 páxinas individuais dos avisos arquivados. O taboleiro mostrou 1 anuncio; Bandos mostrou 63 entradas; Edictos mostrou a mensaxe oficial «Nada encontrado». A unión deduplicada deu 64 avisos e non houbo páxinas fallidas nin truncamento (`complete: true`). O arquivo de Bandos remata na páxina 7.

Os 64 avisos tiñan data explícita, entre 2019-05-30 e 2025-01-01. A categoría conservada foi `Anuncios` no taboleiro e `bandos` no arquivo. As páxinas individuais enriqueceron a descrición dispoñible e os documentos enlazados; hai 22 ligazóns a anexos e 24 descricións non baleiras no resultado. Os avisos sen descrición ou documento non se completaron por inferencia. Os IDs usan a identidade do aviso e o URL municipal. As datas non presentes no campo explícito do orixinal quedan baleiras.

Evidencia HTML gardada en `evidence/`: 72 páxinas distintas (9 listaxes e 63 páxinas de detalle); tamén se conservaron 9 copias das listaxes da primeira comprobación. A última lectura do pipeline escribiu `evidence/anuncios.jsonl` e `evidence/anuncios_state.json`; o estado contén 64 filas e `complete: true`. Os avisos novos permanecen como `pendiente` para clasificación compartida.

## Planeamento

A páxina municipal de [Urbanismo](https://concelloderios.gal/urbanismo/) enlaza o [inventario municipal oficial SIOTUGA](https://siotuga.xunta.gal/siotuga/urb?lang=es_ES). A ficha do INE 32071 identifica o Plan general de ordenación municipal de Riós, aprobado o 2001-11-30. Mantense a saída normal de proxectos separada da captura de anuncios e emítese esa ficha de planeamento co URL do inventario como fonte; non se inventan xeometrías nin modificacións adicionais.

Licenzas e calendario quedan desactivados: non se verificou un rexistro municipal público fiable para esas saídas. A captura inclúe todos os avisos accesibles nos listados identificados, sen filtros por tema ou data.
