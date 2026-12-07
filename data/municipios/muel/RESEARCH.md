# Muel: fuentes municipales y cobertura

Captura comprobada el **2026-12-06** mediante acceso público de solo lectura.
El resultado local está preservado en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`.

## Fuentes oficiales de avisos

1. [Tablón de anuncios de la sede electrónica de Muel](https://muel.sedelectronica.es/board/)
   (Gestiona). Se leyó la página inicial y se siguió una llamada «Más
   publicaciones» de Wicket. El lector compartido devolvió **37 avisos**;
   conservó todos los registros del tablón, incluidas las categorías originales
   de órganos de gobierno (21), anuncios (7), presupuesto (4), ayudas y
   subvenciones (3), ordenanzas y reglamentos (1) y urbanismo (1). Se
   documentaron fecha de publicación, expediente, procedimiento, descripción y
   categoría en los registros de sede donde esos campos están publicados.

2. [Archivo Bando del sitio oficial del Ayuntamiento](https://muel.es/category/bando/).
   Se recorrieron sus **2 páginas** y se abrieron los **13 artículos** enlazados
   para conservar el texto publicado y los adjuntos. El archivo clasifica todos
   esos registros como «Bando» y publica su fecha: del **2021-08-27** al
   **2023-10-27**. Se encontraron enlaces a documentos en 2 artículos. La
   [página municipal Bando](https://muel.es/bando/) fue revisada también; sus 13
   entradas enlazan a los mismos artículos del archivo y no añaden otra página
   de registros.

El lector combinó ambas fuentes por ID estable sin duplicados. La captura final
contiene **50 avisos** (37 de la sede y 13 del archivo municipal), con fechas
publicadas en el rango **2021-08-27 a 2026-12-02**. Los 50 tienen título,
categoría, URL y fecha; los 37 de Gestiona tienen además expediente y
procedimiento; 49 tienen descripción no vacía y 2 incluyen enlaces de adjuntos.
La sede no publica fecha de fin para estos registros. Los anuncios del sitio
municipal no publican expediente ni procedimiento; se mantiene vacía esa
información. No se infieren fechas.

Páginas de contenido recorridas durante la captura: 2 solicitudes del tablón
Gestiona (página y una respuesta Wicket) y 15 del sitio municipal (2 páginas del
archivo y 13 páginas de artículos). Estado de `anuncios_state.json`:
`complete: true`, `rows: 50`, `clicks: 2`. No hubo páginas fallidas, límites ni
bucles en esta lectura.

## Límites y exclusiones documentados

- El sitio municipal Bando solo ofrece 13 artículos en su archivo público
  consultado; los artículos son antiguos. Se capturan todos los que la lista
  expone, sin limitar por fecha ni tema. La página de inicio del Ayuntamiento
  muestra además una selección de bandos, cubierta por el archivo enlazado.
- El [Boletín Oficial de la Provincia de Zaragoza (BOPZ)](https://bop.dpz.es/)
  es un boletín provincial general, no un espejo municipal dedicado. Aunque los
  avisos de Muel citan publicaciones del BOPZ, el flujo provincial completo se
  excluye según el alcance municipal. El [perfil de contratante de la sede](https://muel.sedelectronica.es/)
  enlaza un servicio de contratación separado; no es un tablón municipal y no
  se incorpora.
- Se detectó el [portal de transparencia de Muel](https://muel.cumpletransparencia.es/)
  y una ruta de planeamiento vinculada desde ese portal, pero la lectura directa
  de la ruta de documentos devolvió **403 Forbidden**. No se usa como feed de
  avisos. Como alternativa oficial verificable, el Gobierno de Aragón mantiene
  el [archivo SIUa de planeamiento](https://idearagon.aragon.es/SIUa/archivo/buscador)
  y la [ficha geográfica oficial de Muel](https://icearagon.aragon.es/fichaDescarga/fichaDescarga_50181.html).
  Estos recursos dan acceso al PGOU vigente y a información cartográfica; no se
  verificó un inventario abierto de expedientes de proyectos municipales.
  Por eso `proyectos.enabled` permanece en `false`; no se confunde el PGOU
  vigente con proyectos en curso. `licencias.enabled` y `schedule.enabled`
  también están desactivados, y `geocode.jitter_missing` está en `false`.

## Implementación

`municipio.adapters.muel:MuelAyuntamientoAdapter` combina el lector compartido
Gestiona y el lector determinista del archivo Bando, deduplica por ID estable y
marca la unión como truncada si falla una página o un artículo. Los avisos
quedan con `clase: pendiente` para la clasificación posterior compartida. Las
pruebas locales se ejecutan con:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_muel
```
