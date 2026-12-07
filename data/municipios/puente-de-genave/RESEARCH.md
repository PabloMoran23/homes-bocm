# Puente de Génave — INE 23071

Verificación y captura local: 2026-12-06. La captura usa el tablón oficial de
edictos de la sede electrónica, sin filtros por materia, categoría ni fecha.

## Fuentes oficiales y alcance

- https://www.puentedegenave.es/ — web municipal, HTTP 200. Su enlace «Tablón
  de Edictos» conduce a https://puentedegenave.sedelectronica.es/board.
- https://puentedegenave.sedelectronica.es/board/ — tablón oficial Gestiona,
  HTTP 200 y página HTML pública. Esta es la fuente de captura configurada en
  el manifest. Incluye anuncios de todas las materias y muestra «Mostrar más»
  mediante paginación Wicket cuando hay más páginas.
- https://puentedegenave.sedelectronica.es/ — raíz de la sede redirigió en
  bucle al consultarla directamente; la URL específica del tablón respondió
  correctamente.

La sede muestra enlaces de trámites y un apartado administrativo llamado
«Archivo», pero no se identificó un archivo histórico público separado del
tablón ni una página de avisos archivados. No se consultan el BOP general de
Jaén ni servicios de contratación independientes: son fuentes externas al
tablón municipal dedicado. El enlace útil al BOP provincial es
https://bop.dipujaen.es/.

## Captura y metadatos

Se utilizó `municipio.anuncios_runner.update` con `manifest._output_dir` en
`evidence/`, que invoca `municipio.gestiona_board.read_board`. La lectura visitó
la URL del tablón; no encontró control de página siguiente y completó una página
con **1 anuncio**, `clicks: 0`, `truncated: false`, `complete: true`. La salida
local queda en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

El registro publicado es «report_071-PUENTE DE GÉNAVE»; descripción: «NUMERO DE
ELECTORES NACIONALES RESIDENTES EN EL MUNICIPIO»; expediente mostrado:
«Mis Documentos»; procedimiento original: «Otros»; categoría original:
«Anuncios»; publicación: **2026-11-09**. Documento ID Gestiona:
`fb0c3ac0-cd36-4d5a-a0a4-80d163752ca0`; enlace público:
https://puentedegenave.sedelectronica.es/preview-document/fb0c3ac0-cd36-4d5a-a0a4-80d163752ca0.
No se completan fechas ni metadatos ausentes. El pipeline marca la clasificación
como `pendiente`.

La captura cubre el contenido actualmente expuesto en el tablón. No afirma cubrir
anuncios ya retirados ni un archivo histórico que la sede no ofrece como listado
público separado. Si aparecen páginas adicionales, el lector compartido las
recorre; una interrupción o límite queda reflejado como captura truncada.

## Planeamiento, licencias y validación

No se verificó un feed municipal fiable y consultable de planeamiento; por eso
`proyectos.enabled: false`. Las noticias generales y los anuncios del tablón no
constituyen un inventario de planeamiento. No se verificó un registro público
de licencias concedidas (`licencias.enabled: false`). También quedan
desactivados `schedule` y el jitter para coordenadas ausentes.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_puente_de_genave`: 2 pruebas correctas. Cubren un
aviso no urbanístico, preservación de campos originales y lectura de dos páginas
con identificadores únicos.

La captura en vivo devolvió `status: ok`, 1 fila, 0 clics y sin truncamiento.
No se escribieron sitios externos ni bases de datos.
