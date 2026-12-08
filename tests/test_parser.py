import unittest

from envguard.parser import parse_env_text


class ParserTests(unittest.TestCase):
    def test_parses_quotes_exports_and_inline_comments(self) -> None:
        text = '''
        # Comment line
        export APP_NAME="hello world"
        SINGLE='literal # not comment'
        UNQUOTED=abc123 # trailing comment
        EMPTY=
        '''
        parsed = parse_env_text(text)
        self.assertEqual(parsed.entries["APP_NAME"].value, "hello world")
        self.assertEqual(parsed.entries["SINGLE"].value, "literal # not comment")
        self.assertEqual(parsed.entries["UNQUOTED"].value, "abc123")
        self.assertEqual(parsed.entries["EMPTY"].value, "")
        self.assertEqual(parsed.parse_errors, [])

    def test_parses_schema_directives(self) -> None:
        text = '''
        # @required
        # @type:int
        PORT=8080

        # @optional
        # @regex:^sk-[0-9]+$
        TOKEN=
        '''
        parsed = parse_env_text(text)
        self.assertTrue(parsed.entries["PORT"].rule.required)
        self.assertEqual(parsed.entries["PORT"].rule.value_type, "int")
        self.assertFalse(parsed.entries["TOKEN"].rule.required)
        self.assertEqual(parsed.entries["TOKEN"].rule.regex, "^sk-[0-9]+$")

    def test_detects_duplicates_and_malformed_lines(self) -> None:
        text = '''
        FOO=1
        NOT_A_PAIR
        FOO=2
        '''
        parsed = parse_env_text(text)
        self.assertEqual(len(parsed.duplicates), 1)
        self.assertEqual(parsed.duplicates[0][0], "FOO")
        self.assertEqual(len(parsed.parse_errors), 1)


if __name__ == "__main__":
    unittest.main()
