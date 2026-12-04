# Notes

## Ideas

- Datos de estilo real (chat de ~62.000 mensajes): solo el 1 % de las preguntas lleva "¿"; ~80 % empieza en mayúscula por el autocorrector; mediana de 6 palabras. Ajustar las reglas de calidad del corpus: la falta de "¿" es la norma, las minúsculas iniciales no.
- `normalize_text` treats ñ as n (e.g. `año` vs `ano`), which may cause near-duplicate false positives. → en roadmap
- El conector Dialogflow CX de `oye/test/` se reutilizará en el hito "Conector Dialogflow CX" (2027-03-08); conviene no duplicarlo.

## Pendiente del autor

- Mover `ci/ISSUE_TEMPLATE/` a `.github/ISSUE_TEMPLATE/`.
- Mover `ci/corpus-validate.yml` a `.github/workflows/`.
- Probar `notebooks/oye_corpus_dialogflow_cx.ipynb` contra un agente Dialogflow CX real (ver `docs/dialogflow-cx.md`) y, si se quiere, publicarlo en Colab. Las sesiones diarias no llaman a servicios reales.
