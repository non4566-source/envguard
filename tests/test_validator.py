import unittest

from envguard.parser import parse_env_text
from envguard.validator import validate_env


class ValidatorTests(unittest.TestCase):
    def test_valid_env_passes(self) -> None:
        example = parse_env_text(
            '''
            # @required
            APP_NAME=demo
            # @type:int
            PORT=8000
            # @type:bool
            DEBUG=true
            # @type:url
            API_URL=https://api.example.com
            # @type:email
            ADMIN_EMAIL=admin@example.com
            # @optional
            EXTRA_FLAG=
            '''
        )
        env = parse_env_text(
            '''
            APP_NAME=prod-app
            PORT=9000
            DEBUG=false
            API_URL=https://service.example.com/v1
            ADMIN_EMAIL=ops@example.com
            '''
        )
        report = validate_env(env, example)
        self.assertTrue(report.ok)
        self.assertEqual(report.errors, [])

    def test_detects_missing_type_mismatch_regex_and_strict_extra(self) -> None:
        example = parse_env_text(
            '''
            APP_NAME=demo
            # @type:int
            PORT=8000
            # @regex:^sk-[a-z0-9]+$
            API_KEY=sk-abc123
            '''
        )
        env = parse_env_text(
            '''
            PORT=not-a-number
            API_KEY=bad-token
            UNDOCUMENTED=hello
            '''
        )
        report = validate_env(env, example, strict=True)
        self.assertFalse(report.ok)
        codes = {issue.code for issue in report.errors}
        self.assertEqual(codes, {"MISSING_KEY", "TYPE_MISMATCH", "REGEX_MISMATCH", "EXTRA_KEY"})


if __name__ == "__main__":
    unittest.main()
