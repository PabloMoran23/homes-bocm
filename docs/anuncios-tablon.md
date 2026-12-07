# Anuncios de tablones y boletines municipales

Los nuevos adaptadores deben recoger **todos** los anuncios que publiquen los tablones y boletines oficiales del ayuntamiento, sin filtrar por tema. La clasificación y la selección de los anuncios que aparecen en Radar se hacen después de la captura.

## Flujo

1. `anuncios_update` (paso del orquestador, en `update`, `backfill` y `all`, antes de `enrich_geometry`):
   - `municipio/gestiona_board.py` localiza el tablón (`portal.config.board_url` o el primer host `*.sedelectronica.es` del manifest) y lo lee entero. La primera página trae ~10 anuncios; el resto se carga pulsando «Mostrar más», una llamada AJAX de Wicket con cookie de sesión. `?page=N` **no** pagina. Tope: 60 clics (~600 anuncios).
   - Un manifest con `anuncios.enabled: true` guarda cada aviso con `clase: pendiente` y conserva la categoría y el procedimiento originales. Los tablones Gestiona descubiertos automáticamente usan las reglas de `municipio/anuncio_clase.py`.
   - Escribe `output/municipios/<slug>/anuncios.jsonl` y `anuncios_state.json` (`complete` = se leyó el tablón entero).
   - Es auxiliar: si el tablón falla devuelve `status: failed` sin `error`, así que el municipio no se aparca y proyectos/licencias siguen.
2. `sync_supabase` sincroniza además `homes.anuncio` (`db/anuncios.py`), en su propia escritura. Un fallo aquí no invalida la ingesta principal ni toca `last_ingest_at`.

Desactivar en un municipio: `anuncios: {enabled: false}` en el manifest. Forzar otra URL: `anuncios: {board_url: ...}`.

## Adaptadores nuevos

- En sedes Gestiona, fija `anuncios.enabled: true` y la URL oficial del tablón en `anuncios.board_url`. El lector compartido pagina y recupera todo el listado.
- En las demás sedes, añade `anuncios.lector: adapter` y la URL de referencia en `anuncios.board_url`. Implementa `read_anuncios(board_url) -> BoardResult` en la clase del portal. Documenta qué listados oficiales se consultan. Si el lector cubre varios listados, devuelve su unión sin duplicados.
- Incluye los archivos municipales y las réplicas oficiales del tablón, también cuando las aloje una diputación. El BOP general y las plataformas de contratación independientes son fuentes distintas.
- Conserva un ID estable que incluya la identidad de la fuente y el documento, el título, la URL oficial y, cuando estén disponibles, fechas de publicación y de fin, expediente, descripción, procedimiento, categoría y adjuntos. Deja vacías las fechas que la fuente no acredite.
- Recorre todas las páginas accesibles. Si hay un límite, un fallo intermedio o una fuente inaccesible, devuelve `truncated=True` para incorporar lo recuperado sin retirar anuncios anteriores. Solo considera completo un tablón vacío si la fuente así lo confirma.
- Valida en local mediante `python -m municipio run --municipio <slug> --step anuncios_update`. Revisa `anuncios.jsonl` y `anuncios_state.json`. Un manifest explícitamente configurado solo para anuncios puede sincronizar el tablón aunque no haya proyectos ni licencias.

### Lectores opcionales en municipios existentes

Los adaptadores canónicos de Arcos de la Llana (`arcos-de-la-llana`, INE 09023) y El Pinar de El Hierro (`el-pinar`, INE 38901) incorporan un lector de anuncios que se puede seleccionar con `anuncios.enabled: true`, `anuncios.lector: adapter` y el `anuncios.board_url` correspondiente. Los manifiestos conservan su configuración actual.

- Arcos de la Llana recorre todas las páginas accesibles de su sede Gestiona con el lector compartido. [Tablón municipal](https://arcosdelallana.sedelectronica.es/board/)
- El Pinar de El Hierro combina Gestiona con el histórico y el catálogo de ordenanzas. Antes de activar la captura ampliada en producción, hay que corregir la identificación territorial de la ficha existente de `el-pinar`. [Tablón Gestiona](https://elpinardeelhierro.sedelectronica.es/board/) · [Archivo municipal](https://transparencia.aytoelpinar.org/publico/tablon) · [Catálogo de ordenanzas](https://transparencia.aytoelpinar.org/publico/ordenanzas)

## Tabla `homes.anuncio`

Esquema en `db/schema_anuncio.sql` (también migración `20261126120000_anuncio.sql`; la ingesta lo crea si falta, como la cola de fallos).

- `id`: estable entre lecturas. Gestiona usa `gestiona-` + hash de sede y UUID del documento.
- `first_seen_at` / `last_seen_at` / `retirado_at`: el tablón solo muestra lo vigente. Un anuncio que no aparece en una lectura **completa** se marca retirado; si vuelve, se reactiva.
- `clase: pendiente` identifica los registros disponibles para la clasificación posterior. Quedan fuera de la selección automática de Radar mientras conservan esa marca.
- `clase_regla` distingue clasificaciones por `catalogo`, `texto`, `manual` o `investigacion`. Una nueva captura conserva las clasificaciones manuales y de investigaciones.
- `visible_radar`: `NULL` = sin decidir. La ingesta nunca lo toca.
- `raw`: columnas extra del tablón y datos de captura.

## Clases

`empleo_publico`, `vivienda_protegida`, `expropiacion`, `enajenacion_patrimonio`, `contratacion_adjudicacion`, `contratacion_licitacion`, `ambiental`, `energia`, `planeamiento`, `licencia_actividad`, `licencia_obra` (subclases `primera_ocupacion`, `demolicion`, `suelo_rustico`), `subvencion`, `hacienda_presupuesto`, `normativa`, `convenio`, `organos_gobierno`, `padron_elecciones`, `sancion`, `notificacion`, `bando_aviso`, `urbanismo_otro`, `otros`.

Manda el procedimiento/categoría del catálogo de la sede si da una clase específica; si no, el título y la descripción. Excepciones: si el título nombra planeamiento, expropiación, enajenación, vivienda protegida o energía, manda el título (salvo empleo público). Ojo: en Gestiona «Licencias de Ocupación» es ocupación de vía pública, no primera ocupación.

Para reclasificar los tablones que usan reglas, sube `REGLAS_VERSION`. La siguiente lectura rehace las clases calculadas por catálogo o texto.
