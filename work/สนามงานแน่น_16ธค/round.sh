# round.sh <label> <server code folder>: fresh runs, Server with that code, busy night twice (idle machine, starved machine)
cd /c/Users/win11/Desktop/ANVIL; S="C:/Users/win11/AppData/Local/Temp/claude/s/268667975338/scratchpad"; export PYTHONIOENCODING=utf-8; PY=server/.venv/Scripts/python.exe
for h in ${HOGS:-0 6}; do
 $PY $S/bench/setup.py > /dev/null
 $PY -u $S/bench/serve.py "$2" > $S/bench/serve_$1.log 2>&1 & 
 for i in $(seq 1 60); do curl -s -m 2 http://127.0.0.1:18790/bench/ping > /dev/null && break; sleep 1; done
 HOG=$h $PY $S/bench/load.py ${SECS:-90} 20 ${OWN:-3} ${TEAM:-3} > $S/bench/$1_hog$h.txt 2>&1
 echo "#### $1 HOG $h"; grep -E "wall [0-9]|cores used|NEW|^W complete|^W claim |^W beat|run status|stock|health  |not 200|Error" $S/bench/$1_hog$h.txt
 pid=$(netstat -ano | grep "127.0.0.1:18790.*LISTEN" | awk '{print $5}' | head -1); [ -n "$pid" ] && taskkill //PID $pid //F > /dev/null; sleep 3
done; echo FINISHED
