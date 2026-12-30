"""One-off (memory cut 2026-12-30): write .info.json beside GCN weights finished by the first run, from its log.
The first run's parent printed one line per finished job; jobs whose line is missing get no sidecar (info_missing)."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bib_ledger import write_json
root, logp = sys.argv[1], sys.argv[2]
pat = re.compile(r"^\d\d:\d\d:\d\d gcn (\S+) (\S+) (\d+) (\S+) (\{.*\})$")
n = 0
for line in open(logp):
    m = pat.match(line.strip())
    if not m:
        continue
    cond, task, s, agg, js = m.groups()
    p = "gcn_models/%s/%s/%s_seed%s.pt" % (cond, task, agg, s)
    ip = p[:-3] + ".info.json"
    if os.path.exists(os.path.join(root, p)) and not os.path.exists(os.path.join(root, ip)):
        info = json.loads(js)
        info["recovered_from_log"] = "train_log_run1.txt"
        write_json(root, ip, info)
        n += 1
print("recovered", n)
