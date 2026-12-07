# Polinyà de Xúquer: fuentes y captura

## Tablón oficial

- Fuente configurada: [Tauler d'anuncis de la Seu Electrònica](https://polinyadexuquer.sedelectronica.es/board/).
- Página municipal de entrada, que enlaza el tablón y muestra un widget de publicaciones: [Inici de la Seu Electrònica](https://polinyadexuquer.sedelectronica.es/info.0).
- La sede identifica expresamente «Tauler d'anuncis» y usa esPublico Gestiona. Se utiliza `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y la URL oficial `/board/`.
- No se encontró un espejo municipal dedicado distinto ni un archivo público separado en las páginas oficiales consultadas. La sede presenta el tablón vigente. No se incluyen el BOP general de València ni el servicio independiente de contratación; no son tablones municipales dedicados.

## Captura local

Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`:

- Resultado: `status=ok`, 4 avisos, 0 clics de paginación en `/board/`, `truncated=false`, estado completo.
- La portada `/info.0` también se leyó durante la comprobación de descubrimiento: sus tres avisos iniciales y el control «Més publicacions» recuperaron el cuarto aviso en una petición AJAX, sin más páginas.
- Metadatos de los 4 avisos: UUID documental de Gestiona, título, URL pública de vista previa, expediente, procedimiento, categoría original, descripción y fecha explícita de publicación. No se mostró fecha de fin. Las URL de vista previa son la referencia pública que ofrece la fila; no se encontró un enlace directo a adjunto en las páginas de vista previa consultadas.
- Categorías originales: 2 `Anuncis`, 2 `Edictes`. Fechas: 2026-12-04, 2026-12-01, 2026-11-12 y 2026-11-05.
- La captura está marcada `pendiente` para clasificación posterior, sin clasificación editorial.
- Evidencia local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y la respuesta HTML sin modificar `evidence/source-board.html`.

| Fecha | Título | Expediente | Procedimiento | Categoría |
| --- | --- | --- | --- | --- |
| 2026-12-04 | EDICTE BAIXA OFICI OUSSAMA EZZIAT - MOHAMED HADOU | 1139/2026 | Padró Municipal d'Habitants | Edictes |
| 2026-12-01 | ACTA 2 NOTES DEFINITIVES TEST I CONVOCAT PRÀCTIC | 655/2026 | Seleccions de Personal i Provisions de Llocs de treball | Anuncis |
| 2026-11-12 | ANUNCI CONSTITUCIÓ BORSA PROGRAMA FOMENT OCUPACIO | 852/2026 | Seleccions de Personal i Provisions de Llocs de treball | Anuncis |
| 2026-11-05 | CERTIFICAT ACORD JUTGE DE PAU | 754/2026 | Nomenaments | Anuncis |

## Planeamiento y otras fuentes

La portada oficial enlaza [Consultes prèvies de plans i programes urbanístics](https://www.polinyadexuquer.es/pagina/consultes-previes-planejament) y [Planejament: Normes Subsidiàries](https://transparencia.polinyadexuquer.es/ca/transparencia/plan-general-de-ordenacion-urbana). Ambas URL oficiales se intentaron consultar en vivo, pero el servidor cerró la conexión. La primera es una página de consulta, y la segunda parece referirse al planeamiento vigente; no se pudo verificar un feed accesible y fiable de expedientes/proyectos. Por ello `proyectos.enabled: false`. Los anuncios urbanísticos que el ayuntamiento publique en su tablón sí entran en la captura general.

`licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas. `schedule.enabled: false`: no se verificó un calendario de actuaciones/programación. `geocode.jitter_missing: false`.

## Tests

`python -m unittest municipio.test_polinya_de_xuquer` pasa 2 tests deterministas: conserva un aviso no urbanístico con los metadatos de origen y recorre dos páginas simuladas con deduplicación, usando el lector común.
