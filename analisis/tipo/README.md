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
| `otro` | Otro trámite municipal | presupuesto, personal, órganos de gobierno, tasas, servicios, cultura, notificaciones |

Criterios de desempate: `guia_tipos.md`. La guía es la misma para el revisor ciego y para el LLM.

## Cómo se decide

1. **Reglas deterministas** (`reglas.py`, versión `tipo-2026-12-05.1`). Una sola fuente: en Python para la carga en local y, con `--sql`, la función `homes.radar_tipo_de` para las fichas nuevas. Se aplican en este orden: fuente licencia → asunto ajeno en el título (lista versionada `AJENO`) → instrumento urbanístico nombrado en el título (`URB`; manda si el título empieza por él, y si el asunto ajeno es solo el marco gana `DOMINA`) → clase del anuncio del tablón → instrumento del extractor → objeto de la investigación → registros y documentos de portales de planeamiento. Si nada encaja, la ficha queda **dudosa**.
2. **LLM solo para las dudosas**, en local y por lotes: 3.609 fichas (3,4 %). El resultado está en `llm_dudosos_2026-12-05.jsonl.gz` (tipo y confianza) y se carga con origen `llm`. Se respeta mientras no cambie el título (huella md5). Hasta el siguiente lote, una dudosa nueva recibe un tipo **provisional**: lo que dice hoy el sistema (urbanística, salvo `es_urbanismo=false` o `hace:no_urbanistico`, que pasan a otro trámite).

El SQL y el Python dan el mismo tipo en las 105.755 fichas de la copia local (`test_tipo_sql.py`).

## Precisión

- **Muestra ciega nueva de 100 fichas** (`muestra_ciega_2026-12-05.jsonl`): 60 al azar de las marcadas hoy como operación y 40 del archivo, sin repetir las de la auditoría. Las etiquetó un revisor que no veía la salida del sistema.
  - **Sistema completo: 92/100.** En «operación», 57/60 (95 %); en el archivo, 35/40 (87,5 %).
  - Reglas: 86/94 en las que deciden. LLM: 6/6 dudosas.
  - Fallos: un proyecto de urbanización y un plan especial de una subestación y de una fotovoltaica (salían como actividad), una expropiación para una rotonda (salía como obra; el revisor dijo patrimonio), dos registros y un PDF sin asunto (salían como urbanística), y un contrato de redacción del PGOU.
  - Después corregí tres reglas generales: «el título empieza por el instrumento», «Las Canteras» como topónimo y «núm.» confundido con NUM. Con ellas, 94/100, **pero esa cifra ya no es ciega**.
- **Verdad de la auditoría**: `muestra_clasificada.csv` y `verificacion/`, traducidas al tipo en `verdad_auditoria.py`. Las reglas aciertan 316 de 321 fichas decididas; 4 quedan dudosas. Las reglas se ajustaron viendo estos casos, así que la cifra es optimista.

## Recuento por tipo (copia local del 5-dic, 105.755 fichas)

| Tipo | Total | Planeamiento «operación» hoy | Planeamiento archivo | Anuncios | Licencias |
|---|---:|---:|---:|---:|---:|
| Operación urbanística | 76.754 | 16.050 | 60.324 | 380 | — |
| Licencia u obra | 18.898 | 777 | 1.612 | 109 | 16.400 |
| Otro trámite municipal | 6.335 | 1.417 | 4.885 | 33 | — |
| Actividad o medio ambiente | 1.660 | 717 | 842 | 101 | — |
| Normativa general | 1.577 | 498 | 1.052 | 27 | — |
| Patrimonio o suelo público | 531 | 181 | 309 | 41 | — |

Origen: 102.117 por regla, 3.609 por el LLM y 29 provisionales.

Efecto en «operación» (lo que se ve y avisa por defecto):
- Planeamiento: salen 2.813 de 19.640 (14 %; 1.417 otro trámite, 717 actividad, 498 normativa y 181 patrimonio) y entran 576. Estas últimas tenían `es_urbanismo=false` mal puesto: planes especiales, estudios de detalle, alineaciones…
- Anuncios: salen 193 de 663.

## Producto (migración `20261209060000_radar_tipo_registro.sql`)

- `homes.radar_tipo`: tipo, origen, motivo, versión y huella por ficha. `homes.radar_tipificar(ids)` la rellena; la llama `homes.radar_etiquetar`, así que entra en todos los refrescos sin redefinir `radar_refrescar` ni `radar_plan_calcular`.
- `homes.radar_indice`: columnas `tipo` y `expediente` (`clase='operacion' AND principal`). `operacion` = expediente de tipo urbanística u obra. `etapa` solo se rellena en urbanística y licencias. `instrumento` se vacía si es de otro tipo (un «Plan general» en una ordenanza de aguas).
- `homes.radar_buscar`: nuevo filtro `tipos` (lista). Sin él, todo funciona como antes, así que las búsquedas y avisos guardados no cambian. Con él, filtra los expedientes de esos tipos (y, en el archivo, también registros y documentos). La tarjeta y el mapa llevan el `tipo`.
- Web: casillas «Tipo de registro» en Afinar (filtro básico, para todos los planes), guardadas con la búsqueda. Etiqueta en la tarjeta: en lugar de la etapa cuando no tiene, o junto a los datos si es una licencia u obra. En la ficha: tipo en las etiquetas y, si no es operación, una nota en lugar del recorrido de etapas.

### Avisos (propuesta)

Cada búsqueda guardada decide qué tipos avisan: los avisos leen los ids con `radar_buscar` y los filtros guardados (`radarMatchingIds`). Por defecto, sin tocar el filtro, avisan las operaciones urbanísticas y las licencias u obras. Falta una pieza, en manos de la sesión de la ficha integrada: `homes.radar_eventos` solo genera eventos para `es_urbanismo AND clase='operacion' AND principal`. Para que avisen los demás tipos, debe usar `clase='operacion' AND principal`, sin `es_urbanismo`.

### Lo que no toca esta rama (coordinado con la migración integrada de fecha-hito/etapa)

`homes.radar_plan_calcular`, `radar_detalle`, `radar_tarjeta` y `radar_eventos`. He pedido a esa sesión:

1. Que la etapa sea NULL cuando el tipo de `homes.radar_tipo` no es `urbanistica`.
2. Que el instrumento sea NULL cuando `homes.radar_tipo_instrumento(instrumento)` es distinto del tipo.
3. El cambio de `radar_eventos` descrito arriba.

Hasta entonces, el vaciado de etapa e instrumento solo se ve en el índice, el buscador, las tarjetas y el mapa. La ficha abierta toma etapa, instrumento y tipo del índice (`radarDetail`).

## Aplicar (con OK del usuario)

1. Aplicar `supabase/migrations/20261209060000_radar_tipo_registro.sql` a mano, fuera de :38-:50.
2. `python3 analisis/tipo/subir.py analisis/tipo/llm_dudosos_2026-12-05.jsonl.gz --probar` (solo EXPLAIN) y, sin `--probar`, la carga por tandas de 2.000. Hace las decisiones del LLM, `radar_tipificar` de todo el índice, UPDATE directo de `radar_indice` (sin avisos), índice `(tipo, hito_fecha)` CONCURRENTLY por el puerto 5432, ANALYZE y caché.
3. Desplegar la web.

## Reproducir

```
python3 analisis/tipo/cargar_local.py <auditoria>/datos fichas.jsonl.gz
python3 analisis/tipo/reglas.py fichas.jsonl.gz tipo.json
python3 analisis/tipo/verdad_auditoria.py fichas.jsonl.gz
python3 analisis/tipo/generar_migracion.py
python3 analisis/tipo/test_tipo_sql.py [fichas.jsonl.gz]   # pgserver o DATABASE_URL
```
