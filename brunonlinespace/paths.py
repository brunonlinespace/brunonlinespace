from pathlib import Path
import os, sys, json, tempfile


def base(var, default):
    p = Path(os.environ.get(var) or default).expanduser()
    return p if p.is_absolute() else Path(default)


FACTORY_MODES = {'both': 'Application + user folders (user takes precedence)',
                 'application': 'Application folder only',
                 'user': 'User folder only'}

FACTORY_FOLDER_PREFERENCES = {'application': 'Application', 'user': 'User', 'ask': 'Always Ask'}


def application_factory_root():
    """Use the real launch distribution, never the temporary frozen extraction directory."""
    if getattr(sys, 'frozen', False):
        image = Path(os.environ.get('APPIMAGE', ''))
        if sys.platform != 'win32' and image.is_absolute() and image.is_file():
            return image.resolve().parent / 'factories'
        return Path(sys.executable).resolve().parent / 'factories'
    return Path(__file__).resolve().parent / 'factories'


def factory_stores(roots, mode='both'):
    """Ordered by priority; discovery never creates directories."""
    stores = []
    if mode in ('both', 'user') and 'data' in roots:
        stores.append(Path(roots['data']) / 'factories')
    if mode in ('both', 'application') and 'application_factories' in roots:
        stores.append(Path(roots['application_factories']))
    # Same physical folder should not be visited twice.
    result = []
    for path in stores:
        if path.absolute() not in [p.absolute() for p in result]:
            result.append(path)
    return result


def locations():
    home = Path.home()
    if sys.platform == 'win32':
        local = base('LOCALAPPDATA', home / 'AppData/Local')
        config = base('APPDATA', home / 'AppData/Roaming')
        namespace = 'brunonlinespace/brunonlinespace'
        return {'config':config / namespace,'data':local / namespace,'state':local / namespace / 'state','cache':local / namespace / 'cache','application_factories':application_factory_root()}
    else:
        roots = [base('XDG_CONFIG_HOME', home / '.config'), base('XDG_DATA_HOME', home / '.local/share'),
                 base('XDG_STATE_HOME', home / '.local/state'), base('XDG_CACHE_HOME', home / '.cache')]
    return dict(zip(('config','data','state','cache'), (p / 'brunonlinespace/brunonlinespace' for p in roots)), application_factories=application_factory_root())


class Settings:
    def __init__(self, roots):
        self.path = roots['config'] / 'brunonlinespace.json'
        self.data = {}
        self.warning = ''
        try:
            value = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(value, dict): raise ValueError('Expected JSON object')
            self.data = value
            if self.data.get('theme','system') not in ('system','dark','light'):
                self.data.pop('theme',None); self.warning='Invalid saved theme; using System.'
            if 'output' in self.data and (not isinstance(self.data['output'],str) or not self.data['output'].strip()):
                self.data.pop('output'); self.warning='Invalid saved output directory; using default.'
            if self.data.get('factory_mode','both') not in tuple(FACTORY_MODES):
                self.data.pop('factory_mode',None); self.warning='Invalid saved factory location mode; using both folders.'
            if self.data.get('factory_folder_preference','ask') not in tuple(FACTORY_FOLDER_PREFERENCES):
                self.data.pop('factory_folder_preference',None); self.warning='Invalid saved preferred factory folder; using Always Ask.'
        except FileNotFoundError: pass
        except (OSError, ValueError) as e: self.warning = f'Preferences could not be read: {e}'

    def remembered(self, factory, op):
        # Bind saved values to the adapter metadata fingerprint: changed contracts
        # require a fresh review rather than silently carrying old arguments forward.
        groups=self.data.get('factory_settings',{})
        if not isinstance(groups,dict): return {}
        group=groups.get(factory.id,{})
        if not isinstance(group,dict) or group.get('fingerprint')!=factory.fingerprint: return {}
        operations=group.get('operations',{})
        values=operations.get(op['id'],{}) if isinstance(operations,dict) else {}
        if not isinstance(values,dict): return {}
        result={}
        for f in op['fields']:
            k=f['id']; v=values.get(k); kind=f['kind']
            if not f.get('remember',True) or kind in ('source','zip','file') or any(word in k for word in ('token','password','secret','credential','key')): continue
            if kind=='bool' and type(v) is bool: result[k]=v
            elif kind!='bool' and isinstance(v,str) and '\x00' not in v and (kind!='choice' or v in f['choices']): result[k]=v
        return result

    def remember(self,factory,op,values):
        groups=self.data.get('factory_settings')
        if not isinstance(groups,dict): groups={};self.data['factory_settings']=groups
        group=groups.get(factory.id)
        if not isinstance(group,dict) or group.get('fingerprint')!=factory.fingerprint or not isinstance(group.get('operations'),dict):
            group={'fingerprint':factory.fingerprint,'operations':{}};groups[factory.id]=group
        # Never persist authorisation, environment or source-file selections.
        group['operations'][op['id']]={f['id']:values[f['id']] for f in op['fields'] if f['id'] in values and f.get('remember',True) and f['kind'] not in ('source','zip','file') and not any(word in f['id'] for word in ('token','password','secret','credential','key'))}
        self.save()

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(dir=self.path.parent, prefix='.settings-')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
            os.replace(name, self.path)
        finally:
            if os.path.exists(name): os.unlink(name)


def migrate_legacy(roots):
    """One-time, non-destructive migration. Never overwrite new preferences or factories.

    Old state is retained, including log files referenced by historical records.
    """
    import shutil
    marker=roots['config']/'.migration-v1-complete'
    if marker.is_file(): return
    def copy_missing(src,dst):
        if src.is_symlink() or dst.is_symlink() or dst.exists(): return
        if src.is_file():
            dst.parent.mkdir(parents=True,exist_ok=True)
            # Atomic publication; no overwrite of a file present at the start.
            fd,name=tempfile.mkstemp(dir=dst.parent,prefix='.migration-')
            os.close(fd)
            try:
                shutil.copy2(src,name)
                if not dst.exists(): os.replace(name,dst)
            finally:
                if os.path.exists(name): os.unlink(name)
    def copy_tree(src,dst):
        if src.is_symlink() or dst.is_symlink() or not src.is_dir(): return
        dst.mkdir(parents=True,exist_ok=True)
        for item in src.iterdir():
            target=dst/item.name
            if item.is_symlink(): continue
            if item.is_dir(): copy_tree(item,target)
            else: copy_missing(item,target)
    old_config=roots['config'].with_name('develop-pythoine')
    suite_config=roots['config'].with_name('suite-pythoine')
    copy_missing(old_config/'develop-pythoine.json',roots['config']/'brunonlinespace.json')
    for name in ('developer-intake.json','developer-components.json'):
        copy_missing(suite_config/name,roots['config']/name)
    old_factories=roots['data'].with_name('develop-pythoine')/'factories'
    if old_factories.is_dir():
        for folder in old_factories.iterdir():
            target=roots['data']/'factories'/folder.name
            if folder.is_dir() and not folder.is_symlink() and not target.exists():
                target.parent.mkdir(parents=True,exist_ok=True)
                # Publish complete packages only; partial packages are never mixed.
                with tempfile.TemporaryDirectory(dir=target.parent,prefix='.migration-') as staging:
                    staged=Path(staging)/folder.name
                    copy_tree(folder,staged)
                    if not target.exists(): staged.rename(target)
    old_state=(roots['state'].parent.with_name('develop-pythoine')/'state' if sys.platform=='win32' else roots['state'].with_name('develop-pythoine'))
    copy_tree(old_state/'logs',roots['state']/'logs')
    old_history=old_state/'execution-history'
    if old_history.is_dir():
        for record in old_history.glob('*.json'):
            target=roots['state']/'execution-history'/record.name
            if target.exists() or record.is_symlink(): continue
            try:
                row=json.loads(record.read_text(encoding='utf-8'))
                log=Path(row['log'])
                if log.resolve().parent!=(old_state/'logs').resolve() or log.name!=record.stem+'.log': continue
                row['log']=str((roots['state']/'logs'/log.name).resolve())
            except (OSError,ValueError,KeyError,TypeError): continue
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('x',encoding='utf-8') as handle: json.dump(row,handle,indent=2)
    marker.parent.mkdir(parents=True,exist_ok=True)
    marker.write_text('1\n',encoding='utf-8')
