# Investigación municipal: Alcolea del Río (41006)

## Fuentes oficiales consultadas

- Tablón actual Gestiona: <https://alcoleadelrio.sedelectronica.es/board/>. Fuente principal del aviso destacado en la sede electrónica municipal.
- Tablón público de la sede anterior, dedicado a Alcolea del Río: <https://sede.alcoleadelrio.es/tablon-1.0/do/entradaPublica?ine=41006>. La consulta pública devolvió una tabla municipal separada del tablón actual; se incluye su contenido en la unión.
- Página municipal específica del Plan Básico de Ordenación Municipal (PBOM): <https://www.alcoleadelrio.es/es/municipio/pbom/>.
- La sede también enlaza el BOP de Sevilla y contratación electrónica. El BOP provincial general y la plataforma de contratación separada no forman parte de esta captura municipal.

## Captura de anuncios

Lectura real del 2026-12-05 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. Resultado: `status=ok`, 6 filas, `truncated=false`; estado guardado en `evidence/anuncios_state.json`, filas en `evidence/anuncios.jsonl`. Todos los registros nuevos quedaron como `pendiente` para clasificación posterior.

| Fuente/listado | Páginas consultadas | Avisos | Fechas de publicación disponibles | Metadatos de origen |
|---|---:|---:|---|---|
| Gestiona actual | 1 | 4 | 2026-11-16, 2026-12-01 (2), 2026-12-02 | Título, expediente, procedimiento `Procedimiento Genérico`, categoría `Anuncios`, descripción y enlace de vista del documento |
| Tablón municipal anterior | 1 | 2 | 2025-01-10, 2025-02-05 | Referencia, extracto/asunto, fecha, caducidad 2027-02-10 y 2027-04-05, origen cuando se informa, URL de documento |

Se conservaron avisos no urbanísticos, entre ellos la citación de la Comunidad de Regantes, el acta y listas de la bolsa de ayuda a domicilio y el listado de candidatos a jurados. El lector Gestiona indicó fin de listado sin necesidad de pulsar «Mostrar más»; el listado anterior expuso dos filas de datos y no ofreció página adicional en la respuesta consultada. No se aplicaron filtros por tema, categoría o antigüedad.

El tablón antiguo no publica categoría o procedimiento en campos identificables; esos valores se dejan vacíos. `C.Publ.` y el código permanente se conservan como metadatos de tabla, sin interpretarlos como categoría. Las fechas en la captura son las que la fuente expresa y se normalizaron a `YYYY-MM-DD`.

## Planeamiento / proyectos

Se verificó una página oficial municipal dedicada al PBOM que enlaza dos documentos: “Consulta Pública previa PBOM” y “Providencia Alcaldía”. Se habilitó `proyectos` con cobertura limitada a los documentos listados en esa página; la captura local produjo 2 elementos sin fecha de publicación ni geometría, porque la página no acredita esos datos. La página describe el proceso de elaboración del PBOM; esto no acredita por sí mismo fechas de aprobación ni ejecución.

El PGOU adaptado vigente se describe en el documento oficial de consulta previa, pero no se identificó un catálogo municipal abierto más amplio de instrumentos de planeamiento. Enlaces útiles: <https://www.alcoleadelrio.es/export/sites/alcoleadelrio/.galleries/documentos-pbom/CONSULTA-PUBLICA-PREVIA-PBOM-ALCOLEA1.pdf> y <https://www.alcoleadelrio.es/export/sites/alcoleadelrio/.galleries/documentos-pbom/001_PROVIDENCIA-ALCALDIA-Impulso_F1.pdf>.

No se verificó un registro público municipal de licencias ni una fuente municipal de calendario. Por eso `licencias.enabled=false` y `schedule.enabled=false`; la geocodificación de coordenadas ausentes permanece desactivada.

## Validación

Con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alcolea_del_rio`: 3 pruebas correctas. Cubren un aviso no urbanístico del tablón anterior, lectura de dos páginas Gestiona y extracción determinista de los documentos PBOM.
