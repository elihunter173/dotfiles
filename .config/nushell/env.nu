# env.nu
#
# Loaded before config.nu and login.nu.
# Base environment variables and PATH setup go here so both interactive
# and non-interactive Nushell invocations have the full PATH.

use std/util "path add"

$env.PATH = ($env.PATH? | default [])

$env.EDITOR = "nvim"
$env.STEEL_HOME = ($nu.home-dir | path join ".config/steel")
$env.QT_QPA_PLATFORMTHEME = "qt5ct"
$env.ZK_NOTEBOOK_DIR = ($nu.home-dir | path join "notes/zk")
$env.TRASH = ($nu.home-dir | path join ".local/share/Trash/files")
# Minimal ls colors: only dirs, symlinks, executables, and special files.
$env.LS_COLORS = "di=1;34:ln=36:ex=1;32:or=31:so=35:pi=33:bd=33:cd=33"

# Homebrew
$env.HOMEBREW_PREFIX = "/opt/homebrew"
$env.HOMEBREW_CELLAR = "/opt/homebrew/Cellar"
$env.HOMEBREW_REPOSITORY = "/opt/homebrew"
$env.HOMEBREW_NO_INSECURE_REDIRECT = "1"
$env.HOMEBREW_CASK_OPTS = "--require-sha"
$env.HOMEBREW_DIR = "/opt/homebrew"
$env.HOMEBREW_BIN = "/opt/homebrew/bin"

# Datadog / Go / AWS / Helm
$env.DATADOG_ROOT = ($nu.home-dir | path join "dd")
$env.GOPATH = ($nu.home-dir | path join "go")
$env.GO111MODULE = "auto"
$env.GONOSUMDB = "github.com/DataDog,go.ddbuild.io"
$env.GOPRIVATE = ""
$env.GOPROXY = "https://depot-read-api-go.us1.ddbuild.io/magicmirror/magicmirror/@current/|https://depot-read-api-go.us1.ddbuild.io/magicmirror/magicmirror/@current/|https://depot-read-api-go.us1.ddbuild.io/magicmirror/testing/@current/"
$env.AWS_VAULT_KEYCHAIN_NAME = "login"
$env.AWS_SESSION_TTL = "24h"
$env.AWS_ASSUME_ROLE_TTL = "1h"
$env.HELM_DRIVER = "configmap"
$env.SHOW_INST_TYPE = 'custom-columns=NAME:.metadata.name,READY:.status.containerStatuses[*].ready,STATUS:.status.phase,RESTARTS:.status.containerStatuses[*].restartCount,NODE:.spec.nodeName,INSTANCE_TYPE:.metadata.annotations.admission\.datadoghq\.com/instance-type'

# Pi settings
$env.PI_ASK_USER_DISPLAY_MODE = "inline"
$env.MCP_UI_VIEWER = "none"

# Ensure macOS system paths (/etc/paths and /etc/paths.d/*) are present even
# when Nushell is launched directly by a GUI terminal without path_helper.
let macos_system_paths = [
    "/usr/local/bin"
    "/System/Cryptexes/App/usr/bin"
    "/usr/bin"
    "/bin"
    "/usr/sbin"
    "/sbin"
    "/var/run/com.apple.security.cryptexd/codex.system/bootstrap/usr/local/bin"
    "/var/run/com.apple.security.cryptexd/codex.system/bootstrap/usr/bin"
    "/var/run/com.apple.security.cryptexd/codex.system/bootstrap/usr/appleinternal/bin"
    "/pkg/env/global/bin"
    "/Applications/Privileges.app/Contents/MacOS"
    "/opt/homebrew/bin"
    "/usr/local/munki"
]
for p in $macos_system_paths {
    if ($p | path exists) {
        path add --append $p
    }
}

# Append secondary tool paths (matching ~/.profile)
let appended_paths = [
    "/usr/local/go/bin"
    ($nu.home-dir | path join ".go/bin")
    ($nu.home-dir | path join ".npm/bin")
    ($nu.home-dir | path join ".yarn/bin")
    ($nu.home-dir | path join ".luarocks/bin")
    ($nu.home-dir | path join ".dotnet/tools")
    ($nu.home-dir | path join ".ghcup/bin")
    ($nu.home-dir | path join ".cabal/bin")
]
for p in $appended_paths {
    if ($p | path exists) {
        path add --append $p
    }
}

# Prepend primary user and toolchain paths (later `path add` calls end up first)
let prepended_paths = [
    ($nu.home-dir | path join ".cargo/bin")
    ($nu.home-dir | path join ".local/bin")
    "/opt/dogbrew/bin"
    "/opt/dogbrew/shims/bin"
    "/opt/homebrew/sbin"
    "/opt/homebrew/bin"
    ($nu.home-dir | path join "bin")
    ($nu.home-dir | path join ".pyenv/shims")
    ($nu.home-dir | path join ".rbenv/shims")
    "/opt/homebrew/opt/coreutils/libexec/gnubin"
    ($nu.home-dir | path join "dd/devtools/bin")
    ($nu.home-dir | path join "go/bin")
    ($nu.home-dir | path join ".pi/agent/bin")
]
for p in $prepended_paths {
    if ($p | path exists) {
        path add $p
    }
}

$env.PATH = ($env.PATH | uniq)
