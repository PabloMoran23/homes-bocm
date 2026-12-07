# Pedreguer

## Cobertura de anuncios

Fuente oficial principal: [Tauler Electrònic d'Anuncis i Edictes](https://pedreguer.es/gestions-en-linia/tauler-electronic-danuncis-i-edictes), cuyo enlace conduce a [https://pedreguer.sedelectronica.es/board/](https://pedreguer.sedelectronica.es/board/). La sede municipal confirma que es una Seu Electrònica Gestiona (`espublico gestiona`). Se activa el lector Gestiona compartido con `anuncios.enabled: true`.

Lectura en vivo del 2026-12-07: una página del tablón, 11 avisos, cero llamadas «Mostrar más», `truncated=false` y `complete=true`. Los avisos visibles incluyen categorías/procedimientos de empleo público, concesión de subvenciones, edictos, ordenanzas y reglamentos, presupuesto y anuncios generales. Se conservan todos; las fechas se toman de la columna de publicación solo cuando aparece explícita. En esta lectura las fechas publicadas van del 2024-03-01 al 2026-12-04. Cada elemento contiene ID estable Gestiona con UUID de documento, URL de previsualización, título, expediente cuando se da, procedimiento, categoría, descripción y fecha de publicación cuando consta; no se fabrican fechas de fin ni adjuntos.

La portada del tablón no ofrece un enlace separado de archivo histórico ni controles de paginación. Por tanto, la captura acredita los avisos expuestos por el tablón público en esta lectura; no acredita edictos retirados/no vigentes ni una consulta histórica. El lector compartido sigue «Mostrar más» cuando está presente, y marca recortes/fallos de paginación como incompletos. El sitio municipal también muestra páginas de transparencia/urbanismo y una página de documentos sometidos a información pública que remite al mismo tablón; no se encontraron listados de anuncios municipales paralelos. La sede electrónica de SOM Pedreguer corresponde a una sociedad municipal separada, no se incorporó al tablón del Ajuntament. El perfil del contratante/PLACE es una plataforma de contratación separada; el BOP de Alicante es un boletín provincial general: no se incorporan como feeds independientes. Los enlaces son útiles para consulta y, cuando un anuncio del tablón cita una publicación provincial, ese dato queda conservado en el título/descripción.

Captura local solicitada: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; 11 filas, 0 clics, completa. Se almacenó ahí la salida del lector compartido, toda marcada `clase: pendiente` por el pipeline.

## Planeamiento / proyectos

Se verificaron dos páginas municipales de inventario urbanístico: [Plan General Estructural](https://pedreguer.es/es/informacio-urbanistica/instruments-en-tramitacio/pla-general-estructural), en tramitación, y [Plan Parcial Oquins de Uso Industrial](https://pedreguer.es/es/informacio-urbanistica/instruments-aprovats/pla-parcial-oquins), aprobado. El registro conserva enlaces documentales de la página cuando están expuestos y describe el estado como aparece en el inventario; no infiere fechas. Las páginas no proporcionan geometrías verificadas, de modo que los proyectos no son publication-ready y no se asignan coordenadas. Estos feeds permiten mantener `proyectos.enabled: true`.

`licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false` quedan fijados en el manifest.

## Validación reproducible

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pedreguer` ejecuta 3 pruebas: metadatos de un aviso de empleo (no urbanismo), paginación de dos páginas del lector Gestiona mediante respuestas sintéticas deterministas, y parseo del inventario de planeamiento. Resultado: OK.
