# Pol — INE 27046

Investigación de fuentes y captura en vivo: 6 de diciembre de 2026.

## Anuncios municipales

La sede oficial enlazada desde el [sitio municipal](http://www.concellopol.es/portal_localweb/p_78_principal_ayto_pol.jsp?codResi=15&language=gl) es [https://concellopol.sedelectronica.gal/board](https://concellopol.sedelectronica.gal/board). La sede identifica al Concello de Pol y el sitio municipal enlaza además con su portal de transparencia. No es una sede Gestiona `sedelectronica.es`, por lo que `anuncios.lector: adapter` usa el lector específico.

El [mapa oficial del sitio](https://concellopol.sedelectronica.gal/sitemap.0) descubre el tablón general y sus ocho listas: [Anuncios](https://concellopol.sedelectronica.gal/board/975040b6-f59b-11de-b600-00237da12c6a), [Axudas e Subvencións](https://concellopol.sedelectronica.gal/board/975b37c8-f59b-11de-b600-00237da12c6a), [Bandos](https://concellopol.sedelectronica.gal/board/974e6d5e-f59b-11de-b600-00237da12c6a), [Emprego Público](https://concellopol.sedelectronica.gal/board/9753e838-f59b-11de-b600-00237da12c6a), [Ordenanzas e regulamentos](https://concellopol.sedelectronica.gal/board/97521486-f59b-11de-b600-00237da12c6a), [Órganos de goberno](https://concellopol.sedelectronica.gal/board/9755bc62-f59b-11de-b600-00237da12c6a), [Orzamento](https://concellopol.sedelectronica.gal/board/97579028-f59b-11de-b600-00237da12c6a) e [Urbanismo](https://concellopol.sedelectronica.gal/board/975963e4-f59b-11de-b600-00237da12c6a). O crawler consulta as nove listas, conserva o catálogo orixinal e une por UUID do documento. O sitio ofrece “Máis” mediante AJAX Wicket no tablón principal. A captura seguiu as dúas respostas AJAX ata o final. Nas páxinas e mapa público revisados non aparece unha opción separada de arquivo histórico; captúranse todos os elementos actualmente expostos. As listas baleiras devolveron a táboa oficial `emptyTable`.

Captura real mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: **21 avisos únicos**, `clicks: 3`, `truncated: false`, `complete: true`. Visitáronse 9 primeiras páxinas das listas e 3 páxinas AJAX (12 respostas en total). O listado xeral devolveu 21 elementos en tres páxinas; as vistas por categoría devolveron 12 Anuncios, 1 Axudas e Subvencións, 8 Emprego Público e cero nos outros cinco listados. A unión deduplicada mantén 21 avisos. As categorías presentes non se usan como filtro.

Datas de publicación que a fonte mostra, convertidas a ISO: 2024-12-27, 2025-09-18, 2026-02-20, 2026-06-02, 2026-06-18, 2026-10-23, 2026-11-09, 2026-11-10, 2026-11-13, 2026-11-17, 2026-11-19 e 2026-12-01. Nos 21 rexistros a fonte expón categoría, procedemento, expediente, descrición, data e UUID do documento. O ID estable leva o hash de identidade da sede e documento; a URL e o enlace documental apuntan á vista oficial `preview-document`. Non se inventan datas de fin nin campos que non amosa a fila.

A evidencia da captura local queda en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/coverage.json` e `evidence/source_pages/` (respostas públicas HTML/AJAX e mapa do sitio).

O [BOP xeral da Deputación de Lugo](https://www.deputacionlugo.gal/es/boletin-oficial-da-provincia-de-lugo/bop) ofrece consulta por edición e texto. É unha fonte provincial xeral, non unha réplica dedicada do taboleiro municipal; por iso queda fóra deste lector. A sede municipal xa publica os seus documentos e ligazóns de orixe cando os hai. O perfil do contratante tamén é un servizo independente e non se incorpora ao taboleiro.

## Planeamento

Mantense saída normal de proxectos mediante o inventario oficial da Xunta, [SIOTUGA — Urbanismo](https://siotuga.xunta.gal/siotuga/urb?lang=es_ES). A fila INE 27046 indica “Delimitación de suelo urbano”, aprobación definitiva 1980-07-01 e estado “Sin planeamiento general”; enlaza a documentación pública [Proxecto de delimitación do solo urbano](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/POL/documents/0687no001.pdf). O adaptador captura ese rexistro como planeamento xeral e non afirma xeometría. Proba de captura local: `evidence/proyectos.jsonl`.

A sede inclúe unha lista de Urbanismo baleira na captura. SIOTUGA é unha fonte distinta e comprobable do instrumento de planeamento vixente; por iso `proyectos.enabled: true`. Non se verificou rexistro público fiable de licenzas: `licencias.enabled: false`. Non hai programación municipal publicada verificada, así que `schedule.enabled: false`. A xeocodificación de datos sen coordenadas queda sen desprazamento (`geocode.jitter_missing: false`).

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pol`: 3 probas correctas; inclúen unha convocatoria de emprego (non urbanística), parseo de campos/ISO e navegación dunha segunda páxina Wicket.
- Captura en vivo mediante `municipio.anuncios_runner.update`: 21 filas, tablón accesible, sen truncamento.
- Captura SIOTUGA do feed de planeamento: 1 fila.

Non se identificaron fallos ou páxinas inaccesibles nas listas oficiais consultadas.
