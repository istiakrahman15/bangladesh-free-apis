#!/usr/bin/env python3
"""Tests for validate_apis.py. Run: python3 -m unittest scripts.test_validate_apis
or directly: python3 scripts/test_validate_apis.py"""
import copy
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_apis

API = {
    "name": "Example API",
    "description": "Example data (example app)",
    "auth": "No",
    "https": True,
    "cors": "Unknown",
    "category": "Weather",
    "bangladesh_relevant": False,
    "free_tier": "Free, no key",
    "url": "https://example.com/api",
}
README = """# APIs

[![APIs](https://img.shields.io/badge/APIs-{total}-blue?style=flat-square)](apis.json)

## 1. Weather

| API | Description | Auth | HTTPS | CORS | Free tier |
| --- | --- | --- | --- | --- | --- |
{rows}
"""


def write_repo(root, apis, total=None, badge=None):
    total = len(apis) if total is None else total
    badge = len(apis) if badge is None else badge
    with open(os.path.join(root, "apis.json"), "w", encoding="utf-8") as f:
        json.dump({"total": total, "apis": apis}, f)
    rows = "\n".join(
        f"| [{a.get('name','?')}] ({a.get('url','')}) | {a.get('description','')} | {a.get('auth','')} | "
        f"{'Yes' if a.get('https') else 'No'} | {a.get('cors','')} | {a.get('free_tier','')} |"
        .replace("] (", "](")
        for a in apis
    )
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as f:
        f.write(README.format(total=badge, rows=rows))


class ValidateApisTest(unittest.TestCase):
    def run_validator(self, apis, **kw):
        with tempfile.TemporaryDirectory() as root:
            write_repo(root, apis, **kw)
            return validate_apis.main(root)

    def test_valid_repo_passes(self):
        self.assertEqual(self.run_validator([API]), 0)

    def test_total_mismatch_fails(self):
        self.assertEqual(self.run_validator([API], total=2), 1)

    def test_badge_mismatch_fails(self):
        self.assertEqual(self.run_validator([API], badge=9), 1)

    def test_duplicate_name_case_insensitive_fails(self):
        other = copy.deepcopy(API)
        other["name"] = "example api"
        self.assertEqual(self.run_validator([API, other]), 1)

    def test_https_flag_mismatch_fails(self):
        bad = copy.deepcopy(API)
        bad["https"] = False
        self.assertEqual(self.run_validator([bad]), 1)

    def test_unknown_category_fails(self):
        bad = copy.deepcopy(API)
        bad["category"] = "No Such Section"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_bad_auth_value_fails(self):
        bad = copy.deepcopy(API)
        bad["auth"] = "Sometimes"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_missing_field_fails(self):
        bad = copy.deepcopy(API)
        del bad["free_tier"]
        self.assertEqual(self.run_validator([bad]), 1)

    def test_unknown_field_fails(self):
        bad = copy.deepcopy(API)
        bad["rating"] = 5
        self.assertEqual(self.run_validator([bad]), 1)

    def test_non_bool_https_fails(self):
        bad = copy.deepcopy(API)
        bad["https"] = "yes"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_non_bool_bangladesh_relevant_fails(self):
        bad = copy.deepcopy(API)
        bad["bangladesh_relevant"] = "no"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_url_without_hostname_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https:///api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_url_with_whitespace_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://example.com/my api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_url_with_embedded_credentials_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://user:pass@example.com/api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_readme_link_url_mismatch_fails(self):
        # write_repo links the README row at api["url"]; rewrite the
        # README afterwards so the link disagrees with apis.json.
        with tempfile.TemporaryDirectory() as root:
            write_repo(root, [API])
            readme_path = os.path.join(root, "README.md")
            text = open(readme_path, encoding="utf-8").read()
            open(readme_path, "w", encoding="utf-8").write(
                text.replace(API["url"], "https://example.com/other"))
            self.assertEqual(validate_apis.main(root), 1)

    def test_pipe_in_description_fails(self):
        bad = copy.deepcopy(API)
        bad["description"] = "Data | more data"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_non_string_free_tier_fails(self):
        bad = copy.deepcopy(API)
        bad["free_tier"] = 1000
        self.assertEqual(self.run_validator([bad]), 1)

    def test_control_character_in_name_fails(self):
        bad = copy.deepcopy(API)
        bad["name"] = "Example\tAPI"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_name_with_whitespace_fails(self):
        bad = copy.deepcopy(API)
        bad["name"] = " Example API"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_description_with_whitespace_fails(self):
        bad = copy.deepcopy(API)
        bad["description"] = " Example data (example app)"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_name_with_square_brackets_fails(self):
        bad = copy.deepcopy(API)
        bad["name"] = "Example [API]"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_url_with_parentheses_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://example.com/api(1)"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_uppercase_hostname_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://EXAMPLE.com/api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_trailing_dot_hostname_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://example.com./api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_default_port_url_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://example.com:443/api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_url_with_query_string_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://example.com/api?key=secret"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_url_with_double_slash_path_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://example.com//api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_loopback_ip_url_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://127.0.0.1/api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_private_ip_url_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://192.168.1.1/api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_link_local_ip_url_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://169.254.1.1/api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_localhost_subdomain_url_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://api.localhost/api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_public_ip_url_passes(self):
        ok = copy.deepcopy(API)
        ok["url"] = "https://8.8.8.8/api"
        self.assertEqual(self.run_validator([ok]), 0)

    def test_url_with_fragment_passes(self):
        ok = copy.deepcopy(API)
        ok["url"] = "https://example.com/api#readme"
        self.assertEqual(self.run_validator([ok]), 0)

    def test_underscore_hostname_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://my_api.example.com/api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_leading_hyphen_hostname_label_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://-api.example.com/api"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_hyphenated_hostname_passes(self):
        ok = copy.deepcopy(API)
        ok["url"] = "https://my-api.example.com/api"
        self.assertEqual(self.run_validator([ok]), 0)

    def test_readme_row_missing_pipe_fails(self):
        with tempfile.TemporaryDirectory() as root:
            write_repo(root, [API])
            path = os.path.join(root, "README.md")
            text = open(path, encoding="utf-8").read()
            text = text.replace("| Unknown | Free, no key |", "| Unknown  Free, no key |")
            open(path, "w", encoding="utf-8").write(text)
            self.assertEqual(validate_apis.main(root), 1)

    def test_readme_row_extra_cell_fails(self):
        with tempfile.TemporaryDirectory() as root:
            write_repo(root, [API])
            path = os.path.join(root, "README.md")
            text = open(path, encoding="utf-8").read()
            text = text.replace("| Unknown | Free, no key |", "| Unknown | Free, no key | extra |")
            open(path, "w", encoding="utf-8").write(text)
            self.assertEqual(validate_apis.main(root), 1)

    def test_readme_description_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as root:
            write_repo(root, [API])
            path = os.path.join(root, "README.md")
            text = open(path, encoding="utf-8").read()
            text = text.replace("Example data (example app)", "Other data")
            open(path, "w", encoding="utf-8").write(text)
            self.assertEqual(validate_apis.main(root), 1)

    def test_readme_auth_cell_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as root:
            write_repo(root, [API])
            path = os.path.join(root, "README.md")
            text = open(path, encoding="utf-8").read()
            text = text.replace("| No | Yes |", "| apiKey | Yes |")
            open(path, "w", encoding="utf-8").write(text)
            self.assertEqual(validate_apis.main(root), 1)

    def test_readme_free_tier_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as root:
            write_repo(root, [API])
            path = os.path.join(root, "README.md")
            text = open(path, encoding="utf-8").read()
            text = text.replace("Free, no key", "Free, key required")
            open(path, "w", encoding="utf-8").write(text)
            self.assertEqual(validate_apis.main(root), 1)

    def test_dotdot_path_segment_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://example.com/docs/../admin"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_encoded_slash_in_url_fails(self):
        bad = copy.deepcopy(API)
        bad["url"] = "https://example.com/docs%2fadmin"
        self.assertEqual(self.run_validator([bad]), 1)

    def test_markdown_link_in_description_fails(self):
        bad = copy.deepcopy(API)
        bad["description"] = "Example [click](https://evil.example) data"
        self.assertEqual(self.run_validator([bad]), 1)

if __name__ == "__main__":
    unittest.main()
