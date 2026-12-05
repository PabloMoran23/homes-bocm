# Tipo de registro de las fichas de Radar

Auditoría del 5-dic-2026: una de cada cuatro fichas de planeamiento marcadas como «operación» no lo era. Eran suplementos de crédito, quioscos, la composición de la Junta de Gobierno, tarifas de agua… Como llevaban etapa, instrumento y ubicación, parecían operaciones reales. La decisión fue no ocultar nada: cada ficha lleva un **tipo de registro** que el cliente ve y por el que puede filtrar.

## Clasificación (lista cerrada)

| Código | Para el cliente | Qué entra |
|---|---|---|
| `urbanistica` | Operación urbanística | planeamiento, gestión, urbanización, ordenanzas de edificación, suelo rústico para edificar |
| `obra` | Licencia u obra | licencias, primeras ocupaciones, cédulas y certificados, obra pública (proyectos, licitaciones) |
| `actividad` | Actividad o medio ambiente | licencias de actividad, calificación ambiental, energía, telecomunicaciones, explotaciones |
| `patrimonio` | Patrimonio o suelo público | venta, subasta, cesión o arrendamiento de bienes públicos, concesiones demaniales, vías pecuarias |
| `normativa` | Normativa general | ordenanzas y reglamentos no urbanísticos, leyes y decretos sin ámbito |
| `otro` | Otro trámite municipal | presupuesto, personal, órganos de gobierno, tasas, servicios, cultura, notificaciones, páginas sin asunto |

Los criterios de desempate están en `guia_tipos.md`, la misma guía que usan el revisor ciego y el LLM.

## Cómo se decide

1. **Reglas deterministas** (`reglas.py`, versión `tipo-2026-12-05.2`). Hay una sola fuente: el mismo fichero clasifica en Python (carga en local) y, con `--sql`, genera `homes.radar_tipo_de` para las fichas nuevas. Orden de las reglas:
   1. fuente licencia;
   2. asunto ajeno en el título (`AJENO`, lista versionada);
   3. instrumento urbanístico nombrado en el título (`URB`): manda si el título empieza por él, y si el asunto ajeno es solo el marco gana `DOMINA`;
   4. clase del anuncio del tablón;
   5. instrumento del extractor;
   6. objeto de la investigación;
   7. registros de visores de planeamiento: urbanísticos si hay señal de ámbito (sector, suelo, ámbito, códigos como «UE-3» o «(SU-NC SE 2d)») y, **sin ninguna señal, otro trámite**.

   Cada alternativa de `AJENO`, `URB` y `DOMINA` empieza en límite de palabra (`palabra()`): «curso de» ya no casa con «concurso de», ni «licitación» con «felicitación», ni «antena» con «seixantena». «Puente» y «carretera» solo cuentan como obra si hay contexto de obra, así que «Puente Arce» o «Carretera de Moraleja (UR1)» ya no salen como obra. Si nada encaja, la ficha queda **dudosa**.
2. **LLM solo para las dudosas**, en local y por lotes: 3.779 fichas (3,6 %), en `llm_dudosos_2026-12-05.jsonl.gz` (tipo y confianza). Se cargan con origen `llm` y se respetan mientras no cambie el título (huella md5). Hasta el siguiente lote, una dudosa nueva recibe un tipo **provisional**: lo que dice hoy el sistema.

El SQL y el Python dan el mismo tipo en las 105.755 fichas de la copia local (`test_tipo_sql.py`).

## Precisión

Cada muestra tiene 60 fichas al azar de las marcadas hoy como operación y 40 del archivo, sin repetir las de la auditoría. Las etiqueta un revisor que no ve la salida del sistema.

| Muestra | Reglas | Total | En «operación» | En archivo |
|---|---|---:|---:|---:|
| Ciega 1 (`muestra_ciega_2026-12-05.jsonl`) | .1 | **92/100** | 57/60 | 35/40 |
| Ciega 2, nueva tras la revisión (`muestra_ciega_2_2026-12-05.jsonl`) | .2 | **95/100** | 59/60 | 36/40 |
| Muestra 1 con las reglas .2 (ya no es ciega) | .2 | 96/100 | 60/60 | 36/40 |

- En la muestra ciega 2, las reglas aciertan 89 de las 94 que deciden y el LLM, 6 de 6. Fallos:
  - un «Plan General de Accesibilidad» (sale urbanística; el revisor dice obra);
  - dos registros: una reforma de almacén y un área infantil;
  - un expediente de gestión de un servicio;
  - una página de visor.
- Contra la verdad de la auditoría (`verdad_auditoria.py`, sobre `muestra_clasificada.csv` y `verificacion/`), las reglas aciertan 316 de 321. Es una cifra optimista, porque las reglas se ajustaron viendo esos casos.

## Recuento por tipo (copia local del 5-dic, 105.755 fichas)

| Tipo | Total | Planeamiento «operación» hoy | Planeamiento archivo | Anuncios | Licencias |
|---|---:|---:|---:|---:|---:|
| Operación urbanística | 68.104 | 16.074 | 51.650 | 380 | — |
| Licencia u obra | 18.677 | 764 | 1.406 | 107 | 16.400 |
| Otro trámite municipal | 15.197 | 1.399 | 13.764 | 34 | — |
| Actividad o medio ambiente | 1.646 | 716 | 829 | 101 | — |
| Normativa general | 1.587 | 500 | 1.060 | 27 | — |
| Patrimonio o suelo público | 544 | 187 | 315 | 42 | — |

Origen: 101.976 por regla y 3.779 por el LLM. El archivo tiene muchos más «otro» que en la primera versión: son registros de visores sin ninguna señal de ámbito (UUID, nombres de página, trámites).

Efecto en «operación», que es lo que se ve y avisa por defecto:
- Planeamiento: salen 2.802 de 19.640 (14 %) y entran 582 que tenían mal puesto `es_urbanismo=false` (planes especiales, estudios de detalle, alineaciones…).
- Anuncios: salen 195 de 663.

## Producto (migración `20261209060000_radar_tipo_registro.sql`)

- **`homes.radar_tipo`**: guarda tipo, origen, motivo, versión y huella. La rellena `homes.radar_tipificar(ids)`, a la que llama `homes.radar_etiquetar`, así que entra en todos los refrescos.
- **`homes.radar_indice`**: nuevas columnas `tipo` y `expediente` (`clase='operacion' AND principal`).
  - `operacion` pasa a ser «expediente de tipo urbanística u obra».
  - `etapa` solo en urbanística y obra (la obra pública la conserva).
  - `instrumento` se vacía si es de otro tipo, como un «Plan general» puesto a una ordenanza de aguas.
- **`homes.radar_buscar`**: nuevo filtro `tipos` (lista). La tarjeta y el mapa llevan el tipo.
  - Sin `tipos`: igual que antes, operaciones urbanísticas y licencias u obras; en el archivo, todo.
  - Con `tipos`: expedientes de esos tipos; en el archivo, también registros y documentos.
  - **Con `ids` y `soloIds` (avisos) también se aplican operación y tipos.** Con `ids` sin `soloIds` (cartera, fichas sueltas) no se filtra.
- **Web**:
  - Casillas «Tipo de registro» en Afinar, como filtro básico para todos los planes, que se guardan con la búsqueda. En el archivo salen todas marcadas, porque ahí se ve todo.
  - Tarjeta: etiqueta del tipo en lugar de la etapa cuando no tiene, o junto a los datos si es licencia u obra.
  - Ficha: tipo en las etiquetas y, si no es operación, una nota en lugar del recorrido de etapas.
  - Mapa: el tipo cuando no hay etapa.

### Avisos por tipo

- **Quién recibe cada aviso.** Los avisos cruzan las fichas con eventos con cada búsqueda guardada (`alerts.ts` → `radarMatchingIds` → `radar_buscar` con `ids` y `soloIds`). Sin tipos, avisan las operaciones urbanísticas y las licencias u obras; con tipos, solo esos. La cartera avisa siempre.
- **Qué fichas generan eventos.** Lo cambia la migración `20261209070000_radar_avisos_por_tipo.sql`. `homes.radar_eventos` solo seguía `es_urbanismo AND clase='operacion' AND principal`; ahora sigue todo expediente principal, sin exigir `es_urbanismo`.
- **Estado inicial sin avisos falsos.** Antes de aplicar la 070000, `sembrar_estado.py` fija por tandas `radar_estado` de los expedientes que no lo tenían, leyendo de `radar_ficha`. La 070000 repite esa siembra al principio de la misma transacción. En la copia local son 2.157 expedientes principales de planeamiento con `es_urbanismo=false`, más los anuncios; la cifra exacta la da `--probar`.
- **Ojo con el relleno de la rama integrada.** `db/radar_ficha_backfill.py` (rama `radar-ficha-integrada`) fija `radar_estado` solo para las fichas con `es_urbanismo`. Si se relanza después de la 070000, los demás expedientes conservarían su estado antiguo y el cambio de reglas daría avisos de «nuevo hito» falsos. En ese caso hay que lanzarlo con el filtro `clase='operacion' AND principal`.

### Lo que no toca esta rama

`homes.radar_plan_calcular`, `radar_detalle` y `radar_tarjeta`, que redefine la migración integrada 20261209050000. Lo acordado con esa sesión: etapa e instrumento se vacían solo en la capa de presentación, es decir, en el índice y, desde él, en el buscador, las tarjetas, el mapa y la ficha (que los toma del índice en `radarDetail`). Hacerlo dentro de `radar_plan_calcular` tiene dos problemas:
- Es `LANGUAGE sql` y no puede leer una tabla que nace en una migración posterior.
- En el refresco corre antes que `radar_tipificar`. `radar_indice_sincronizar`, en cambio, corre después de los dos.

Pendiente: `radar_cache_opciones` solo ofrece en el desplegable los instrumentos de `operacion`. Los de otros tipos, como «Licencia de actividad» u «Ordenanza», no aparecen aunque se filtre por esos tipos.

## Aplicar (con OK del usuario, después de la 050000)

1. Aplicar `supabase/migrations/20261209060000_radar_tipo_registro.sql` a mano, fuera de :38-:50.
2. Ejecutar `python3 analisis/tipo/subir.py analisis/tipo/llm_dudosos_2026-12-05.jsonl.gz --probar` (solo EXPLAIN). Después, sin `--probar`, la carga hace por este orden:
   1. las decisiones del LLM;
   2. `radar_tipificar` de todo el índice;
   3. UPDATE de `radar_indice`, solo de las filas que cambian y sin avisos;
   4. el índice `(tipo, hito_fecha)`, CONCURRENTLY por el puerto 5432;
   5. `VACUUM (ANALYZE)` y la caché.
3. Desplegar la web. Habrá un conflicto trivial en `web/lib/radar-live.ts` con la rama integrada: rebasar sobre `main` cuando esté fusionada.
4. Avisos de todos los tipos, por separado:
   1. `python3 analisis/tipo/sembrar_estado.py --probar`;
   2. el mismo script sin `--probar`;
   3. aplicar `20261209070000_radar_avisos_por_tipo.sql`.

## Reproducir

```
python3 analisis/tipo/cargar_local.py <auditoria>/datos fichas.jsonl.gz
python3 analisis/tipo/reglas.py fichas.jsonl.gz tipo.json
python3 analisis/tipo/verdad_auditoria.py fichas.jsonl.gz
python3 analisis/tipo/generar_migracion.py
python3 analisis/tipo/test_tipo_sql.py [fichas.jsonl.gz]   # pgserver o DATABASE_URL
```
