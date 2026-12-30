# 짧은 출력판: q.sh <d.py 인자...>
timeout ${T:-100} python tools/d.py "$@" > shots/last.txt 2>&1
n=$(grep -n '^\[판단\]' shots/last.txt | tail -1 | cut -d: -f1)
tail -n +${n:-1} shots/last.txt | grep -E '^\[|^kind|^위치|^파티|^가방|^\{' | cut -c1-600
true
