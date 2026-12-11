import unittest

from eaa_lint_lite import analyze_contrast, scan_html


class TestEaaLintLite(unittest.TestCase):
    def test_clean_html_has_no_errors(self) -> None:
        html = '<html lang="en"><body><img src="a.png" alt="Logo"><button>Save</button></body></html>'
        self.assertEqual(scan_html(html), [])

    def test_missing_html_lang_detected(self) -> None:
        html = '<html><body><p>Hello</p></body></html>'
        findings = scan_html(html)
        self.assertEqual([f["rule_id"] for f in findings], ["EAA-LITE-001"])

    def test_missing_img_alt_detected(self) -> None:
        html = '<html lang="en"><body><img src="chart.png"></body></html>'
        findings = scan_html(html)
        self.assertEqual([f["rule_id"] for f in findings], ["EAA-LITE-002"])

    def test_empty_button_without_aria_label_detected(self) -> None:
        html = '<html lang="en"><body><button><svg></svg></button></body></html>'
        findings = scan_html(html)
        self.assertEqual([f["rule_id"] for f in findings], ["EAA-LITE-003"])

    def test_focusable_inside_aria_hidden_detected(self) -> None:
        html = '<html lang="en"><body><div aria-hidden="true"><a href="/x">Skip</a></div></body></html>'
        findings = scan_html(html)
        self.assertEqual([f["rule_id"] for f in findings], ["EAA-LITE-004"])

    def test_declarative_shadow_dom_flagged_info(self) -> None:
        html = '<html lang="en"><body><my-widget><template shadowrootmode="open"><button>X</button></template></my-widget></body></html>'
        findings = scan_html(html)
        self.assertEqual([f["rule_id"] for f in findings], ["EAA-LITE-005"])

    def test_contrast_dead_zone_math(self) -> None:
        res = analyze_contrast("#2F7D52", "#FDFDFD", "#1D1E21")
        self.assertTrue(res["light_aa_normal_pass"])
        self.assertFalse(res["dark_aa_normal_pass"])
        self.assertTrue(res["single_hex_dead_zone"])
        self.assertLess(res["surface_mutual_contrast"], 20.25)
        self.assertGreater(res["dead_zone_delta_l"], 0.05)


if __name__ == "__main__":
    unittest.main()
