# Install a known Omarchy AI CLI when its command is typed but missing.
# Sourced from /etc/bash.bashrc so every interactive bash shell gets it.
# The installer is Omarchy's own: omarchy-install-ai-cli maps opencode (and the
# other curated agents) to their signed omarchy-repository package and runs the
# account/launcher setup afterwards.

command_not_found_handle() {
  local cmd=${1:-}
  [[ -n $cmd ]] || { printf 'bash: command not found\n' >&2; return 127; }
  shift

  # Never recurse through a command that the installer itself is missing.
  if [[ -z ${OMARCHY_CNF_ACTIVE:-} && $- == *i* ]] &&
     command -v omarchy-install-ai-cli >/dev/null 2>&1; then
    local package
    package=$(omarchy-install-ai-cli --package "$cmd" 2>/dev/null) || package=

    if [[ -n $package ]]; then
      printf '\n%s is not installed. Installing %s from the Omarchy repository...\n' "$cmd" "$package"
      local OMARCHY_CNF_ACTIVE=1
      export OMARCHY_CNF_ACTIVE
      if omarchy-install-ai-cli "$cmd"; then
        unset OMARCHY_CNF_ACTIVE
        hash -r
        if command -v "$cmd" >/dev/null 2>&1; then
          printf 'Installed. Starting %s...\n\n' "$cmd"
          command "$cmd" "$@"
          return $?
        fi
      else
        unset OMARCHY_CNF_ACTIVE
      fi
      printf 'Could not install %s. Run "omarchy install ai cli %s" to retry.\n' "$cmd" "$cmd" >&2
      return 127
    fi
  fi

  printf 'bash: %s: command not found\n' "$cmd" >&2
  return 127
}