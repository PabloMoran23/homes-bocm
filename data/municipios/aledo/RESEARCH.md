# Aledo — INE 30006

## Fuentes oficiales y alcance

Verificado en vivo el 2026-12-06. La captura municipal reúne los dos listados
oficiales que exponen anuncios:

- [Tablón de Edictos eXperta](https://sede.aledo.regiondemurcia.es/web/tablonEdictos.do?entidad=30006&idioma=1&opcion=0).
  Se abrió la página y se envió el formulario con fecha, tipo, procedencia,
  descripción y referencia vacíos. La pantalla inicia con un intervalo de 90 días;
  vaciarlo es necesario para leer las entradas antiguas. La respuesta pública
  renderiza los registros en JavaScript y permite abrir cada documento con
  `opcion=6&idDoc=...`. Se extrajeron **24 anuncios**, desde 2020-02-26 hasta
  2024-12-05. La vista no expuso enlaces de paginación ni un selector de archivo
  histórico. No se restringió por tema ni se aplicó fecha mínima.
- [Tablón municipal y archivo](https://www.aledo.es/tablon_anuncios.php). La página
  indica explícitamente **Página 1 de 1**. Se extrajeron **10 entradas** y sus
  **80 documentos** enlazados. Una entrada tiene fecha explícita en el título,
  2021-02-16; las otras no reciben fecha inferida. Incluye anuncios de empleo,
  vivienda, ayudas y otros asuntos, además de publicaciones de proyectos
  municipales; se conservan todas las entradas sin filtro temático.

Resultado del lector conjunto: **34 registros**, 104 adjuntos enlazados; captura
`complete: true`, sin páginas fallidas ni bucles. La identificación eXperta usa
el ID de registro de la sede; la del archivo municipal usa la primera URL
documental estable y, si falta, un hash del título/fecha. `anuncios.jsonl` y
`anuncios_state.json` de la ejecución están preservados en `evidence/`.

### Metadatos de origen

El tablón eXperta aporta fecha de publicación (19 valores distintos: 2020-02-26,
2021-12-01, 2021-12-16, 2021-12-27, 2023-09-15, 2023-09-21, 2023-12-26,
2024-04-11, 2024-04-15, 2024-04-16, 2024-04-22, 2024-04-25, 2024-05-02,
2024-05-03, 2024-05-07, 2024-05-08, 2024-05-14 y 2024-12-05), `Procedencia`,
número de boletín cuando existe, expediente y enlaces/títulos de documentos. Se
conserva el vector de campos original completo en `raw_campos`. La consulta ofrece filtro de tipo «Anuncio» o
«Edicto», pero el listado devuelto no expone ese valor por entrada; tampoco hay un
campo individual de procedimiento. No se inventan categoría ni procedimiento.
El archivo de la web aporta título, texto descriptivo y documentos; no muestra
clasificación sistemática.

El archivo municipal y el tablón eXperta son dos listados de la misma autoridad.
Se deduplican por título/fecha/expediente normalizados; los registros que tienen
identidades documentales distintas permanecen en la unión para no retirar avisos
que solo aparecen en uno de los espejos.

El **Boletín Oficial de la Región de Murcia** ([BORM](https://www.borm.es/)) es un
boletín general regional, no un archivo municipal dedicado; no se incorpora como
un tercer feed. Sus documentos enlazados desde los tablones municipales sí se
conservan como adjuntos. El [Perfil del contratante municipal](https://www.aledo.es/perfil_contratante.php)
es un acceso útil a contratación, pero la plataforma de contratación separada no
forma parte de esta captura del tablón. Estas fuentes no se consideran una
omisión de los dos tablones municipales.

## Planeamiento / proyectos

[Urbanismo e Infraestructuras públicas](https://www.aledo.es/urbanismo.html)
identifica la **Aprobación provisional del Plan General Municipal de Ordenación
de Aledo** y enlaza las dos hojas oficiales de cartografía: ordenación
pormenorizada y ordenación estructural. Se registra un instrumento de
planeamiento con ambos documentos. La página no acredita fecha de aprobación
definitiva ni expediente de una actuación concreta; esos campos quedan vacíos.
Aunque hay cartografía PDF, no se verificó geometría vectorial vinculada al
instrumento, por lo que `publication_ready` es falso y no se inventan
coordenadas. `proyectos.enabled: true` conserva esta fuente de planeamiento.

No se verificó un registro público fiable de licencias concedidas:
`licencias.enabled: false`. `schedule.enabled: false` y
`geocode.jitter_missing: false`.

## Validación y evidencia

- `python -m unittest municipio.test_aledo`: **4 pruebas correctas**, incluidas
  una convocatoria de empleo (no urbanismo), recorrido de un archivo simulado de
  dos páginas, fechas/adjuntos, filtros vacíos y ausencia de fechas/coords
  inventadas.
- `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`:
  **34 filas**, 2 páginas/listados de captura (24 eXperta y página 1 de 1 del
  archivo municipal), 104 adjuntos, `truncated: false`.
- `AledoAyuntamientoAdapter.backfill_proyectos` en local: **1 instrumento**, 2
  enlaces cartográficos oficiales y ningún valor de fecha o coordenada inferido.

La cobertura es la de todas las entradas expuestas por esos dos listados
accesibles en la fecha de captura. eXperta no presenta control de paginación o un
archivo separado en su vista pública; no se afirma que la sede ofrezca otro
histórico no enlazado desde allí.
