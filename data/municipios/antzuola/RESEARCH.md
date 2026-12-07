# Antzuola — INE 20011

Verificación y captura directa: 2026-12-06. Fuentes consultadas con acceso
público de solo lectura.

## Tablón y listas oficiales

- [Sede electrónica de Antzuola](https://udal.egoitza.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/home.do?De=CA011), alojada por Gipuzkoa. El menú «Exposición pública» enlaza al [listado de expedientes en exposición](https://udal.egoitza.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/tablonPublico.do). HTTP 200; el contenido declara expresamente «Ez da espedienterik aurkitu» (no se encontraron expedientes). No hay páginas de filas activas en esta captura.
- La misma portada oficial enlaza al [listado de ofertas de empleo](https://udal.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/011?idioma=es). HTTP 200; lista 3 avisos: Alguacil-Notificador/a (1 Plaza), Operario(a) de Limpieza Viaria (1 Plaza) y Operario(a) de Limpieza de Edif. M. (1 Plaza). La fuente no da fechas de publicación en el listado. Se conserva categoría «Ofertas de empleo» y procedimiento «Convocatoria pública de empleo».
- Captura combinada: 2 páginas/listas consultadas, 3 avisos, 3 IDs estables, 0 fechas acreditadas. Cada detalle enlazado desde la lista; no se han inventado fechas ni datos de expediente. Nuevas capturas quedan como `pendiente` en el pipeline.

## Cobertura y límites

La lectura del listado activo de exposición quedó vacía según el propio mensaje oficial y no se toma por fallo. La lista de empleo sí produjo avisos. El sitio municipal tiene páginas sectoriales para [Hirigintza](https://antzuola.eus/udala/hirigintza), [contratación](https://antzuola.eus/tramiteak-eta-agiriak/kontratugilearen-profila), subvenciones y normativa; estas pueden publicar documentos municipales independientes, pero no se verificó un índice/archivo exhaustivo común que permita incorporarlos con el lector actual. El perfil de contratación es una fuente útil, pero sus procedimientos de licitación son un servicio separado y quedan fuera de esta captura. El archivo general del Boletín Oficial de Gipuzkoa tampoco se incluye: no es un espejo dedicado exclusivamente al tablón municipal.

Por esos listados municipales sectoriales no recorridos, el lector marca `truncated=true` aunque las dos listas configuradas respondieran correctamente. La captura no representa todos los avisos históricos ni todas las publicaciones sectoriales. No se halló un tablón municipal Gestiona.

## Planeamiento, licencias y otras salidas

La página de Hirigintza presenta documentos e información sobre el plan general, pero no se verificó un feed estable con inventario completo de anuncios/proyectos y estado; por ello `proyectos.enabled=false`. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`. No se aportan geometrías.

## Evidencia local y validación

La ejecución de `municipio.anuncios_runner.update` escribió `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` en el directorio de evidencia del lote. Resultado: 3 filas, 2 listas consultadas, `complete=false` por cobertura parcial. Pruebas deterministas: `python -m unittest municipio.test_antzuola` (2 pasan), incluyendo aviso de empleo no urbanístico y unión de páginas sucesivas.
