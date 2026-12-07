# Altorricón — INE 22025

Verificado en vivo el 6 de diciembre de 2026. La captura se limita a fuentes
municipales oficiales y su archivo dedicado; el tablón provincial general no se
considera un tablón municipal.

## Tablones y archivos oficiales

- Sede electrónica Gestiona: https://altorricon.sedelectronica.es/board/ .
  Responde públicamente con HTTP 200 y contiene el tablón Gestiona. Se utiliza el
  lector compartido `municipio.gestiona_board.read_board`, con paginación Wicket.
- Tablón del Ayuntamiento: https://www.xn--altorricn-d7a.es/tabl%C3%B3n-de-anuncios .
  Es un archivo público Liferay de actualidad municipal, dedicado al tablón, con
  enlace de siguiente página. La primera página expone 21 entradas y la segunda
  11; la segunda no ofrece otra página. Se siguen además los 32 detalles oficiales
  y sus vínculos adjuntos. IDs estables basados en el ID de contenido Liferay.

El adaptador combina ambas fuentes y deduplica por ID estable. La ejecución
`municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`
capturó **40 registros**: 8 de Gestiona y 32 del archivo Liferay. Visitó el
tablón Gestiona (lector compartido, 0 clics de “Mostrar más” en esta lectura),
las dos páginas de archivo web y 32 páginas de detalle. En total el estado del
runner registra 2 páginas/clics de paginación y `complete: true`; no hubo páginas
fallidas ni ciclos. La evidencia local es `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`.

Los 40 registros tienen fecha de publicación documentada, rango observado
2022-06-01 a 2026-12-01. En la lectura, los 8 registros Gestiona conservaron su
categoría y procedimiento originales; ninguno documentaba fecha de fin. Los 32
registros Liferay conservaron título, fecha del listado, URL de detalle,
descripción extraída del detalle y 32 colecciones de vínculos; no se encontró
categoría, procedimiento, expediente ni fecha fin como campo de la lista. No se
deducen fechas de los documentos enlazados. Todos quedan `clase: pendiente` para
clasificación posterior.

El portal incluye publicaciones de empleo, ayudas, planes/inversiones, bandos,
notificaciones y otros temas; no se aplica filtro temático. Los cuatro avisos
Gestiona cuyo título comienza «ANUNCIO» son notificaciones con detalles alojados
en la sede y se incluyen. La página municipal de Urbanismo
(https://www.xn--altorricn-d7a.es/urbanismo) es informativa y no ofrece un feed
fiable de expedientes de planeamiento; por eso `proyectos.enabled: false`.
Licencias y schedule permanecen desactivados y no se habilita geocodificación de
coordenadas ausentes.

El Boletín Oficial de la Provincia de Huesca
(https://bop.dphuesca.es/) es un boletín provincial general, no un espejo
municipal dedicado identificado en la investigación, por lo que queda fuera de
esta captura. También se localizó un enlace municipal al Perfil del Contratante
de la Plataforma de Contratación del Sector Público; es un servicio separado y
no una sección/archivo del tablón municipal, por lo que se menciona como recurso
útil sin tratar su ausencia como brecha del tablón.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m
unittest municipio.test_altorricon`: 3 pruebas correctas. Cubren un aviso no
urbanístico, extracción de fecha, ID estable y recorrido de más de una página.
La captura real mediante `anuncios_runner.update` devolvió status `ok`, 40 filas,
`truncated: false`.
