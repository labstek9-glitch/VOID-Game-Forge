# Texture quality diagnostics

Measure unintended texture wrap seams before changing a material. This read-only
tool works on existing 2D texture pixels and accepts no design or layout input.
It is an original portable quality gate inspired by earlier material production
work comparing texture seams to natural interior variation.

```bash
python3 tools/texture_quality.py path/to/material.png > seam-report.json
python3 -m unittest discover -s tests -p test_texture_quality.py -v
```

PNG reading requires Pillow (optional; not installed by this tool). The
standard-library API accepts packed bytes through `inspect_pixels(data, width,
height, mode)`. Supported modes: 8-bit L, LA, RGB, RGBA. Inputs must be at least
2×2, with no more than 16,777,216 pixels. Palette, high-bit-depth, animated and
implicit-alpha PNG files are rejected rather than silently transformed.

## Interpreting results

For each direction, compute RMS of the channel differences between adjacent
interior texels, then between opposite edges (the wrap adjacency). Report the
ratio, maximum wrap difference per channel, sample counts and decoded pixel
SHA-256. A ratio of 1 means wrap and interior variation are equal by this metric.
A ratio substantially above 1 may indicate a seam; this is diagnostic, not a
universal acceptance threshold. A constant channel reports a null ratio if
interior RMS is zero. Opposite border texels do not have to be identical.

Inspect A/B reports for the same original material, then visually inspect
several repeats under matched lighting, checking that the patch does not
introduce excessive blur, motif repetition or a changed design. Never edit
non-tileable maps merely because the ratio is high. Color values are encoded
8-bit values, not linear-light color or human perceptual differences; alpha is
reported separately, and RGB in fully transparent texels remains included.
This does not measure normal-map angular errors, texture compression artifacts
or photorealism. It neither modifies textures nor forces an art style.
