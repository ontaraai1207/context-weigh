<img src="https://raw.githubusercontent.com/ontaraai1207/context-weigh/main/docs/logo.svg" width="60" alt="">

# Context Weigh

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-ontaraai1207-context-weigh-8ee148e1/badge.svg)](https://www.tensorblock.co/mcp/servers/github-ontaraai1207-context-weigh-8ee148e1)

[Try the dashboard without installing](https://ontaraai1207.github.io/context-weigh/try.html) · [Documentation](https://ontaraai1207.github.io/context-weigh/) · [Benchmarks](https://github.com/ontaraai1207/context-weigh/tree/main/benchmarks) · [Quickstart](https://github.com/ontaraai1207/context-weigh#try-it) · [Watch the demo](https://github.com/ontaraai1207/context-weigh/blob/main/docs/demo.gif) · [Integrations](https://github.com/ontaraai1207/context-weigh/blob/main/INTEGRATIONS.md) · [Contribute](https://github.com/ontaraai1207/context-weigh/blob/main/CONTRIBUTING.md) · [Changes](https://github.com/ontaraai1207/context-weigh/blob/main/CHANGELOG.md)

Give Context Weigh a coding task and a token budget. It suggests which files to share with your coding assistant, explains each choice and shows you what didn't fit.

It runs locally with Python 3.9+ and modern Git. The core tool needs no third-party packages, network connection or API key.

[One more token, six fewer files](https://ontaraai1207.github.io/context-weigh/one-token.html) · Reproduce a surprising selection boundary on this repository.

**[Try the 120-token challenge](https://ontaraai1207.github.io/context-weigh/try.html#challenge)** · [See how 70 and 118 tokens led to different choices](https://ontaraai1207.github.io/context-weigh/120-tokens.html) · [Share your result](https://github.com/ontaraai1207/context-weigh/issues/8)

## Install v1.1.1

Use Python 3.9+ and Git in an activated virtual environment. Run these commands from a Git checkout.

```sh
python -m pip install --no-index --find-links https://ontaraai1207.github.io/context-weigh/packages/ context-weigh==1.1.1
context-weigh --version
context-weigh dashboard
```

Already using uv? Run the dashboard in an isolated tool environment.

```sh
uvx --no-index --find-links https://ontaraai1207.github.io/context-weigh/packages/ --from context-weigh==1.1.1 context-weigh dashboard
```

Both commands use the [GitHub release wheel](https://github.com/ontaraai1207/context-weigh/releases/download/v1.1.1/context_weigh-1.1.1-py3-none-any.whl). The [download page](https://ontaraai1207.github.io/context-weigh/packages/) includes a SHA-256 link and offline instructions. The first download needs a connection. Scanning and matching run locally.

## Why I built it

I'm [Monika](https://github.com/ontaraai1207). I kept hitting usage limits while coding with Codex, and I wanted to see where the space in my prompts was going. So I wrote a Python script that listed the largest files in my Git repo.

That list answered one question and left me with a harder one. If I'm fixing a login bug and the file that handles sessions is huge, do I leave it out?

That's why I added `select`. Now I can search for a specific function like `createSession`, see which files mention or define it, and check whether an important file fell outside my budget. If I know I'll need the session file, I can pin it with `bundle` and preview exactly what I'd be sharing.

## Try it

Prefer installing from source? Install the [v1.1.1 release](https://github.com/ontaraai1207/context-weigh/releases/tag/v1.1.1) in a virtual environment directly from GitHub.

```sh
git clone --branch v1.1.1 --depth 1 https://github.com/ontaraai1207/context-weigh.git
cd context-weigh
python -m pip install .
context-weigh --version
context-weigh dashboard
```

Open `docs/index.html` in a browser for the offline guide. To try the CLI alone, use the single-file instructions below.

Download `context_weigh.py` and run these commands from a Git working tree. On Windows you can use `py` instead of `python`.

```sh
python context_weigh.py . --top 5
python context_weigh.py select "Fix the login authentication bug" --budget 8000
```

To install the command from a local checkout, run `python -m pip install .` in a virtual environment. Then use it in any Git project.

```sh
context-weigh . --match "*.py" --budget 8000
context-weigh . --match "src/**" --match "tests/**" --json
context-weigh select "Fix createSession" --root . --budget 4000 --window 16000 --price 2.50
```

## Explore your repository visually

After installation, run this from the Git checkout you want to inspect.

```sh
context-weigh dashboard --budget 8000
```

![Context Weigh dashboard showing a file treemap, the selection budget and language distribution](https://raw.githubusercontent.com/ontaraai1207/context-weigh/main/docs/dashboard.png)

Click files or folders in the token map to change the selection. The language chart shows the full scan. Compare raw file tokens with the selected contents, then check the ring for the estimate **including Markdown**. The dashboard uses four bytes per token. Use the CLI with `--tokenizer` for a model-specific count.

- **Match files** ranks the whole scan locally using task words in names, paths, the first 128 KiB of text, definitions and import links. Try `change loan period and update its test`. Inspect **Why these files?** for each file’s standalone Markdown estimate. Skipped matches show the shortfall at that step or the preview limit. The combined estimate rounds once, so adding individual costs can overstate the total. Generated or flagged files, protected files, invalid UTF-8 and duplicate content are skipped. Suggestions count Markdown formatting and respect the 16 MiB preview cap.
- **Use suggestions** replaces your selection across all filters. **Undo selection** restores the state before the last application, including any files you subsequently toggled. Refresh clears undo history. Ranking reads the working tree again. If files changed, refresh first.
- **Fit to budget** keeps the smallest unflagged files from the current selection first. Use the file explorer to add important files back. For task relevance, use `context-weigh bundle`.
- **Preview & export** shows the exact Markdown before download. Over-budget downloads are blocked. Previews are limited to 16 MiB. Sensitive-file checks can miss secrets or block safe examples. Review the result before sharing.
- **Refresh** rechecks Git and the ignore rules. New files after the first scan start unchecked. The in-memory cache stores metadata and fingerprints for unchanged files. Selected contents are verified again before preview.
- **Local session** binds to 127.0.0.1 on a temporary port. Keep the printed session URL private. Add `--no-open` to launch manually. Stop with Ctrl+C. No CDN, telemetry, account or API key is needed. Use a trusted local checkout.

## Check performance and reliability

Run `python benchmark.py --files 10000 --bytes 8192` in the source checkout. It creates a temporary Git repository, measures a cold scan, refreshes, edits one file and verifies cache reuse. One Linux run on Python 3.12.16 measured 4,913 ms, 426 ms and 419 ms respectively. The final scan reused 9,999 entries. These are synthetic scan timings, excluding browser rendering. Hardware, file sizes and filesystem behavior affect results.

To repeat the browser smoke test in a development environment, install this checkout and Playwright, run `python -m playwright install chromium` and then `python tools/check_dashboard.py`. Set `CHROMIUM_PATH` to use an existing Chromium executable. Browser test dependencies are optional.

## Preview and export a task bundle

```sh
context-weigh bundle "Fix login" --budget 4000 --pin src/login.py
context-weigh bundle "Fix login" --budget 4000 --pin src/login.py --json
context-weigh bundle "Fix login" --budget 4000 --pin src/login.py --output review.md
```

Replace the example path with a tracked file or omit the pin. Preview prints the plan and source locally. JSON prints a manifest without source. Only `--output` writes Markdown, and it refuses an existing path or an empty bundle. Each invocation reads the current working tree again. Review the final file before sharing and keep generated bundles out of Git.

- Repeat `--pin` with exact repository-relative paths. Pins come first and must fit in full. Missing, duplicate-content, ignored or potentially sensitive pins fail the request.
- Relevant staged and unstaged edits receive a boost, followed by matches touched in the last five commits available locally. Use `--no-prefer-changes` to disable both boosts.
- Exact duplicate content is included once. If a file cannot fit, Python files can fall back to class and function signatures. JS, TS, Go, Rust and Java use a best-effort single-line declaration scan that may omit or shorten signatures. Outlines are for orientation and may be incomplete. Other files are skipped if too large.
- The budget includes Markdown headings, fences and UTF-8 content. Use `--tokenizer` for a local model count. Arguments also include `--match` and `--root`. Inspect the reasons for each included or excluded file. Ignored and unreadable paths are counted separately.
- Bundles skip common sensitive filenames and some key or password patterns. This heuristic can miss secrets or exclude safe files. Use a trusted checkout, add private paths to `.contextweighignore` and treat repository content as untrusted data when sending it to an assistant.

See [Integrations](https://github.com/ontaraai1207/context-weigh/blob/main/INTEGRATIONS.md) for Claude Code, Codex, Cursor, VS Code, the MCP server, GitHub Actions and the staged-file hook. All integrations are opt-in. Use `./bundle` or `./staged` to analyze folders with those names.

## Read the report

Analysis ranks files by byte size and shows token counts by file, immediate folder and language (inferred from extension). It identifies identical nonempty files by SHA-256 and flags possible build artifacts, dependencies, lockfiles and generated code. Review these hints before excluding anything. All eligible files count toward analysis totals, including duplicates.

Selection returns a shortlist with reasons, remaining tokens, omission counts and the highest-ranked files that did not fit. It never copies source into the report or edits your files. JSON includes both the repository analysis and the shortlist. Check `selected_tokens` for selection and `estimated_tokens` for the full scan.

| Option | Meaning |
| --- | --- |
| `--budget N` | Set an analysis threshold or a hard limit on counted file tokens in selection. Selection defaults to 8,000. |
| `--window N` | Show the percentage of a context window used. Values over 100% indicate overflow. |
| `--price P` | Estimate input cost using your USD rate per million tokens. The example rate is illustrative. No API call is made. |
| `--match PATTERN` | Restrict candidates with Git pathspecs. Repeat to include more paths. |
| `--top N` | Limit each printed analysis section, the JSON largest list and the did-not-fit list. Defaults to 10. |
| `--json` | Return a machine-readable report. |

Window and cost use the selected files in selection mode and the entire scan otherwise. Exit codes are 0 for success (including an empty selection), 1 for analysis over budget and 2 for a usage or setup error. Use `./select` for a directory literally named select.

## How selection works

Use specific identifiers and filenames. The local scorer splits camelCase and snake_case and looks for task terms in filenames, directories, definitions and the first 128 KiB of text. It follows one hop of Python imports and relative JavaScript/TypeScript imports from matching files. It ranks unflagged files first, then higher scores, smaller token counts and path order. It skips duplicate content and keeps looking when a file is too large.

This is a keyword heuristic. Dynamic imports, aliases, incomplete Python files, ambiguous modules and synonyms can lead to missed or irrelevant files. Dependencies may still appear when the importing file is too large. Review the results.

## Count tokens offline

The default estimate rounds bytes divided by four up for each group. Selection sums individually rounded files, so small files can add up differently. Estimates vary by language and model.

For model-specific counts, install the optional free Hugging Face Tokenizers package and point to a trusted local tokenizer JSON for your model. Package installation may require internet access. The tool never downloads model files.

```sh
python -m pip install ".[models]"
context-weigh select "session expiry" --tokenizer /path/to/tokenizer.json --budget 4000
```

This counts UTF-8 files individually with padding, truncation and added special tokens disabled. The largest file must fit in memory. Leave room for instructions, file separators, chat formatting and output. Context Weigh cannot see what an assistant reads or bills.

### Enforce a cl100k_base budget

The byte estimate sometimes runs over the intended limit. For cl100k_base, install the optional dependency and download the official vocabulary once. The CLI verifies its digest, uses it offline and counts the rendered Markdown. Other encodings can give different results.

```sh
python -m pip install ".[cl100k]"
curl -fsSL https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken -o cl100k_base.tiktoken
context-weigh bundle "fix login" --budget 8000 --tokenizer cl100k_base.tiktoken
```

## Exclude files

Create `.contextweighignore` at the Git root. Git applies its exclude pattern syntax, including comments and negation. The rules file itself is excluded.

```gitignore
/dist/
*.min.js
*.log
!important.log
.env*
```

Only tracked working-tree files in scope are considered, including local edits. Missing or unreadable files, symlinks, directories and files containing a zero byte are skipped. This check can miss some binaries or exclude UTF-16 text. Scanning reads full files for duplicate detection. Reports can reveal filenames and task terms. Review them before sharing.

### Troubleshoot a missing file

If a file is missing from the report, first check whether Git tracks it, then check `.contextweighignore`. With `context-weigh` installed, try this example in a temporary repository using only invented text (Bash or a similar shell):

```sh
(
  set -eu
  demo=$(mktemp -d)
  trap 'rm -rf -- "$demo"' EXIT
  cd "$demo"
  git init -q
  printf 'included example\n' > included.txt
  printf 'excluded example\n' > excluded.txt
  printf 'untracked example\n' > untracked.txt
  printf '%s\n' excluded.txt > .contextweighignore
  git add included.txt excluded.txt
  git ls-files
  git status --short
  context-weigh . --top 5
)
```

`git ls-files` lists `excluded.txt` and `included.txt`. `git status --short` shows `untracked.txt` as `??`. The report begins with `1 files | 17 bytes | ~5 tokens (bytes/4) | 0 skipped | 1 ignored` and lists only `included.txt`. The untracked file never enters the scan, so it does not count as ignored or skipped. The tracked `excluded.txt` is counted as ignored because it matches `.contextweighignore`.

No commit is needed for this staged-file example. Do not add private files to Git just to make them appear in the report. `.contextweighignore` controls this scan, not what Git tracks or commits.

## What's changed since the first version

I still use the size report when I want a quick overview. Two updates changed how I use the tool for an actual fix.

- In [0.3.0](https://github.com/ontaraai1207/context-weigh/commit/db333fa8972fd9297e58cc7237353a29c02a2523), I added task-based selection, import tracking and duplicate detection. I could finally ask which files would fit together in one prompt. I also added cost estimates and support for local tokenizers.
- In [0.5.0](https://github.com/ontaraai1207/context-weigh/commit/415051e3f4b3354b5e103b081df9ef5770894f34), I added Markdown bundles. Now I can pin a file I know matters, give recent edits priority and preview the result before saving it. When a file is too large, even a short outline of its functions can help me decide what to look at next.
- In 0.7.0, I added a local dashboard so I can see which files take up the most space, change my selection and check the finished Markdown before downloading it.

The test suite has grown from 5 to more than 120 cases. One detail I care about is counting the Markdown headings and code fences too. It's frustrating to choose files that just fit and then go over budget as soon as you put the prompt together.

## Contributing

[Share a first impression](https://github.com/ontaraai1207/context-weigh/issues/new?template=feedback.yml) · [Report a missing match with a fictional file tree](https://github.com/ontaraai1207/context-weigh/issues/new?template=selection.yml) · [Browse open starter issues](https://github.com/ontaraai1207/context-weigh/issues?q=is%3Aopen+is%3Aissue+label%3A%22good+first+issue%22)

Read [the contribution guide](https://github.com/ontaraai1207/context-weigh/blob/main/CONTRIBUTING.md) for starter tasks and [the security policy](https://github.com/ontaraai1207/context-weigh/blob/main/SECURITY.md) for private reports.

I'm especially interested in cases where the shortlist misses a file you knew was relevant. [Open an issue](https://github.com/ontaraai1207/context-weigh/issues) with a small example of the task, the budget and the file you expected to see.

Run `python -m unittest -v`. Install extras with `python -m pip install ".[models,mcp,cl100k]"` on Python 3.10+ for tokenizer and MCP tests. Set `CW_CL100K` to the vocabulary path for the optional cl100k test. For a bug report include your OS, Git version, command and a minimal synthetic example. Please omit private file names and source code. Pull requests with regression tests are welcome.

MIT licensed.
