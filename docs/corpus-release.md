# Corpus release

Manual packaging steps for releasing Oye Corpus v0.3. These steps are run by the project author. Daily sessions never tag, upload or publish anything.

## 1. Check the repository

Run the checks from a clean checkout of `main`:

```bash
git status
pytest
python -m corpus.validate --strict
python -m corpus.stats
```

`python -m corpus.stats` prints the corpus version, which must be `0.3`. The release notes are in [the changelog](https://github.com/pikaping/oye/blob/main/corpus/CHANGELOG.md).

## 2. Tag the release

```bash
git tag -a corpus-v0.3 -m "Oye Corpus v0.3"
git push origin corpus-v0.3
```

## 3. Files to include

Package these files, and nothing else:

- `corpus/data/*.jsonl`: every corpus batch.
- `corpus/schema.json`: the JSON schema of an entry.
- `corpus/CHANGELOG.md`: the release notes.

```bash
mkdir -p dist
tar -czf dist/oye-corpus-v0.3.tar.gz \
  corpus/data/*.jsonl corpus/schema.json corpus/CHANGELOG.md
```

## 4. Checksum

Generate the checksum next to the archive:

```bash
cd dist
sha256sum oye-corpus-v0.3.tar.gz > oye-corpus-v0.3.tar.gz.sha256
```

Anyone who downloads the archive can verify it with:

```bash
sha256sum -c oye-corpus-v0.3.tar.gz.sha256
```

The command prints `oye-corpus-v0.3.tar.gz: OK` when the file is intact. Any other output means the download is corrupt or was modified.

## 5. Publishing

Publishing the archive (for example to Hugging Face) is a separate milestone that needs the author's approval. Do not upload anything before that approval.
