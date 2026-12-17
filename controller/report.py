"""Generate offline predictions, explicitly not emulated packets."""
import csv
import json
from itertools import permutations, product
from pathlib import Path
from controller.logic import allowed, shortest_path

def main():
    out=Path('results/generated')
    out.mkdir(parents=True,exist_ok=True)
    rows=[(a,b,'ALLOW' if allowed(a,b) else 'DROP')
          for a,b in permutations(range(1,11),2)]
    with (out/'model-policy.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['source_host','destination_host','model_decision'])
        writer.writerows(rows)
    g={}
    for a,b in product(range(1,6),range(6,11)):
        g.setdefault(a,{})[b]=1
        g.setdefault(b,{})[a]=1
    before=shortest_path(g,6,10)
    del g[1][10]; del g[10][1]
    after=shortest_path(g,6,10)
    result={'kind':'offline_model_prediction','directed_pairs':len(rows),
            'allow':sum(r[2]=='ALLOW' for r in rows),
            'drop':sum(r[2]=='DROP' for r in rows),
            'spine_path_before':before,'spine_path_after_one_link_failure':after}
    (out/'model-summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
