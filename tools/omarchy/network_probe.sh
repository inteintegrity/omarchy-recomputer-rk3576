#!/usr/bin/env bash
set -u
echo RESOLVER
readlink -f /etc/resolv.conf
cat /etc/resolv.conf
echo PUBLIC_DNS_LOOKUP
getent ahostsv4 arm-stable-mirror.omarchy.org || true
echo IPV4_ROUTES
cat /proc/net/route
