# Oye documentation

**Test your agents with how people actually talk.**

Oye is an open source kit to test conversational agents with real colloquial Spanish: typos, slang, missing accents and regional expressions, not textbook phrases. It ships a JSONL corpus, a command line tester and tools to analyse production conversations.

## Start here

- [Quickstart](quickstart.md): install Oye and run the corpus against the fake agent in under 5 minutes.
- [Command line](cli.md): every `oye` subcommand.
- [Testing](testing.md): how the test suites work without credentials or network.
- [Corpus schema](https://github.com/pikaping/oye/blob/main/corpus/SCHEMA.md): the format of Oye Corpus entries.

## All pages

- [Anonymization guide](anonymization.md): what counts as personal data and how to remove it from corpus phrases.
- [Oye command line](cli.md): installing and using the `oye` command to validate and run the corpus.
- [Quickstart](quickstart.md): install Oye, validate the corpus and run it against the fake agent in under 5 minutes.
- [HTML report](html-report.md): the self-contained HTML report of `oye test` and `oye run`.
- [Corpus CI](corpus-ci.md): the GitHub Actions workflow that validates the corpus on pull requests.
- [Corpus release](corpus-release.md): manual packaging steps, files to include and checksum verification for a corpus release.
- [Dialogflow CX](dialogflow-cx.md): running the corpus against a Dialogflow CX agent.
- [HTTP agent](http-agent.md): running the corpus against any agent over HTTP.
- [Vertex AI](vertex-ai.md): running the corpus against a Gemini model on Vertex AI.
- [Gemini variant generator](gemini-variants.md): generating synthetic colloquial variants from existing entries.
- [Simulated multi-turn conversations](multiturn.md): `oye test --simulate` with the fake or Gemini user simulator.
- [Testing](testing.md): what each integration suite covers and why `pytest` needs no credentials or network.

## Preview the docs locally

```bash
pip install -e ".[docs]"
mkdocs serve
```

Then open http://127.0.0.1:8000. Run `mkdocs build --strict` to check for broken links, as CI does.
