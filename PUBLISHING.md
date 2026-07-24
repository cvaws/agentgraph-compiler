# Publishing AgentGraph Compiler to PyPI

> Follow these steps when you're ready to publish a new release to PyPI so developers can `pip install agentgraph-compiler`.

---

## Prerequisites

```bash
uv sync --all-extras         # Ensure all dev deps including build tools are installed
pip install twine            # PyPI upload tool
```

Create a PyPI account at https://pypi.org if you don't have one, and generate an **API token** under Account Settings → API Tokens.

---

## Pre-Publish Checklist

- [ ] Update `version` in [`pyproject.toml`](pyproject.toml)
- [ ] Update [`CHANGELOG.md`](CHANGELOG.md) with the new version's changes
- [ ] All tests pass: `uv run pytest -v`
- [ ] `README.md` is up to date (PyPI renders this as the package landing page)
- [ ] `project.urls` in `pyproject.toml` points to the real GitHub repo URL

---

## 1. Build the Package

```bash
uv run python -m build
```

This creates:
```text
dist/
├── graphforge-0.2.0-py3-none-any.whl    ← wheel (installed by pip)
└── graphforge-0.2.0.tar.gz              ← source distribution
```

---

## 2. Validate the Distribution

```bash
uv run twine check dist/*
```

Fix any warnings before uploading.

---

## 3. Test on TestPyPI First (Recommended)

```bash
uv run twine upload --repository testpypi dist/*
```

Then verify it installs and works:

```bash
pip install --index-url https://test.pypi.org/simple/ graphforge
forge --help
forge init
```

---

## 4. Publish to PyPI

```bash
uv run twine upload dist/*
```

Enter your PyPI username (`__token__`) and your API token as the password.

---

## 5. Verify the Release

```bash
pip install agentgraph-compiler
forge --version
forge init
forge compile configs/agents/agent.yaml
```

---

## 6. Tag the Release on GitHub

```bash
git tag v0.2.0
git push origin v0.2.0
```

Then create a GitHub Release from the tag and paste the relevant section from `CHANGELOG.md`.

---

## Install from GitHub (Without PyPI)

Before publishing to PyPI, developers can install directly from GitHub:

```bash
# Install latest main branch
pip install agentgraph-compiler

# Install specific version tag
pip install agentgraph-compiler@v0.2.0

# With uv
uv add git+https://github.com/cvaws/agentgraph-compiler.git
```

---

## Install Extras

```bash
# Include Qdrant client
pip install "graphforge[qdrant]"

# Include Tavily search
pip install "graphforge[tavily]"

# Include Pinecone
pip install "graphforge[pinecone]"

# Install all extras
pip install "graphforge[qdrant,tavily,pinecone]"
```

---

## Version Numbering

Follow [Semantic Versioning](https://semver.org/):

| Change type | Example |
|---|---|
| Bug fixes, doc updates | `0.2.0` → `0.2.1` |
| New features, backward-compatible | `0.2.1` → `0.3.0` |
| Breaking YAML schema changes | `0.3.0` → `1.0.0` |
