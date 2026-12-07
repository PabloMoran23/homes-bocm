# Castropol: fuentes y cobertura

## Tablón oficial

- Tablón Gestiona de la sede electrónica municipal: <https://castropol.sedelectronica.es/board/>.
- La página de inicio de la sede enlaza al mismo tablón: <https://castropol.sedelectronica.es/info.0>.
- Lectura local completada el 2026-12-05 UTC con el lector compartido `municipio.gestiona_board.read_board`, ejecutado mediante `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`.
- Se visitaron 2 páginas de resultados: la página inicial y 1 respuesta «Más publicaciones» de Gestiona. El estado guardado en `evidence/anuncios_state.json` dice `complete: true`, `clicks: 1`, `rows: 15`; no hubo páginas fallidas ni límite alcanzado.
- Los 15 avisos conservan ID Gestiona, título, URL de previsualización, fecha de publicación, expediente, categoría original, procedimiento original y descripción. Los 15 exponen esos seis metadatos; ninguna fila expone fecha de fin. Las fechas publicadas van de `2018-07-04` a `2026-12-02`.
- Se recogieron avisos de distintas materias, por ejemplo nombramiento de personal, notificaciones del padrón, subvención deportiva, presupuesto y ocupación/expropiación. No se aplicaron filtros de materia ni fecha.
- La sede no expone en el tablón una página adicional de archivo separada: «Más publicaciones» agotó los resultados y el lector confirmó el final.

La web municipal también tiene una sección de contenido titulada [Anuncios](https://www.castropol.es/anuncios), pero la página indexada corresponde a publicaciones del sitio (por ejemplo, renovación del alumbrado) y no presenta un segundo tablón ni un archivo oficial paginado distinto. Se deja como enlace de contexto; no se mezcla con el tablón de la sede.

El [BOPA del Principado de Asturias](https://miprincipado.asturias.es/ast/bopa/disposiciones) es una gaceta regional general, no un espejo municipal dedicado ni un archivo de ediciones municipales, así que queda fuera de esta captura. Los anuncios que Castropol publica en el BOPA y replica en el tablón municipal quedan capturados por la sede cuando están expuestos allí. El [perfil de contratante](https://castropol.sedelectronica.es/) es un servicio separado; no se incluyó como tablón municipal.

## Planeamiento y proyectos

- El ayuntamiento publica el [Plan General de Urbanismo](https://www.castropol.es/plan-general-de-urbanismo) y el [Catálogo Urbanístico](https://www.castropol.es/catalogourbanisticocastropol), con normativa, planos y fichas. Se configuró el adaptador para producir un inventario de documentos oficiales de esas dos páginas, sin inventar fechas ni geometría.
- La web municipal expone además información pública del [Plan Parcial del Subsector Sur RC1-A](https://www.castropol.es/noticia/-/asset_publisher/cfO0N8NhZBUc/content/informaci%25C3%25B3n-p%25C3%25BAblica-del-plan-parcial-del-subsector-sur-rc1-a-del-plan-general-de-ordenaci%25C3%25B3n-de-castropol.). La aprobación también consta en la gaceta general [BOPA, disposición 2025-07586](https://miprincipado.asturias.es/ast/bopa/disposiciones?_pa_sede_bopa_web_portlet_SedeBopaDispositionWeb_mvcRenderCommandName=%2Fdisposition%2Fdetail&p_p_id=pa_sede_bopa_web_portlet_SedeBopaDispositionWeb&p_p_lifecycle=0&p_r_p_dispositionDate=23%2F09%2F2025&p_r_p_dispositionReference=2025-07586&p_r_p_dispositionText=2025-07586). No se descubrió una API municipal separada de expedientes de planeamiento.
- Cobertura de ejecución parcial en esta captura: el host `www.castropol.es` respondió HTTP 503 a una solicitud de cabeceras a la página del Plan General y las solicitudes de contenido expiraron sin respuesta. Por ello no se generó `proyectos.jsonl` en `evidence/`. El adaptador queda configurado para reintentar el inventario en la siguiente actualización; la página oficial y su contenido público están identificados, pero la lectura de documentos no pudo verificarse en esta ejecución.
- No se verificó un registro público fiable de licencias concedidas; `licencias.enabled` queda en `false`. `schedule.enabled` y `geocode.jitter_missing` también quedan en `false`.

## Verificación

Comando requerido ejecutado con el entorno indicado:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_castropol
Ran 2 tests ... OK
```

Los tests verifican la conservación de un aviso de empleo (no urbanismo), su categoría/procedimiento/fecha/URL y el recorrido de una segunda página de Gestiona.
