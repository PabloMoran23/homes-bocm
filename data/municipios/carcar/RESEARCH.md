# Cárcar — INE 31066

Verificación y captura en vivo: 2026-12-06. El tablero municipal está accesible en lectura pública. La captura cubre la lista de anuncios publicados y el archivo público ofrecido desde «Obtener certificados de publicación»; se conserva la unión completa, sin filtrar por materia, categoría o fecha. Cada aviso nuevo queda `pendiente` para clasificación compartida.

## Fuentes oficiales y cobertura

- [Tablón electrónico de Cárcar](https://sedeelectronica.carcar.es/tablondeanuncios/default.aspx) — lista «Anuncios publicados», accesible sin iniciar sesión. La sede ofrece además [RSS del tablón](https://sedeelectronica.carcar.es/tablondeanuncios/tablon_rss.aspx); el RSS refleja la lista actual, no sustituye al archivo.
- [Archivo público de certificados de publicación](https://sedeelectronica.carcar.es/tablondeanuncios/default.aspx?pub=false) — enlace ofrecido por el propio tablón. El selector ASP.NET devuelve diez páginas, recorridas con los postbacks normales de solo lectura.
- [Plan General Municipal](https://www.carcar.es/general/plan-general-municipal/) — página oficial municipal que identifica el PGM 2018 y su aprobación definitiva mediante O.F. 55E/2018, de 10 de mayo. La página expone el acuerdo y los documentos del plan. No se halló un feed municipal más amplio de proyectos individualizados.

La cobertura del tablón no incorpora el [Boletín Oficial de Navarra](https://bon.navarra.es/) general ni servicios de contratación separados: no son espejos dedicados del tablón de Cárcar. La sede sí presenta filtros de área («Acuerdos y resoluciones municipales», «Bando», «Convocatorias y concursos», «Edictos», «Empleo público», «Otras AAPP – Gobierno de Navarra», «Otras AAPP – Otros» y «Otros anuncios»); la captura conserva todos los anuncios independientemente del filtro o asunto.

## Captura y metadatos

`municipio.anuncios_runner.update` ejecutado con `manifest._output_dir` apuntando a `evidence/`:

- Estado `ok`, 306 avisos únicos, `truncated: false`, `complete: true`.
- 11 páginas de listado: 1 de anuncios actuales y 10 del archivo. Los 300 registros del archivo y los 7 del listado actual comparten un aviso; su unión deduplicada suma 306.
- Se consultó la página de detalle de cada aviso (306 páginas) para recoger su sello de publicación y enlaces documentales. Resultado: 656 enlaces a documentos, presentes en los 306 avisos.
- Fechas del intervalo de exposición explícitas en el tablón: inicio 2023-03-09 a 2026-12-02 y fin 2023-04-18 a 2026-12-31. Los 306 avisos tienen ambas fechas y fecha del sello de publicación. Siete detalles incluyen una referencia/expediente explícito.
- IDs estables basados en el identificador de anuncio de Sedipualba. URLs canónicas de detalle y adjuntos HTTPS de la sede. Las páginas no exponen descripción, categoría ni procedimiento individual en los datos públicos capturados; esos campos no se inventan. El nombre del documento adjunto tampoco está disponible en el enlace público, así que se conserva como «Documento del anuncio» con su URL oficial.
- Evidencia local del pipeline: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; estado de 306 filas y lectura completa. El listado y sus detalles respondieron sin errores.

El PGM se captura como un registro de planeamiento municipal, con fecha de aprobación explícita 2018-05-10 y sus documentos enlazados. La página no publica geometría asociada a expedientes; el registro lleva coordenadas vacías y `publication_ready: false`. Evidencia local: `evidence/proyectos.jsonl`. No se verificó un registro público fiable de licencias concedidas; licencias quedan desactivadas. No se verificó planificación temporal de actuaciones; schedule queda desactivado y `geocode.jitter_missing` es `false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_carcar -v` — 2 pruebas correctas. Cubren fechas e IDs, un aviso de empleo no urbanístico, recorrido de varias páginas, documentos y extracción del PGM con fecha publicada explícita.
