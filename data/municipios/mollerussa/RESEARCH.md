# Mollerussa: captura municipal

Revisión y captura efectuadas el **2026-12-07** (hora local). Identificadores: INE `25137`, provincia Lleida, comunidad autónoma `catalunya`.

## Anuncios oficiales

- La sede municipal enlaza “Tauler d'anuncis” a [e-TAULER de Mollerussa en AOC](https://tauler.seu-e.cat/inici?idEns=2513700000), un tablón municipal dedicado. El enlace se verificó desde la [sede electrónica municipal](https://valid.mollerussa.cat/catala/eMiservicio/41E6BF9D755E4825AF8E6B49E85B5079.asp), operada por Absis/eConstruye.
- Captura: `POST https://tauler.seu-e.cat/api/edictes?page=N&size=25&sort=dataPublicacioEfectiva%2Cdesc&ens=2513700000&locale=ca`, con filtros vacíos (`conceptes=[]`, `cerca=""`, `destacat=null`) y estado combinado `0`. Se recorrieron las páginas 0–68 (69 solicitudes), sin bucles ni fallos; el API informó 69 páginas y 1.716 avisos. Unión deduplicada por identificador estable `mollerussa-etauler-{id_edicte}`. La lectura observada no tuvo truncamiento.
- La captura contiene 23 avisos `ACTIU` y 1.693 `HISTORIC`, incluidos todos los temas (por ejemplo, bajas de oficio de padrón, convocatoria del pleno, empleo, ayudas y contratación según aparezcan en las páginas). No se aplican filtros de materia ni fecha.
- Los 1.716 registros documentaban fecha de publicación y fecha de retirada. Rango de publicación: `2018-11-19`–`2026-12-04`. El API publica título y descripción, etiquetas de estado y clasificadores originales; estos clasificadores fueron mayoritariamente `Procedència / Procedència interna` (1.705), con 7 `Interna - Àrea de gestió`, 3 `Procedència externa` y 1 `Externa / Consell Comarcal del Pla d'Urgell`. El API no proporcionó un procedimiento separado; queda vacío. Se conserva el enlace de detalle y el endpoint oficial de evidencia del documento.
- Evidencia reproducible de respuestas fuente: [página 0](../../../evidence/etauler-pages/etauler-page-0000.json) y el resto `etauler-page-0001.json` a `etauler-page-0068.json`. Resultado de runner: [anuncios.jsonl](../../../evidence/anuncios.jsonl), estado completo [anuncios_state.json](../../../evidence/anuncios_state.json).
- La sede enlaza además al [perfil del contractant municipal](https://www.mollerussa.cat/ajuntament/perfil-del-contractant/), servicio de contratación separado que no es el tablón general municipal. No se cuenta como falta de cobertura. Los diarios oficiales generales tampoco se incorporan como si fueran un espejo dedicado del tablón.

## Planeamiento y proyectos

- La página municipal de [Urbanisme](https://www.mollerussa.cat/municipi/urbanisme/) dirige a su apartado **Planejament urbanístic** y al [directorio municipal de documentos filtrado por planeamiento](https://www.mollerussa.cat/ajuntament/directori-de-documents/?f=docs%2FUrbanisme%2FPlanejament+Urban%C3%ADstic). El directorio ofrece PDFs de instrumentos, modificaciones, planes parciales, proyectos de reparcelación y anuncios/edictos correspondientes.
- Se verificaron 366 enlaces PDF publicados bajo la ruta municipal de planeamiento; la captura de proyecto conserva el título y el URL de cada PDF. El directorio no aporta fechas documentales consistentes en el listado ni geometrías vinculadas. No se inventan coordenadas o fechas y `publication_ready` queda `false`.
- Resultado del inventario de planeamiento: [proyectos.jsonl](../../../evidence/proyectos.jsonl). No se habilita el feed de licencias porque no se encontró un registro fiable de licencias concedidas. Agenda desactivada. No se aplica jitter a ubicaciones ausentes.

## Cobertura y límites

La captura representa el listado público que expone el e-TAULER municipal, tanto vigente como histórico. No se descubrió otra lista de anuncios municipales independiente que duplicara o ampliara este tablón. La página de detalle ofrece evidencia pública por anuncio; la captura guarda el endpoint de evidencia, sin descargar contenido binario. El índice de planeamiento es un inventario documental, no una fuente geográfica de proyectos.
