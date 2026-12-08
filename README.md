# envguard

Zero-dependency Python CLI to validate `.env` files against `.env.example` schemas before bugs reach production.

## Why envguard?

Environment configuration drift is a common cause of broken local setups and failed deployments:
- A teammate adds a new variable to `.env.example`, and your local `.env` silently misses it.
- A port or boolean flag gets mistyped (`PORT=abc`, `DEBUG=maybe`).
- Duplicate keys quietly overwrite each other.
- `.env.example` falls out of sync with real environment variables.

`envguard` solves this with **Python's standard library only** (no third-party runtime dependencies) and inline comment annotations inside `.env.example`.

## Features

- **Drift detection**: Catch missing keys, empty required values, duplicate keys, and undocumented extra keys (`--strict`).
- **Inline schema rules**: Annotate `.env.example` with `@required`, `@optional`, `@type:int|float|bool|url|email`, and `@regex:<pattern>`.
- **CI-ready output**: Clean human-readable text output or structured `--format json` with predictable exit codes (`0` pass, `1` validation error, `2` file/usage error).
- **Safe `.env.example` sync**: Generate a redacted `.env.example` from `.env` via `envguard sync`.
- **Pre-commit compatible**: Includes `.pre-commit-hooks.yaml` out of the box.

## Installation

### From source (local development)

```bash
git clone https://github.com/non4566-source/envguard.git
cd envguard
pip install -e .
```

### After publishing to PyPI

```bash
pip install envguard-cli
```

## Quickstart

1. Annotate your `.env.example`:

```dotenv
# @required
APP_NAME=my-service

# @type:int
PORT=8000

# @type:bool
DEBUG=false

# @type:url
DATABASE_URL=https://db.example.com/app

# @regex:^sk-[a-zA-Z0-9]{8,}$
API_KEY=sk-example1234

# @optional
SENTRY_DSN=
```

2. Validate your `.env` file:

```bash
envguard check
```

3. Fail on undocumented keys as well (recommended for CI):

```bash
envguard check --strict --format json
```

4. Generate or preview a redacted `.env.example` from your local `.env`:

```bash
# Preview to stdout
envguard sync --env .env

# Write directly to .env.example
envguard sync --env .env --example .env.example --write
```

## Supported Schema Annotations

Add comment directives immediately above a variable in `.env.example`:

| Annotation | Behavior |
| :--- | :--- |
| `# @required` | Key must exist and have a non-empty value (default for non-empty template keys). |
| `# @optional` | Key may be omitted or left empty without error. |
| `# @type:int` | Value must parse as an integer (e.g. `8000`, `-1`). |
| `# @type:float` | Value must parse as a floating-point number (e.g. `0.75`). |
| `# @type:bool` | Value must be `true`, `false`, `1`, `0`, `yes`, or `no` (case-insensitive). |
| `# @type:url` | Value must be a valid URL with scheme and host (e.g. `https://example.com`). |
| `# @type:email` | Value must match a standard email format. |
| `# @regex:<pattern>` | Value must match the given Python regular expression. |

## Development & Testing

```bash
python -m unittest discover -s tests -v
```

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## License

MIT License. See [LICENSE](LICENSE) for details.
