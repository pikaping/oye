# Dialogflow CX

Oye Test can run the Oye Corpus against a Dialogflow CX agent. The connector is
`oye.test.dialogflow_cx.DialogflowCXAgent`. It needs no credentials for the
tests (they use mocks); you only need them to run against a real agent.

## 1. Create the agent

1. Open the [Dialogflow CX console](https://dialogflow.cloud.google.com/cx/projects)
   and pick or create a Google Cloud project.
2. Create an agent. Choose a location (for example `global` or `europe-west1`)
   and Spanish (`es`) as the default language.
3. Add the intents and flows you want to test. Note the agent id (the last part
   of the agent resource name).

## 2. Enable the API

Enable the Dialogflow API in your project:

```bash
gcloud services enable dialogflow.googleapis.com --project YOUR_PROJECT_ID
```

## 3. Authenticate

Create a service account with a role that can call the agent (for example
Dialogflow API Client), then create a JSON key for it and keep it out of git.

For local exploration you can instead run
`gcloud auth application-default login`. When `GOOGLE_APPLICATION_CREDENTIALS`
is not set, `DialogflowCXAgent` falls back to Application Default Credentials;
if none are found it fails with an error explaining both options.

## 4. Environment variables

| Variable | Meaning |
|----------|---------|
| `GOOGLE_CLOUD_PROJECT` | Google Cloud project id. |
| `DIALOGFLOW_CX_LOCATION` | Agent location, for example `global` or `europe-west1`. |
| `DIALOGFLOW_CX_AGENT_ID` | Dialogflow CX agent id. |
| `DIALOGFLOW_CX_ENVIRONMENT` | Optional. Environment id; without it the draft environment is used. Overridden by `--environment`. |
| `GOOGLE_APPLICATION_CREDENTIALS` | Optional. Path to the service account key file; if unset, Application Default Credentials are used. |

```bash
export GOOGLE_CLOUD_PROJECT=my-project
export DIALOGFLOW_CX_LOCATION=global
export DIALOGFLOW_CX_AGENT_ID=00000000-0000-0000-0000-000000000000
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json
```

If any of them is missing, the connector fails with an error that lists what to set.

## 5. Install

The SDK is an optional extra:

```bash
pip install "oye[dialogflow]"
```

## 6. Use the CLI or the notebook

From the command line, run `oye run --agent dialogflow` (see [cli.md](cli.md)).

Two flags apply only to `--agent dialogflow`:

- `--language CODE`: language code sent to the agent (default: `es`).
- `--environment ENV`: Dialogflow CX environment id. Defaults to
  the `DIALOGFLOW_CX_ENVIRONMENT` variable, or the draft environment if that is unset.

```bash
oye run --agent dialogflow --language es --environment my-env-id
```

## Errors and retries

Every failed API call is reported as a `DialogflowCXError`
(`oye.test.dialogflow_cx`). Missing configuration or a missing SDK raises
`DialogflowCXConfigError` instead, before any request is sent.

Transient errors are retried: `ServiceUnavailable`, `DeadlineExceeded` and
`ResourceExhausted`. `DialogflowCXAgent` takes two parameters for this:

- `retries` (default `2`): how many times to retry after the first attempt.
- `backoff` (default `1.0`): seconds to wait; the wait grows linearly, so the
  first retry waits `backoff`, the second `2 * backoff`, and so on.

When the retries run out, a `DialogflowCXError` reports the error name and the
number of attempts.

Permanent errors are not retried and raise `DialogflowCXError` right away with
a hint:

- `NotFound`: the agent or session was not found; check the project, location
  and agent id.
- `PermissionDenied`: check the credentials and IAM roles.

Any other error is also wrapped in `DialogflowCXError`, without retries.

For the notebook:

Open [notebooks/oye_corpus_dialogflow_cx.ipynb](https://github.com/pikaping/oye/blob/main/notebooks/oye_corpus_dialogflow_cx.ipynb)
from the root of the repository (so `corpus/data/` is found). It loads the
corpus, runs every phrase against the agent and prints fallback rate and intent
accuracy by region, intent and trait.

If the four variables are not all set, the notebook uses an offline `FakeAgent`,
so it always runs but says nothing about your real agent.

## Costs

Running the corpus sends one request per phrase to your agent. See the official
[Dialogflow pricing page](https://cloud.google.com/dialogflow/pricing) for
current prices.
