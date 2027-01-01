# Contributing to Context Weigh

The easiest way to help is to show where a recommendation went wrong. A three-file example and the command you ran are often enough. Use synthetic paths and fake data.

Looking for a small code change? [Help separate CSS from Other in language reports](https://github.com/ontaraai1207/context-weigh/issues/17) or [browse open starter issues](https://github.com/ontaraai1207/context-weigh/issues?q=is%3Aopen+is%3Aissue+label%3A%22good+first+issue%22). Check for an existing volunteer before starting.

1. Fork the repository, create a branch and run `python -m unittest -v` in the checkout.
2. Add a regression test for your change. Keep the core usable with Python 3.9+, Git and the standard library. New integrations should be optional and offline by default.
3. Run the tests again. To exercise the optional tests use Python 3.10+ and `python -m pip install ".[models,mcp]"`. For dashboard changes run the browser check described in the README.
4. Open a pull request with the problem, a small example, your test results and any platform limits. Use screenshots of synthetic projects only.

For dashboard changes, rebuild the [interactive demo](https://ontaraai1207.github.io/context-weigh/try.html) with `python -m tools.build_demo`. The generator creates a temporary Git checkout from six fictional files. Test the result by opening `docs/try.html` and trying Fit to budget, Preview and Reset.

## Small starter contributions


- Add an unfamiliar file extension to the language mapping and cover it with a test.
- Document an example where a task name matches multiple unrelated files.
- Test keyboard navigation in the dashboard and report the first inaccessible control.

Check existing issues before beginning. Use [the private reporting instructions](SECURITY.md) for sensitive concerns.
