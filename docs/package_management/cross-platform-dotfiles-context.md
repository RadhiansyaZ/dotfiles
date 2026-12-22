# Cross-platform dotfiles: maintainer context

The goal is to restore a familiar set of developer tools and settings on macOS, Debian/Ubuntu, Debian WSL, and native Windows. Routine additions should take a manifest and lockfile change or a file in the appropriate configuration package. Save installer changes for cases the existing declarations cannot handle.

## What the mise rollout established

- The [zoxide rollout (#4)](https://github.com/RadhiansyaZ/dotfiles/pull/4) moved zoxide 0.11.0 to mise on Debian/Ubuntu, Debian WSL, and native Windows. Clean and repeat locked installs passed on x64 in Debian 13 and Ubuntu 24.04 containers, Debian WSL, and Windows using a checkout in WSL. Fresh Zsh and PowerShell sessions selected the managed binary ahead of an older copy. Adding Hyperfine on WSL and Windows required only the manifest and lockfile. macOS verification was limited to a dry run and checking the Homebrew declaration.
- The [CLI consolidation (#5)](https://github.com/RadhiansyaZ/dotfiles/pull/5) extended the same approach to other developer tools and verified clean and repeat installs on Debian WSL and native Windows x64. Linux and Windows ARM64 lock entries were checked; ARM64 runtime was outside the test scope. macOS kept Homebrew and its existing installers.
- For a routine CLI addition, follow the [locked CLI guide](../../README.md#locked-cli-tools). Keep one installer responsible for each command per platform. Review version, download URL, and checksum coverage for each intended target. A lockfile records the selected artifacts; upstream still needs to serve them.

APT and WinGet still handle system integration and packages outside mise. The [tooling inventory](../wiki/machine-tooling.md) records ownership by platform. Defer a separate package catalogue until the native manifests leave a specific need unmet. The [earlier package lifecycle proposal](ideas.md) gives the background on catalogue design and restore guarantees.

## Configuration deployment

- **macOS, Linux, and WSL:** Keep GNU Stow responsible for repository-backed home symlinks. Follow the [Stow package and conflict rules](../stow-packages.md) when adding a configuration file.
- **Native Windows:** Keep the existing PowerShell configuration deployment. [`sync-win.ps1`](../../sync-win.ps1) copies selected Pi and Zed settings from the repository to Windows. Preserve one-way sync, local copies, backups, and the Pi allowlist. Zed needs a regular local settings file for reliable editing from its settings UI.

The Zed copy pilot on native Windows x64 used a disposable destination. Mise read the source from a WSL checkout, refreshed the local copy after a source change, and reapplied it successfully. Zed 1.30.2 opened the local file, and local edits left the WSL source unchanged. The pilot used a separate backup guard to preserve the pre-existing file’s contents and modification time. The recommendation was to keep PowerShell responsible for copying and backups. Production sync and Pi settings were unchanged.

If Windows deployment is revisited, start with the [dotfile manager comparison](dotfile-manager-comparison.md) and repeat those checks before changing production sync. Test Pi separately before expanding scope.

## Open decisions

- Which OS releases and CPU architectures need a clean restore test?
- Which tools require exact versions and reviewed checksums, and which system packages or desktop apps can follow their usual update channels?
- How long must old revisions be restorable, and does that require retaining upstream artifacts?

For future migrations, report the OS and CPU combinations actually tested. Distinguish clean and repeat installations from dry runs and lockfile checks.
