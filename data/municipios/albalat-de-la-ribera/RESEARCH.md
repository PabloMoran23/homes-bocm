# Albalat de la Ribera: research de anuncios y planeamiento

Fecha de verificación y captura: 2026-12-05 (UTC). Se usó acceso HTTP público
de solo lectura. Las respuestas HTML y la captura JSONL/estado se conservaron
en `evidence/`.

## Fuentes de anuncios

| Fuente oficial | URL | Lectura verificada | Captura |
|---|---|---|---|
| Tablón de anuncios de la sede electrónica municipal (Gestiona) | <https://albalatdelaribera.sedelectronica.es/board/> | HTTP 200; una página devuelta, 8 filas y ningún control «Mostrar más» en esta lectura. No se encontró enlace a un archivo histórico del tablón. | 8 anuncios, 0 clics, sin truncamiento. |
| Avisos del sitio web municipal | <https://www.albalatdelaribera.es/va> | HTTP 200; la portada expone dos enlaces de aviso y ambos se siguieron a su página de detalle. No se encontró una página de archivo o paginación de Avisos. | 2 avisos, sin fechas explícitas de publicación. |

La lectura combina ambas fuentes y deduplica por ID estable. El tablón Gestiona
incluye sus documentos de vista previa y ofrece fecha de publicación, expediente,
procedimiento, categoría y descripción en la tabla. No se asigna fecha de fin
porque no aparece explícita. Los dos avisos web conservan su página fuente,
categoría y enlaces a adjuntos; sus páginas no dan fecha de publicación explícita.

### Registros del tablón Gestiona

| Fecha publicada | Título | Expediente | Procedimiento / categoría |
|---|---|---|---|
| 2026-12-04 | Acta - Relació complementària | 586/2024 | Seleccions de Personal i Provisions de Llocs de treball / Ocupació pública |
| 2026-12-04 | Anunci de la convocatòria | PLN/2026/8 | Convocatòria de El Ple / Anuncis |
| 2026-12-01 | DECRET 2026-1311 [Decret relació complementaria] | 586/2024 | Seleccions de Personal i Provisions de Llocs de treball / Ocupació pública |
| 2026-11-25 | 20261124_ALFREDO SEGURA CLIMENT | 1409/2026 | Procediment Genèric / Edictes |
| 2026-11-25 | DECRET 2026-1292 [Decret nomenament] | 586/2024 | Seleccions de Personal i Provisions de Llocs de treball / Ocupació pública |
| 2026-11-23 | 5. Edicte Tauler d'Anuncis | 1445/2026 | Concessió de Subvencions / Ajudes i Subvencions |
| 2026-11-16 | 08 Edicte exposició pública ap. inicial | 1575/2026 | Modificacions Pressupostàries / Pressupost |
| 2026-06-23 | DECRET 2026-0808 [Constitució borsa] | 323/2025 | Seleccions de Personal i Provisions de Llocs de treball / Anuncis |

### Avisos de la portada municipal

- [Modificació de l'ordenança sobre la protecció, tinença i venda d'animals](https://www.albalatdelaribera.es/va/noticia-aviso-pagina/modificacio-lordenanca-sobre-proteccio-tinenca-venda-danimals): descripción de consulta pública y dos adjuntos PDF. No se interpretó la fecha de la sesión plenaria incluida en el texto como fecha de publicación.
- [Cens d'animals de companyia - formulari](https://www.albalatdelaribera.es/va/aviso-pagina/cens-danimals-companyia-formulari): un formulario PDF adjunto; sin fecha explícita.

La prueba de regresión simula una respuesta paginada Gestiona e incluye tanto
una convocatoria de empleo como un aviso no urbanístico. Verifica que el lector
pulsa «Mostrar más», entrega las dos filas e IDs distintos.

## Otras fuentes y límites

- La sede enlaza el [Perfil de contractant](https://contrataciondelestado.es/wps/portal/perfilcontratante), que es el servicio independiente de contratación pública y queda fuera de esta captura.
- El [BOP de la Diputació de València](https://bop.dival.es/) es el boletín provincial general. No se encontró un tablón municipal dedicado ni un archivo de ediciones exclusivo de Albalat, por lo que no se incorpora como feed separado.
- La página municipal de [Urbanisme](https://www.albalatdelaribera.es/va/pagina/urbanisme) publica las Normes subsidiàries de planejament de 1992, pero no ofrece un feed o inventario verificable de proyectos urbanísticos. Por ello `proyectos.enabled` queda en `false`; los anuncios de planeamiento que aparezcan en las fuentes capturadas sí se conservan sin filtros. La página menciona un PDF de las normas: <https://www.albalatdelaribera.es/sites/www.albalatdelaribera.es/files/nnss.pdf>.
- No se verificó un registro público de licencias concedidas; `licencias.enabled` queda en `false`.
- La captura representa las páginas y anuncios expuestos públicamente en la fecha indicada. No se encontró un archivo histórico del tablón Gestiona ni un archivo/paginador de Avisos en la web municipal; no se atribuyen avisos históricos adicionales a estas listas.

## Evidencia local

- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: salida de
  `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a
  `evidence/`; estado completo, 10 filas, 0 clics Gestiona.
- `evidence/source-pages/`: instantáneas de la portada del tablón, portada web,
  dos páginas de Avisos y página de Urbanisme.
