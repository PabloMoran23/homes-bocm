# Investigación: la Font de la Figuera (46128)

## Fuentes de anuncios

- Tablón oficial municipal: https://lafontdelafiguera.sedelectronica.es/board/
- Página oficial de la sede, con el bloque «Tauler d'anuncis»: https://lafontdelafiguera.sedelectronica.es/info.0
- Lectura mediante `municipio.gestiona_board.read_board`; el manifest activa `anuncios.enabled: true` y fija la URL del tablón. No se aplican filtros de materia ni fecha. Gestiona publica las filas activas y ofrece «Mostrar más»; no presenta un archivo histórico separado en la página consultada.
- Hay otra sede para la Mancomunitat de La Font de la Figuera, Montesa y Fontanars dels Alforins: https://mancosslafontmontesaifontanars.sedelectronica.es/info.0. Es el tablón de una entidad supramunicipal con avisos de varios municipios, no una réplica dedicada del tablón del Ayuntamiento de La Font de la Figuera; por eso no se mezcló en la captura municipal.
- El BOP de València publica anuncios municipales, pero es el boletín provincial general y queda fuera de esta captura. Ejemplo de publicación con referencia explícita al tablón municipal: https://bop.dival.es/bop/downloads?anuncioNumReg=2026%2F01974&lang=es. No se marca el tablón municipal incompleto por omitir el BOP ni plataformas independientes de contratación.

## Captura local

Ejecución el 2026-12-06 mediante `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, llamando `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`.

- Estado: `ok`; 23 avisos; 2 pulsaciones de «Mostrar más»; `truncated: false`, `complete: true`.
- Páginas/lotes recorridos: página inicial y dos respuestas de paginación AJAX (tres lotes en total).
- Fechas de publicación expresas encontradas: 2022-09-06 a 2026-12-04; 23/23 avisos tenían fecha de publicación. Ningún aviso ofreció fecha de fin.
- Metadatos de catálogo conservados: categoría original en 23/23 (Anuncis: 10; Ocupació pública: 7; Ordenances i reglaments: 6); procedimiento original en 23/23; expediente en 23/23; descripción en 23/23. Los 23 tienen título y enlace oficial a la vista previa del documento.
- La captura conserva las filas de todas las materias, incluidas empleo público, ordenanzas, anuncios fiscales, calendario, aguas y padrón. La canalización deja las 23 clases como `pendiente`.
- Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y otros feeds

El DOGV/BOP y el registro autonómico contienen documentación de planeamiento (por ejemplo, el expediente de aprobación del Plan General Estructural). No se verificó un feed municipal o registro de publicaciones de proyectos suficientemente delimitado para alimentar el flujo de proyectos: se deja `proyectos.enabled: false`. Referencias documentales oficiales: https://dogv.gva.es/datos/2022/06/14/pdf/2022_5248.pdf y https://bop.dival.es/bop/downloads?anuncioNumReg=2025%2F04646&lang=es. El visor cartográfico autonómico es consultable, pero no se verificó una interfaz de publicaciones de proyectos apropiada: https://visor.gva.es/visor/.

Licencias y agenda siguen desactivadas; no se verificaron feeds públicos específicos para ellas. La geocodificación de coordenadas faltantes conserva `jitter_missing: false`.
