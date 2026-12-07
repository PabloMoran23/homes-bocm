# Castilleja de Guzmán: fuentes y captura

## Tablones y archivos de anuncios

La captura municipal consulta la unión deduplicada de estas fuentes oficiales:

- Tablón Electrónico de Edictos del Ayuntamiento, alojado por la Diputación de Sevilla: https://sedecastillejadeguzman.dipusevilla.es/tablon-1.0/do/entradaPublica?ine=41028
- Archivo municipal de anuncios: https://www.castillejadeguzman.es/es/ayuntamiento/transparencia/anuncios/
- Archivo municipal de bandos: https://www.castillejadeguzman.es/es/ayuntamiento/transparencia/bandos/

El tablón muestra la referencia, asunto, categoría/origen, fecha de publicación, caducidad y enlaces del edicto. En la lectura verificada mostró cinco registros y señaló que mostraba todos. El sitio municipal ofrece archivos paginados separados para anuncios y bandos; se siguieron todos los enlaces «Siguiente» hasta el final. El adaptador reúne los tres listados, conserva las fechas expresas y combina el PDF municipal cuando un aviso del tablón aparece también en el archivo.

## Captura local verificada

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`. El resultado fue `status: ok`, 358 registros, 35 avances de paginación y `truncated: false`; `evidence/anuncios_state.json` marca `complete: true`. Se visitaron 32 páginas de Anuncios, 5 de Bandos y la página del tablón. Tras deduplicar el aviso coincidente, el resultado contiene 310 entradas de Anuncios, 43 de Bandos y 5 edictos del tablón.

Los 358 registros tienen fecha de publicación expresa, entre 2007-05-16 y 2026-11-29. Los cinco edictos aportan expediente/referencia, asunto, categoría/origen, procedimiento del catálogo de la sede, descripción y fecha de caducidad. Los archivos municipales aportan el título, fecha publicada, categoría general (Anuncios o Bandos) y enlace al PDF. Los documentos adjuntos se conservan cuando están expuestos por el archivo. Las clases quedan como `pendiente` para clasificación posterior.

En una petición intermedia el sitio municipal devolvió HTTP 503; el adaptador reintenta errores transitorios y la lectura completa posterior terminó sin páginas fallidas. No queda una brecha de paginación observada en la captura aceptada. El tablón no expone en su pantalla pública un archivo histórico propio; el archivo municipal ofrece publicaciones históricas desde 2007. No se incorporan el BOP general de Sevilla ni el servicio independiente de contratación, que no son tablones o archivos municipales dedicados.

## Planeamiento

El Ayuntamiento mantiene una sección documental propia del PGOM: https://www.castillejadeguzman.es/es/temas/pgom/documentacion/. El adaptador recorre sus páginas anunciadas y deduplica los documentos por URL; la lectura observada encontró 33 documentos únicos en 6 páginas. Incluye documentación de participación de la Fase 1 y documentos y planos del Avance/DIE de la Fase 3. Se mantiene `proyectos.enabled: true` para conservar este inventario oficial en la salida normal de proyectos. La página no acredita fechas individuales de publicación ni geometrías asociadas; no se infieren. No es un inventario de licencias.

## Decisiones de configuración

- `codigo_ine`: `41028`; provincia: Sevilla; comunidad autónoma: Andalucía.
- `licencias.enabled: false`: no se verificó un registro público fiable de licencias.
- `schedule.enabled: false`: no se verificó un calendario oficial reutilizable.
- `geocode.jitter_missing: false`: no se crean coordenadas.
