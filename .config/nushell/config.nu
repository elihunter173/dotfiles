# config.nu
#
# Nushell configuration file.

# # Load tokens from macOS Keychain (matching ~/.config/eli/local_zshrc.zsh)
# if (which security | is-not-empty) {
#     let user = ($env.USER? | default (whoami | str trim))
#     let gitlab = (^security find-generic-password -a $user -s gitlab_token -w | complete)
#     if $gitlab.exit_code == 0 {
#         $env.GITLAB_TOKEN = ($gitlab.stdout | str trim)
#     }
#     let jira = (^security find-generic-password -a $user -s jira_api_token -w | complete)
#     if $jira.exit_code == 0 {
#         $env.JIRA_API_TOKEN = ($jira.stdout | str trim)
#     }
# }

# Direnv hook
if (which direnv | is-not-empty) {
    $env.config.hooks.env_change.PWD = ($env.config.hooks.env_change.PWD? | default []) ++ [{||
        let out = (^direnv export json | complete)
        if $out.exit_code == 0 and ($out.stdout | is-not-empty) {
            $out.stdout | from json | default {} | load-env
            if ($env.PATH | describe) == "string" {
                $env.PATH = ($env.PATH | split row (char esep))
            }
        }
    }]
}

# Aliases
alias k = kubectl

# Functions ported from .zshrc
def verget [...args: string] {
    ^kubectl get pod -o jsonpath='{.metadata.labels.version}' ...$args
    print ""
}

def ws [target: string] {
    ^ssh $"workspace-eli-hunter-($target)" -t tmux new -A -s $"ws-($target)"
}

# Functions ported from .privilegesalias
def --wrapped sudo [...args: string] {
    ^/Applications/Privileges.app/Contents/MacOS/PrivilegesCLI -a
    ^/usr/bin/sudo ...$args
}

def --wrapped brew [...args: string] {
    let priv_commands = ["install" "update" "upgrade" "uninstall" "rm" "remove" "cleanup" "reinstall" "doctor" "config"]
    let first_arg = ($args | get 0? | default "")
    if ($first_arg in $priv_commands) and (is-terminal --stdout) {
        let groups = (^/usr/bin/groups | complete | get stdout)
        if not ($groups =~ '\b(admin|wheel)\b') {
            let res = (^/Applications/Privileges.app/Contents/MacOS/PrivilegesCLI -a | complete)
            if $res.exit_code == 0 {
                sleep 1sec
            } else {
                print -e "PrivilegesCLI failed to elevate. Aborting brew command."
                error make { msg: "PrivilegesCLI failed to elevate" }
            }
        }
    }
    ^/opt/homebrew/bin/brew ...$args
}
