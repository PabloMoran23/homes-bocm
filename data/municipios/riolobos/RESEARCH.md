# Riolobos — INE 10155

Verificación de fuentes y captura en vivo: 2026-12-06.

## Tablón municipal: captura completa de la lista publicada

Fuente oficial: [Tablón de anuncios de la sede electrónica](https://riolobos.sedelectronica.es/board/), plataforma Gestiona de Riolobos. La portada oficial de la sede enlaza este tablón y enumera como publicaciones oficiales externas el BOE, el DOE y el BOP de Cáceres. La portada expone también enlaces de perfil de contratante y al servicio municipal Bando Móvil.

La lectura se hizo con `municipio.gestiona_board.read_board`, en acceso público de solo lectura y sin búsqueda ni filtros. Se visitaron **3 páginas**: la página inicial y las dos páginas cargadas con «Mostrar más» en la misma sesión Wicket. Resultado: **20 anuncios, 2 clics, `truncated: false`**. El listado mostró 20 elementos y dejó de ofrecer más resultados. El parámetro `?page=1` devuelve la misma página, por lo que la captura usa la paginación oficial AJAX.

Se conservaron los 20 anuncios, incluidos los no urbanísticos y sin discriminar categorías: 9 de categoría original «Anuncios», 8 «Ayudas y Subvenciones», 2 «Empleo Público» y 1 «Bandos». Las fechas de publicación explícitas van de **2025-02-21** a **2026-12-03**; los 20 registros traen fecha de publicación, título, categoría, procedimiento, expediente, descripción y enlace de documento Gestiona. No aparece fecha de fin en los registros. Los procedimientos originales capturados fueron «Subvenciones Solicitadas a Otra Administración» (11), «Procedimiento Genérico» (4), «Elecciones» (2), «Selecciones de Personal y Provisiones de Puestos» (2) y «Concesión de Subvenciones» (1). Los 20 se conservan como pendientes de clasificación por el pipeline.

La sede no ofrece en la página examinada un archivo histórico ni enlace a una vista archivada; la interfaz observada es el listado paginado del tablón. Por ello la cobertura declarada es el contenido públicamente expuesto en ese tablón al capturar, no un histórico de anuncios retirados. No se detectó una réplica municipal oficial adicional. Bando Móvil es un canal de comunicación municipal separado, pero no se identificó como archivo oficial del tablón. El BOP de Cáceres y el DOE son boletines generales; se mencionan como referencias oficiales para anuncios de publicidad legal, pero no se incorporan como fuentes paralelas de captura municipal. El perfil de contratante es un servicio de contratación separado, no el tablón municipal.

## Planeamiento / salida normal de proyectos

Fuente autonómica oficial: [registro SITEX de la figura 36457](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/36457), enlazada desde la consulta de planeamiento de la Junta de Extremadura. SITEX identifica el «Proyecto de Delimitación de Suelo Urbano», ámbito Riolobos, código de consulta 434, estado «Vigente». Expone aprobación definitiva **1983-06-17**, publicación en BOP **1983-10-10** y doce documentos descargables del expediente. Se conserva un registro de planeamiento con sus enlaces de memoria y planos. SITEX acredita una figura y sus documentos, pero no proporciona una geometría municipal vinculable al registro; no se generan coordenadas y `publication_ready` queda en `false`.

El DOE publicó el anuncio municipal de aprobación inicial del Plan General Municipal el 2024-07-05 ([DOE 2024081088](https://doe.juntaex.es/otrosFormatos/html.php?anio=2024&doe=1300o&xml=2024081088)). Es un anuncio del boletín general, no un tablón municipal ni un feed de planeamiento con geometría verificable; no se añade como fuente paralela de avisos. El registro SITEX verificado sustenta `proyectos.enabled: true`. No se ha verificado un registro público de licencias concedidas (`licencias.enabled: false`). `schedule.enabled` y `geocode.jitter_missing` permanecen desactivados.

## Validación y evidencia

- `python -m unittest municipio.test_riolobos`: **2 pruebas correctas** con el intérprete `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`. Incluyen un aviso no urbanístico, recorrido de varias páginas, metadatos/fechas originales y documentos SITEX.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`: `status=ok`, 20 registros, 2 clics, sin truncamiento. La captura asigna `clase: pendiente` a los 20.
- Salida de planeamiento en vivo: 1 registro SITEX. Evidencia local conservada en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/proyectos.jsonl`.
