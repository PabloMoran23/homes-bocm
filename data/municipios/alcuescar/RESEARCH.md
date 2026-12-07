# Alcuéscar — INE 10010

Verificación y captura real: 2026-12-06.

## Anuncios oficiales

Se consultaron dos fuentes municipales oficiales:

- Tablón de exposición de la sede electrónica Gestiona: <https://alcuescar.sedelectronica.es/board/>. El lector compartido recorrió la primera página y cuatro cargas «Mostrar más» (cinco páginas en total). La lectura aportó 41 registros, incluidos empleo público, subvenciones, anuncios, órganos de gobierno y otras categorías. De los registros de sede, 41 conservaban categoría, procedimiento y expediente originales; no se añadió fecha de fin porque la fuente no la mostró.
- Tablón y archivo del sitio municipal: <https://www.alcuescar.es/tablon-de-anuncios>. El formulario oficial permite buscar por fechas y cada resultado conduce a una ficha municipal. Se recorrieron 177 intervalos entre 1900-01-01 y 2026-12-06, subdividiendo los intervalos que llegaban al límite de 100. Se visitaron 1.371 fichas de anuncio y se incorporaron todos los resultados recuperados, sin filtrar por materia. Se conservaron 1.046 enlaces oficiales a documentos en 1.043 registros.

La captura de `anuncios_runner.update` escribió 1.412 registros con clasificación pendiente: 1.371 procedentes solo del tablón municipal web, 40 exclusivos de Gestiona y 1 registro presentado en ambas fuentes. Todos tienen título, URL municipal y fecha publicada explícita. Las fechas cubren 2008-05-21 a 2026-12-04. `expediente`, `categoria` y `procedimiento` se conservan cuando están expuestos por Gestiona; las fichas del archivo web aportan la descripción visible y los enlaces de documentos disponibles. No se asignaron fechas no acreditadas.

## Cobertura parcial del archivo

El portal limita cada respuesta a 100 resultados. La subdivisión llegó a intervalos de un día, pero dos respuestas siguieron devolviendo exactamente el límite: **2020-12-04** y **2021-01-07**. Esos días pueden tener resultados adicionales no expuestos en la respuesta. Por ello `anuncios_state.json` declara `complete: false` y el lector devuelve `truncated: true`; se mantienen los resultados obtenidos para evitar retirar capturas anteriores.

La carpeta `evidence/` contiene `anuncios.jsonl`, `anuncios_state.json`, las páginas consultadas y `source_pages.jsonl`, que asocia cada URL fuente con su copia HTML. El tablón Gestiona devolvió resultados y no presentó fallos de página. Los 1.371 enlaces de ficha consultados respondieron; se conservaron los documentos que esas fichas enlazaban.

La web municipal también enlaza el PGOU y páginas de actuaciones urbanísticas, pero las páginas revisadas no contienen un inventario verificable de expedientes/proyectos. Por ello `proyectos.enabled: false`. Licencias y calendario también quedan desactivados, y no se generan coordenadas. El tablón municipal incluye algunos avisos cuya ficha enlaza el PDF concreto del BOP de Cáceres; no se ingesta el BOP provincial general ni el perfil/plataforma de contratación independiente.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alcuescar` — correcto (2 pruebas). Cubre un aviso de empleo público no urbanístico, la conversión de fecha, ID estable y la subdivisión de un resultado de 100 filas en intervalos más pequeños.

La captura en vivo se ejecutó con `manifest._output_dir` apuntando a `evidence/`: 1.412 filas, 181 solicitudes/pulsaciones reportadas en el estado y `complete: false` por los dos días al límite.
