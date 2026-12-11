#!/usr/bin/env bash
set -u
root=/var/tmp/recomputer-omarchy-20261209/rootfs
echo CACHE_SIZE
du -sh "$root/var/cache/pacman/pkg"
echo RECENT_DOWNLOADS
find "$root/var/cache/pacman/pkg" -maxdepth 1 -type f -printf '%TY-%Tm-%Td %TH:%TM:%TS %f %s\n' | sort | tail -8
echo PACKAGE_PROCESSES
ps -eo pid,ppid,stat,etime,pcpu,args | grep -E 'pacman|qemu-aarch64' | grep -v grep | head -8
