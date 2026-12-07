# Pozuelo del Rey — INE 28116

## Fuentes oficiales verificadas

- Tablón municipal Gestiona: https://pozuelodelrey.sedelectronica.es/board/ — HTTP 200 en la captura local del 2026-12-06. Es la lista pública de publicaciones y el manifest fija `anuncios.enabled: true` con esta URL. La portada municipal enlaza a la sede en https://www.pozuelodelrey.es/; la página de inicio de la sede https://pozuelodelrey.sedelectronica.es/info.0 también presenta el tablón. Ambas son superficies de acceso al mismo tablón, no fuentes distintas.
- Lista capturada: 5 filas, 0 llamadas «Más publicaciones», `truncated: false`, `complete: true`. Se visitó una página del tablón. El lector compartido extrae el UUID documental, URL pública de vista previa, título, expediente, procedimiento, categoría, descripción y fecha de publicación documentados por cada fila. No se hallaron campos de fecha de fin ni adjuntos aparte de la propia vista previa. Los cinco registros se conservan como `clase: pendiente`, sin filtrar por materia.
- Fechas de publicación observadas (ISO): 2026-11-30; 2026-10-21; 2026-04-27; 2025-11-17; 2024-12-27. Incluyen convocatoria de pleno, bandos, calendario fiscal y lista de jurado, evidenciando cobertura fuera de urbanismo. Las fechas son las mostradas por el tablón, no fechas inferidas del nombre del documento.
- El tablón público devuelve las cinco filas disponibles y no expone en la respuesta capturada el control de paginación/archivo. No se encontró un archivo histórico público adicional ni un espejo oficial dedicado distinto. La página doméstica enseña un subconjunto reciente; la lista completa se obtiene de `/board/`.
- La referencia de contratación visible desde la sede es un servicio separado y no se incorpora como tablón municipal. El BOCM general tampoco se captura: no es un espejo dedicado del tablón. Como referencia útil para publicaciones oficiales: https://www.bocm.es/.

## Planeamiento y proyectos

La Comunidad de Madrid publica el Visor del Sistema de Información Territorial (SIT), que permite consultar planeamiento aprobado definitivamente para sus municipios: https://www.comunidad.madrid/medio-ambiente/sistema-informacion-territorial-visor-sit. Su propio alcance informa de planeamiento vigente, instrumentos y documentación; también aclara que no aporta grado de ejecución. La documentación regional consultada identifica las Normas Subsidiarias de Pozuelo del Rey, aprobadas por OM de 1975, y el portal SIT es útil como referencia urbanística regional.

No se encontró un feed municipal fiable de proyectos urbanísticos/obras con expedientes vigentes, estado de ejecución o geometrías vinculables. La capa de planeamiento regional describe instrumentos normativos y no acredita proyectos municipales ejecutables ni su avance; por ello `proyectos.enabled: false`. No se generan proyectos sintéticos ni coordenadas. `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` quedan en `false`.

## Validación y evidencia

- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 5 avisos, 0 clics, `truncated: false`; véanse `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- `python -m unittest municipio.test_pozuelo_del_rey`: 3 pruebas pasaron. Cubren metadatos de un bando no urbanístico, recorrido de páginas múltiples mediante la paginación compartida y delegación del adaptador al lector Gestiona.
