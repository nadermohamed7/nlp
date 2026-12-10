"""Small helper for saving manually written policy batches."""
import json
from pathlib import Path

def p(n, eg, msa, en, ae, am, an, false, hop, multi):
    data = dict(n=n, eg=eg.split('|'), msa=msa.split('|'), en=en.split('|'),
                a=dict(eg=ae, msa=am, en=an), false=false.split('|'), hop=hop, multi=multi.split('|'))
    assert [len(data[k]) for k in ('eg','msa','en','false','multi')]==[6,3,6,2,2], n
    return data

def save(name, rows):
    Path(__file__).with_name(name+'.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')

