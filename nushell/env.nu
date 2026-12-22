# env.nu
#
# Installed by:
# version = "0.111.0"
#
# Previously, environment variables were typically configured in `env.nu`.
# In general, most configuration can and should be performed in `config.nu`
# or one of the autoload directories.
#
# This file is generated for backwards compatibility for now.
# It is loaded before config.nu and login.nu
#
# See https://www.nushell.sh/book/configuration.html
#
# Also see `help config env` for more options.
#
# You can remove these comments if you want or leave
# them for future reference.

# oh-my-pi (omp) — put Bun global bin + Bun runtime on PATH so `omp` resolves.
# Added 2026-06-22. On this machine Bun's global bin is redirected to D:\Dev\cache\.bun\bin
# (not ~/.bun/bin); the omp.exe shim also needs bun.exe (in ~/.bun/bin) reachable.
$env.Path = (
    $env.Path
    | prepend ($env.USERPROFILE | path join ".bun" "bin")  # bun.exe (runtime the omp shim invokes)
    | prepend "D:\\Dev\\cache\\.bun\\bin"                   # omp.exe (Bun global bin on this machine)
    | uniq
)
# Claude Code uses the claude.ai login; the machine-wide API key would switch it to API-key auth.
hide-env -i ANTHROPIC_API_KEY
