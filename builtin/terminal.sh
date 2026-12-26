# Terminal look: two-line prompt, colours and history. Loaded from ~/.bashrc.
[[ $- == *i* ]] || return

HISTSIZE=20000
HISTFILESIZE=40000
HISTCONTROL=ignoreboth
shopt -s histappend checkwinsize

alias ls='ls --color=auto'
alias ll='ls -lh --color=auto'
alias la='ls -lah --color=auto'
alias grep='grep --color=auto'

# Up/Down search the history for commands that start with what is already typed.
bind '"\e[A": history-search-backward'
bind '"\e[B": history-search-forward'
bind 'set completion-ignore-case on'
bind 'set show-all-if-ambiguous on'
bind 'set colored-stats on'

[ -r /usr/lib/git-core/git-sh-prompt ] && . /usr/lib/git-core/git-sh-prompt
GIT_PS1_SHOWDIRTYSTATE=1
PROMPT_DIRTRIM=3

# Settings come from the MSB Studio window. An empty answer means the default.
__ui_setting() { dconf read "/org/gnome/shell/extensions/msb-studio/$1" 2>/dev/null; }

# The studio writes the chosen prompt into this file. It is text for PS1, never code to run.
__ui_prompt_file=${XDG_CONFIG_HOME:-~/.config}/msb-studio/prompt
[ -r "$__ui_prompt_file" ] && __ui_template=$(<"$__ui_prompt_file")
: "${__ui_template:='\[\e[90m\]╭─ \[\e[36m\]\[\e[1m\]\w\[\e[0m\]\[\e[32m\]${__ui_git_text}\[\e[31m\]${__ui_error_text}\[\e[0m\]\n\[\e[90m\]╰─\[\e[${__ui_status_colour}m\]❯\[\e[0m\] '}"
__ui_symbol='$'

# The template asks for these by name, so a branch name can never run as code.
__ui_prompt() {
    local status=$? branch=''
    __ui_status_colour=36 __ui_error_text='' __ui_git_text=''
    [ "$status" -ne 0 ] && __ui_status_colour=31 __ui_error_text=" ✗ $status"
    declare -F __git_ps1 >/dev/null && branch=$(__git_ps1 '%s')
    [ -n "$branch" ] && __ui_git_text=" on  $branch"
    PS1="\[\e]0;\w\a\]$__ui_template"
}
case ";${PROMPT_COMMAND[*]};" in
    *__ui_prompt*) ;;
    *) PROMPT_COMMAND=(__ui_prompt "${PROMPT_COMMAND[@]}") ;;
esac

__ui_greeting() {
    local data=${XDG_DATA_HOME:-~/.local/share} file line
    for file in "$data"/msb-studio-library/texts/greetings.txt "$data"/msb-studio/builtin/texts/greetings.txt; do
        [ -r "$file" ] && line=$(shuf -n1 "$file") && printf '\e[36m▌\e[0m \e[90m%s\e[0m\n' "$line" && return
    done
}
[ "$(__ui_setting terminal-greeting)" = false ] || __ui_greeting
