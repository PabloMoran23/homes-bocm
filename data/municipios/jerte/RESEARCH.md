# Jerte — INE 10107

Verificación en vivo: 2026-12-06. La captura municipal usa el tablón oficial de
la sede electrónica Gestiona. Se preserva todo el contenido que expone el
tablón, sin selección por categoría, fecha o palabras clave.

## Fuentes y cobertura

- [Tablón oficial](https://jerte.sedelectronica.es/board/) — HTTP 200. La página
  expone seis filas en una sola página y no presenta el control de paginación
  `Mostrar más`. El lector compartido visitó esta página (1 página, 0 clics),
  devolvió 6 anuncios y `truncated: false`.
- [Inicio de la sede](https://jerte.sedelectronica.es/info.0) — HTTP 200. Su
  tablón de portada enseña tres avisos y el botón «Más publicaciones». Una
  petición Wicket pública adicional expone los tres restantes; la respuesta
  siguiente oculta el botón. Los seis registros corresponden a los mismos seis
  documentos de `/board/`, así que no se añaden duplicados. Esta vista no ofrece
  un histórico separado ni una página de archivo del tablón.
- [Portal de transparencia](https://jerte.sedelectronica.es/transparency) — HTTP
  200. Expone categorías de documentación de transparencia, entre ellas
  Urbanismo, Obras Públicas y Medio Ambiente (186), Contratación (4) y Empleo
  (3). Es un catálogo temático de transparencia, no un archivo dedicado de
  anuncios del tablón; no se mezcla con la captura de anuncios.
- [Portal municipal](https://www.jerte.es/) — el acceso HTTP directo devolvió
  403. La sede enlaza como alternativas oficiales el tablón anterior y el
  servicio [Bando Móvil](https://bandomovil.com/jerte), de avisos vecinales. No
  es otro tablón o boletín oficial municipal.

El tablón capturado contenía estos documentos:

| Fecha de publicación | Título | Expediente | Procedimiento | Categoría original |
| --- | --- | --- | --- | --- |
| 2026-10-07 | CARTEL PAMIF JERTE | 136/2025 | Procedimiento Genérico | Anuncios |
| 2026-03-29 | Anucio Fondos Bibliográficos 2026 | 179/2024 | Subvenciones Solicitadas a Otra Administración | Ayudas y Subvenciones |
| 2026-03-29 | Anucio Plan Empleo EELL 2026 | 181/2025 | Procedimiento Genérico | Empleo Público |
| 2026-03-29 | Anuncio Plan Activa Cultura y Deporte 2026 | 178/2024 | Subvenciones Solicitadas a Otra Administración | Ayudas y Subvenciones |
| 2026-03-29 | Anuncio Plan Integra + 2026 | 159/2025 | Subvenciones Solicitadas a Otra Administración | Empleo Público |
| 2026-03-29 | Anuncio Plan Provincial 2026 | 150/2025 | Subvenciones Solicitadas a Otra Administración | Ayudas y Subvenciones |

Los seis registros tienen descripción; ninguno expone fecha de fin. Cada enlace
de anuncio es el documento estable `preview-document/<UUID>` de la sede. La
ficha informa del formato PDF y ofrece «Descargar una copia»; el enlace de
descarga contiene un token de sesión, por lo que la captura conserva la ficha
pública estable como `url`. Los IDs `gestiona-<hash>` los genera el lector
compartido a partir del host oficial y el UUID. Las categorías y procedimientos
se guardan literalmente y la clasificación queda `pendiente`.

La sede enlaza el [Diario Oficial de Extremadura](https://doe.juntaex.es/) y el
[Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/bop/index.html).
Son publicaciones generales, no un espejo o archivo dedicado exclusivamente a
Jerte; se documentan como fuentes útiles y no se incorporan como feeds
municipales independientes. No se encontró un archivo de números dedicado a
Jerte en esas publicaciones. La sede también enlaza el perfil de contratante
general de la Plataforma de Contratación del Sector Público; esa plataforma
independiente queda fuera del tablón municipal.

## Planeamiento y licencias

No se verificó un feed fiable de proyectos de planeamiento municipal. La sección
de transparencia enlaza documentación temática, pero no presenta un inventario
de proyectos con expediente y geometría asociados; por eso
`proyectos.enabled: false`. La web municipal denegó el acceso y no se inventan
proyectos ni coordenadas. Tampoco se verificó un registro público de licencias
concedidas, así que `licencias.enabled: false`. La sede muestra trámites para
solicitar licencias, que no acreditan un registro de concesiones.

## Captura y validación

La ejecución solicitada de `municipio.anuncios_runner.update` escribió evidencia
local en `evidence/` con `manifest._output_dir` apuntando a ese directorio:

- `anuncios.jsonl`: 6 registros, todos `clase: pendiente`, con fecha de captura
  2026-12-06.
- `anuncios_state.json`: `complete: true`, `rows: 6`, `clicks: 0`, tablón
  `https://jerte.sedelectronica.es/board/`.
- Pruebas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_jerte -v` — 1 prueba pasó. Comprueba
  un aviso de empleo (no urbanismo), conservación de metadatos/URL y el
  seguimiento determinista de la página siguiente del lector Gestiona.
