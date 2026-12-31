# Changelog

## 1.1.1 · 2026-12-31

- See each match’s standalone Markdown cost, including files that did not fit. Thanks to [gravion-ux](https://github.com/ontaraai1207/context-weigh/pull/12).
- Check how many estimated tokens a match exceeds the budget by at each step. The dashboard identifies the 16 MiB preview limit separately.
- Diagnose missing files with a temporary Git example from [Murtuza-Chawala](https://github.com/ontaraai1207/context-weigh/pull/14).
- Find the TensorBlock MCP listing from the [README badge](https://github.com/ontaraai1207/context-weigh/pull/13).

## 1.1.0 · 2026-12-31

- Match files to a task in the local dashboard. Review reasons and budget omissions, apply suggestions and undo the selection. Matching uses the CLI ranking logic and accounts for Markdown overhead.
- Compare size-based fitting with task matching in the [interactive sample](https://ontaraai1207.github.io/context-weigh/try.html#challenge).
- Git inventories deduplicate tracked paths in Python for compatibility with older Git versions without `ls-files --deduplicate` ([#9](https://github.com/ontaraai1207/context-weigh/issues/9)).
- Recognize explicit JavaScript and TypeScript module extensions, contributed by [Saksham576](https://github.com/ontaraai1207/context-weigh/pull/5).
- Separate launch runs from routine CI cancellation. Publication still requires macOS, Linux, Windows and package checks.

## 1.0.1 · 2026-12-31

- Vue and Svelte components appear separately in language reports. File sizes and overall estimates are unchanged.
- Closing Preview returns focus to its button. Deselecting a filtered row moves focus to a remaining checkbox or the filter.
- Added a [keyboard walkthrough](https://ontaraai1207.github.io/context-weigh/#keyboard) contributed by [JuanWithJunJie](https://github.com/ontaraai1207/context-weigh/pull/3) and a browser regression check for the sequence.
- The [interactive sample](https://ontaraai1207.github.io/context-weigh/try.html) ships in the source archive and works offline.
- Release checks now require macOS 15 Intel alongside Windows and Linux.

## 1.0.0 · 2026-12-31

- Added optional offline cl100k_base counts, improved filename ranking and fixed false positives on common credential references. See the [benchmark](benchmarks/README.md) for results and limitations.

- The command line, dashboard and VS Code integration now share a version. Check it with `context-weigh --version`.
- The release includes the offline CLI, task-based selection, Markdown export, local dashboard, staged-file checks and optional tokenizer and MCP integrations.
- Distribution checks build a wheel from the source archive, verify its metadata, install it without dependencies or an index, then exercise the CLI outside the source tree.
- Upgrading from 0.7.0 requires no configuration changes. No migration or account is required.

## 0.7.0

Added an interactive dashboard with an in-memory scan cache, protected previews, Markdown budget checks and a reproducible benchmark.

## 0.5.0

Added bundle export, outlines, pins, staged checks and editor integrations.

## 0.3.0

Added task ranking, direct imports, duplicate detection, budget analysis and optional local tokenizers.
