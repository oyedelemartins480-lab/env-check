<p align="center"><img src="assets/banner.svg" alt="env-check" width="100%"></p>

[![CI](https://github.com/oyedelemartins480-lab/env-check/actions/workflows/ci.yml/badge.svg)](https://github.com/oyedelemartins480-lab/env-check/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/Python%203.10%2B-5eead4?style=flat&labelColor=0e131b) ![zero dependencies](https://img.shields.io/badge/zero%20dependencies-5eead4?style=flat&labelColor=0e131b) [![MIT](https://img.shields.io/badge/licence-MIT-8b98a9?style=flat)](LICENSE)

Someone clones your project, runs it, and gets `KeyError: 'DATABASE_URL'`. They fix that, and get the next one. `env-check` reads your code, your `.env` and your `.env.example`, and tells you everything that's missing in one go.

```console
$ env-check shop
missing   DATABASE_URL            used in settings.py:3
empty     PAYSTACK_SECRET_KEY     used in settings.py:4
unused    OLD_API_KEY             set but not found in the code
undocumented DATABASE_URL         add it to .env.example
undocumented DEBUG                add it to .env.example
undocumented PAYSTACK_SECRET_KEY  add it to .env.example

4 variable(s) used in code, 2 problem(s)
```

`DEBUG` has a fallback in the code, so it is not reported as missing.

## Install

```bash
pip install git+https://github.com/oyedelemartins480-lab/env-check
```

## Use

```bash
env-check                  # this folder
env-check --write-example  # add undocumented names to .env.example, values left blank
env-check --ci             # in a pipeline, where no .env exists
```

It exits with `1` when there is a problem, so it works as a pre-commit hook or a CI step:

```yaml
- run: pip install git+https://github.com/oyedelemartins480-lab/env-check
- run: env-check --ci
```

With `--ci` the build fails if someone uses a new variable and forgets to document it.

## What it finds

| Language | Patterns |
| --- | --- |
| Python | `os.environ["X"]`, `os.environ.get("X")`, `os.getenv("X")`, `config("X")` from python-decouple |
| JavaScript and TypeScript | `process.env.X`, `process.env["X"]`, `import.meta.env.X`, also in `.vue` and `.svelte` |

It also warns about names set twice, values nobody uses, and the serious one: a `.env` that is committed to git.

**Secret values are never printed**, and a test makes sure of it.

## How it reads your code

Python files are parsed into a syntax tree, not searched as text. So `os.getenv("OLD")` inside a comment or a string is ignored, and *setting* `os.environ["X"] = ...` doesn't count as needing it.

JavaScript uses pattern matching, which is lighter but has limits: destructuring such as `const { PORT } = process.env` is not detected, and neither are names built at runtime in either language.

## Licence

MIT. See [LICENSE](LICENSE).

---

Built by [Martins Oyedele](https://wmars.live) in Lagos, Nigeria.
