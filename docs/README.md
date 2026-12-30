# Oye documentation

Index of the project documentation.

- [Anonymization guide](anonymization.md): what counts as personal data and how to remove it from corpus phrases.
- [Oye command line](cli.md): installing and using the `oye` command to validate and run the corpus.
- [Quickstart](quickstart.md): install Oye, validate the corpus and run it against the fake agent in under 5 minutes.
- [HTML report](html-report.md): the self-contained HTML report of `oye test` and `oye run`.
- [Corpus CI](corpus-ci.md): the GitHub Actions workflow that validates the corpus on pull requests.
- [Corpus release](corpus-release.md): manual packaging steps, files to include and checksum verification for a corpus release.
- [Dialogflow CX](dialogflow-cx.md): running the corpus against a Dialogflow CX agent.
- [Gemini variant generator](gemini-variants.md): generating synthetic colloquial variants from existing entries.
- [Simulated multi-turn conversations](multiturn.md): `oye test --simulate` with the fake or Gemini user simulator.
- [Testing](testing.md): what each integration suite covers and why `pytest` needs no credentials or network.
- [Corpus schema](../corpus/SCHEMA.md): the JSONL schema of Oye Corpus entries.

## Preview the docs locally

```bash
pip install -e ".[docs]"
mkdocs serve
```

Then open http://127.0.0.1:8000. Run `mkdocs build --strict` to check for broken links, as CI does.
