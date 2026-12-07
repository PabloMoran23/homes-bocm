# Villanueva de Alcardete: fuentes municipales

Revisión y captura en vivo: 2026-12-06. Código INE `45192`, provincia Toledo,
comunidad autónoma `castilla-la-mancha`.

## Anuncios

El tablón oficial de la sede está en
<https://villanuevadealcardete.sedelectronica.es/board/>. Es una sede Gestiona;
el adaptador usa `municipio.gestiona_board.read_board` y no filtra por tema.
La lectura del 2026-12-06 devolvió 19 avisos en la página inicial, sin clics
«Mostrar más» y sin truncamiento.

La web municipal enlaza además un archivo explícito «Tablón de Anuncios»:
<https://villanuevadealcardete.es/tablon-de-anuncios/>. Se leyeron sus tres
páginas y los 49 enlaces a sus publicaciones. Para cubrir listas municipales
dedicadas que contienen publicaciones no etiquetadas en el Tablón, también se
recorrieron todos sus archivos públicos:

| Archivo municipal | Páginas | Publicaciones enlazadas |
| --- | ---: | ---: |
| [Tablón de Anuncios](https://villanuevadealcardete.es/tablon-de-anuncios/) | 3 | 49 |
| [Empleo y Formación](https://villanuevadealcardete.es/empleo-formacion/) | 14 | 237 |
| [Bandos](https://villanuevadealcardete.es/documentos/bandos/) | 2 | 32 |
| [Ordenanzas](https://villanuevadealcardete.es/documentos/ordenanzas/) | 2 | 19 |
| [Reglamentos y Estatutos](https://villanuevadealcardete.es/documentos/reglamentos-y-estatutos/) | 1 | 8 |
| [Urbanismo](https://villanuevadealcardete.es/urbanismo/) | 1 | 6 |

Las seis listas aportaron 351 referencias. Se visitaron las 23 páginas de
listado, las 326 publicaciones municipales únicas y los 19 detalles de la
sede, además de la página principal del tablón Gestiona. El lector unió y
deduplicó las fuentes, guardando 345 avisos con IDs únicos: 19 de la sede y
326 del sitio municipal. El estado del runner indica `complete: true`
(`truncated: false`). No hubo páginas fallidas, límites ni bucles.

Cada uno de los 345 registros tiene un título, una URL pública de fuente y una
fecha de publicación visible, normalizada a ISO; el intervalo documentado va
de `2010-12-17` a `2026-12-04`. Los 19 avisos Gestiona incluyen expediente y
procedimiento y categoría. Los archivos web aportan la categoría publicada en
326 registros. Se conserva texto descriptivo en los 345 avisos y 386 enlaces a
adjuntos en 327 avisos. El pipeline marca todos como `pendiente` para
clasificación posterior.

El archivo de la sede solo expone sus avisos vigentes en `/board/`; no se halló
un archivo histórico propio de la sede. Las páginas históricas municipales
anteriores sí están recogidas en los archivos web indicados.

No se incorporó el BOP general de Toledo porque no es un boletín dedicado al
municipio. Tampoco se incorporó el Perfil del Contratante/plataforma de
contratación como feed separado. Se puede consultar el
[Perfil del Contratante municipal](https://villanuevadealcardete.es/transparencia/perfil-del-contratante/)
como enlace útil; no se considera que su exclusión deje incompleto el tablón.
El menú administrativo de la sede ofrece el trámite «Subvenciones», pero no
se halló un archivo municipal autónomo de subvenciones: los anuncios de empleo,
ayudas y otras materias que sí están en los tablones y archivos anteriores se
capturan sin filtrar.

## Planeamiento y proyectos

La web municipal mantiene el archivo de [Urbanismo](https://villanuevadealcardete.es/urbanismo/)
y sus avisos publicados del Plan de Delimitación de Suelo Urbano. El registro
de proyectos conserva las dos publicaciones PDSU documentadas en esa lista:

- [Exposición del proyecto PDSU](https://villanuevadealcardete.es/exposicion-del-proyecto-de-plan-de-delimitacion-de-suelo-urbano-de-villanueva-de-alcardete-toledo/), fecha publicada `2026-02-27`.
- [Ampliación del plazo de alegaciones PDSU](https://villanuevadealcardete.es/ampliacion-de-plazo-presentacion-de-alegaciones-pdsu-de-villanueva-de-alcardete/), fecha publicada `2026-05-21`, con PDF municipal enlazado desde la publicación.

El aviso original señala la documentación del proyecto y la evaluación
ambiental estratégica en el
[expediente público de la sede](https://villanuevadealcardete.sedelectronica.es/transparency/d4207c10-8d7e-4f35-92b2-52b32b303f79/).
Las fuentes verificadas no vinculan geometría de parcelas/proyecto; los
registros no inventan coordenadas y mantienen `publication_ready: false`.

No se verificó un registro público de licencias concedidas (`licencias.enabled:
false`). No se encontró una programación municipal fiable (`schedule.enabled:
false`). `geocode.jitter_missing` permanece `false`.

## Evidencia local

La captura de anuncios se ejecutó mediante `municipio.anuncios_runner.update`
con `manifest._output_dir` en `evidence/`. Allí quedan `anuncios.jsonl`,
`anuncios_state.json`, la respuesta del tablón de la sede, las 23 páginas de
archivos y las 326 páginas de detalle consultadas. También se conserva el
inventario de proyectos generado desde el archivo Urbanismo.
