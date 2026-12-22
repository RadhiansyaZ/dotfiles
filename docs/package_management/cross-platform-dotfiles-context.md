# Cross-platform dotfiles: maintainer context

The goal is to restore a familiar set of developer tools and settings on macOS, Debian/Ubuntu, Debian WSL, and native Windows. Routine additions should take a manifest and lockfile change or a file in the appropriate configuration package. Save installer changes for cases the existing declarations cannot handle.

## What the mise rollout established

- The [zoxide pilot (#4)](https://github.com/RadhiansyaZ/dotfiles/pull/4) moved zoxide to mise on Debian/Ubuntu, WSL, and native Windows. It also tested adding Hyperfine through the manifest and lockfile alone on WSL and Windows.
- The [CLI consolidation (#5)](https://github.com/RadhiansyaZ/dotfiles/pull/5) extended the same approach to other developer tools and verified clean and repeat installs on Debian WSL and native Windows x64. Linux and Windows ARM64 lock entries were checked; ARM64 runtime was outside the test scope. macOS kept Homebrew and its existing installers.
- For a routine CLI addition, follow the [locked CLI guide](../../README.md#locked-cli-tools). Keep one installer responsible for each command per platform. Review version, download URL, and checksum coverage for each intended target. A lockfile records the selected artifacts; upstream still needs to serve them.

APT and WinGet still handle system integration and packages outside mise. The [tooling inventory](../wiki/machine-tooling.md) records ownership by platform. Defer a separate package catalogue until the native manifests leave a specific need unmet. The [earlier package lifecycle proposal](ideas.md) gives the background on catalogue design and restore guarantees.

## Configuration deployment

- **macOS, Linux, and WSL:** Keep GNU Stow responsible for repository-backed home symlinks. Follow the [Stow package and conflict rules](../stow-packages.md) when adding a configuration file.
- **Native Windows:** Keep the existing PowerShell configuration deployment. [`sync-win.ps1`](../../sync-win.ps1) copies selected Pi and Zed settings from the repository to Windows. Preserve one-way sync, local copies, backups, and the Pi allowlist. Zed needs a regular local settings file for reliable editing from its settings UI.

If Windows deployment is revisited, start with the [dotfile manager comparison](dotfile-manager-comparison.md). Test Zed with a disposable destination before changing production sync: cover reading the WSL checkout from Windows, backing up an existing file, refreshing after a source change, and repeating the operation. Confirm Zed can open the local copy and edits never flow back to the repository. Test Pi separately before expanding scope.

## Open decisions

- Which OS releases and CPU architectures need a clean restore test?
- Which tools require exact versions and reviewed checksums, and which system packages or desktop apps can follow their usual update channels?
- How long must old revisions be restorable, and does that require retaining upstream artifacts?

For future migrations, report the OS and CPU combinations actually tested. Distinguish clean and repeat installations from dry runs and lockfile checks.
