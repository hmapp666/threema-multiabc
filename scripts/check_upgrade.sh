#!/usr/bin/env bash
# Verifies that every new APK can be installed as an UPDATE over the APK of the
# previous release: same package name, same signing certificate, versionCode
# not lower. Variants without a previous APK (newly added) are only listed.
#
# Usage: check_upgrade.sh <dir-with-new-apks> <dir-with-previous-apks>
# APK file names must look like: ch.threema.app.libre.<id>-<version>.apk
set -euo pipefail

new_dir=$1
old_dir=$2
BT=$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -n1)

pkg()  { "$BT/aapt2" dump badging "$1" | sed -n "s/^package: name='\([^']*\)'.*/\1/p"; }
vcode(){ "$BT/aapt2" dump badging "$1" | sed -n "s/^package: .*versionCode='\([0-9]*\)'.*/\1/p"; }
cert() { "$BT/apksigner" verify --print-certs "$1" | sed -n 's/.*certificate SHA-256 digest: //p' | head -n1; }

fail=0
shopt -s nullglob
for new in "$new_dir"/ch.threema.app.libre.*.apk; do
  id=$(basename "$new" | sed -E 's/^ch\.threema\.app\.libre\.([a-z0-9_]+)-.*/\1/')
  olds=("$old_dir"/ch.threema.app.libre."$id"-*.apk)
  printf '%-8s %s  versionCode=%s  cert=%s\n' "$id" "$(pkg "$new")" "$(vcode "$new")" "$(cert "$new")"
  if [ ${#olds[@]} -eq 0 ]; then
    echo "         (no previous APK - new variant, skipping update check)"
    continue
  fi
  old=${olds[0]}
  if [ "$(pkg "$new")" != "$(pkg "$old")" ]; then
    echo "::error::$id: package name changed ($(pkg "$old") -> $(pkg "$new")). Installed app would NOT be updated."
    fail=1
  fi
  if [ "$(cert "$new")" != "$(cert "$old")" ]; then
    echo "::error::$id: signing certificate changed. Android will refuse the update."
    fail=1
  fi
  if [ "$(vcode "$new")" -lt "$(vcode "$old")" ]; then
    echo "::error::$id: versionCode went down ($(vcode "$old") -> $(vcode "$new")). Android will refuse the downgrade."
    fail=1
  fi
done
exit $fail
