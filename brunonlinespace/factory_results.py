"""Read opt-in structured reports from fresh output, without executing or opening reported paths."""
import json, re
from pathlib import Path
from .contract import linked, relative

MAX_REPORT=8*1024*1024
MAX_ROWS=2000

def short(value,limit=500):
    if not isinstance(value,(str,int)) or isinstance(value,bool): return ''
    return ' '.join(str(value).split())[:limit]

def read_report(op, output, factory_version):
    spec=op.get('result_report')
    if not spec or not output: return None
    root=Path(output); path=root
    if linked(root): raise ValueError('Linked output root')
    for part in relative(spec['path']).parts:
        path=path/part
        if linked(path): raise ValueError('Linked report path')
    if not path.is_file(): raise ValueError('Factory did not produce a report')
    with path.open('rb') as stream: raw=stream.read(MAX_REPORT+1)
    if len(raw)>MAX_REPORT: raise ValueError('Factory report exceeds size limit')
    d=json.loads(raw)
    if not isinstance(d,dict) or str(d.get('factory_version'))!=factory_version or d.get('stage')!=spec['stage']: raise ValueError('Factory report identity or stage mismatch')
    rows=d.get('results')
    if not isinstance(rows,list) or len(rows)>MAX_ROWS: raise ValueError('Invalid or oversized factory result list')
    results=[]
    for r in rows:
        if not isinstance(r,dict) or not isinstance(r.get('status'),str) or not r['status'].strip(): raise ValueError('Invalid component result')
        row={k:short(r.get(k)) for k in ('id','version','source','status','last_completed_stage','error')}
        if r.get('runtime_probe_verified') is True:
            row['verification_note']='Restricted uninstalled runtime probe; not installed or functional verification'
            if r.get('startup_smoke_verified') is True: row['verification_note']+='; declared smoke passed'
        trust=r.get('signature_trust')
        if trust in ('independently-pinned','embedded-key-only','unsigned-local'):
            row['signature_trust']=trust
        blockers=r.get('blockers',[])
        if isinstance(blockers,list): row['blockers']=[short(x,250) for x in blockers[:10]]
        bundle=r.get('bundle')
        if isinstance(bundle,dict):
            # This is a report claim, not an independently verified artifact.
            name=short(bundle.get('path'),1000)
            h=bundle.get('sha256')
            if name and isinstance(h,str) and re.fullmatch('[0-9a-f]{64}',h): row['reported_bundle']={'path':name,'sha256':h}
        results.append(row)
    result={'stage':spec['stage'],'rows':results}
    if len(json.dumps(result,ensure_ascii=False).encode('utf-8'))>2*1024*1024: raise ValueError('Report summary exceeds history limit; consult original report.json')
    return result

def result_lines(report):
    for r in report.get('rows',[]):
        yield f"{r.get('id') or r.get('source') or 'Unknown source'} {r.get('version','')} — {r['status']}" + (f" (last completed: {r['last_completed_stage']})" if r.get('last_completed_stage') else '')
        if r.get('verification_note'): yield '  '+short(r['verification_note'])
        if r.get('signature_trust'): yield '  Signature trust: '+short(r['signature_trust'])
        if r.get('error'): yield '  '+r['error']
        for blocker in r.get('blockers',[]):
            if blocker: yield '  '+blocker
        if r.get('reported_bundle'): yield '  Factory-reported bundle (not independently verified): '+r['reported_bundle']['path']+' | SHA-256 '+r['reported_bundle']['sha256']
