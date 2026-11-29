#!/bin/bash
# watch.sh: print each status change of the size-sweep trainings, exit when all have finished (bash 3.2 safe)
ids="Qwen3-0.6B:e6f57b25-0d5e-49a8-975c-8fa4cd83bd33 LFM2.5-350M:1fe1f559-637d-45c5-a4d9-e03a0d05ca39 gemma-3-270m-it:7bf8581a-9c0a-41e8-a700-37cdfee6c7d9 SmolLM2-135M:b4b897e4-f443-400f-87e7-5bd2e2cceffe"
state=$(mktemp -d)
while true; do
  done_n=0
  for p in $ids; do
    n=${p%%:*}; id=${p#*:}
    prev=$(cat "$state/$n" 2>/dev/null)
    st=$(distil slm status --output json "$id" 2>/dev/null | jq -r '.status // empty' 2>/dev/null)
    [ -z "$st" ] && st="${prev:-unknown}"
    if [ "$st" != "$prev" ]; then echo "$(date +%H:%M) $n: $st"; echo "$st" > "$state/$n"; fi
    case "$st" in JOB_SUCCESS|JOB_FAILURE|JOB_STOPPED) done_n=$((done_n+1));; esac
  done
  [ $done_n -eq 4 ] && { echo "all 4 finished"; exit 0; }
  sleep 60
done
