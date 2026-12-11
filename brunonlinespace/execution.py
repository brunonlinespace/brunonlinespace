"""Execute the reviewed adapter command in a disposable factory snapshot."""
import os, tempfile, subprocess, threading, queue, signal, time, codecs
from pathlib import Path
from .history import snapshot, changes, record, now
from .contract import stage, command, availability, relative, validate, execution_environment, probe_python
from .factory_results import read_report


def stop_tree(p):
    """Best-effort local cleanup; never imply external work was rolled back."""
    if os.name == 'nt':
        try:
            result = subprocess.run(['taskkill','/PID',str(p.pid),'/T','/F'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if result.returncode:
                if p.poll() is None: p.kill()
                return 'taskkill could not confirm descendant cleanup'
        except (OSError, subprocess.TimeoutExpired) as e:
            if p.poll() is None: p.kill()
            return f'taskkill failed: {e}'
    else:
        try: os.killpg(p.pid,signal.SIGTERM)
        except ProcessLookupError: return ''
        time.sleep(.5)
        try: os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError: pass
    return ''


def execute_process(args, root, env, cancel, write):
    kwargs={'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP} if os.name=='nt' else {'start_new_session':True}
    p=subprocess.Popen(args,cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,**kwargs)
    q=queue.Queue(maxsize=256); abandon=threading.Event(); reader_error=[]
    def offer(value):
        while not abandon.is_set():
            try: q.put(value,timeout=.1); return
            except queue.Full: pass
    def read():
        try:
            with p.stdout as pipe:
                while not abandon.is_set():
                    chunk=pipe.read1(8192)
                    if not chunk: break
                    offer(chunk)
        except Exception as e: reader_error.append(str(e))
        finally: offer(None)
    reader=threading.Thread(target=read,daemon=True)
    decoder=codecs.getincrementaldecoder('utf-8')('replace')
    eof=False; cancelled=False; failed=False; stopped=False; deadline=None; exited=None; last_output=None
    def stop():
        nonlocal stopped,deadline,failed
        stopped=True; deadline=time.monotonic()+5
        warning=stop_tree(p)
        if warning: failed=True; write('\nWARNING: '+warning+'\n')
    try:
        reader.start()
        while not eof or p.poll() is None:
            now=time.monotonic()
            if cancel.is_set() and not stopped:
                cancelled=True
                write('\nCancellation requested; stopping local process tree. External container or remote work may require manual cleanup.\n'); stop()
            if p.poll() is not None:
                if exited is None: exited=now; last_output=now
                if not eof and not stopped and (now-last_output>3 or now-exited>30):
                    failed=True; write('\nERROR: Factory exited but a descendant still holds the output pipe; attempting cleanup.\n'); stop()
            if deadline is not None and now>deadline:
                failed=True; write('\nWARNING: Local cleanup or output drain timed out; descendants may remain and log may be incomplete.\n'); break
            try: chunk=q.get(timeout=.1)
            except queue.Empty: continue
            if chunk is None: eof=True
            else:
                decoded=decoder.decode(chunk)
                if decoded: write(decoded)
                if exited is not None and not stopped: last_output=time.monotonic()  # allow active draining, with absolute cap
        write(decoder.decode(b'',final=True))
        if reader_error: failed=True; write('\nERROR: Output capture failed: '+reader_error[0]+'\n')
        try: code=p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            failed=True; p.kill(); code=p.wait(timeout=2)
        return ('Cancelled' if cancelled else 'Failed' if failed or code else 'Completed'),code
    finally:
        abandon.set()
        if not stopped and (p.poll() is None or not eof):
            try: stop_tree(p)
            finally:
                if p.poll() is None: p.kill()
                p.wait(timeout=5)
        if reader.ident is not None: reader.join(timeout=.2)
        else: p.stdout.close()


def run(factory, op, values, roots, cancel, emit, step, reviewed_env=None):
    logdir=roots['state']/'logs'; logdir.mkdir(parents=True,exist_ok=True)
    work=roots['cache']/'workspaces'; work.mkdir(parents=True,exist_ok=True)
    fd,logname=tempfile.mkstemp(prefix=factory.id+'-',suffix='.log',dir=logdir)
    log=Path(logname); status='Failed'; code=None; active=0; started=now(); output=''; before={}; observed=False; inventory_warning=''; artifacts=[]; factory_report=None; report_warning=''
    with os.fdopen(fd,'w',encoding='utf-8',errors='replace') as stream:
        def write(s): stream.write(s); stream.flush(); emit(s)
        try:
            with tempfile.TemporaryDirectory(prefix='run-',dir=work) as tmp:
                step(0,'running'); root=stage(factory,Path(tmp),cancel); step(0,'done')
                if cancel.is_set(): raise InterruptedError('Cancelled before launch')
                active=1; step(1,'running')
                if not (root / relative(op['entry'])).is_file(): raise ValueError('Entry point missing')
                values=validate(op,values)
                env,mapped=execution_environment(op,values,roots,reviewed_env)
                reason=availability(op,env)
                if reason: raise RuntimeError(reason)
                probe_python(op,env)
                args,_=command(op,values,root,env)
                write('Command arguments: '+repr(args)+'\n'); write('Effective mapped environment: '+repr(mapped)+'\n'); step(1,'done')
                if cancel.is_set(): raise InterruptedError('Cancelled before launch')
                active=2; step(2,'running')
                output=values.get('output','') if any(f['id']=='output' and f['kind']=='output' for f in op['fields']) else ''
                if output and any(Path(roots[k]).resolve().is_relative_to(Path(output)) or Path(output).is_relative_to(Path(roots[k]).resolve()) for k in ('state','cache') if k in roots):
                    inventory_warning='Output overlaps host state or cache; inventory omitted'
                else: before,inventory_warning=snapshot(output,cancel)
                if cancel.is_set(): raise InterruptedError('Cancelled before launch')
                observed=True
                status,code=execute_process(args,root,env,cancel,write)
                step(2,'done' if status=='Completed' else 'failed'); active=3; step(3,'running')
            write(f'\n{status}; factory exit code: {code}\n'); step(3,'done')
        except InterruptedError as e: status='Cancelled'; write(str(e)+'\n'); step(active,'failed')
        except Exception as e: status='Failed'; write(f'ERROR: {e}\n'); step(active,'failed')
        if observed and output:
            after,warning=snapshot(output) if not inventory_warning else ({},'')
            inventory_warning='; '.join(w for w in (inventory_warning,warning) if w)
            if not inventory_warning: artifacts=changes(before,after)
            else: write('Output inventory incomplete: '+inventory_warning+'; changes not attributed.\n')
            write(f'Observed new/changed output files: {len(artifacts)} (not verified factory artifacts).\n')
        if observed and output and op.get('result_report'):
            try: factory_report=read_report(op,output,factory.meta['version'])
            except (OSError,ValueError,TypeError,RecursionError) as exc:
                report_warning=str(exc); write('Factory report unavailable: '+report_warning+'\n')
        try:
            record(roots['state'],log,{'schema':1,'started':started,'finished':now(),'factory':factory.meta['name'],'factory_id':factory.id,'factory_version':factory.meta['version'],'operation':op['label'],'operation_id':op['id'],'status':status,'exit_code':code,'log':str(log),'output':output,'artifacts':artifacts,'inventory_warning':inventory_warning,'factory_report':factory_report,'report_warning':report_warning})
        except (OSError,ValueError) as e: write(f'WARNING: execution history could not be saved: {e}\n')
    return status,code,str(log)
