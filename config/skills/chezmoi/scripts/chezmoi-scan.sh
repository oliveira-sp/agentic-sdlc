#!/usr/bin/env bash
# Read-only scan of chezmoi state. No modifications, ever.
#
# Emits a pipe-separated table on stdout:
#   target|kind|projected source path|add flags|note
# kind: unmanaged | edited | suspicious | versioned
#
# Noise filtering is driven by $HOME/.ignore (interpreted via fd): the top-level
# entries .ignore hides are discovered dynamically, so the denylist never drifts.
# A small residual_noise() filter catches junk .ignore doesn't express.
#
# Never prints file contents or secret values.

set -uo pipefail

SRC="$(chezmoi source-path 2>/dev/null)"
HOME_DIR="$HOME"

# ---- .ignore-aware noise filter ---------------------------------------------

top_segment() {
  local p b
  while IFS= read -r p; do
    b="${p#"$HOME_DIR"/}"
    b="${b%/}"
    case "$b" in
      */*) printf '%s\n' "${b%%/*}" ;;
      *)   printf '%s\n' "$b" ;;
    esac
  done
}

# Top-level segments that $HOME/.ignore hides (via fd), discovered dynamically.
IGNORED_TOP="$(comm -13 <(fd -H --max-depth 1 . "$HOME_DIR" 2>/dev/null | sort) \
                        <(fd -H --no-ignore --max-depth 1 . "$HOME_DIR" 2>/dev/null | sort) \
                | top_segment)"

ignore_first_segment() {
  local seg="${1%%/*}"
  printf '%s\n' "$IGNORED_TOP" | grep -qxF "$seg"
}

# Residual junk .ignore doesn't cover (shell sessions, tool data, our own files).
residual_noise() {
  case "$1" in
    .bash_sessions|.zsh_sessions)                     return 0 ;;
    .colima|.docker|.copilot|.oh-my-zsh|.local)       return 0 ;;
    .matplotlib|.viminfo|.lesshst)                    return 0 ;;
    .bash_history|.zsh_history)                       return 0 ;;
    .python_history|.tig_history|.CFUserTextEncoding) return 0 ;;
    .zcompdump*|.zshrc.pre-oh-my-zsh)                 return 0 ;;
    *node_modules*)                                   return 0 ;;
    .gitignore|.git|.ignore)                          return 0 ;;
    Desktop|Documents|Downloads|OneDrive|workspace)   return 0 ;;
    .config/chezmoi|.config/test)                     return 0 ;;
  esac
  return 1
}

# Prints a one-word reason on stdout and returns 0 if the path is suspicious.
suspicious_reason() {
  local p="$1" base="$2"
  case "$p" in
    .ssh|.gitlab|.netrc|.pypirc|.npmrc) echo "credential store"; return 0 ;;
    .env|.env.*)                        echo "env secrets";      return 0 ;;
    *.pem|*.p12|*.pfx|*.key)            echo "private key";      return 0 ;;
    id_*)                               echo "ssh key";          return 0 ;;
  esac
  case "$base" in
    *secret*|*token*|*credential*|*password*) echo "credential filename"; return 0 ;;
  esac
  return 1
}

# Projected source path for a not-yet-managed target (dot_ rule).
derive_source() {
  local t="$1" out="" seg="" first=1
  local IFS='/'
  for seg in $t; do
    [ -z "$seg" ] && continue
    if [ "$first" -eq 1 ]; then
      case "$seg" in
        .*) out="dot_${seg#.}" ;;
        *)  out="$seg" ;;
      esac
      first=0
    else
      case "$seg" in
        .*) out="$out/dot_${seg#.}" ;;
        *)  out="$out/$seg" ;;
      esac
    fi
  done
  printf '%s' "$out"
}

# ---- emit table --------------------------------------------------------------

emit_unmanaged() {
  local t="$1" abs="$2" note="" flags=""
  # content scan for credential-like patterns (regular files only)
  if [ -f "$abs" ] && grep -IlE 'BEGIN [A-Z ]*PRIVATE KEY|ghp_|ghs_|glpat-|sk-[A-Za-z0-9]|AKIA|AIza' "$abs" >/dev/null 2>&1; then
    note="contains credential-like content"
    flags="--encrypt"
  fi
  if [ -d "$abs" ]; then
    flags="${flags:+$flags }--recursive"
    note="${note:+$note }directory"
  fi
  printf '%s|%s|%s|%s|%s\n' "$t" unmanaged "$(derive_source "$t")" "$flags" "$note"
}

# unmanaged candidates
while IFS= read -r t || [ -n "$t" ]; do
  [ -z "$t" ] && continue
  residual_noise "$t" && continue
  ignore_first_segment "$t" && continue

  abs="$HOME_DIR/$t"
  base="$(basename "$t")"

  # already-versioned directory (own git repo) -> note and skip
  if [ -d "$abs" ] && [ -d "$abs/.git" ]; then
    printf '%s|%s|%s|%s|%s\n' "$t" versioned "$(derive_source "$t")" "" "own git repo"
    continue
  fi

  if reason="$(suspicious_reason "$t" "$base")"; then
    printf '%s|%s|%s|%s|%s\n' "$t" suspicious "$(derive_source "$t")" "--encrypt" "$reason"
    continue
  fi

  emit_unmanaged "$t" "$abs"
done < <(chezmoi unmanaged 2>/dev/null)

# managed but edited (deployment-pending)
while IFS= read -r line; do
  [ -z "$line" ] && continue
  st="${line%% *}"
  t="${line#* }"
  case "$st" in
    '??'|'..'|"") continue ;;
  esac
  residual_noise "$t" && continue
  ignore_first_segment "$t" && continue

  abs="$HOME_DIR/$t"
  base="$(basename "$t")"

  sp="$(chezmoi source-path "$abs" 2>/dev/null)"
  [ -z "$sp" ] && sp="$(derive_source "$t")"
  case "$sp" in
    "$SRC/"*) sp="${sp#"$SRC"/}" ;;
  esac

  if reason="$(suspicious_reason "$t" "$base")"; then
    printf '%s|%s|%s|%s|%s\n' "$t" suspicious "$sp" "--encrypt" "$reason"
    continue
  fi
  printf '%s|%s|%s|%s|%s\n' "$t" edited "$sp" "" "re-capture via chezmoi add"
done < <(chezmoi status 2>/dev/null)