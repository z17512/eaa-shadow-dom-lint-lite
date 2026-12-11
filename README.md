# eaa-shadow-dom-lint-lite

Zero-dependency, offline Python 3.10+ CLI to catch high-frequency **EU European Accessibility Act (Directive (EU) 2019/882 / EN 301 549)** and **WCAG 2.2 AA** HTML defects — plus a mathematical **Light/Dark Contrast Dead-Zone detector**.

- **Interactive Browser Calculator (Zero Upload):** https://z17512.github.io/zshare-tools/eaa-wcag-shield.html
- **License:** MIT

## Quickstart

```bash
git clone https://github.com/z17512/eaa-shadow-dom-lint-lite.git
cd eaa-shadow-dom-lint-lite

# Scan an HTML file
python3 eaa_lint_lite.py scan ./sample.html --json

# Prove whether a single brand hex can pass 4.5:1 on both light and dark surfaces
python3 eaa_lint_lite.py contrast "#2F7D52" "#FDFDFD" "#1D1E21"
```

Example `contrast` output:

```json
{
  "foreground": "#2F7D52",
  "foreground_luminance": 0.1588,
  "light_bg": "#FDFDFD",
  "light_bg_luminance": 0.9823,
  "light_contrast_ratio": 4.94,
  "light_aa_normal_pass": true,
  "dark_bg": "#1D1E21",
  "dark_bg_luminance": 0.0131,
  "dark_contrast_ratio": 3.31,
  "dark_aa_normal_pass": false,
  "surface_mutual_contrast": 16.37,
  "single_hex_dead_zone": true,
  "dead_zone_delta_l": 0.0547
}
```

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## Lite (MIT) vs. Deadline Shield Pro

Need cross-Shadow DOM `IDREF` traversal, GitHub Code Scanning SARIF v2.1.0 gates, EN 301 549 (19-clause) compliance evidence exports, and atomic `--fix` HTML patching?

| Capability | `eaa-shadow-dom-lint-lite` (Free MIT) | Deadline Shield Full Edition |
| :--- | :---: | :---: |
| Core Static HTML Checks (`lang`, `alt`, `<button>`, `aria-hidden`) | 5 rules | **21 rules (`A11Y-001`..`A11Y-021`)** |
| WCAG 2.2 Light/Dark Contrast Dead-Zone Math | Yes | Yes + hue-preserving token fixer |
| Declarative & Imperative Shadow DOM Traversal | Notice only | **Full cross-boundary IDREF + ARIA state validator** |
| GitHub Actions SARIF v2.1.0 + EN 301 549 19-Clause Export | — | **Included** |
| Atomic Idempotent `--fix` Source HTML Patcher | — | **Included** |

- **Try Interactive Sandbox:** https://z17512.github.io/zshare-tools/eaa-wcag-shield.html
- **Full Package (One-Time, Zero Telemetry):**
  - Solo ($29): https://payhip.com/b/Za2d3
  - Pro CI/CD Team ($59): https://payhip.com/b/ZLnmH
  - Agency White-Label ($129): https://payhip.com/b/9ixXd
