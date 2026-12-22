# Dotfile manager comparison

This comparison covers options for deploying dotfiles on native Windows alongside the repository's existing Unix setup.

| Option | Windows | Stow-like packages | Deployment | Other capabilities | Fit for this repository |
|---|---|---|---|---|---|
| GNU Stow | Works in WSL; not a native Windows solution | Yes | Symbolic links | Focused on link management | Already used on macOS, Linux, and WSL |
| mise | Native Windows support | Yes, through dotfile groups | Per-file links or copies; Windows defaults vary by mode | Tool versions, environments, and tasks | Candidate for Windows deployment, including copy-based Pi and Zed settings |
| Dotter | Native Windows support | Yes | Symbolic links or copies | Templates and machine-specific configuration | Suitable for focused dotfile management |
| chezmoi | Native Windows support | Organized around managed files | Primarily applies files; supports some symbolic links | Templates, secrets integrations, and machine-specific configuration | Suitable for a broader dotfile-management redesign |
| PowerShell scripts | Built in | Requires custom scripting | Symbolic links or copies | Control over Windows setup | Already used here; requires maintaining the scripts |

## Considerations

- **mise** is worth evaluating if tool and task management are also useful. Its groups can deploy existing package-style trees file by file. On Windows, `symlink-each` copies files by default; enable `dotfiles.windows_symlinks` for file links. Explicit copy mode is better suited to files that should be refreshed from their source.
- **Dotter** is a focused alternative for package-based dotfile deployment.
- **PowerShell** remains the simplest choice if the existing scripts meet the need.
- File symlinks on Windows generally require Developer Mode or appropriate privileges. Some applications replace links when saving settings.
- Pi and Zed settings currently use copy-based, one-way sync from the repository to Windows. Preserve that direction unless a conflict-resolution policy is agreed for Windows-to-WSL changes.

## Sources

- [mise dotfile groups](https://mise.jdx.dev/dotfiles/groups.html)
- [mise Windows dotfile behavior](https://mise.jdx.dev/dotfiles/managed.html#windows)
- [Dotter](https://github.com/SuperCuber/dotter)
- [chezmoi on Windows](https://www.chezmoi.io/user-guide/machines/windows/)
