#!/bin/bash
# A public image has no owner account or preset password.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C TERM=linux
STATE=/var/lib/recomputer-firstboot
test "$(id -u)" = 0 || exit 1
test ! -f "$STATE/owner-created" || exit 0
install -d -m0700 "$STATE"
if command -v chvt >/dev/null 2>&1; then chvt 1 2>/dev/null || true; fi
printf '\nDeepin 25 | Seeed reComputer RK3576\n\nCreate your account to continue to the desktop.\nNo default account or password is configured.\n\n'
if test -s "$STATE/pending-owner"; then
    owner=$(cat "$STATE/pending-owner")
    printf 'Continue setup for: %s\n' "$owner"
else
    while true; do
        read -r -p 'Username: ' owner
        if [[ ! "$owner" =~ ^[a-z][a-z0-9_-]{0,30}$ ]]; then
            printf 'Use a lowercase name, beginning with a letter.\n'; continue
        fi
        if getent passwd "$owner" >/dev/null; then
            printf 'That name already exists. Choose another name.\n'; continue
        fi
        break
    done
    printf '%s\n' "$owner" > "$STATE/pending-owner"
    chmod 0600 "$STATE/pending-owner"
fi
if ! getent passwd "$owner" >/dev/null; then
    useradd --create-home --uid 1000 --user-group --shell /bin/bash "$owner"
fi
test "$(id -u "$owner")" = 1000
for group in sudo adm audio video render netdev; do
    if getent group "$group" >/dev/null; then usermod -aG "$group" "$owner"; fi
done
while true; do
    read -r -s -p 'Password: ' first; printf '\n'
    read -r -s -p 'Confirm password: ' second; printf '\n'
    if test "${#first}" -lt 8; then
        printf 'Use a password of at least 8 characters.\n'; unset first second; continue
    fi
    if test "$first" != "$second"; then
        printf 'Passwords do not match. Try again.\n'; unset first second; continue
    fi
    hash=$(printf '%s\n' "$first" | openssl passwd -6 -stdin)
    printf '%s:%s\n' "$owner" "$hash" | chpasswd --encrypted
    unset first second hash
    break
done
printf '%s\n' "$owner" > "$STATE/owner-created"
chmod 0600 "$STATE/owner-created"
rm -f "$STATE/pending-owner"
sync
printf '\nAccount created. Starting the Deepin login screen...\n'
