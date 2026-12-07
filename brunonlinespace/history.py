"""Bounded observational output inventory and per-run history, separate from preferences."""
import datetime, json, os, stat, tempfile
from pathlib import Path

LIMIT=20000

def snapshot(root, cancel=None):
    """Do not follow links/reparse points. Return inventory and completeness warning."""
    if not root: return {}, ''
    root=Path(root); files={}; todo=[root]; count=0; warnings=[]
    try:
        try: st=root.lstat()
        except FileNotFoundError: return {}, ''
        if not stat.S_ISDIR(st.st_mode) or getattr(st,'st_file_attributes',0)&0x400: return {}, 'Output root is not a regular directory'
        while todo:
            if cancel is not None and cancel.is_set(): return files,'Inventory cancelled'
            directory=todo.pop()
            st=directory.lstat()
            if not stat.S_ISDIR(st.st_mode) or getattr(st,'st_file_attributes',0)&0x400: continue
            with os.scandir(directory) as entries:
                for entry in entries:
                    count+=1
                    if count>LIMIT: return files,'Output inventory limit reached'
                    if cancel is not None and cancel.is_set(): return files,'Inventory cancelled'
                    try:
                        s=entry.stat(follow_symlinks=False)
                        if stat.S_ISLNK(s.st_mode) or getattr(s,'st_file_attributes',0)&0x400: continue
                        if stat.S_ISDIR(s.st_mode): todo.append(Path(entry.path))
                        elif stat.S_ISREG(s.st_mode): files[str(Path(entry.path))]=(s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_ino)
                    except OSError as e:
                        if not warnings: warnings.append(str(e))
    except OSError as e: warnings.append(str(e))
    return files,'; '.join(warnings)

def changes(before, after):
    return [{'path':p,'change':'New' if p not in before else 'Changed','size':v[0]} for p,v in sorted(after.items()) if before.get(p)!=v]

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()

def record(state, log, data):
    directory=state/'execution-history';directory.mkdir(parents=True,exist_ok=True)
    target=directory/(Path(log).stem+'.json')
    fd,tmp=tempfile.mkstemp(prefix='.run-',dir=directory)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
        os.replace(tmp,target)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def read_history(state):
    records=[]; errors=0
    for p in (state/'execution-history').glob('*.json'):
        try:
            if p.is_symlink() or p.stat().st_size>10*1024*1024: raise ValueError('Invalid history file')
            row=json.loads(p.read_text(encoding='utf-8'))
            if not isinstance(row,dict) or row.get('status') not in ('Completed','Failed','Cancelled') or not all(isinstance(row.get(k),str) for k in ('started','finished','factory','operation','log','output')) or not isinstance(row.get('artifacts'),list):raise ValueError('Invalid history record')
            if any(not isinstance(a,dict) or not isinstance(a.get('path'),str) or a.get('change') not in ('New','Changed') for a in row['artifacts']):raise ValueError('Invalid artifact record')
            if any('\x00' in row[k] for k in ('log','output')): raise ValueError('Invalid path')
            if row['output'] and not Path(row['output']).is_absolute(): raise ValueError('Invalid output reference')
            if any('\x00' in a['path'] or not row['output'] or not Path(a['path']).is_absolute() or not Path(a['path']).is_relative_to(Path(row['output'])) or '..' in Path(a['path']).parts for a in row['artifacts']): raise ValueError('Invalid artifact path')
            log=Path(row['log']); logroot=(state/'logs').resolve()
            if log.resolve().parent!=logroot or log.name!=p.stem+'.log':raise ValueError('Invalid log reference')
            report=row.get('factory_report')
            if report is not None:
                if not isinstance(report,dict) or not isinstance(report.get('rows'),list) or len(report['rows'])>2000: raise ValueError('Invalid saved factory report')
                for r in report['rows']:
                    if not isinstance(r,dict) or not isinstance(r.get('status'),str) or any(not isinstance(r.get(k,''),str) for k in ('id','version','source','error','last_completed_stage')): raise ValueError('Invalid saved result')
                    if not isinstance(r.get('blockers',[]),list) or any(not isinstance(x,str) for x in r.get('blockers',[])): raise ValueError('Invalid saved blockers')
                    if any(not isinstance(r.get(k,''),str) for k in ('verification_note','signature_trust')): raise ValueError('Invalid verification note')
                    if 'reported_bundle' in r and (not isinstance(r['reported_bundle'],dict) or any(not isinstance(r['reported_bundle'].get(k),str) for k in ('path','sha256'))): raise ValueError('Invalid saved bundle')
            records.append(row)
        except (OSError,ValueError,TypeError,RuntimeError):errors+=1
    return sorted(records,key=lambda r:r['started'],reverse=True),errors
