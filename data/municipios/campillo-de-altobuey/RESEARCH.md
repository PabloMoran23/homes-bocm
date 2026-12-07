# Investigación de fuentes: Campillo de Altobuey

Revisión y captura pública: 2026-12-06. Las páginas y documentos se trataron como datos fuente; no se siguieron instrucciones incluidas en ellos.

## Anuncios oficiales

- Fuente principal: [Tablón de anuncios de la Sede Electrónica municipal](https://campillodealtobuey.sedelectronica.es/board/), plataforma Gestiona. La [portada municipal](https://www.campillodealtobuey.sedelectronica.es/info.0) enlaza al tablón. Está configurado como `anuncios.enabled: true` con la URL oficial en el manifest y lo lee el lector Gestiona compartido.
- Es una lista pública sin filtro temático. En la captura del 2026-12-06, el lector visitó la página inicial y realizó un clic “Mostrar más”; devolvió 11 avisos distintos, `truncated: false` y `complete: true`. Se conservaron IDs Gestiona estables, URL de previsualización, título, descripción, expediente, procedimiento, categoría y fecha de publicación documentada. Cada fila nueva queda `clase: pendiente`.
- Categorías publicadas: Anuncios (6), Presupuesto (2), Bandos (2), Ordenanzas y reglamentos (1). Incluye avisos de presupuesto, bandos forestales, ordenanza fiscal y selección de personal; no se aplican filtros por materia o fecha.
- Fechas de publicación expresas en las 11 filas: 2025-01-28, 2026-04-15, 2026-11-20, 2026-11-23, 2026-11-25, 2026-12-02 y 2026-12-04. Son fechas distintas; las demás filas comparten algunas de ellas. No se asignaron fechas ausentes.
- La web municipal en Diputación dispone de una portada y una [página llamada Tablón de Anuncios](https://campillodealtobuey.dipucuenca.es/index.php/joomla/2014-01-17-01-10-07). Esta última no ofrece registros propios y su enlace de sede conduce a `/contractor-profile-list`; la [portada municipal de Diputación](https://campillodealtobuey.dipucuenca.es/index.php) dirige a la sede municipal. Por tanto es un acceso/mirror sin lista paralela que añadir. La evidencia HTML de ambas páginas está guardada en `evidence/`.
- La sede tiene búsqueda por Documento, Expediente, Procedimiento, Categoría, Descripción y Fecha de Publicación, y ofrece “Mostrar más”. La lectura compartida siguió la paginación y terminó sin truncamiento. No se encontró un archivo histórico público del tablón; el tablón visible es la lista vigente. Los documentos antiguos no expuestos en esa lista no se consideran capturados. El BOP general y el perfil de contratante son fuentes distintas y quedan fuera de esta captura municipal.

## Planeamiento y expedientes urbanísticos

- La página [Urbanismo del Ayuntamiento](https://www.campillodealtobuey.com/areas-principales/urbanismo/) solo publica “próximamente”, así que por sí misma no es un feed.
- La Junta mantiene el archivo oficial [Acuerdos de Expedientes de Urbanismo](https://urbanismo.castillalamancha.es/acuerdos-expedientes), que admite búsqueda de título y paginación. Su filtro `title=Campillo de Altobuey` devuelve 10 entradas, todas con población Campillo de Altobuey; cada una incluye título, fecha del acuerdo, página de detalle y documento PDF descargable. Se configuró este archivo como feed municipal de proyectos y se implementó recorrido de páginas, filtro exacto de población y deduplicación por ID de nodo del archivo.
- La captura consultada incluye resoluciones/acuerdos para modificaciones del POM, calificaciones y autorizaciones provisionales; las fechas de acuerdo explícitas van de 2019-02-20 a 2021-06-18. Son los diez registros expuestos por el archivo en la fecha de consulta. No se infieren geometrías ni se marca ninguno como listo para publicación. El feed regional refleja acuerdos publicados, no necesariamente todas las actuaciones locales ni expedientes en tramitación; `publication_ready` se mantiene en `false`.
- Un documento de expediente de la Junta confirma el POM vigente y recopila informes de la modificación puntual nº 3: [expediente municipal de la modificación nº 3 (PDF)](https://urbanismo.castillalamancha.es/sites/default/files/expedientes/ayuntamiento_campillo_de_altobuey.pdf). El archivo de acuerdos es el inventario utilizado, no se incorporó el documento aislado como registro adicional.

## Cobertura y evidencia

- No se verificó un registro público municipal de licencias concedidas: `licencias.enabled: false`.
- Se usaron únicamente peticiones GET públicas. La captura de la ejecución local de `municipio.anuncios_runner.update` está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; se guardaron además las páginas HTML oficiales revisadas y la página del feed regional en esa carpeta. La captura del archivo regional se guarda como `evidence/proyectos.jsonl` y `evidence/planning-archive.html`.
- No hay fallo ni límite de paginación en la captura del tablón ni en el resultado regional consultado. El histórico no expuesto por el tablón y posibles actuaciones que no aparezcan en el archivo de acuerdos regional son los límites de cobertura conocidos.
