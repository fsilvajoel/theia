#!/bin/bash
# uso: shot.sh nome W H
cd /tmp/telas
google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --window-size=$2,$3 --screenshot=/tmp/telas/$1.png file:///tmp/telas/$1.html 2>/dev/null >/dev/null
ls -la /tmp/telas/$1.png | awk '{print $5, $9}'
