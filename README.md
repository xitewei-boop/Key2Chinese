# Key2Chinese

Offline, explainable reconstruction of noisy keyboard input into Chinese text.

## Current status

The repository is being bootstrapped. Version 0.1 focuses on **evidence-preserving normalization**, not guessing a fluent Chinese sentence.

The supplied sample appears to contain concatenated pinyin-like letter streams, repeated characters, punctuation, digits, and long regions of `c/v` noise. These layers must be analyzed separately.

## Principles

1. Never overwrite or discard the original input.
2. Generate multiple normalization candidates instead of assuming one repetition rule.
3. Preserve digits, punctuation, and unknown character runs.
4. Keep uncertain pinyin segmentation and Chinese character selection explicit.
5. Do not use language-model fluency as proof that a reconstruction is correct.

## v0.1 roadmap

- [x] Repository bootstrap and evidence-preserving normalization.
- [ ] Compare conservative and aggressive repeated-character hypotheses.
- [ ] Detect opaque/noise spans such as repeated `c/v` sequences.
- [ ] Add pinyin syllable segmentation with ranked alternatives.
- [ ] Add Chinese candidate generation and confidence explanations.
- [ ] Add a CLI that exports JSON for manual review.

## Development

Requires Python 3.10+.

```bash
python -m pip install -e ".[dev]"
pytest
```

## Input handling

Pass the original text as a UTF-8 file. The tool should report candidate views and offsets; it must not silently rewrite the source.
