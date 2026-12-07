# Macotera — INE 37174

Verificación y captura en vivo: 2026-12-07 (hora Europe/Madrid).

## Tablón municipal

- [Tablón de anuncios de la sede electrónica](https://macotera.sedelectronica.es/board/): fuente Gestiona oficial. HTTP 200. La portada de la sede redirigió en bucle desde esta ejecución, pero la URL directa del tablón respondió correctamente.
- El lector compartido Gestiona recorrió la página inicial; no encontró control «Mostrar más» ni una página siguiente (`clicks: 0`, `truncated: false`). Resultado: **1 anuncio**, captura completa del listado público actual.
- Registro: «Listado definitivo candidatos a tribunal del jurado», expediente `257/2024`, procedimiento `Certificados o Informes`, categoría original `Anuncios`, descripción «Listado definitivos de candidatos en la provincia de Salamanca a Tribunal del jurado», publicado **2024-12-17**. El enlace oficial abre el documento de vista previa: https://macotera.sedelectronica.es/preview-document/6592606b-6b94-4f11-8bfc-53da9fc5d4ac . El pipeline lo deja como `pendiente`.
- [Página municipal llamada Tablón de anuncios](https://macotera.es/tablon-de-anuncios/): HTTP 200; contiene una explicación del tablón físico, pero no lista publicaciones, páginas, fechas ni adjuntos. No expone un archivo navegable. Se registra como página informativa sin entradas legibles, no como fuente de avisos adicional.
- No se observó en la sede un archivo histórico del tablón. La captura representa los avisos visibles actualmente en el listado Gestiona y no reconstruye anuncios retirados.

## Planeamiento (salida de proyectos separada)

La web municipal enlaza Urbanismo al [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León, consulta de Macotera](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=37&municipio=174). HTTP 200; el archivo confirma el nombre del municipio y el código INE 37174. La consulta visitada devuelve tres documentos en una página, con `Mostrar históricos` desmarcado. Se conservaron los títulos, códigos originales y las fechas explícitas de publicación y acuerdo:

| Documento | Publicación | Acuerdo | ID documental |
| --- | --- | --- | --- |
| NORMAS URBANÍSTICAS MUNICIPALES (PU / NUM) | 2007-11-19 | 2007-07-31 | 290799 |
| MODIFICACIÓN PUNTUAL Nº 5 DE LAS NUM. Supresión de calles entre calle Honda, calle San Isidro y carretera SA-113. Hacer una única manzana de las cuatro actuales. (PU / NUM) | 2013-11-19 | 2013-07-25 | 290013 |
| PLAN PARCIAL DEL SECTOR INDUSTRIAL UR-2 (PU / PPI) | 2010-10-06 | 2010-08-02 | 295542 |

Los documentos y listados oficiales de ficheros están enlazados desde cada registro: https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=290799 , https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=290013 y https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=295542 . Se mantienen como registros de planeamiento; no se infieren vigencia, obras, licencias ni geometría. No se halló geometría asociada a estos identificadores, por lo que `publication_ready` queda en false y las coordenadas vacías.

## Alcance, fuentes auxiliares y límites

- La web municipal también enlaza el [Perfil del contratante](https://macotera.es/perfil-del-contratante/) y el [BOCYL](https://bocyl.jcyl.es/). Se mencionan como accesos útiles; los servicios generales de contratación y el boletín autonómico no se incorporan al tablón municipal. La consulta específica de planeamiento de JCyL sí se conserva como salida de proyectos.
- No se encontró una página pública municipal de licencias concedidas; licencias se desactivan. No se configura actualización programada. `geocode.jitter_missing` queda false.
- La evidencia generada por el runner está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; los tres proyectos están en `evidence/proyectos.jsonl`. El estado del tablón indica `complete: true`, un registro y cero clics de paginación.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_macotera`: **3 pruebas correctas**. Comprueba inclusión de un aviso no urbanístico, recorrido de dos páginas con el lector Gestiona compartido y conservación de fechas/identificador/documentos del archivo de planeamiento.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 1 aviso, `truncated: false`.
- Captura en vivo de proyectos con el adaptador: `status: ok`, 3 registros de planeamiento de Macotera.
