# Bolbaite: fuentes oficiales y cobertura

## Tablón municipal

- Tablón oficial Gestiona: <https://bolbaite.sedelectronica.es/board/>. Consultado el 2026-12-06 mediante `municipio.anuncios_runner.update` y el lector compartido `municipio.gestiona_board.read_board`.
- La lectura en vivo recorrió una página, no necesitó pulsar «Mostrar más» y devolvió 1 aviso; el estado quedó `complete: true`, `clicks: 0`. El registro conserva el ID estable Gestiona, URL de documento, expediente, título, procedimiento, categoría, descripción y fecha explícita de publicación.
- Aviso obtenido: «doc04059420261103093939», descripción «EDICTO», expediente `1395/2026`, procedimiento «Procedimiento Genérico», categoría «Anuncios», publicado el 2026-12-04. El título del tablón parece un nombre de archivo, por eso se mantiene literalmente sin sustituirlo por una interpretación.
- No se aplican filtros de materia, categoría ni fecha. La oficina también ofrece su catálogo de trámites y servicios, incluido el perfil de contratante, pero no son tablones o archivos de anuncios adicionales.
- En esta ejecución, la portada `https://bolbaite.sedelectronica.es/` redirigió a `https://bolbaite.sedelectronica.es/info.0`, que devolvió un bucle de redirección al leerla directamente. La ruta específica del tablón sí respondió correctamente. El resultado web indexado de la portada muestra una lista breve y un botón «Más publicaciones», pero no se pudo verificar si ese botón ofrece un archivo independiente; queda anotada esta limitación. No se usó el BOP provincial general como fuente municipal, y no se incluyó el servicio separado de contratación.
- Enlaces útiles: [sede electrónica](https://bolbaite.sedelectronica.es/), [tablón](https://bolbaite.sedelectronica.es/board/), [perfil de contratante en la sede](https://bolbaite.sedelectronica.es/).

## Planeamiento y otras salidas

- La web municipal publica las [Normas Subsidiarias de Planeamiento de Bolbaite](https://www.bolbaite.es/sites/www.bolbaite.es/files/u23/normas_subsidiarias.pdf). Es documentación estática, no un inventario o feed fiable de expedientes y publicaciones de planeamiento; por eso `proyectos.enabled` permanece en `false`.
- La portada municipal `https://www.bolbaite.es/` agotó el tiempo de espera en la consulta directa. No se acreditó un registro público de licencias municipales; `licencias.enabled` es `false`.
- `schedule.enabled` es `false` y `geocode.jitter_missing` es `false`; no se halló fuente oficial verificada para calendario o coordenadas de actuaciones.
