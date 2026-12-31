# Context Weigh 1.1.1 launch checklist

GitHub release assets are built from the launch commit after Linux, Windows, macOS 15 Intel and distribution checks pass. PyPI publication is a separate manual action and requires the complete CI run.

## Verify the candidate

1. Use a fresh checkout of main with Python 3.12 in a virtual environment. Run `python -m pip install ".[models,mcp]" build twine` and `python -m unittest -v`.
2. Run `python -m build`, `python -m twine check --strict dist/*` and `python tools/release_check.py` in that order. Use an empty dist directory. The last command verifies package contents, tests an offline install and creates SHA256SUMS.
3. Verify the browser smoke test described in the README. Before publishing to PyPI check the exact main commit has passed every CI job, including macOS. Review the distributions and documentation. Do not publish a failed candidate.

## Publish when ready

- In the GitHub repository create a deployment environment named `pypi`. Restrict deployments to main and configure review if available.
- For a new project, add a [pending trusted publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) in the maintainer's PyPI account. Use project `context-weigh`, owner `ontaraai1207`, repository `context-weigh`, workflow `release.yml`, environment `pypi`. A pending publisher does not reserve a name. Stop if ownership is unclear.
- Verify the GitHub release and tag `v1.1.1` on the tested main commit using the notes below. Leave the draft and prerelease flags off. Keep main unchanged until publication finishes.
- In GitHub Actions, run **Publish an approved release** from main with tag `v1.1.1`. It checks the tag, release, version and CI result, rebuilds the packages and uses PyPI Trusted Publishing. No saved PyPI token is needed.
- Verify `python -m pip install context-weigh==1.1.1` in another clean environment and run `context-weigh --version`. Only then advertise index installation. If a release is faulty, evaluate yanking it and ship a new version. Do not reuse a published version.

## Release notes

Context Weigh helps you decide which files to send to a coding assistant. Start with `context-weigh dashboard` in a Git checkout or try `context-weigh select "fix login" --budget 4000`. Review the Markdown with `context-weigh bundle "fix login"` before saving it.

The core runs locally with Git and Python 3.9+. Model-specific counts and editor integrations are optional. Estimates exclude chat instructions and responses. Review generated bundles for private information before sharing.
