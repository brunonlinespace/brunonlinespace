"""Qt-free discovery and declarative adapter contract. No factory imports."""
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import hashlib, json, os, re, shutil, stat, sys, zipfile, datetime, platform, subprocess, uuid

from .paths import factory_stores
from .host_environment import host_environment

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
        if 'show_details' in op and type(op['show_details']) is not bool: raise ValueError('Invalid show_details setting')
        if 'empty_output' in op and type(op['empty_output']) is not bool: raise ValueError('Invalid empty_output')
        if 'runtime_branch_field' in op and not isinstance(op['runtime_branch_field'],str): raise ValueError('Invalid runtime branch field')
        for module in array(op.get('python_modules',[]),'python_modules'):
            if op['runner']!='python' or not isinstance(module,str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*',module): raise ValueError('Invalid Python dependency probe')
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
            if 'remember' in field and type(field['remember']) is not bool: raise ValueError('Invalid remember policy')
            fields[k] = field
        if op.get('empty_output') and fields.get('output',{}).get('kind')!='output': raise ValueError('Empty output requires output field')
        if 'runtime_branch_field' in op and fields.get(op['runtime_branch_field'],{}).get('kind')!='text': raise ValueError('Invalid runtime branch field')
        if 'result_report' in op:
            report=mapping(op['result_report'],'result_report')
            if set(report)!={'path','stage'} or not op.get('empty_output'): raise ValueError('Report requires fresh output and explicit stage')
            relative(report['path']); text(report['stage'],'report stage')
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


def discover_stores(stores):
    """One adapter per ID, first store wins. Do not silently fall back from an invalid override."""
    valid=[]; errors=[]; shadowed=[]; claimed={}
    for root in stores:
        root=Path(root)
        try:
            if linked(root): raise ValueError('Linked factory store is not supported')
            if not root.exists(): continue
            if not root.is_dir(): raise ValueError('Factory store is not a directory')
            children=sorted(root.iterdir(),key=lambda p:p.name.casefold())
        except (OSError,ValueError) as e:
            errors.append(f'{root}: {e}'); continue
        for p in children:
            if p.name.startswith('.'): continue
            try:
                if not (p.is_dir() or linked(p)): continue
                if p.name in claimed:
                    shadowed.append(f'{p} shadowed by {claimed[p.name]}'); continue
                # Reserve the ID even if the preferred package cannot be loaded.
                claimed[p.name]=p
                valid.append(load(p))
            except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError) as e:
                errors.append(f'{p}: {e}')
    return valid,errors,shadowed


def discover(root):
    valid,errors,_=discover_stores([root])
    return valid,errors


def inventory_signature(stores):
    """Detect changes in either location, including creation/removal of missing stores."""
    def stamp(path):
        try:
            s=path.lstat()
            return (s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_ino)
        except OSError: return None
    result=[]
    for root in stores:
        root=Path(root)
        result.append((str(root),stamp(root)))
        try:
            if linked(root) or not root.is_dir(): continue
            for p in sorted(root.iterdir(),key=lambda p:p.name):
                if p.name.startswith('.') or not (p.is_dir() or linked(p)): continue
                result.append((str(p),stamp(p),None if linked(p) else stamp(p/'factory.json'),None if linked(p) else stamp(p/'payload.zip')))
        except OSError as e: result.append((str(root),type(e).__name__,e.errno))
    return tuple(result)


def protect_factory_stores(paths, roots):
    # Protect both stores even when one is disabled for discovery.
    stores=[p.resolve() for p in factory_stores(roots)]
    for value in paths:
        path=Path(value).expanduser()
        if not path.is_absolute(): raise ValueError('Output and cache paths must be absolute')
        resolved=path.resolve()
        if any(resolved.is_relative_to(store) or store.is_relative_to(resolved) for store in stores):
            raise ValueError('Outputs and build caches must be outside the immutable factory stores')


def python_runner(env=None):
    if not getattr(sys,'frozen',False): return sys.executable
    path=(env if env is not None else host_environment()).get('PATH','')
    for name in ('python3','python','python.exe'):
        found=shutil.which(name,path=path)
        if found and Path(found).resolve()!=Path(sys.executable).resolve(): return str(Path(found).absolute())
    raise ValueError('External Python 3.11+ is required on PATH (the packaged host is not Python)')


def probe_python(op, env=None):
    if op['runner']!='python': return
    if env is None: env=host_environment()
    interpreter=python_runner(env)
    modules=op.get('python_modules',[])
    if not modules and not getattr(sys,'frozen',False): return
    script="import sys, importlib; assert sys.version_info >= (3,11), 'Python 3.11+ required'; [importlib.import_module(m) for m in sys.argv[1:]]"
    try:
        result=subprocess.run([interpreter,'-P','-c',script,*modules],env=env,cwd=str(Path.home()),capture_output=True,text=True,errors='replace',timeout=15)
    except (OSError,subprocess.TimeoutExpired) as exc: raise ValueError(f'Cannot check factory Python {interpreter}: {exc}') from exc
    if result.returncode: raise ValueError(f'Factory Python {interpreter} cannot load required modules ({", ".join(modules) or "Python 3.11+"}). Install dependencies in that interpreter. {result.stderr[-1000:].strip()}')


def fresh_output(value):
    p=Path(value).expanduser().resolve()
    # Suggest a sibling; never create or delete a directory during configuration.
    return str(p.with_name(p.name+'-run-'+uuid.uuid4().hex[:12])) if p.name else str(p/('run-'+uuid.uuid4().hex[:12]))


def availability(op, env=None):
    if env is None: env=host_environment()
    path=env.get('PATH', os.defpath)
    if sys.platform not in op['platforms']: return 'Unavailable on this operating system'
    if op.get('x64') and platform.machine().lower() not in ('x86_64','amd64'): return 'Requires x86-64'
    for tool in op.get('requires',[]):
        if not any(shutil.which(t,path=path) for t in tool.split('|')): return 'Missing: '+tool.replace('|',' or ')
    if op['runner']=='powershell' and not (shutil.which('powershell.exe',path=path) or shutil.which('pwsh',path=path)): return 'Missing PowerShell'
    if op['runner']=='bash' and not shutil.which('bash',path=path): return 'Missing bash'
    if op['runner']=='python':
        try: python_runner(env)
        except ValueError as e: return str(e)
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
            original=Path(v).expanduser()
            if kind=='output' and linked(original): raise ValueError('Linked output root is not supported')
            p=original.resolve()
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
    if op.get('empty_output'):
        p=Path(out['output'])
        if p.exists() and any(p.iterdir()): raise ValueError('Output must be empty; choose a fresh run directory')
        source=out.get('source')
        if source and Path(source).is_dir() and p.is_relative_to(Path(source)): raise ValueError('Output must be outside input source directories')
    if 'runtime_branch_field' in op and not re.fullmatch(r'[0-9]+\.[0-9]+',out[op['runtime_branch_field']]): raise ValueError('Invalid KDE runtime branch (use e.g. 6.10)')
    return out


def command(op, values, root, env=None):
    if env is None: env=host_environment()
    path=env.get('PATH', os.defpath)
    entry=str(root / relative(op['entry']))
    if op['runner']=='python': args=[python_runner(env),'-u',entry]
    elif op['runner']=='bash': args=[shutil.which('bash',path=path) or 'bash',entry]
    else: args=[shutil.which('powershell.exe',path=path) or shutil.which('pwsh',path=path) or 'powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',entry]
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
    env=host_environment(inherited)
    _, overrides=command(op,values,Path('.'),env)
    env.update(overrides)
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1')
    mapped={key:env[key] for key in op.get('env',{}) if key in env}
    # Factory 9 also recognises these legacy tool-path aliases.
    for canonical,alias in (('APPIMAGETOOL_PATH','APPIMAGETOOL'),('APPIMAGE_RUNTIME_PATH','APPIMAGETOOL_RUNTIME_FILE')):
        if canonical in op.get('env',{}) and not mapped.get(canonical) and env.get(alias): mapped[alias]=env[alias]
    if mapped.get('PYTHOINE_RELEASE_BUILD')=='1':
        for key in ('APPIMAGETOOL_SHA256','APPIMAGE_RUNTIME_SHA256'):
            if not SHA.fullmatch(mapped.get(key,'').lower()): raise ValueError('Pinned release needs both SHA-256 hashes (explicit or inherited)')
    paths=[values[f['id']] for f in op['fields'] if f['kind']=='output' and values.get(f['id'])]
    # Mapped output fields can inherit cache/output paths from the environment.
    output_fields={f['id'] for f in op['fields'] if f['kind']=='output'}
    paths.extend(mapped[key] for key,field in op.get('env',{}).items() if field in output_fields and mapped.get(key))
    if mapped.get('PYTHOINE_FACTORY_CACHE'): paths.append(mapped['PYTHOINE_FACTORY_CACHE'])
    protect_factory_stores(paths,roots)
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
