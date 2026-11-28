# watch_launch.sh <slm-id>: exit 0 when training starts, 1 on the SkyPilot error or failure, 2 after ~15 min undecided
id=$1
for i in $(seq 1 15); do
  st=$(distil slm status --output json "$id" 2>/dev/null | jq -r '.status // empty')
  logs=$(distil slm logs --output json "$id" 2>/dev/null | jq -r '.logs // empty')
  if echo "$logs" | grep -q "InvalidSkyPilotConfigError"; then echo "$id: SkyPilot error again ($st)"; exit 1; fi
  if echo "$logs" | grep -q -E "'loss'|train_runtime|Training complete|Evaluating"; then echo "$id: training started ($st)"; exit 0; fi
  case "$st" in JOB_SUCCESS) echo "$id: $st"; exit 0;; JOB_FAILURE|JOB_STOPPED) echo "$id: $st"; exit 1;; esac
  sleep 60
done
echo "$id: undecided after 15 min ($st, last log: $(echo "$logs" | grep -v '^\s*$' | tail -1 | cut -c1-120))"; exit 2
