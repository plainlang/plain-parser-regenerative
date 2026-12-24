# Corpus

A small set of parse cases for the regenerated parser. The workflow `publish` runs them against the built
package before it publishes.

Each case in `cases/<group>/<name>/` has `meta.json`, the folder `input/` and one golden: `expected.json`
(the document that `plain-parser parse` must print) or `expected_error.json` (the error that it must print).
The goldens come from the reference parser, `plainlang/plain-parser` at the commit in `meta.json`.

Run the cases:

```
python3 corpus/run_corpus.py --cmd "plain-parser parse" --verbose
```

This folder is temporary. `run_corpus.py` and the case format are from `plainlang-parse-corpus`. When that
corpus has the new syntax, the workflow reads the cases from there and this folder is removed.
