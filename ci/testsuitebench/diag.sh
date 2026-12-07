#!/bin/bash
# CI-only diagnostics: print host memory, disk, container usage, kernel OOM
# kills and the latest verifier output every 2 minutes while Harbor runs.
jobs_dir=$1
while true; do
  sleep 120
  echo "::group::diag $(date -u +%H:%M:%S)"
  free -m | head -3
  df -h / | tail -1
  docker stats --no-stream --format '{{.Name}} cpu={{.CPUPerc}} mem={{.MemUsage}} pids={{.PIDs}}' 2>/dev/null
  sudo dmesg 2>/dev/null | grep -iE 'oom|killed process' | tail -5
  ps -eo rss,comm --sort=-rss | head -6
  for c in $(docker ps -q 2>/dev/null); do
    docker exec "$c" sh -c 'ls /logs/verifier 2>/dev/null | tr "\n" " "; echo; tail -n 4 /logs/verifier/test-stdout.txt 2>/dev/null; ps -eo rss,etimes,args --sort=-rss 2>/dev/null | head -4 | cut -c1-160' 2>/dev/null | sed "s/^/[$c] /"
  done
  find "$jobs_dir" -name 'test-stdout.txt' -exec tail -n 4 {} \; 2>/dev/null
  echo "::endgroup::"
done
