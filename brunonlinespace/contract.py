"""Qt-free discovery and declarative adapter contract. No factory imports."""
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import hashlib, json, os, re, shutil, stat, sys, zipfile, datetime, platform

ID = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
FIELD = re.compile(r'[a-z][a-z0-9_]*\Z')
SHA = re.compile(r'[a-f0-9]{64}\Z')
KINDS = {'file','zip','directory','source','output','text','choice','bool','date','sha256','globs'}


def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()


def relative(s):
    if not isinstance(s,str) or not s or '\\' in s or ':' in s or '\x00' in s:
        raise ValueError('Unsafe relative path')
    if any(ord(c)<32 or c in '<>"|?*' for c in s): raise ValueError('Non-portable path')
    p = PurePosixPath(s)
    if p.is_absolute() or any(x in ('','.','..') for x in s.split('/')): raise ValueError(f'Unsafe path: {s}')
    if any(part.rstrip(' .') != part or part.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))} for part in p.parts):
        raise ValueError('Non-portable path')
    return p


def text(value, label, empty=False):
    if not isinstance(value,str) or '\x00' in value or (not empty and not value.strip()):
        raise ValueError(f'Invalid {label}')
    return value


def array(value, label):
    if not isinstance(value,list): raise ValueError(f'{label} must be a list')
    return value


def mapping(value, label):
    if not isinstance(value,dict): raise ValueError(f'{label} must be an object')
    return value


@dataclass(frozen=True)
class Factory:
    folder: Path
    meta: dict
    fingerprint: str
    @property
    def id(self): return self.meta['id']
    @property
    def archive(self): return self.folder / 'payload.zip'


def linked(path):
    try: return path.is_symlink() or bool(getattr(path.lstat(),'st_file_attributes',0) & getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0x400))
    except FileNotFoundError: return False

def load(folder):
    file = folder / 'factory.json'
    if linked(folder) or linked(file): raise ValueError('Symlinked or reparse-point package not supported')
    if not file.is_file(): raise ValueError('Missing regular factory.json')
    with file.open('rb') as stream: raw = stream.read(256001)
    if len(raw)>256000: raise ValueError('Metadata too large')
    m = json.loads(raw)
    if not isinstance(m,dict) or type(m.get('schema')) is not int or m.get('schema') != 1 or not ID.fullmatch(m.get('id','')) or folder.name != m['id']:
        raise ValueError('Invalid schema or folder ID')
    for k in ('name','version','family','description','adapter_version'):
        if not isinstance(m.get(k),str) or not m[k].strip(): raise ValueError(f'Missing {k}')
    if not SHA.fullmatch(m.get('payload_sha256','')): raise ValueError('Invalid payload hash')
    archive = folder / 'payload.zip'
    if not archive.is_file() or linked(archive): raise ValueError('Missing regular payload.zip')
    if m.get('payload_root','') != '': relative(m['payload_root'])
    if 'deferred_reason' in m: text(m['deferred_reason'],'deferred reason',True)
    ops = m.get('operations')
    if not isinstance(ops,list): raise ValueError('Operations must be a list')
    if not ops and not m.get('deferred_reason'): raise ValueError('No operations')
    seen = set()
    for op in ops:
        mapping(op,'operation')
        if not FIELD.fullmatch(op['id']) or op['id'] in seen: raise ValueError('Invalid operation ID')
        seen.add(op['id'])
        if not isinstance(op['label'],str) or not op['label']: raise ValueError('Invalid operation label')
        if not array(op['platforms'],'platforms') or not set(op['platforms']) <= {'linux','win32'}: raise ValueError('Invalid platforms')
        if op['runner'] not in ('python','bash','powershell'): raise ValueError('Invalid runner')
        relative(op['entry'])
        fields = {}
        for tool in array(op.get('requires',[]),'requires'): text(tool,'required tool')
        if 'confirmation' in op: text(op['confirmation'],'confirmation',True)
        if 'x64' in op and type(op['x64']) is not bool: raise ValueError('Invalid x64 setting')
        for field in array(op['fields'],'fields'):
            mapping(field,'field')
            k=field['id']
            if not FIELD.fullmatch(k) or k in fields or field['kind'] not in KINDS or not isinstance(field['label'],str): raise ValueError('Invalid field')
            if field['kind']=='choice' and (not array(field.get('choices'),'choices') or not all(isinstance(x,str) and x for x in field['choices'])): raise ValueError('Invalid choices')
            if 'required' in field and type(field['required']) is not bool: raise ValueError('Invalid required setting')
            if 'default' in field:
                default=field['default']
                if field['kind']=='bool' and type(default) is not bool: raise ValueError('Invalid boolean default')
                if field['kind']!='bool': text(default,'default',True)
                if field['kind']=='choice' and default not in field['choices']: raise ValueError('Invalid choice default')
            fields[k] = field
        for arg in array(op['args'],'args'):
            if isinstance(arg,str): text(arg,'literal argument',True); continue
            if not isinstance(arg,dict) or arg.get('field') not in fields or arg.get('style','value') not in ('value','flag','repeat'): raise ValueError('Invalid argument')
            if 'flag' in arg: text(arg['flag'],'flag')
            style=arg.get('style','value')
            if style in ('flag','repeat') and not arg.get('flag'): raise ValueError('Missing argument flag')
            if (style=='flag') != (fields[arg['field']]['kind']=='bool'): raise ValueError('Boolean fields require flag arguments')
            if style=='repeat' and fields[arg['field']]['kind']!='globs': raise ValueError('Repeat requires globs')
        for env,k in mapping(op.get('env',{}),'env').items():
            if not re.fullmatch('[A-Z][A-Z0-9_]*',env) or k not in fields: raise ValueError('Invalid environment mapping')
    return Factory(folder,m,hashlib.sha256(raw).hexdigest())


def discover(root):
    valid=[]; errors=[]
    if not root.exists(): return valid,errors
    for p in sorted(root.iterdir(),key=lambda p:p.name.casefold()):
        if p.name.startswith('.'): continue
        try:
            if p.is_dir() or p.is_symlink(): valid.append(load(p))
        except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError) as e: errors.append(f'{p.name}: {e}')
    return valid,errors


def availability(op):
    if sys.platform not in op['platforms']: return 'Unavailable on this operating system'
    if op.get('x64') and platform.machine().lower() not in ('x86_64','amd64'): return 'Requires x86-64'
    for tool in op.get('requires',[]):
        if not any(shutil.which(t) for t in tool.split('|')): return 'Missing: '+tool.replace('|',' or ')
    if op['runner']=='powershell' and not (shutil.which('powershell.exe') or shutil.which('pwsh')): return 'Missing PowerShell'
    if op['runner']=='bash' and not shutil.which('bash'): return 'Missing bash'
    return ''


def validate(op, values):
    out={}
    for f in op['fields']:
        k=f['id']; kind=f['kind']; v=values.get(k,False if kind=='bool' else '')
        if kind=='bool':
            if type(v) is not bool: raise ValueError(f"{f['label']} must be a boolean")
            out[k]=v; continue
        v=str(v).strip()
        if '\x00' in v: raise ValueError('NUL in field value')
        if not v:
            if f.get('required'): raise ValueError(f"{f['label']} is required")
            out[k]=''; continue
        if kind in ('file','zip','directory','source','output'):
            p=Path(v).expanduser().resolve()
            if kind in ('file','zip') and not p.is_file(): raise ValueError(f'{p} is not a file')
            if kind=='zip' and (p.suffix.lower()!='.zip' or not zipfile.is_zipfile(p)): raise ValueError('Choose a ZIP archive')
            if kind=='directory' and not p.is_dir(): raise ValueError(f'{p} is not a directory')
            if kind=='source' and not (p.is_dir() or (p.is_file() and p.suffix.lower()=='.zip' and zipfile.is_zipfile(p))): raise ValueError('Choose a directory or ZIP archive')
            if kind=='output' and p.exists() and not p.is_dir(): raise ValueError('Output is not a directory')
            v=str(p)
        elif kind=='choice' and v not in f['choices']: raise ValueError('Invalid choice')
        elif kind=='date':
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',v): raise ValueError('Use YYYY-MM-DD')
            datetime.date.fromisoformat(v)
        elif kind=='sha256' and not SHA.fullmatch(v.lower()): raise ValueError('Expected a 64-character SHA-256 digest')
        if kind=='sha256': v=v.lower()
        out[k]=v
    return out


def command(op, values, root):
    entry=str(root / relative(op['entry']))
    if op['runner']=='python': args=[sys.executable,'-u',entry]
    elif op['runner']=='bash': args=[shutil.which('bash') or 'bash',entry]
    else: args=[shutil.which('powershell.exe') or shutil.which('pwsh') or 'powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',entry]
    for a in op['args']:
        if isinstance(a,str): args.append(a); continue
        v=values[a['field']]; style=a.get('style','value'); flag=a.get('flag')
        if not v: continue
        if style=='flag': args.append(flag)
        elif style=='repeat':
            for x in str(v).split(';'):
                if x.strip(): args.extend([flag,x.strip()])
        else: args.extend(([flag] if flag else [])+[str(v)])
    env={key: ('1' if values[k] is True else str(values[k])) for key,k in mapping(op.get('env',{}),'env').items() if values[k]}
    return args,env


def execution_environment(op, values, roots, inherited=None):
    """Freeze the reviewed environment, including inherited mapped settings."""
    env=dict(os.environ if inherited is None else inherited)
    _, overrides=command(op,values,Path('.'))
    env.update(overrides)
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1')
    mapped={key:env[key] for key in op.get('env',{}) if key in env}
    # Factory 9 also recognises these legacy tool-path aliases.
    for canonical,alias in (('APPIMAGETOOL_PATH','APPIMAGETOOL'),('APPIMAGE_RUNTIME_PATH','APPIMAGETOOL_RUNTIME_FILE')):
        if canonical in op.get('env',{}) and not mapped.get(canonical) and env.get(alias): mapped[alias]=env[alias]
    if mapped.get('PYTHOINE_RELEASE_BUILD')=='1':
        for key in ('APPIMAGETOOL_SHA256','APPIMAGE_RUNTIME_SHA256'):
            if not SHA.fullmatch(mapped.get(key,'').lower()): raise ValueError('Pinned release needs both SHA-256 hashes (explicit or inherited)')
    store=(roots['data']/'factories').resolve() if 'data' in roots else None
    paths=[values[f['id']] for f in op['fields'] if f['kind']=='output' and values.get(f['id'])]
    if mapped.get('PYTHOINE_FACTORY_CACHE'): paths.append(mapped['PYTHOINE_FACTORY_CACHE'])
    if store:
        for value in paths:
            path=Path(value).expanduser()
            if not path.is_absolute(): raise ValueError('Output and cache paths must be absolute')
            if path.resolve().is_relative_to(store): raise ValueError('Outputs and build caches must be outside the immutable factory store')
    return env,mapped


def stage(factory, destination, cancel=None):
    """Snapshot archive first, then verify exact original bytes and safely extract."""
    current=load(factory.folder)
    if current.fingerprint != factory.fingerprint: raise ValueError('Factory metadata changed; refresh and review again')
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Cancelled during staging')
    def copy(src,dst,limit=None):
        total=0
        while True:
            check(); chunk=src.read(1024*1024)
            if not chunk: break
            total+=len(chunk)
            if limit is not None and total>limit: raise ValueError('Factory archive exceeds 512 MiB')
            dst.write(chunk)
    snapshot=destination/'original.zip'
    with current.archive.open('rb') as src,snapshot.open('xb') as dst: copy(src,dst,512*1024*1024)
    if digest(snapshot)!=factory.meta['payload_sha256']: raise ValueError('Payload SHA-256 mismatch')
    target=destination/'payload'; target.mkdir()
    with zipfile.ZipFile(snapshot) as z:
        seen=set(); total=0
        for info in z.infolist():
            check()
            name=info.filename.rstrip('/'); p=relative(name)
            key=name.casefold()
            if key in seen: raise ValueError('Duplicate ZIP path')
            seen.add(key); mode=info.external_attr >> 16
            if stat.S_IFMT(mode) not in (0,stat.S_IFREG,stat.S_IFDIR): raise ValueError('Non-regular ZIP entry')
            total+=info.file_size
            if total>512*1024*1024: raise ValueError('Factory payload exceeds 512 MiB')
            dest=target.joinpath(*p.parts)
            if info.is_dir(): dest.mkdir(parents=True,exist_ok=True); continue
            dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open(info) as src,dest.open('xb') as dst: copy(src,dst)
            if os.name!='nt' and mode & 0o777: dest.chmod(mode & 0o777)
    root=target / factory.meta['payload_root'] if factory.meta.get('payload_root') else target
    if not root.is_dir(): raise ValueError('Payload root missing')
    return root
