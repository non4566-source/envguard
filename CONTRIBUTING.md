# Contributing to envguard

Thank you for your interest in contributing to `envguard`!

## Getting Started

1. Fork the repository and clone your fork:
   ```bash
   git clone https://github.com/non4566-source/envguard.git
   cd envguard
   ```
2. Create a virtual environment and install in editable mode:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -e .
   ```
3. Run the test suite:
   ```bash
   python -m unittest discover -s tests -v
   ```

## Guidelines

- Keep `envguard` **zero-dependency** (Python 3.9+ standard library only) for runtime code.
- Add unit tests in `tests/` for every new feature or bug fix.
- Use clear commit messages (e.g. `feat: add enum annotation support`, `fix: handle escaped quotes in parser`).
- Open an issue first if you plan a large architectural change so we can align on the design.
