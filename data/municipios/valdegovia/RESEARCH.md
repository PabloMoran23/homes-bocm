# Valdegovía / Gaubea: fuentes y captura

## Tablón municipal

Fuente oficial consultada: [Tablón de anuncios del Ayuntamiento](https://valdegovia.eus/es/anuncios). Es una tabla pública en la web municipal con páginas Joomla `?start=N`; no requiere autenticación. La página indica cinco páginas y el adaptador siguió los enlaces «Siguiente» hasta el final. No aplica filtros de tema, tipo ni fecha.

Páginas visitadas en la captura local:

- [Página 1](https://valdegovia.eus/es/anuncios)
- [Página 2](https://valdegovia.eus/es/anuncios?start=20)
- [Página 3](https://valdegovia.eus/es/anuncios?start=40)
- [Página 4](https://valdegovia.eus/es/anuncios?start=60)
- [Página 5](https://valdegovia.eus/es/anuncios?start=80)

La respuesta incluyó 20, 20, 20, 20 y 4 registros, respectivamente: **84 anuncios**, 84 identificadores únicos. Los registros abarcan de **2021-11-30 a 2026-08-10** según la fecha visible en cada fila. La fecha se normalizó de `DD-MM-YYYY` a ISO. La página publica el título/descripción de cada anuncio y un enlace de descarga; 83 filas enlazan a un documento municipal y una fila apunta a la portada del sitio, que se conserva como anuncio sin tratarla como adjunto. La tabla no expone categorías, procedimientos ni números de expediente. Se conserva el título original y los enlaces de documentos disponibles. El pipeline dejó los 84 registros con `clase: pendiente`.

No se encontró paginación adicional ni un archivo separado del tablón en el sitio municipal. La página termina en noviembre de 2021 en esta consulta. No se identificó un espejo oficial dedicado del tablón alojado por la Diputación; el [BOTHA](https://www.araba.eus/botha/) es el boletín general del territorio y no se incorpora como feed municipal independiente. La web también enlaza al [portal ciudadano de Álava](https://udalenegoitza.araba.eus/valdegovia-gaubea/web/inicioWebc.do?opcion=noreg&entidad=VALDEGOVIA), al [perfil del contratante municipal](https://valdegovia.eus/es/tu-ayuntamiento/perfil-del-contratante) y a [ordenanzas municipales](https://valdegovia.eus/es/tu-ayuntamiento/ordenanzas-municipales); no son páginas de archivo del tablón, por lo que se documentan como accesos útiles sin ampliar esta captura a feeds provinciales o de contratación separados.

## Planeamiento y otros registros

No se verificó un feed público municipal fiable de expedientes de planeamiento; `proyectos.enabled` permanece en `false`. `licencias.enabled` y `schedule.enabled` también están desactivados. La captura del tablón sí conserva cualquier anuncio sobre esos temas que publique el Ayuntamiento, junto con empleo, normas, subvenciones, contratación y otros asuntos.

## Verificación local

- `python -m unittest municipio.test_valdegovia`: 3 pruebas correctas. Incluye un aviso no urbanístico, enlaces/fechas y recorrido de dos páginas.
- Captura con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`: `status=ok`, 84 filas, 4 páginas adicionales, `truncated=false`, estado `complete=true`.
- Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
