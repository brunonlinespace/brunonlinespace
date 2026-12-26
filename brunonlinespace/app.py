"""Standalone factory shell. UI geometry derived from Suite Pythoine 1.0.6."""
import os, sys, threading, json
from pathlib import Path
from PyQt6.QtCore import Qt, QSize, QEvent, QUrl, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QDesktopServices, QFontDatabase, QTextCursor
from PyQt6.QtWidgets import (QApplication,QDialog,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QLineEdit,QListWidget,QListWidgetItem,QPushButton,QComboBox,QCheckBox,QGroupBox,QPlainTextEdit,QMessageBox,QFileDialog,QScrollArea,QFrame,QStyle,QWizard,QWizardPage,QAbstractItemView,QDialogButtonBox,QMenu)
from . import __version__
from .paths import locations,Settings, migrate_legacy, factory_stores, FACTORY_MODES, FACTORY_FOLDER_PREFERENCES
from .developer.developer_intake import DeveloperIntakeConfig, DeveloperComponentCatalog, DeveloperIntakeDialog
from .developer.developer_intake_vault import cleanup_stale_intake_vaults
from PyQt6.QtGui import QShortcut, QKeySequence
from .contract import discover_stores, inventory_signature, protect_factory_stores, availability,validate,command,load,execution_environment,probe_python,fresh_output,python_runner
from .factory_results import result_lines
from .execution import run
from .history import read_history
from .operation_ui import configure_operation_window,operation_branding_header
from .theme import apply_theme, WindowsAppearanceGuard

ICON=Path(__file__).parent/'assets/brunonlinespace.png'
TITLE='brunonlinespace'

def plain(text=''):
    w=QLabel(text); w.setTextFormat(Qt.TextFormat.PlainText); w.setWordWrap(True); return w

def button(text,callback):
    b=QPushButton(text); b.clicked.connect(callback); return b

def open_folder(path):
    if not path.is_dir() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
        raise OSError(f'Cannot open folder: {path}')

def error(parent,e): QMessageBox.warning(parent,TITLE,str(e))

def open_local(path):
    p=Path(path)
    if not p.is_file() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(p))):
        raise OSError(f'Cannot open file: {p}')

class HistoryDialog(QDialog):
    def __init__(self,parent,state,log=None):
        super().__init__(parent); self.setWindowTitle('Execution History — '+TITLE); self.resize(720,520)
        layout=QVBoxLayout(self); self.records,self.errors=read_history(state)
        if log: self.records=[r for r in self.records if r['log']==log]
        self.runs=QListWidget(); layout.addWidget(self.runs,1)
        for r in self.records:
            self.runs.addItem(f"{r['status']} • {r['factory']} • {r['operation']} • {r['started']}")
        self.info=plain();layout.addWidget(self.info)
        self.report=QPlainTextEdit();self.report.setReadOnly(True);self.report.hide();layout.addWidget(self.report,1)
        self.files=QListWidget();layout.addWidget(self.files,1)
        row=QHBoxLayout();self.log=button('Open Log',self.open_log);self.folder=button('Open Output Folder',self.open_output);self.artifact=button('Open Selected File',self.open_artifact)
        for b in (self.log,self.folder,self.artifact):row.addWidget(b)
        row.addStretch();row.addWidget(button('Close',self.accept));layout.addLayout(row)
        self.runs.currentRowChanged.connect(self.sync);self.files.currentRowChanged.connect(self.sync_file);self.files.itemDoubleClicked.connect(lambda _:self.open_artifact())
        if self.records:self.runs.setCurrentRow(0)
        else:self.sync(-1)
    def current(self):
        i=self.runs.currentRow();return self.records[i] if 0<=i<len(self.records) else None
    def sync(self,*_):
        r=self.current();self.files.clear();self.report.clear();self.report.hide();self.log.setEnabled(bool(r and Path(r['log']).is_file()));self.folder.setEnabled(bool(r and r['output'] and Path(r['output']).is_dir()))
        if r:
            if r.get('factory_report') or r.get('report_warning'):
                self.report.setPlainText('Factory-reported results (not independent certification):\n'+'\n'.join(result_lines(r.get('factory_report') or {}))+'\n'+str(r.get('report_warning','')));self.report.show()
            self.info.setText(f"Exit code: {r.get('exit_code')} • Observed new/changed files (not verified artifacts)\n{r.get('inventory_warning','')}".rstrip())
            for a in r['artifacts']:
                item=QListWidgetItem(f"{a['change']} — {a['path']}");item.setData(Qt.ItemDataRole.UserRole,a['path']);self.files.addItem(item)
        else:self.info.setText('No saved execution records.'+(f' {self.errors} invalid records ignored.' if self.errors else ''))
        self.sync_file()
    def sync_file(self,*_):
        item=self.files.currentItem();self.artifact.setEnabled(bool(item and Path(item.data(Qt.ItemDataRole.UserRole)).is_file()))
    def open_log(self):
        try:open_local(self.current()['log'])
        except (OSError,TypeError) as e:error(self,e)
    def open_output(self):
        try:open_folder(Path(self.current()['output']))
        except (OSError,TypeError) as e:error(self,e)
    def open_artifact(self):
        item=self.files.currentItem()
        if not item:return
        # Never launch a generated binary automatically; opening a file is explicit.
        p=Path(item.data(Qt.ItemDataRole.UserRole))
        if QMessageBox.question(self,'Open output file',f'Open this file using the system default application? Only open trusted outputs.\n{p}',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:open_local(p)
        except OSError as e:error(self,e)

class Runner(QThread):
    output=pyqtSignal(str); step=pyqtSignal(int,str); result=pyqtSignal(str,object,str)
    def __init__(self,factory,op,values,roots,parent,reviewed_env):
        super().__init__(parent); self.args=(factory,op,values,roots); self.cancel=threading.Event(); self.reviewed_env=reviewed_env
    def run(self):
        try: result=run(*self.args,self.cancel,self.output.emit,self.step.emit,self.reviewed_env)
        except Exception as e: self.output.emit(f'ERROR: {e}\n'); result=('Failed',None,'')
        self.result.emit(*result)

class RunningPage(QWizardPage):
    def __init__(self):
        super().__init__(); self._complete=False
    def isComplete(self): return self._complete
    def mark_complete(self):
        self._complete=True; self.completeChanged.emit()

class ExecutionWizard(QWizard):
    labels=['Verify and stage immutable factory','Prepare command and check environment','Execute original factory','Record factory exit status']
    def __init__(self,parent,factory,op,values,roots,settings):
        super().__init__(parent); self.setWindowTitle(f"{op['label']} — {TITLE}"); self.setWizardStyle(QWizard.WizardStyle.ModernStyle); configure_operation_window(self)
        self.setOption(QWizard.WizardOption.NoBackButtonOnLastPage,True); self.setWindowIcon(QIcon(str(ICON))); self.worker=None; self.finished_run=False; self.pending=None; self.logpath=''; self.factory=factory; self.op=op; self.values=values; self.roots=roots; self.settings=settings
        review=QWizardPage(); review.setTitle('Review factory operation'); review.setSubTitle('Review the exact operation before starting the original factory.'); layout=QVBoxLayout(review)
        layout.addWidget(operation_branding_header(factory.meta['name'],f"Factory {factory.meta['version']} • Adapter {factory.meta['adapter_version']}",icon_path=ICON))
        self.reviewed_env,env=execution_environment(op,values,roots); cmd,_=command(op,values,Path('<staged-payload>'),self.reviewed_env)
        summary=QPlainTextEdit(); summary.setReadOnly(True); summary.setPlainText('Command arguments (staged path resolved at execution):\n'+json.dumps(cmd,indent=2,ensure_ascii=False)+'\n\nEffective mapped environment (including inherited values):\n'+json.dumps(env,indent=2)+'\n\nFactory folder:\n'+str(factory.folder)+'\n\nOriginal payload SHA-256:\n'+factory.meta['payload_sha256']); layout.addWidget(summary,1)
        layout.addWidget(plain('Factories run with your user privileges. Only proceed with a factory package you trust. Host environment variables are inherited (including credentials); frozen Linux launches remove bundled search paths from external factory processes. Mapped factory settings are shown above. A blank or unchecked setting inherits an existing value. Outputs may be written or replaced by the factory.'))
        self.trust=QCheckBox('I trust this factory and authorise this operation'); review.registerField('trust*',self.trust); layout.addWidget(self.trust)
        if op.get('confirmation'):
            confirm=QCheckBox(op['confirmation']+' — explicitly authorise remote submission'); review.registerField('submission*',confirm); layout.addWidget(confirm)
        self.addPage(review)
        page=RunningPage(); self.running_page=page; page.setTitle(op['label']); page.setSubTitle('The checklist shows host execution state; technical factory output is available below.'); layout=QVBoxLayout(page)
        layout.addWidget(operation_branding_header(factory.meta['name'],f"Factory {factory.meta['version']} • {op['label']}",icon_path=ICON))
        self.steps=QListWidget(); self.steps.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection); self.steps.setMinimumHeight(180)
        for label in self.labels: self.steps.addItem('○  '+label)
        layout.addWidget(self.steps,1); self.status=plain('Waiting for factory…'); layout.addWidget(self.status)
        self.command_label=plain('Command: '+op['label']); layout.addWidget(self.command_label)
        self.toggle=QPushButton('Show technical details'); self.toggle.setCheckable(True); self.toggle.toggled.connect(self.details); layout.addWidget(self.toggle)
        self.output=QPlainTextEdit(); self.output.setReadOnly(True); self.output.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)); self.output.setMinimumHeight(150); self.output.setMaximumHeight(260); self.output.document().setMaximumBlockCount(5000); self.output.hide(); layout.addWidget(self.output,1)
        row=QHBoxLayout(); self.copy=button('Copy visible log',lambda: QApplication.clipboard().setText(self.output.toPlainText())); self.save=button('Save full log…',self.save_log); self.save.setEnabled(False); row.addWidget(self.copy); row.addWidget(self.save); row.addStretch(); self.folder=button('Open Output Folder',self.open_output); self.folder.setEnabled(False); row.addWidget(self.folder); layout.addLayout(row)
        self.results=button('Execution Results…',lambda:HistoryDialog(self,self.roots['state'],self.logpath).exec());self.results.setEnabled(False);layout.addWidget(self.results)
        self.progress_id=self.addPage(page); self.currentIdChanged.connect(self.on_page); self.setButtonText(QWizard.WizardButton.NextButton,'Start'); self.setButtonText(QWizard.WizardButton.FinishButton,'Close'); self.collapsed=None
        if op.get('show_details'): self.toggle.setChecked(True)
    def details(self,checked):
        if checked:
            self.collapsed=self.size(); self.output.show(); self.toggle.setText('Hide technical details'); screen=self.screen(); height=min(self.height()+200,screen.availableGeometry().height()-32) if screen else self.height()+200; self.resize(self.width(),max(self.height(),height))
        else:
            self.output.hide(); self.toggle.setText('Show technical details');
            if self.collapsed: self.resize(self.collapsed)
    def on_page(self,id):
        if id!=self.progress_id or self.worker is not None: return
        self.button(QWizard.WizardButton.BackButton).setEnabled(False); self.button(QWizard.WizardButton.FinishButton).setEnabled(False)
        try:self.settings.remember(self.factory,self.op,self.values)
        except OSError as e:error(self,'Settings could not be saved: '+str(e))
        self.worker=Runner(self.factory,self.op,self.values,self.roots,self,self.reviewed_env); self.worker.output.connect(self.append); self.worker.step.connect(self.update_step); self.worker.result.connect(self.receive); self.worker.finished.connect(self.complete); self.worker.start()
    def append(self,text):
        self.output.moveCursor(QTextCursor.MoveOperation.End); self.output.insertPlainText(text); self.output.ensureCursorVisible()
    def update_step(self,index,state): self.steps.item(index).setText({'running':'●','done':'✓','failed':'✗'}[state]+'  '+self.labels[index])
    def receive(self,status,code,log): self.pending=(status,code,log)
    def complete(self):
        self.finished_run=True; self.running_page.mark_complete(); status,code,self.logpath=self.pending or ('Failed',None,''); self.status.setText(f'{status} — exit code: {code if code is not None else "not available"}\nLog: {self.logpath or "not available"}'); self.button(QWizard.WizardButton.FinishButton).setEnabled(True); self.button(QWizard.WizardButton.BackButton).setEnabled(False); self.button(QWizard.WizardButton.CancelButton).setEnabled(False); self.save.setEnabled(bool(self.logpath)); self.results.setEnabled(bool(self.logpath and (self.roots['state']/'execution-history'/(Path(self.logpath).stem+'.json')).is_file())); self.folder.setEnabled(bool(self.values.get('output') and Path(self.values['output']).is_dir()))
        if status!='Completed': self.toggle.setChecked(True)
    def save_log(self):
        import shutil
        name,_=QFileDialog.getSaveFileName(self,'Save full log',Path(self.logpath).name,'Logs (*.log);;All files (*)')
        if name:
            try: shutil.copyfile(self.logpath,name)
            except OSError as e:error(self,e)
    def open_output(self):
        try:open_folder(Path(self.values['output']))
        except OSError as e:error(self,e)
    def reject(self):
        if self.worker is not None and not self.finished_run:
            if self.worker.cancel.is_set(): return
            if QMessageBox.question(self,'Cancel factory operation','Stop the local process tree? External container or remote operations may continue, and partial outputs may remain.',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
                self.worker.cancel.set(); self.status.setText('Cancelling… waiting for factory process to exit.'); self.button(QWizard.WizardButton.CancelButton).setEnabled(False)
            return
        super().reject()
    def accept(self):
        if self.finished_run:super().accept()
    def closeEvent(self,event):
        if self.worker is not None and not self.finished_run: event.ignore(); self.reject()
        else: super().closeEvent(event)

class Operation(QDialog):
    def __init__(self,parent,factory,roots,settings):
        super().__init__(parent); self.factory=factory; self.roots=roots; self.settings=settings; self.widgets={}; self.drafts={}; self.previous_op=None; self.setWindowTitle(f"{factory.meta['name']} — {TITLE}"); configure_operation_window(self); self.setAcceptDrops(True)
        outer=QVBoxLayout(self); outer.setSpacing(10); outer.addWidget(operation_branding_header(factory.meta['name'],f"Factory {factory.meta['version']} • Adapter {factory.meta['adapter_version']}",description=factory.meta['description'],icon_path=ICON))
        if not factory.meta['operations']:
            outer.addWidget(plain(factory.meta['deferred_reason'])); outer.addStretch(); outer.addWidget(button('Close',self.close)); return
        row=QHBoxLayout(); row.addWidget(button('Choose Source…',self.choose_source)); row.addWidget(button('Configure…',self.configure)); row.addStretch(); outer.addLayout(row)
        group=QGroupBox('Factory operation'); g=QVBoxLayout(group); form=QFormLayout(); self.choice=QComboBox(); self.choice.addItems([op['label'] for op in factory.meta['operations']]); form.addRow('Action:',self.choice); g.addLayout(form)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.Shape.NoFrame); body=QWidget(); self.form=QFormLayout(body); scroll.setWidget(body); g.addWidget(scroll,1); outer.addWidget(group,1)
        summary=QGroupBox('Factory Summary'); sl=QVBoxLayout(summary); self.summary=plain(); self.summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); sl.addWidget(self.summary); outer.addWidget(summary)
        self.status=plain(); outer.addWidget(self.status); row=QHBoxLayout(); row.addWidget(button('Clear / Reset',lambda:self.rebuild(reset=True))); row.addStretch(); self.open=button('Open Output Folder',self.open_output); row.addWidget(self.open); self.action=button('Action',self.execute); row.addWidget(self.action); outer.addLayout(row)
        self.choice.currentIndexChanged.connect(lambda _index:self.rebuild(preserve_source=True)); self.rebuild()
    def configure(self):
        self.parent().configure(); self.refresh()
    def op(self): return self.factory.meta['operations'][self.choice.currentIndex()]
    def rebuild(self,preserve_source=False,reset=False):
        prior=self.values() if self.widgets else {}
        if preserve_source and self.previous_op is not None:self.drafts[self.previous_op]=prior
        self.previous_op=self.op()['id']
        saved={} if reset else self.drafts.get(self.previous_op,self.settings.remembered(self.factory,self.op()))
        if reset:self.drafts.pop(self.previous_op,None)
        self.widgets={}
        while self.form.rowCount(): self.form.removeRow(0)
        for field in self.op()['fields']:
            k=field['id']; kind=field['kind']; default=field.get('default',''); default=str(self.settings.data.get('output',Path.home()/'brunonlinespace-Output')) if default=='@output' else default
            if default=='@python':
                try: default=python_runner()
                except ValueError: default=''
            default=saved.get(k,default) if field.get('remember',True) else default
            if k=='source' and preserve_source and k not in saved and prior.get(k):default=prior[k]
            if kind=='bool': w=QCheckBox(); w.setChecked(bool(default)); w.toggled.connect(self.refresh)
            elif kind=='choice': w=QComboBox(); w.addItems(field['choices']); w.setCurrentText(str(default)); w.currentTextChanged.connect(self.refresh)
            else:
                w=QLineEdit(); w.setText(str(default)); w.textChanged.connect(self.refresh)
            self.widgets[k]=w
            if kind in ('source','zip','file','directory','output'):
                row=QHBoxLayout(); row.addWidget(w,1); row.addWidget(button('Browse…',lambda checked=False,f=field:self.browse(f)))
                if kind=='source': row.addWidget(button('Directory…',lambda checked=False,f=field:self.browse(f,True)))
                if k=='output' and self.op().get('empty_output'): row.addWidget(button('New Run…',lambda checked=False,w=w:w.setText(fresh_output(w.text() or str(Path.home()/'brunonlinespace-Output')))))
                self.form.addRow(field['label']+':',row)
            else:self.form.addRow(field['label']+':',w)
        self.refresh()
    def values(self): return {k:(w.isChecked() if isinstance(w,QCheckBox) else w.currentText() if isinstance(w,QComboBox) else w.text()) for k,w in self.widgets.items()}
    def browse(self,f,directory=False):
        w=self.widgets[f['id']]; kind=f['kind']; start=w.text() or str(Path.home())
        if directory or kind in ('directory','output'): p=QFileDialog.getExistingDirectory(self,'Choose directory',start)
        else: p,_=QFileDialog.getOpenFileName(self,'Choose file',start,'ZIP archives (*.zip)' if kind in ('zip','source') else 'All files (*)')
        if p:w.setText(p)
    def choose_source(self):
        for f in self.op()['fields']:
            if f['id']=='source':
                if f['kind']=='source':
                    choice=QMessageBox(self);choice.setWindowTitle('Choose source');choice.setText('Choose a source ZIP or directory.'); archive=choice.addButton('ZIP archive…',QMessageBox.ButtonRole.ActionRole);directory=choice.addButton('Directory…',QMessageBox.ButtonRole.ActionRole);choice.addButton(QMessageBox.StandardButton.Cancel);choice.exec()
                    if choice.clickedButton() is archive:self.browse(f)
                    elif choice.clickedButton() is directory:self.browse(f,True)
                else:self.browse(f,f['kind']=='directory')
                return
    def refresh(self,*_):
        if not hasattr(self,'action'): return
        op=self.op(); reason=availability(op); values=self.values(); source=values.get('source',''); out=values.get('output',''); self.summary.setText(f"Factory: {self.factory.meta['name']} {self.factory.meta['version']}\nOperation: {op['label']}\nSource: {source or '—'}\nOutput: {out or 'Not applicable'}\nPlatforms: {', '.join(op['platforms'])}")
        try: checked=validate(op,values); execution_environment(op,checked,self.roots); message=reason or 'Ready to review. No factory has been executed.'; ready=not reason
        except (OSError,ValueError,RuntimeError) as e: message=reason or str(e); ready=False
        self.status.setText(message); self.action.setEnabled(ready); self.open.setEnabled(bool(out and Path(out).expanduser().is_dir()))
    def execute(self):
        try:
            values=validate(self.op(),self.values()); reason=availability(self.op());
            if reason: raise ValueError(reason)
            env,_=execution_environment(self.op(),values,self.roots)
            probe_python(self.op(),env)
            wizard=ExecutionWizard(self,self.factory,self.op(),values,self.roots,self.settings); wizard.exec()
            for field in self.op()['fields']:
                if not field.get('remember',True):
                    widget=self.widgets[field['id']]
                    if field['kind']=='bool': widget.setChecked(bool(field.get('default',False)))
                    elif field['kind']=='choice': widget.setCurrentText(str(field.get('default','')))
                    else: widget.setText(str(field.get('default','')))
            self.refresh()
        except (OSError,ValueError,RuntimeError) as e:error(self,e)
    def open_output(self):
        try:open_folder(Path(self.values()['output']).expanduser())
        except OSError as e:error(self,e)
    def dragEnterEvent(self,e):
        if getattr(self,'widgets',{}).get('source') and e.mimeData().hasUrls() and len(e.mimeData().urls())==1 and e.mimeData().urls()[0].isLocalFile():e.acceptProposedAction()
    def dropEvent(self,e):
        if getattr(self,'widgets',{}).get('source') and e.mimeData().hasUrls() and len(e.mimeData().urls())==1 and e.mimeData().urls()[0].isLocalFile():
            self.widgets['source'].setText(e.mimeData().urls()[0].toLocalFile()); e.acceptProposedAction()

class Launcher(QDialog):
    def __init__(self,roots,settings):
        super().__init__(); self.roots=roots; self.settings=settings; self.factories={}; self.errors=[]; self.shadowed=[]
        self.intake_config=DeveloperIntakeConfig(roots['config']/'developer-intake.json'); self.intake_catalog=DeveloperComponentCatalog(roots['config']/'developer-components.json', self.intake_config)
        self.setAcceptDrops(True)
        self.setWindowTitle(TITLE); self.resize(430,590); self.setMinimumSize(340,370); self.setWindowIcon(QIcon(str(ICON)))
        layout=QVBoxLayout(self); layout.setContentsMargins(14,14,14,14); layout.setSpacing(9); layout.addWidget(operation_branding_header(TITLE,f'Version {__version__}',icon_path=ICON)); title=QLabel('Factories'); font=title.font(); font.setBold(True); font.setPointSize(max(font.pointSize()+2,11));title.setFont(font);layout.addWidget(button("Developer Intake…",self.open_intake)); layout.addWidget(title)
        self.intake_shortcut=QShortcut(QKeySequence("Ctrl+Alt+Shift+D"),self); self.intake_shortcut.activated.connect(self.open_intake)
        self.search=QLineEdit(); self.search.setPlaceholderText('Search factories, operations or descriptions…'); self.search.setClearButtonEnabled(True); self.search.textChanged.connect(self.filter); self.search.returnPressed.connect(self.launch); layout.addWidget(self.search)
        self.entries=QListWidget();self.entries.setIconSize(QSize(26,26));self.entries.setSpacing(1);self.entries.currentItemChanged.connect(self.sync);self.entries.itemDoubleClicked.connect(lambda _:self.launch()); self.entries.installEventFilter(self);self.entries.viewport().installEventFilter(self);self.search.installEventFilter(self);layout.addWidget(self.entries,1)
        row=QHBoxLayout();self.about_btn=button('About Factory',self.about_factory);self.launch_btn=button('Open Factory',self.launch);row.addWidget(self.about_btn);row.addWidget(self.launch_btn);layout.addLayout(row)
        row=QHBoxLayout();row.addWidget(button('Configure…',self.configure));row.addWidget(button('Refresh',self.refresh));self.folder_btn=button('Factories Folder',self.open_preferred_factory_folder);self.folder_menu=QMenu(self.folder_btn);self.folder_menu.addAction('Application Factories Folder',lambda:self.folder('application'));self.folder_menu.addAction('User Factories Folder',lambda:self.folder('user'));self.update_factory_folder_button();row.addWidget(self.folder_btn);layout.addLayout(row);layout.addWidget(button('Execution History…',lambda:HistoryDialog(self,self.roots['state']).exec()));self.status=plain();layout.addWidget(self.status);self.refresh();self.timer=QTimer(self);self.timer.setInterval(2000);self.timer.timeout.connect(self.check_inventory);self.timer.start()
    def open_intake(self, path=None):
        dialog=DeveloperIntakeDialog(self,self.intake_config,self.intake_catalog,open_path_callback=open_folder)
        try:
            if isinstance(path,Path) and not dialog.load_zip(path): return
            dialog.exec()
        finally:
            dialog.cleanup_session_vault()
    def dragEnterEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile() and Path(urls[0].toLocalFile()).suffix.casefold()=='.zip': event.acceptProposedAction()
        else: event.ignore()
    def dropEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile() and Path(urls[0].toLocalFile()).suffix.casefold()=='.zip':
            event.acceptProposedAction(); self.open_intake(Path(urls[0].toLocalFile()))
        else: event.ignore()
    def active_stores(self):
        return factory_stores(self.roots,self.settings.data.get('factory_mode','both'))
    def check_inventory(self):
        if inventory_signature(self.active_stores())!=getattr(self,'signature',None): self.refresh()
    def key(self):
        item=self.entries.currentItem();return item.data(Qt.ItemDataRole.UserRole) if item else None
    def sync(self,*_):
        yes=self.key() in self.factories;self.launch_btn.setEnabled(yes);self.about_btn.setEnabled(yes)
    def refresh(self):
        stores=self.active_stores()
        self.signature=inventory_signature(stores)
        valid,self.errors,self.shadowed=discover_stores(stores)
        self.factories={f.id:f for f in valid};self.filter()
        message=f'{len(valid)} factories discovered'
        if self.errors: message+=f' • {len(self.errors)} invalid'
        if self.shadowed: message+=f' • {len(self.shadowed)} overridden'
        if self.errors or self.shadowed: message+=' (see Configure…)'
        self.status.setText(message+(f'\n{self.settings.warning}' if self.settings.warning else ''))
        self.status.setToolTip('\n'.join([*(str(p) for p in stores),*self.errors,*self.shadowed]))
    def filter(self,*_):
        key=self.key();self.entries.blockSignals(True);self.entries.clear();first=None;restore=None;q=self.search.text().strip().casefold();groups={}
        for f in self.factories.values():
            if q not in ' '.join([f.id,f.meta['name'],f.meta['family'],f.meta['description'],*[op['label'] for op in f.meta['operations']]]).casefold():continue
            groups.setdefault(f.meta['family'],[]).append(f)
        for group in sorted(groups,key=lambda g:(g!='Pythoine',g.casefold())):
            heading=QListWidgetItem(group);heading.setFlags(Qt.ItemFlag.NoItemFlags);font=heading.font();font.setBold(True);heading.setFont(font);heading.setSizeHint(QSize(0,28));self.entries.addItem(heading)
            for f in sorted(groups[group],key=lambda f:f.meta['name']):
                item=QListWidgetItem(f"{f.meta['name']}  ({f.meta['version']})");item.setData(Qt.ItemDataRole.UserRole,f.id);item.setSizeHint(QSize(0,39));item.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView));item.setToolTip(f.meta['description']+'\n'+str(f.folder)+'\n'+f.meta.get('deferred_reason',''));self.entries.addItem(item);first=first or item
                if f.id==key:restore=item
        if first:self.entries.setCurrentItem(restore or first)
        self.entries.blockSignals(False);self.sync()
    def eventFilter(self,obj,e):
        if obj in (self.search,self.entries,self.entries.viewport()) and e.type() in (QEvent.Type.DragEnter,QEvent.Type.DragMove,QEvent.Type.Drop):
            urls=e.mimeData().urls()
            if len(urls)==1 and urls[0].isLocalFile() and Path(urls[0].toLocalFile()).suffix.casefold()=='.zip':
                e.acceptProposedAction()
                if e.type()==QEvent.Type.Drop: self.open_intake(Path(urls[0].toLocalFile()))
                return True
        if obj is self.entries and e.type()==QEvent.Type.KeyPress and e.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):self.launch();return True
        return super().eventFilter(obj,e)
    def launch(self):
        f=self.factories.get(self.key())
        if f:
            try:
                valid,_,_=discover_stores(self.active_stores())
                current=next((item for item in valid if item.id==f.id),None)
                if current is None or current.folder!=f.folder or current.fingerprint!=f.fingerprint:
                    self.refresh();raise ValueError('Factory location or metadata changed; review the refreshed list first')
                Operation(self,f,self.roots,self.settings).exec()
            except (OSError,ValueError,KeyError,TypeError,AttributeError,RecursionError) as e:error(self,e)
    def about_factory(self):
        f=self.factories.get(self.key())
        if f:
            msg=QMessageBox(self);msg.setWindowTitle('About Factory');msg.setTextFormat(Qt.TextFormat.PlainText);msg.setText(f"{f.meta['name']} {f.meta['version']}\n\n{f.meta['description']}\n\nAdapter {f.meta['adapter_version']}\n{f.folder}\nSHA-256: {f.meta['payload_sha256']}\n\n"+'\n'.join(op['label']+': '+(availability(op) or 'Available') for op in f.meta['operations'])+f.meta.get('deferred_reason',''));msg.exec()
    def update_factory_folder_button(self):
        preference=self.settings.data.get('factory_folder_preference','ask')
        self.folder_btn.setMenu(self.folder_menu if preference=='ask' else None)

    def open_preferred_factory_folder(self):
        preference=self.settings.data.get('factory_folder_preference','ask')
        if preference in ('application','user'):
            self.folder(preference)

    def folder(self,mode):
        try:
            path=factory_stores(self.roots,mode)[0];path.mkdir(parents=True,exist_ok=True);open_folder(path)
        except OSError as e:error(self,e)
    def configure(self):
        d=QDialog(self);d.setWindowTitle(f'Configuration — {TITLE}');d.resize(640,420)
        layout=QVBoxLayout(d);form=QFormLayout()
        theme=QComboBox();theme.addItems(['System','Dark','Light']);theme.setCurrentText(str(self.settings.data.get('theme','system')).title());form.addRow('Appearance:',theme)
        out=QLineEdit(str(self.settings.data.get('output',Path.home()/'brunonlinespace-Output')));form.addRow('Default output:',out)
        mode=QComboBox()
        for key,label in FACTORY_MODES.items(): mode.addItem(label,key)
        mode.setCurrentIndex(max(0,mode.findData(self.settings.data.get('factory_mode','both'))));form.addRow('Factory locations:',mode)
        preferred=QComboBox()
        for key,label in FACTORY_FOLDER_PREFERENCES.items(): preferred.addItem(label,key)
        preferred.setCurrentIndex(preferred.findData(self.settings.data.get('factory_folder_preference','ask')));form.addRow('Preferred Factory Folder:',preferred)
        form.addRow('Application factories:',plain(str(self.roots['application_factories'])))
        form.addRow('User factories:',plain(str(self.roots['data']/'factories')))
        layout.addLayout(form);layout.addWidget(plain('brunonlinespace '+__version__+' • Standalone graphical factory host'))
        details=QPlainTextEdit();details.setReadOnly(True);details.setPlainText('\n'.join(self.errors+self.shadowed) or 'No discovery errors or overridden factories.');layout.addWidget(details,1)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(d.accept);buttons.rejected.connect(d.reject);layout.addWidget(buttons)
        if d.exec()==QDialog.DialogCode.Accepted:
            try:
                if not out.text().strip(): raise ValueError('Default output directory is required')
                target=Path(out.text()).expanduser().resolve()
                if target.exists() and not target.is_dir(): raise ValueError('Default output must be a directory')
                protect_factory_stores([str(target)],self.roots)
                self.settings.data.update(theme=theme.currentText().lower(),output=str(target),factory_mode=mode.currentData(),factory_folder_preference=preferred.currentData());self.settings.save();self.update_factory_folder_button();apply_theme(QApplication.instance(),theme.currentText().lower());self.refresh()
            except (OSError,ValueError,RuntimeError) as e:error(self,e)

def run_intake_only(roots, intake_path):
    """Reuse the actual Intake dialog without creating the factory launcher."""
    try:
        intake_config = DeveloperIntakeConfig(roots['config']/'developer-intake.json')
        intake_catalog = DeveloperComponentCatalog(roots['config']/'developer-components.json', intake_config)
        dialog = DeveloperIntakeDialog(None, intake_config, intake_catalog, open_path_callback=open_folder)
    except OSError as exc:
        error(None, exc)
        return 1
    try:
        # load_zip handles preparation errors and directory-picker cancellation
        # itself. Return cleanly just as Launcher.open_intake does; this process
        # exit is not an assertion that Intake or installation succeeded.
        if intake_path is not None and not dialog.load_zip(intake_path):
            return 0
        dialog.exec()
        return 0
    finally:
        dialog.cleanup_session_vault()


def main(*, intake_only=False, intake_path=None):
    app=QApplication([sys.argv[0]] if intake_only else sys.argv);app.setApplicationName(TITLE);app.setOrganizationName("brunonlinespace");app.setDesktopFileName("io.github.brunonlinespace.brunonlinespace");app.setApplicationVersion(__version__);app.setWindowIcon(QIcon(str(ICON)));roots=locations();
    try: migrate_legacy(roots); cleanup_stale_intake_vaults()
    except OSError as e: error(None,e); return 1
    settings=Settings(roots);apply_theme(app,settings.data.get('theme','system'))
    appearance_guard=WindowsAppearanceGuard(app,lambda:settings.data.get('theme','system'))
    if intake_only:
        return run_intake_only(roots, intake_path)
    try:window=Launcher(roots,settings)
    except OSError as e:error(None,e);return 1
    window.show()
    if len(sys.argv)>1 and sys.argv[1].casefold().endswith(".zip"):
        QTimer.singleShot(0,lambda:window.open_intake(Path(sys.argv[1])))
    return app.exec()
