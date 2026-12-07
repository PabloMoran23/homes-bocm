# Burguillos del Cerro — fuentes y cobertura

## Tablón municipal

- Fuente oficial: [Tablón de anuncios de la sede electrónica](https://burguillosdelcerro.sedelectronica.es/board/).
- Plataforma Gestiona (`*.sedelectronica.es`); manifest configura `anuncios.enabled: true` y `anuncios.board_url` para utilizar `municipio.gestiona_board.read_board`.
- Captura pública en 2026-12-06 mediante `municipio.anuncios_runner.update`: **4 avisos**, **0** pulsaciones de paginación, `truncated=false` y `complete=true`. Resultado preservado en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Todos los cuatro avisos tienen título, URL de previsualización, expediente, procedimiento, categoría, descripción y fecha explícita de publicación; ninguno muestra fecha de fin o adjunto separado en las filas. Categorías originales: Empleo Público (3), Anuncios (1). Procedimientos: Selecciones de Personal y Provisiones de Puestos (2), Elecciones (1), Subvenciones Solicitadas a Otra Administración (1).
- Fechas publicadas: 2026-12-02, 2026-12-01, 2026-11-30 y 2026-11-19. Se conservan las categorías y procedimientos originales. El pipeline marca los cuatro como `pendiente`.
- Prueba de captura: incluye un anuncio de empleo (no urbanismo) y una segunda página simulada; el lector retorna ambas páginas y no marca truncamiento. No se halló un archivo histórico del tablón enlazado desde la sede. La opción de navegación “Archivo” no se verificó como un archivo de publicaciones del tablón. Por ello, la cobertura comprobada es el tablón público vigente, no publicaciones retiradas o un archivo histórico no expuesto.
- No se añade el BOP general de Badajoz ni el perfil independiente de contratación: son feeds separados, no un espejo municipal dedicado. La sede enlaza BOP y perfil de contratante para consulta útil.

## Planeamiento / proyectos

- Feed oficial autonómico verificado: [SITEX — consulta de planeamiento](https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=38954), ficha [Normas Subsidiarias](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/35709) y ficha [modificación 015](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/38954).
- Fichas y páginas consultadas durante el desarrollo: las dos fichas `viewsigcat` anteriores; cada una entrega descargas documentales oficiales a través de `https://sitex.juntaex.es/SITEX/ptofiguras/downloaddocumento/376` y `https://sitex.juntaex.es/SITEX/ptofiguras/downloaddocumento/385` (la ficha de modificación expone además los documentos 386 y 7242–7256).
- Se conserva el inventario de documentos del planeamiento, con IDs estables a partir de sus URLs oficiales. SITEX no presenta en estas fichas fecha de publicación ni geometría utilizable por el adaptador; dichos datos no se inventan. El inventario no equivale a un feed de actuaciones o licencias nuevas.
- Licencias y calendario quedan desactivados; no se verificó un registro público municipal de licencias concedidas ni un feed de agenda pertinente. `geocode.jitter_missing` permanece desactivado.

## Validación local

Comandos ejecutados con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`:

```text
python -m unittest municipio.test_burguillos_del_cerro -v
Ran 1 test — OK
```

La captura de anuncios viva devolvió `status=ok`, 4 filas y 0 clics. La ejecución se dirigió a `evidence/` mediante `manifest._output_dir`.
