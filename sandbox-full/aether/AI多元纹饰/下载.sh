#!/bin/bash
# 用法：bash 下载.sh <url1> <url2> ... <url6>
set -e
i=1
for u in "$@"; do
  curl -sSL -o "母本_0${i}.png" "$u"
  echo "母本_0${i}.png $(du -h 母本_0${i}.png | cut -f1)"
  i=$((i+1))
done
