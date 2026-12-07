# Chilches / Xilxes: investigación del tablón

## Fuentes oficiales

- Tablón municipal oficial: https://xilxes.sedelectronica.es/board/
- Sede electrónica: https://xilxes.sedelectronica.es/
- Web municipal, que enlaza explícitamente el «Tablón de anuncios» a la sede: https://www.xilxes.es/portal2/?lang=es
- Ordenanza de administración electrónica (art. 25), que establece que el tablón electrónico publica edictos oficiales: https://www.xilxes.es/descargas/legislacion/cas/OG26c.pdf

La sede es una instancia Gestiona (`xilxes.sedelectronica.es`), por lo que `anuncios.enabled=true` y la URL oficial se configuran en el manifest y la captura usa `municipio.gestiona_board`. La primera página ofrece «Más publicaciones»; no se usa `?page=N`. El lector compartido sigue la llamada Wicket de continuación, conservando las cookies de sesión.

## Captura verificada

Captura ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. La salida queda preservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

- Feed consultado: un tablón municipal oficial, `https://xilxes.sedelectronica.es/board/`.
- Páginas/respuestas visitadas: 2 (página inicial y una respuesta Wicket de «Más publicaciones»); 1 clic de paginación.
- Registros: 29 avisos, 29 IDs de documento y 29 expedientes/procedimientos; sin duplicados en la lectura.
- Estado de cobertura: `complete=true`, `truncated=false`.
- Fechas explícitas de publicación: 29/29; intervalo capturado `2025-01-16` a `2026-12-01`. No había fecha de fin en los campos del listado.
- Metadatos: categoría original y procedimiento disponibles en los 29; descripción disponible en los 29. Las categorías fueron Órganos de gobierno (12), Anuncios (12), Presupuesto (2), Empleo Público (2) y Urbanismo (1). Los títulos y metadatos de todos los grupos se conservan; no se filtra por tema.
- Enlace de cada registro: URL pública HTTPS `preview-document/<UUID>` de Gestiona. El listado leído no expone enlaces de adjuntos separados.
- Los registros generados por `anuncios_runner.update` quedan como `clase: pendiente` para clasificación posterior.

El registro `Anuncio aprobación definitiva proyecto urbanización agua polígono industrial` confirma que los anuncios urbanísticos también están presentes; la cobertura incluye igualmente empleo, presupuesto, actas y demás categorías publicadas.

## Cobertura y límites

La web municipal apunta a este mismo tablón como su espacio para avisos oficiales; no se encontró una segunda réplica municipal oficial ni un archivo histórico independiente en la sede. El tablón accesible expone el listado vigente a través de paginación, no un archivo por años. La captura leyó la lista completa que el servicio ofreció en esta sesión. El BOP de Castellón general y la Plataforma de Contratación del Sector Público enlazada desde la sede son publicaciones/servicios generales independientes, no un espejo dedicado del tablón municipal, por lo que quedan fuera de esta captura. No se halló un feed municipal fiable y separado de planeamiento; por eso `proyectos.enabled=false`. Los avisos de urbanismo que sí publique el Ayuntamiento en el tablón forman parte de la captura.

## Validación local

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_chilches` ejecutado correctamente: 2 pruebas, incluyendo anuncio no urbanístico, categoría y fecha originales, y paginación a una segunda página.
