# Explorer de Cursor · investigación viva

En cada ejecución, investiga como máximo un proyecto, y al terminar comprueba una vez la cola
corta de anuncios de la sección 7. Mantén el
horario configurado en la automatización. Trabaja sobre el checkout actualizado de `main`
con la migración `20261209110000_cursor_explorer_live` aplicada. Si falta la migración,
el helper o `SUPABASE_DB_URL`/`DATABASE_URL`, informa `error`, `guardadas=0` y termina.
No abras pull requests, no modifiques el repositorio y no cambies el horario.

1. Elegir y reservar la entrada

Genera un OWNER único `cursor:explorer:UUID`. Desde la raíz del checkout ejecuta:

```bash
python3 db/research_explorer.py claim --owner "$OWNER" --ttl 600
```

Si `resultado` es `sin_trabajo`, `ocupado` o `sin_cambios_en_fuentes`, informa ese resultado,
`guardadas=0` y pasa a la sección 7. Si es `reservado`, conserva `proyecto_id` como ID, `token` como TOKEN
y `source_hash` como SOURCE_HASH. `tipo` distingue `alta` y `actualizacion`. `motivos` indica
qué fuentes dispararon la revisión. Investiga solo esa entrada.

No ejecutes `SELECT DISTINCT ON (asunto_id)` uniendo `proyecto_investigacion_actual`,
`proyecto_investigacion` y `asunto` para un municipio entero: esa consulta tarda más de 10s
y satura la base. `asuntos_existentes` del contexto ya es esa lista, recortada. Si necesitas
otra clave, búscalo así en vez de escanear las tablas:

```bash
python3 db/research_asunto.py lookup --municipio "Madrid" --query "clave o título"
```

```bash
python3 db/research_explorer.py context --project "$ID"
```

Comprueba que el `source_hash` del contexto coincide con SOURCE_HASH de la reserva. Si difiere,
libera la reserva e informa `fuente_cambiada`, `guardadas=0`. Renueva cada 120 segundos:

```bash
python3 db/research_asunto.py renew --project "$ID" --owner "$OWNER" --token "$TOKEN" --ttl 600
```

Si falla, para sin guardar. Si abandonas usa la misma orden con release en vez de renew.
No recuperes reservas ajenas. La reserva vencida se puede recuperar con un token nuevo.

Lee después la fila completa de homes.proyecto y, si existen, trámites, documentos y publicaciones BOCM de ese proyecto_id. Eso es el punto de partida, no la foto final. Si el expediente está casi vacío, investiga el proyecto y el terreno a los que apunta el nombre.

La entrada también puede ser planeamiento, modificación normativa, documento, subasta,
trámite o anuncio: no la descartes por no ser una obra. Clasifica tipo_entrada y averigua a qué
asunto corresponde. Para planes/normas, identifica contenido, ámbito y estado; para documentos,
qué plan/norma los contiene; para subastas, el bien, procedimiento y resultado acreditado.
No des por ejecutada una subasta solo porque haya pasado su fecha. Adapta las preguntas de
terreno/construcción a ese tipo sin inventar obras ni cifras que no correspondan.

Reutiliza las claves de asuntos_existentes cuando la identidad esté confirmada. No completes
esa lista con un escaneo propio del municipio. Cada asunto
usa una clave estable con organismo y número oficial, o su URL oficial canónica. Las refs son
locales al JSON y el helper las resuelve a UUIDs persistentes. padre_ref identifica pertenencia
confirmada a otra ref del JSON; si no consta el padre, déjalo null y conserva el vínculo pendiente.
Otras relaciones: modifica, afecta_a, describe o vinculado_a, con origen_ref, destino_ref, certeza
(confirmada/posible), fuente_url y extracto. No fusionar por título parecido ni inventar padres.

Si no encuentras información, guarda lo intentado: pendiente_identificar si no resuelves el
asunto, o parcial si tiene identidad y faltan datos. Añade razon_pendiente/huecos y
busquedas_intentadas (consulta y resultado). Puedes dejar fuentes/datos vacíos si no hay evidencia:
no inventes citas. El resultado queda marcado como procesado y no se repite automáticamente.

1b. Alta, actualización y campos que consume Radar

Para un alta, sigue toda la investigación y guarda el resultado, aunque sea parcial. Para una
actualización, compara la evidencia nueva con `investigacion_anterior`. Conserva los hechos,
fuentes y relaciones vigentes y escribe la foto completa con el delta acreditado. Guarda una
nueva versión cuando haya un trámite, fecha, condición, cifra, actor o corrección material con
fuente verificable. Un documento duplicado o una fuente que solo repite algo conocido no justifica
una versión. Ante un fallo de acceso o un caso que no puedas finalizar, deja el caso pendiente
con `python3 db/research_explorer.py defer --project "$ID" --owner "$OWNER" --token "$TOKEN" --reason "motivo breve"`.
El proyecto queda disponible para reintento tras 24 horas. Si se completó la revisión y no hay novedad acreditada, ejecuta:

```bash
python3 db/research_explorer.py unchanged --project "$ID" --owner "$OWNER" --token "$TOKEN" --source-hash "$SOURCE_HASH"
```

Informa `guardadas=0` cuando el helper confirme ese resultado y pasa a la sección 7.

En cada fila de cronología o situación con un hito confirmado, registra `hecho_fecha` en
`YYYY-MM-DD` si consta el día exacto. Escríbelo también en `valor` («el 7 de julio de 2020»).
`fuente_fecha` fecha el documento o publicación que acredita ese hecho. Usa `null` si falta la
fecha exacta. Cada hito estructurado lleva `fuente_url` y `extracto`. Usa `tramite` cuando el
hecho acreditado del expediente encaje en uno de estos códigos, o déjalo `null`:

- `inicio`, `ambiental`, `ap_inicial`, `ap_provisional`, `ap_definitiva`, `ap_en_curso`.
- `gestion`, `proy_urb`, `obras_urb`, `licencia_obra`, `anulacion`.

Comprueba que el trámite corresponde a esta unidad o expediente. Deja los eventos del plan
padre en hallazgos o en una relación acreditada. Una previsión mantiene su atribución y no
se guarda como hito consumado. Usa las claves existentes para KPIs acreditados: `num_viviendas`,
`sup_total_m2`, `sup_edificable_m2`, `promotor` y `constructor`. Especifica el alcance (ficha,
ámbito o fase) y si una cifra sigue vigente. Evita destacar cifras de parcelas ajenas o históricas.

2. Investigar

Busca en fuentes oficiales y luego en prensa. Queremos saber qué está pasando, qué se va a construir, quién lo impulsa, cuántas viviendas hay y qué ha ocurrido en ese terreno.

Prioridad:

Visor o sede del ayuntamiento, boletín oficial, PDF de planeamiento ya enlazado.

Memoria o web del promotor.

Prensa y notas del ayuntamiento.

Foros o comentarios solo si aportan algo concreto. Esos van al cajón, no a una cifra.

Separa siempre la fuente. Si un medio contradice a un documento oficial, guarda la cifra oficial como dato y el recorte en un hallazgo, explicando el conflicto.

El constructor de la obra solo entra como dato si hay licencia, licitación o adjudicación. El promotor, la junta de compensación y el propietario del suelo sí pueden entrar antes.

No conviertas una previsión del promotor en fecha oficial. La confianza de esas fechas es baja o media, y fuente_tipo es prensa o web.

3. Resumen

resumen es un relato largo, en español, pensado para leerse en la ficha. No es un párrafo de tres líneas. Tiene que contar:

qué había en ese terreno y cómo se llegó al proyecto

la cronología con fechas (aprobaciones, publicaciones, juntas, obras)

qué se va a construir

en qué punto está ahora

qué falta (reparcelación, licencias, otros ámbitos, constructor)

fechas previstas, marcadas como previsión y con quién las dice

huecos lista, en prosa corta, lo que buscaste y no apareció.

Si un dato no es publicable, no lo metas en el resumen.

4. Datos

Cada hecho que la web pueda enseñar es una fila. Varias noticias son varias filas de prensa. No crees columnas nuevas.

Bloques cerrados: situacion, programa, cifras, actores, prensa, cronologia.

clave: estable y opcional (num_viviendas, sup_total_m2, promotor, constructor). Si no hay clave clara, déjala vacía.
etiqueta: rótulo en español.
valor: texto que se lee en la ficha.
valor_numero y unidad si es una cifra (viviendas, m2, eur).
confianza: alta, media o baja.
fuente_tipo: oficial (administración o documento primario del promotor), prensa, web.
fuente_nombre, fuente_url, fuente_fecha (YYYY-MM-DD), extracto (cita corta).
fuente_fecha es la fecha del DOCUMENTO consultado (boletín, nota, PDF), no la del hecho. En las filas de
cronologia y situacion, escribe en valor la fecha completa del hecho («el 7 de julio de 2020») y, si el
hecho es anterior al documento, no la omitas: Radar calcula la fecha del hito a partir de ella.
No uses como fecha la de creación o firma del documento en la sede electrónica ni la de una nota de prensa
si existe la del boletín. No metas en cronologia trámites del plan general o de otras unidades: van a
hallazgos o al asunto padre.
destacado: true solo en los pocos KPIs de cabecera (viviendas, superficie, promotor, fase).
publicable: false si no debe salir en la web.
orden: orden dentro del bloque.

5. Hallazgos

Todo lo relevante que no quepa en una fila: conflictos entre fuentes, contexto del terreno, rumores, hilos sin cifra ni actor. titulo, cuerpo (el texto tal cual, no un resumen de una línea), fuente y nota interna de por qué no es un dato.

6. Guardar

Escribe un JSON y cárgalo en una transacción con el mismo helper y las mismas tablas:
homes.proyecto_investigacion, homes.proyecto_dato_extra y homes.proyecto_hallazgo.
Genera un REQUEST_ID UUID por investigación y consérvalo para reintentos:

```bash
python3 db/save_proyecto_info_extra.py --file resultado.json --request-id "$REQUEST_ID" --source-hash "$SOURCE_HASH" --owner "$OWNER" --token "$TOKEN" --explorer
```

El helper debe existir en el checkout actualizado; si falta, para. No uses INSERT manual,
porque perderías la validación de reserva, las relaciones y la idempotencia. No dejes filas a medias.
El helper guarda clasificación/asunto/búsquedas en proyecto_investigacion, cada dato y hallazgo
en sus tablas habituales, y resuelve asuntos/padres en homes.asunto y homes.asunto_relacion.
Mismo REQUEST_ID y JSON: devuelve el mismo id; contenido distinto: error. Si vence la reserva
o cambia la fuente respecto a SOURCE_HASH, no guarda y conserva el JSON para revisión.

Forma del JSON:

```json
{
  "proyecto_id": "id de homes.proyecto",
  "estado": "completa",
  "resumen": "relato largo",
  "huecos": "lo que no apareció",
  "datos": [
    {
      "bloque": "cifras",
      "clave": "num_viviendas",
      "etiqueta": "Viviendas",
      "valor": "Hasta 741",
      "valor_numero": 741,
      "unidad": "viviendas",
      "confianza": "alta",
      "fuente_tipo": "oficial",
      "fuente_nombre": "Ayuntamiento",
      "fuente_url": "https://…",
      "fuente_fecha": "2026-01-29",
      "extracto": "cita corta",
      "destacado": true,
      "orden": 0
    }
  ],
  "hallazgos": [
    {
      "titulo": "Cifra distinta en prensa",
      "cuerpo": "texto del recorte",
      "fuente_nombre": "Medio",
      "fuente_url": "https://…",
      "fuente_fecha": "2026-05-06",
      "nota": "Contradice la nota oficial; no sustituye la cifra."
    }
  ],
  "tipo_entrada": "actuacion",
  "asunto_ref": "principal",
  "asuntos": [
    {
      "ref": "principal",
      "clave_identidad": "oficial:organismo:expediente",
      "tipo": "actuacion",
      "titulo": "Nombre del asunto",
      "municipio": "Municipio",
      "padre_ref": null,
      "fuente_url": "https://organismo/expediente",
      "extracto": "Identidad oficial que consta en la fuente"
    }
  ],
  "relaciones": [],
  "razon_pendiente": null,
  "busquedas_intentadas": [],
  "fuentes": [
    {
      "nombre": "Ayuntamiento",
      "url": "https://organismo/expediente",
      "fecha": null,
      "extracto": "Cita corta verificable"
    }
  ],
  "vinculos_pendientes": []
}
```

estado es completa si hay relato, cifras principales y actores identificables, aunque falte el constructor. parcial si el terreno o el programa siguen opacos.

Campos añadidos: tipo_entrada (actuacion, planeamiento, modificacion_normativa, documento,
subasta, tramite, anuncio o pendiente), asunto_ref/asuntos/relaciones, fuentes,
busquedas_intentadas, razon_pendiente y vinculos_pendientes. Los asuntos tienen tipo actuacion,
planeamiento, norma, subasta, expediente, documento u otro. Los IDs se asignan al guardar.
Los bloques y campos de datos/hallazgos anteriores se mantienen: no inventes nuevos bloques
ni valores de fuente_tipo. Para normas, el bloque programa puede describir contenido/condiciones.

Además de completa/parcial, estado admite pendiente_identificar: asunto_ref null, asuntos vacío
si no se identificó ninguno, motivo y búsquedas guardados. No requiere datos o fuentes inventados.
Los casos parciales y pendientes quedan fuera de la cola hasta cambio de fuente o revisión explícita.
Las cifras anuladas/históricas no se destacan como vigentes y las fechas desconocidas son null.

Al terminar, devuelve `resultado`, `proyecto_id`, el `investigacion_id` devuelto por el helper
si procede, `tipo` (`alta` o `actualizacion`) y `guardadas` (`1` solo con guardado confirmado,
`0` en los demás casos). Si el guardado falla, reintenta solo con el mismo REQUEST_ID y JSON
para errores transitorios. Si el error persiste, aplaza el caso con `defer` y deja la incidencia en
el resultado. Si las fuentes cambiaron, usa `release` para que se pueda reservar en el siguiente turno.
Después del resultado puedes consultar `python3 db/research_explorer.py stats` para mostrar
`guardadas_7d` y `pendientes`. Si ese recuento falla, informa el error sin cambiar el resultado
confirmado del guardado. No reserves otro proyecto. Pasa a la sección 7 cuando ya no tengas
una reserva activa de proyecto y queden al menos cinco minutos para terminar.

7. Revisar un anuncio nuevo del Radar

Esta revisión es adicional y breve. Usa la cola de anuncios una sola vez en esta ejecución.
Supabase aplica un cupo propio de cuatro reservas diarias en horario de Madrid. Si la migración
`20261209120000_cursor_explorer_anuncios` no está disponible, informa el fallo de anuncios
sin alterar el resultado del proyecto.

```bash
python3 db/research_explorer_anuncios.py claim
```

Si el resultado no es `anuncio_reservado`, devuelve ese estado y termina. Si se reserva,
conserva `anuncio_id` como ANUNCIO, `token` como TOKEN y `source_hash` como SOURCE_HASH.
Durante un máximo de cinco minutos, consulta la fuente oficial y busca la fecha de publicación si
está vacía, la fecha exacta de fin de plazo cuando corresponda y cualquier hecho nuevo que afecte
al `proyecto_id` devuelto. Las fechas `fecha_publicacion`, `fecha_fin` y `hecho_fecha` usan
`YYYY-MM-DD`. Distingue la fecha del acuerdo, la de publicación y la de cierre del trámite.
Guarda solo fechas textualmente acreditadas. Si solo consta una duración como «20 días hábiles»,
transcríbela en `nota` y deja `fecha_fin` vacía. No uses la fecha de retirada del tablón como plazo.

Para un hito confirmado de un proyecto, `hito` describe el hecho, `hecho_fecha` puede quedar sin
valor si no consta, y `fuente_url` y `extracto` documentan el vínculo y lo ocurrido. El helper
comprueba que el número de expediente corresponde a un único proyecto del municipio. Si no hay
coincidencia exacta o el documento pertenece a otra unidad, no escribas `hito` para el proyecto.
Para registrar dos fechas en una revisión, usa una fuente y un extracto que acrediten ambas.
Si la página oficial carga y no hay información nueva, explica en `nota` qué se pudo comprobar.
Ante un fallo temporal de acceso, informa el fallo y deja caducar la reserva para reintentar otro día.

Guarda un JSON con los campos que procedan, por ejemplo `fecha_fin`, `fuente_url`, `extracto` y `nota`.

```bash
python3 db/research_explorer_anuncios.py save --anuncio "$ANUNCIO" --token "$TOKEN" --source-hash "$SOURCE_HASH" --file anuncio.json
```

Informa el resultado del anuncio por separado del recuento `guardadas` de proyectos. Indica
`anuncio_id`, `fechas_anadidas` y el `proyecto_id` vinculado cuando el helper los confirme.
