# Notes

## Ideas

- Datos de estilo real (chat de ~62.000 mensajes): solo el 1 % de las preguntas lleva "¿"; ~80 % empieza en mayúscula por el autocorrector; mediana de 6 palabras. Ajustar las reglas de calidad del corpus: la falta de "¿" es la norma, las minúsculas iniciales no. → en roadmap
- El conector Dialogflow CX de `oye/test/` se reutilizará en el hito "Conector Dialogflow CX" (2027-03-08); conviene no duplicarlo.
- Test de recorte de cuota `typo` en `generate_batch` (descarte de variantes sin typo desde el final). → en roadmap
- El generador fake no marca `typo` si el texto fuente empieza por `¿`. → en roadmap
- `oye run` sobre directorio sin *.jsonl produce informe vacío sin aviso. → en roadmap
- El entorno de la sesión no trae `pyyaml` y `pytest` falla en la recolección de `tests/test_ci_corpus_workflow.py`; instalar `pip install -e .[dev]` al preparar el entorno.

## Pendiente del autor

- Mover `ci/ISSUE_TEMPLATE/` a `.github/ISSUE_TEMPLATE/`.
- Mover `ci/corpus-validate.yml` a `.github/workflows/`.
- Probar `notebooks/oye_corpus_dialogflow_cx.ipynb` contra un agente Dialogflow CX real (ver `docs/dialogflow-cx.md`) y, si se quiere, publicarlo en Colab. Las sesiones diarias no llaman a servicios reales.
- Ejecutar `python -m oye.generate --generator gemini` con una clave real (ver `docs/gemini-variants.md`) y revisar a mano la salida antes de añadirla a `corpus/data/`.
