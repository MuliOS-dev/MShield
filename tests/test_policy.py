import tempfile
import unittest
from pathlib import Path
from tools.mshield_policy import PolicyError, parse_policy

class PolicyParserTests(unittest.TestCase):
    def parse_text(self, text):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "policy.conf"
            path.write_text(text, encoding="utf-8")
            return parse_policy(path)
    def test_default_policy(self):
        self.assertEqual(parse_policy(Path(__file__).parents[1] / "policies/default.conf"), {"ptrace_scope": 1})
    def test_all_shipped_policies(self):
        for path in (Path(__file__).parents[1] / "policies").glob("*.conf"):
            with self.subTest(path=path.name):
                self.assertIn(parse_policy(path)["ptrace_scope"], range(4))
    def test_comments_and_whitespace(self):
        self.assertEqual(self.parse_text(" # comment\n ptrace_scope = 2 # strict\n"), {"ptrace_scope": 2})
    def test_missing_setting(self):
        with self.assertRaises(PolicyError): self.parse_text("# empty\n")
    def test_unknown_setting(self):
        with self.assertRaises(PolicyError): self.parse_text("ptrace_scope=1\nnetwork=deny\n")
    def test_duplicate_setting(self):
        with self.assertRaises(PolicyError): self.parse_text("ptrace_scope=1\nptrace_scope=2\n")
    def test_out_of_range_or_noninteger(self):
        for value in ("-1", "4", "false", "1.5"):
            with self.subTest(value=value), self.assertRaises(PolicyError):
                self.parse_text(f"ptrace_scope={value}\n")
    def test_malformed_line(self):
        with self.assertRaises(PolicyError): self.parse_text("ptrace_scope 1\n")

if __name__ == "__main__":
    unittest.main()
