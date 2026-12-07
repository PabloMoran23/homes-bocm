# Fuente el Fresno: investigación del tablón y cobertura

## Fuentes oficiales consultadas

- Tablón municipal de la sede electrónica (Gestiona): <https://fuenteelfresno.sedelectronica.es/board/>. Fuente principal de anuncios públicos. El manifest activa `anuncios.enabled: true`; `municipio.gestiona_board` recoge el tablón completo, incluidos anuncios de cualquier materia.
- Inicio de la sede, que enlaza el tablón y muestra anuncios recientes: <https://fuenteelfresno.sedelectronica.es/info.0>.
- Archivo municipal “Bando informativo”: <https://fuenteelfresno.es/bando-informativo/>. La lista ofrece paginación con “Anterior”; el adapter recorre las páginas y captura todas sus entradas sin filtros, como archivo municipal dedicado a bandos y avisos. “Ordenanzas” (<https://fuenteelfresno.es/ordenanzas/>) y “Plan de Ordenación Municipal” (<https://fuenteelfresno.es/plan-de-ordenacion-municipal/>) son páginas documentales temáticas, no feeds generales de anuncios.
- El Boletín Oficial de la Provincia de Ciudad Real publica anuncios de la localidad, pero es el boletín provincial general y no una réplica dedicada del tablón: queda fuera del alcance de esta captura. La Plataforma de Contratación es asimismo un servicio separado y no se suma al tablón municipal.

## Captura de verificación

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`, usando acceso público de solo lectura el 2026-12-06 (marca de captura UTC: `2026-12-06T00:01:03.803629+00:00`). El resultado fue `status: ok`, 148 anuncios, `truncated: false` y `complete: true`: 15 avisos de Gestiona tras una petición AJAX de “Mostrar más” y 133 entradas del archivo municipal en 14 páginas. El recorrido terminó cuando no hubo enlace de página siguiente. El lector deduplicó registros por ID y las entradas compartidas por URL.

Los 148 registros quedaron con `clase: pendiente`, sin filtrar por materia. Todas las entradas devuelven una fecha explícita, con 104 fechas distintas entre 2015-10-16 y 2026-12-04. Los 15 avisos de Gestiona conservan expediente, descripción, categoría y procedimiento originales; categorías: `Anuncios`, `Bandos`, `Empleo Público`; procedimientos: `Padrón Municipal de Habitantes`, `Procedimiento Genérico`, `Selecciones de Personal y Provisiones de Puestos`. No se expuso fecha final en esos registros. Las entradas de archivo incluyen la URL de su post y la página de archivo donde aparecieron, pero no mostraron adjuntos en las tarjetas del listado. Cada aviso de Gestiona enlaza a su vista previa oficial `https://fuenteelfresno.sedelectronica.es/preview-document/<UUID>`.

Ejemplos de cobertura transversal: el tablón incluye “Anuncio Decreto de Alcaldía aprueba bases conserje monitor Instalaciones Deportivas 2027” (empleo, publicado 2026-12-04), “Anuncio de notificación trámite de audiencia en expte bajas de oficio por inscripción indebida en el PMH” (padrón, fecha documentada 2026-11-12) y “Lista definitiva de candidatos a Jurado (Bienio 2025/2026)” (procedimiento genérico, 2025-01-14). La captura de evidencia está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Cobertura de proyectos y límites

La web municipal enlaza el Plan de Ordenación Municipal y sus documentos, pero no se verificó un feed oficial actualizado de expedientes de planeamiento ni un registro de licencias. Por eso `proyectos.enabled: false` y `licencias.enabled: false`; la publicación del plan base no se presenta como inventario de proyectos. `schedule.enabled: false` y `geocode.jitter_missing: false` según el alcance solicitado.

No se detectó una brecha en las fuentes incorporadas: Gestiona confirmó el final del tablón y el archivo terminó en su página 14. El listado histórico “Bando informativo” cubre publicaciones desde 2015-10-16, pero no se presenta como réplica completa de los avisos retirados de Gestiona ni como hemeroteca de todas las materias. No se afirma cobertura del BOP general ni de licitaciones independientes.
