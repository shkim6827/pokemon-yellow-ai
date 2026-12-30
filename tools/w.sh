# 다음 판단 요청이 올 때까지 대기 후 짧게 출력
for i in $(seq ${N:-50}); do timeout 10 python app/ctl.py > shots/last.txt; grep -q -e '-----' shots/last.txt && break; sleep 1; done
grep -E '^\[|^kind|^위치|^파티|^가방|brain' shots/last.txt | tail -${L:-14} | cut -c1-500
