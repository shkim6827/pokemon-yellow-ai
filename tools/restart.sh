pid=$(netstat -ano | grep '127.0.0.1:8377' | grep LISTENING | awk '{print $5}' | head -1)
[ -n "$pid" ] && taskkill //F //PID $pid >/dev/null
sleep 1; nohup python app/server.py "$@" > server.log 2>&1 &
sleep ${W:-5}
