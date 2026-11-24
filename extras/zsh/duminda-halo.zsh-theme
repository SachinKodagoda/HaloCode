# duminda-halo — rounded "pill" prompt built on Halo Code's Nerd Font icons.
#
#  Duminda   ~/Desktop/money-app   main +2 !1 ?3 ⇡1                 3s   v22  14:05
# ❯
#
# Switch to it in ~/.zshrc:  ZSH_THEME="duminda-halo"

setopt prompt_subst
autoload -Uz add-zsh-hook

# ---- glyphs (Nerd Font code points, all present in Halo Code) ----
typeset -g H_L=$''        # rounded left cap
typeset -g H_R=$''        # rounded right cap
typeset -g H_SEP=$''      # arrow between pills
typeset -g H_APPLE=$''
typeset -g H_HOME=$''
typeset -g H_FOLDER=$''
typeset -g H_BRANCH=$''
typeset -g H_NODE=$''
typeset -g H_CLOCK=$''
typeset -g H_TIMER=$''
typeset -g H_FAIL=$''
typeset -g H_STASH=$''      # inbox
typeset -g H_CONFLICT=$''   # warning triangle
typeset -g H_JOBS=$''

typeset -g H_BRANCH_MAX=${H_BRANCH_MAX:-30}   # longest branch name shown in full

# ---- palette (24-bit colour; VS Code, iTerm2, Ghostty and Warp support it) ----
typeset -g C_USER_BG='#000000' C_USER_FG='#ffffff'
typeset -g C_DIR_BG='#2f8cff'  C_DIR_FG='#0b1020'
typeset -g C_GIT_CLEAN='#3ee07a' C_GIT_DIRTY='#ffc233' C_GIT_FG='#0b1020'
typeset -g C_DIM='#8b95b5'     C_OK='#3ee07a'  C_ERR='#ff5c7a'
# Terminal.app has no 24-bit colour: fall back to bright 256-colour equivalents
if [[ $TERM_PROGRAM == Apple_Terminal ]]; then
  C_USER_BG=16 C_USER_FG=231 C_DIR_BG=33 C_DIR_FG=16
  C_GIT_CLEAN=47 C_GIT_DIRTY=220 C_GIT_FG=16 C_DIM=146 C_OK=47 C_ERR=204
fi

# ---- command timer ----
typeset -g H_TIMER_START=0 H_ELAPSED=""
_h_preexec() { H_TIMER_START=$EPOCHREALTIME }
_h_precmd() {
  H_RET=$?
  H_ELAPSED=""
  if (( H_TIMER_START > 0 )); then
    local -i s=$(( EPOCHREALTIME - H_TIMER_START ))
    if (( s >= 2 )); then
      if (( s >= 60 )); then H_ELAPSED="$((s / 60))m$((s % 60))s"; else H_ELAPSED="${s}s"; fi
    fi
  fi
  H_TIMER_START=0
}
zmodload zsh/datetime
add-zsh-hook preexec _h_preexec
precmd_functions=(_h_precmd ${precmd_functions:#_h_precmd})   # first, so $? is still the command's

# ---- segments ----
# pill <bg> <fg> <text>: draws a segment, joining it to the previous one
typeset -g H_PREV=""
_h_pill() {
  if [[ -n $H_PREV && -n $H_NOSEP ]]; then
    print -n "%K{$1}%F{$2} $3 "      # flat join, no arrow
    H_NOSEP=""
  elif [[ -z $H_PREV ]]; then
    print -n "%F{$1}${H_L}%K{$1}%F{$2} $3 "
  else
    print -n "%K{$1}%F{$H_PREV}${H_SEP}%F{$2} $3 "
  fi
  H_PREV=$1
}
_h_end() { [[ -n $H_PREV ]] && print -n "%k%F{$H_PREV}${H_R}%f"; H_PREV="" }

_h_user() { _h_pill $C_USER_BG $C_USER_FG "${H_APPLE} Duminda" }

_h_dir() {
  local icon=$H_FOLDER
  [[ $PWD == $HOME ]] && icon=$H_HOME
  H_NOSEP=1   # no arrow between the name and folder pills
  _h_pill $C_DIR_BG $C_DIR_FG "${icon} %3~"
}

_h_git() {
  local line branch="" oid="" ahead=0 behind=0 staged=0 changed=0 untracked=0 conflicts=0
  local st; st=$(command git status --porcelain=v2 --branch 2>/dev/null) || return
  for line in ${(f)st}; do
    case $line in
      "# branch.head "*) branch=${line#\# branch.head } ;;
      "# branch.oid "*)  oid=${line#\# branch.oid } ;;
      "# branch.ab "*)   local ab=(${=line#\# branch.ab }); ahead=${ab[1]#+}; behind=${ab[2]#-} ;;
      "? "*) (( untracked++ )) ;;
      "u "*) (( conflicts++ )) ;;
      [12]" "*)
        [[ ${line[3]} != "." ]] && (( staged++ ))
        [[ ${line[4]} != "." ]] && (( changed++ )) ;;
    esac
  done

  # In-progress operation (rebase 3/7, merge, cherry-pick, revert, bisect) gets its own red pill
  local gd op=""
  gd=$(command git rev-parse --git-dir 2>/dev/null)
  if [[ -d $gd/rebase-merge ]]; then
    op="REBASE $(<$gd/rebase-merge/msgnum)/$(<$gd/rebase-merge/end)"
  elif [[ -d $gd/rebase-apply ]]; then
    if [[ -f $gd/rebase-apply/applying ]]; then op="AM"; else op="REBASE"; fi
    op+=" $(<$gd/rebase-apply/next)/$(<$gd/rebase-apply/last)"
  elif [[ -f $gd/MERGE_HEAD ]]; then op="MERGING"
  elif [[ -f $gd/CHERRY_PICK_HEAD ]]; then op="CHERRY-PICK"
  elif [[ -f $gd/REVERT_HEAD ]]; then op="REVERTING"
  elif [[ -f $gd/BISECT_LOG ]]; then op="BISECTING"
  fi
  [[ -n $op ]] && _h_pill $C_ERR $C_GIT_FG "$op"

  # Detached HEAD: name the branch being rebased, else the short commit id
  if [[ $branch == "(detached)" ]]; then
    local hn
    for hn in $gd/rebase-merge/head-name $gd/rebase-apply/head-name; do
      [[ -f $hn ]] && { branch=${$(<$hn)#refs/heads/}; break }
    done
    [[ $branch == "(detached)" ]] && branch="➦ ${oid[1,7]}"
  fi

  local -i stashes=$(command git rev-list --walk-reflogs --count refs/stash -- 2>/dev/null)

  # Long branch names keep their start and end: feature/very-long-name-123 -> feature/ver…name-123
  if (( ${#branch} > H_BRANCH_MAX )); then
    local -i head=$(( (H_BRANCH_MAX - 1) * 3 / 5 )) tail=$(( H_BRANCH_MAX - 1 - (H_BRANCH_MAX - 1) * 3 / 5 ))
    branch="${branch[1,head]}…${branch[-tail,-1]}"
  fi
  local info="${H_BRANCH} ${branch}"
  (( conflicts )) && info+=" ${H_CONFLICT} ${conflicts}"
  (( staged ))    && info+=" +${staged}"
  (( changed ))   && info+=" !${changed}"
  (( untracked )) && info+=" ?${untracked}"
  (( stashes ))   && info+=" ${H_STASH} ${stashes}"
  (( ahead ))     && info+=" ⇡${ahead}"
  (( behind ))    && info+=" ⇣${behind}"
  local bg=$C_GIT_CLEAN
  (( staged + changed + untracked + conflicts )) && bg=$C_GIT_DIRTY
  _h_pill $bg $C_GIT_FG "$info"
}

_h_left() {
  H_PREV=""
  _h_user; _h_dir; _h_git; _h_end
}

_h_right() {
  local out=()
  (( H_RET != 0 )) && out+=("%F{$C_ERR}${H_FAIL} ${H_RET}%f")
  local -i njobs=${#jobstates}
  (( njobs )) && out+=("%F{$C_GIT_DIRTY}${H_JOBS} ${njobs}%f")
  [[ -n $H_ELAPSED ]] && out+=("%F{$C_GIT_DIRTY}${H_TIMER} ${H_ELAPSED}%f")
  if [[ -f package.json ]] && (( $+commands[node] )); then
    out+=("%F{$C_OK}${H_NODE} ${$(node -v 2>/dev/null)#v}%f")
  fi
  out+=("%F{$C_DIM}${H_CLOCK} %D{%H:%M}%f")
  print -n "${(j:  :)out}"
}

zmodload zsh/parameter   # for $jobstates

# Full prompt for the line you're typing on
typeset -g H_PROMPT=$'\n''$(_h_left)'$'\n''%(?.%F{'$C_OK'}.%F{'$C_ERR'})❯%f '
typeset -g H_RPROMPT='$(_h_right)'
PROMPT=$H_PROMPT
RPROMPT=$H_RPROMPT
ZLE_RPROMPT_INDENT=0

# Transient prompt: once you press Enter, the pill bar above the command collapses to ❯,
# so scrollback shows one line per command. The next prompt is drawn in full again.
_h_transient() {
  PROMPT='%(?.%F{'$C_OK'}.%F{'$C_ERR'})❯%f '
  RPROMPT=''
  zle .reset-prompt
}
_h_restore_prompt() { PROMPT=$H_PROMPT; RPROMPT=$H_RPROMPT }
add-zsh-hook precmd _h_restore_prompt
autoload -Uz add-zle-hook-widget
add-zle-hook-widget line-finish _h_transient
