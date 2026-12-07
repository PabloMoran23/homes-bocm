# Lorquí — INE 30025

Investigación y captura en vivo: 7 de diciembre de 2026. Zona horaria del
entorno: Europe/Madrid. Adaptador de anuncios: `municipio.adapters.lorqui:LorquiAyuntamientoAdapter`.

## Tablón oficial

- Tablón de Edictos en la sede electrónica PAEMUR/eXperta:
  https://sede.lorqui.regiondemurcia.es/web/tablonEdictos.do?opcion=0&entidad=30025&idioma=1
- Inicio público de la sede, desde cuyo código se enlaza la acción «Tablón de
  Edictos»: https://sede.lorqui.regiondemurcia.es/web/inicioWebc.do?opcion=noreg&entidad=30025
- La disposición publicada en BORM que crea la sede identifica como dirección
  oficial `sede.lorqui.regiondemurcia.es`. El anfitrión legado
  `https://lorqui.sedelectronica.es/board/` devuelve «Sede Electrónica
  Indeterminada»; no se usa como tablón.

El portal carga los resultados al enviar `opcion=5` a
`https://sede.lorqui.regiondemurcia.es/web/tablonEdictos.do?entidad=30025&idioma=1`.
El lector manda sin fechas, tipo de publicación, procedencia, descripción ni
referencia, de modo que no restringe por tema o periodo. El servidor devolvió
los 96 edictos activos en una única respuesta; no emitió enlaces de paginación.
El tablón no ofrece en la página consultada un enlace a un archivo histórico de
edictos retirados. La captura cubre el listado activo, no un histórico de
publicaciones ya retiradas.

## Captura y campos

La lectura en vivo mediante `municipio.anuncios_runner.update` visitó la página
del tablón y envió una consulta de resultados: 2 solicitudes HTTP, 1 página de
resultados, 0 páginas adicionales, 96 anuncios, `truncated=false` y estado
`complete=true`. Los 96 registros tienen título, fecha de publicación y fecha
de retirada. Fechas de publicación observadas: 2025-10-30 a 2026-12-02; fechas
de retirada: 2026-12-30 a 2035-12-31. Hay expediente explícito en 88, órgano en
79 y 198 enlaces de documentos repartidos entre los 96 anuncios. El catálogo
del tablón no proporcionó categoría ni procedimiento en los registros leídos;
se guardan en `null` y se conserva la fila original en `raw.campos_portal`.
Los documentos apuntan a la descarga pública oficial `opcion=6`.

La muestra incluye avisos no urbanísticos, entre ellos «LISTADO PROVISIONAL DE
ADMITIDOS Y EXCLUIDOS Proceso selectivo dos plazas auxiliar administrativo
sistema oposición OEP 2024» (publicado 2026-12-02, expediente 4510/2025). No se
aplican filtros de contenido. Los anuncios se generan con identidad basada en
el identificador que facilita el tablón y quedan `pendiente` para clasificación
posterior.

La web municipal https://ayuntamientodelorqui.es/ respondió HTTP 403 desde este
entorno, tanto en raíz como en rutas probadas de tablón. Se revisó la sede
PAEMUR como alternativa oficial accesible y se confirmó que expone el tablón
municipal íntegro. No se halló un segundo archivo oficial accesible ni un
listado municipal espejo verificable. La sede enlaza además al Perfil del
Contratante, pero es un servicio de contratación separado y no se captura como
tablón. El BORM general tampoco se agrega: no es un espejo dedicado del tablón
municipal.

## Planeamiento y licencias

- Índice territorial oficial CARM, SIT Murcia / IDERM-STR:
  https://sitmurcia.carm.es/planeamiento-urbanistico
- Consulta oficial de expedientes de planeamiento URBMurcia:
  https://urbmurcia.carm.es/urbmurcia/faces/pla/query.jsp
- Visor geográfico oficial IDERM:
  https://visoriderm.carm.es/

SIT Murcia indica que el visor incluye planeamiento general vigente y sus
modificaciones para Lorquí, con actualización de los datos del municipio en
marzo de 2006. La ficha de investigación no convierte esa fecha de actualización
en fecha de aprobación. Se conserva el flujo normal de proyectos con un
registro del índice, marcado `publication_ready=false`, sin fecha exacta ni
geometría inventada. Para la vigencia documental y las modificaciones
individuales se debe consultar URBMurcia y los acuerdos oficiales enlazados en
el visor. No se verificó un registro público municipal de licencias concedidas;
licencias y agenda se mantienen desactivadas, y `geocode.jitter_missing=false`.

## Evidencia local y validación

La captura de anuncios dejó `evidence/anuncios.jsonl` (96 filas) y
`evidence/anuncios_state.json`; se conservaron además las respuestas fuente
`evidence/lorqui_board_page.html` y `evidence/lorqui_board_results.html`. El
registro del índice de planeamiento se guardó como `evidence/proyectos.jsonl`.
No se descargaron masivamente los adjuntos ni se escribió en sistemas externos.

Validación determinista:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_lorqui -v
Ran 2 tests ... OK
```

Los tests prueban un anuncio de empleo no urbanístico, fechas y adjuntos, además
del enlace de paginación y la prevención de un ciclo. En la lectura real actual
no había segunda página expuesta; el lector sigue las páginas que publique el
portal y marca la captura incompleta si detecta un ciclo, tope o fallo.
