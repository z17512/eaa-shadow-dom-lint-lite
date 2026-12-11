#!/usr/bin/env python3
"""Zero-dependency WCAG 2.2 AA & EU EAA static HTML + contrast dead-zone CLI (Lite)."""

from __future__ import annotations

import argparse
import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


class _LiteA11yParser(HTMLParser):
    """Collect core WCAG 2.2 AA / EAA markup defects from static HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.findings: list[dict[str, Any]] = []
        self.has_html_tag = False
        self.html_has_lang = False
        self.aria_hidden_depth = 0
        self.tag_stack: list[tuple[str, bool]] = []
        self.button_stack: list[dict[str, Any]] = []

    def _add(self, rule_id: str, wcag: str, severity: str, message: str, line: int) -> None:
        self.findings.append({
            "rule_id": rule_id,
            "wcag": wcag,
            "severity": severity,
            "line": line,
            "message": message,
        })

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}
        line, _ = self.getpos()

        if t == "html":
            self.has_html_tag = True
            if attr_map.get("lang", "").strip():
                self.html_has_lang = True

        is_aria_hidden = attr_map.get("aria-hidden", "").strip().lower() == "true"
        if t not in VOID_ELEMENTS:
            self.tag_stack.append((t, is_aria_hidden))
            if is_aria_hidden:
                self.aria_hidden_depth += 1

        if t == "img" and "alt" not in attr_map:
            self._add(
                "EAA-LITE-002",
                "WCAG 1.1.1",
                "error",
                "<img> element is missing an alt attribute.",
                line,
            )

        if t == "button":
            has_label = bool(
                attr_map.get("aria-label", "").strip()
                or attr_map.get("aria-labelledby", "").strip()
                or attr_map.get("title", "").strip()
            )
            self.button_stack.append({"line": line, "has_attr_label": has_label, "text": []})

        if t == "template" and "shadowrootmode" in attr_map:
            mode = attr_map.get("shadowrootmode", "").strip() or "open"
            self._add(
                "EAA-LITE-005",
                "Shadow DOM",
                "info",
                f"Declarative Shadow DOM (<template shadowrootmode=\"{mode}\">) detected; light-DOM linters skip encapsulated shadow trees.",
                line,
            )

        # Check focusable elements trapped inside aria-hidden="true"
        focusable = (
            t in {"button", "input", "select", "textarea"}
            or (t == "a" and "href" in attr_map)
            or (attr_map.get("tabindex", "").strip() not in {"", "-1"})
        )
        if focusable and not attr_map.get("disabled") and (self.aria_hidden_depth > 0 or is_aria_hidden):
            self._add(
                "EAA-LITE-004",
                "WCAG 4.1.2",
                "error",
                f"Focusable <{t}> sits inside aria-hidden=\"true\" (keyboard focus trap for screen readers).",
                line,
            )

    def handle_data(self, data: str) -> None:
        if self.button_stack:
            self.button_stack[-1]["text"].append(data)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "button" and self.button_stack:
            btn = self.button_stack.pop()
            text = "".join(btn["text"]).strip()
            if not btn["has_attr_label"] and not text:
                self._add(
                    "EAA-LITE-003",
                    "WCAG 4.1.2",
                    "error",
                    "<button> has no accessible name (empty text and no aria-label/aria-labelledby/title).",
                    btn["line"],
                )

        while self.tag_stack:
            open_tag, was_hidden = self.tag_stack.pop()
            if was_hidden and self.aria_hidden_depth > 0:
                self.aria_hidden_depth -= 1
            if open_tag == t:
                break

    def finalize(self) -> list[dict[str, Any]]:
        if self.has_html_tag and not self.html_has_lang:
            self._add(
                "EAA-LITE-001",
                "WCAG 3.1.1",
                "error",
                "<html> element is missing a non-empty lang attribute.",
                1,
            )
        return sorted(self.findings, key=lambda x: (x["line"], x["rule_id"]))


def scan_html(html_text: str) -> list[dict[str, Any]]:
    """Run 5 static WCAG 2.2 AA / EAA checks on an HTML string."""
    parser = _LiteA11yParser()
    parser.feed(html_text)
    parser.close()
    return parser.finalize()


def hex_to_luminance(hex_color: str) -> float:
    """Compute WCAG 2.2 relative luminance for a #RRGGBB hex color."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(ch * 2 for ch in cleaned)
    if len(cleaned) != 6:
        raise ValueError(f"Invalid hex color: {hex_color!r}")
    channels = []
    for idx in (0, 2, 4):
        srgb = int(cleaned[idx : idx + 2], 16) / 255.0
        lin = srgb / 12.92 if srgb <= 0.04045 else ((srgb + 0.055) / 1.055) ** 2.4
        channels.append(lin)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_ratio(lum_a: float, lum_b: float) -> float:
    """Compute WCAG 2.2 contrast ratio between two relative luminances."""
    hi, lo = max(lum_a, lum_b), min(lum_a, lum_b)
    return (hi + 0.05) / (lo + 0.05)


def analyze_contrast(fg_hex: str, light_bg_hex: str, dark_bg_hex: str | None = None) -> dict[str, Any]:
    """Evaluate foreground contrast against one or two (light/dark) surfaces."""
    l_fg = hex_to_luminance(fg_hex)
    l_light = hex_to_luminance(light_bg_hex)
    ratio_light = contrast_ratio(l_fg, l_light)

    result: dict[str, Any] = {
        "foreground": fg_hex,
        "foreground_luminance": round(l_fg, 4),
        "light_bg": light_bg_hex,
        "light_bg_luminance": round(l_light, 4),
        "light_contrast_ratio": round(ratio_light, 2),
        "light_aa_normal_pass": ratio_light >= 4.5,
    }

    if dark_bg_hex is not None:
        l_dark = hex_to_luminance(dark_bg_hex)
        ratio_dark = contrast_ratio(l_fg, l_dark)
        surface_ratio = contrast_ratio(l_light, l_dark)
        max_dark_lum_for_light = (l_light + 0.05) / 4.5 - 0.05
        min_light_lum_for_dark = 4.5 * (l_dark + 0.05) - 0.05
        dead_zone = surface_ratio < 20.25
        result.update({
            "dark_bg": dark_bg_hex,
            "dark_bg_luminance": round(l_dark, 4),
            "dark_contrast_ratio": round(ratio_dark, 2),
            "dark_aa_normal_pass": ratio_dark >= 4.5,
            "surface_mutual_contrast": round(surface_ratio, 2),
            "single_hex_dead_zone": dead_zone,
            "dead_zone_delta_l": round(max(0.0, min_light_lum_for_dark - max_dark_lum_for_light), 4),
        })
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="eaa-lint-lite",
        description="Offline WCAG 2.2 AA & EU EAA static HTML + contrast dead-zone CLI (Lite).",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_scan = sub.add_parser("scan", help="Scan a local HTML file for core EAA/WCAG 2.2 defects")
    p_scan.add_argument("html_file", help="Path to HTML file")
    p_scan.add_argument("--json", action="store_true", help="Print JSON output")

    p_con = sub.add_parser("contrast", help="Check WCAG 2.2 contrast and single-hex light/dark dead zones")
    p_con.add_argument("fg", help="Foreground hex color (e.g. #2F7D52)")
    p_con.add_argument("light_bg", help="Light background hex color (e.g. #FDFDFD)")
    p_con.add_argument("dark_bg", nargs="?", default=None, help="Optional dark background hex (e.g. #1D1E21)")

    args = parser.parse_args(argv)
    if args.cmd == "scan":
        content = Path(args.html_file).read_text(encoding="utf-8", errors="replace")
        findings = scan_html(content)
        errors = [f for f in findings if f["severity"] == "error"]
        if args.json:
            print(json.dumps({"file": args.html_file, "error_count": len(errors), "findings": findings}, indent=2))
        else:
            if not findings:
                print(f"[PASS] {args.html_file}: 0 lite findings.")
            else:
                for f in findings:
                    print(f"[{f['severity'].upper()}] {f['rule_id']} ({f['wcag']}) line {f['line']}: {f['message']}")
        return 2 if errors else 0

    res = analyze_contrast(args.fg, args.light_bg, args.dark_bg)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
