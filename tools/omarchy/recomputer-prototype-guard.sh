#!/usr/bin/env bash
# This ext4/U-Boot prototype has no validated boot rollback/reset lifecycle yet.
echo 'RK3576 prototype: this operation needs a reviewed board-specific rebuild.' >&2
echo 'Generic Omarchy boot switching, factory reset and system upgrades are not enabled.' >&2
exit 1
