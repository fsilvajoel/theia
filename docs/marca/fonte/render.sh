#!/bin/bash
# render.sh in.svg out.png width height
html=/tmp/marca_src/_r.html
echo "<html><body style='margin:0;background:transparent'><img src='file://$1' style='width:$3px;height:$4px;display:block'></body></html>" > $html
google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --default-background-color=00000000 --window-size=$3,$4 --screenshot=$2 file://$html 2>/dev/null >/dev/null
