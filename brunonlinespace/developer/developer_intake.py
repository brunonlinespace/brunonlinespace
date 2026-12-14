from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import zipfile

from PyQt6.QtCore import Qt, QProcess, QProcessEnvironment
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QPlainTextEdit,
)

from .. import APP_NAME, __version__
from ..installer import InstallError, validate_zip
from ..contract import relative as portable_relative
from ..ui_titles import app_dialog_title
from ..operation_ui import apply_operation_icon, configure_operation_window, operation_branding_header
from .developer_intake_vault import DeveloperIntakeSessionVault
from .suite_handoff import available_bridge, handoff_arguments, bridge_environment
from .intake_catalog import (
    DeveloperIntakeConfig, DeveloperComponentCatalog, DeveloperIdentity,
    LocalDeveloperComponent, DEFAULT_SOURCE_RELATIVE, DEFAULT_NOTES_RELATIVE,
    DEFAULT_README_FILENAME, save_application_settings,
)


@dataclass(frozen=True, slots=True)
class PreparedIntake:
    identity: DeveloperIdentity
    incoming_zip: Path
    configured_root: Path
    dev_folder: Path
    source_folder: Path
    notes_folder: Path
    stored_zip: Path
    source_relative: str
    notes_relative: str
    readme_filename: str
    delete_zip_after_success: bool
    delete_original_after_success: bool
    store_zip_only: bool


def safe_relative_path(value: str, *, label: str) -> Path:
    text = str(value).strip()
    if not text:
        raise ValueError(f"{label} cannot be empty.")
    path = Path(text)
    if os.name == "nt":
        portable_relative(text.replace("\\", "/"))
    if path.is_absolute() or any(part == ".." for part in path.parts):
        raise ValueError(f"{label} must be a safe relative path below the development folder.")
    return path


def optional_relative_path(value: str, *, label: str) -> Path | None:
    """Return a validated relative layout path, or None for a flat root layout."""
    text = str(value).strip()
    if not text:
        return None
    return safe_relative_path(text, label=label)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _is_symlink_info(info: zipfile.ZipInfo) -> bool:
    unix_mode = (info.external_attr >> 16) & 0xFFFF
    return (unix_mode & 0o170000) == 0o120000


def safe_extract_zip(
    zip_path: Path, destination: Path, *, protected_paths: tuple[Path, ...] = (),
    refuse_existing: bool = False,
) -> int:
    destination = destination.expanduser().resolve(strict=False)
    destination.mkdir(parents=True, exist_ok=True)
    protected = {path.expanduser().resolve(strict=False) for path in protected_paths}
    count = 0
    with zipfile.ZipFile(zip_path) as archive:
        infos = archive.infolist()
        for info in infos:
            pure = PurePosixPath(info.filename.replace("\\", "/"))
            if not pure.parts or pure.is_absolute() or ".." in pure.parts or _is_symlink_info(info):
                raise InstallError(f"Developer Intake refused unsafe ZIP entry: {info.filename}")
            target = destination.joinpath(*pure.parts).resolve(strict=False)
            try:
                target.relative_to(destination)
            except ValueError as exc:
                raise InstallError(f"Developer Intake refused ZIP entry outside extraction folder: {info.filename}") from exc
            if target in protected:
                raise InstallError(f"Developer Intake refused to overwrite its stored source ZIP: {info.filename}")
            if refuse_existing and not (info.is_dir() or info.filename.endswith("/")) and target.exists():
                raise InstallError(
                    f"Developer Intake will not overwrite an existing file in the intake/version folder: {target}"
                )
        for info in infos:
            pure = PurePosixPath(info.filename.replace("\\", "/"))
            target = destination.joinpath(*pure.parts)
            if info.is_dir() or info.filename.endswith("/"):
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output, length=1024 * 1024)
            count += 1
    return count


class LocalComponentEditDialog(QDialog):
    def __init__(self, parent, component: LocalDeveloperComponent | None = None, app_root: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle(app_dialog_title("Edit Application" if component else "Add Application"))
        self.setMinimumWidth(560)
        layout = QVBoxLayout(self)
        note = QLabel("Register the exact ID from a Pythoine or LinSpectacles source manifest. This registration is for development only; it does not grant installation authority.")
        note.setWordWrap(True)
        layout.addWidget(note)
        form = QFormLayout()
        self.name_edit = QLineEdit(component.name if component else "")
        self.id_edit = QLineEdit(component.component_id if component else "")
        self.id_edit.setPlaceholderText("Exact application manifest ID")
        if component is not None:
            self.id_edit.setReadOnly(True)
        self.root_edit = QLineEdit(app_root)
        self.root_edit.setPlaceholderText("Not configured")
        root_row = QHBoxLayout()
        root_row.addWidget(self.root_edit, 1)
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._browse_root)
        root_row.addWidget(browse)
        form.addRow("Name:", self.name_edit)
        form.addRow("Application ID:", self.id_edit)
        form.addRow("App Root:", root_row)
        layout.addLayout(form)
        root_note = QLabel("App Root may be left empty. Intake will prompt for a folder when needed.")
        root_note.setWordWrap(True)
        layout.addWidget(root_note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _browse_root(self) -> None:
        start = self.root_edit.text().strip() or str(Path.home())
        name = self.name_edit.text().strip() or "Application"
        path = QFileDialog.getExistingDirectory(self, app_dialog_title(f"Choose {name} Development Root"), start)
        if path:
            self.root_edit.setText(path)

    def value(self) -> LocalDeveloperComponent:
        name = self.name_edit.text().strip()
        cid = self.id_edit.text().strip()
        return LocalDeveloperComponent(cid, name)

    def root_value(self) -> str:
        return self.root_edit.text().strip()


class DeveloperSettingsDialog(QDialog):
    def __init__(self, parent, config: DeveloperIntakeConfig, local_catalog: DeveloperComponentCatalog) -> None:
        super().__init__(parent)
        self.config = config
        self.local_catalog = local_catalog
        self.local_components = list(local_catalog.components)
        self._initial_ids = {item.component_id for item in self.local_components}
        saved_roots = config.data.get("app_roots", {})
        self.app_roots = {cid: saved_roots.get(cid, "") for cid in self._initial_ids}
        self.setWindowTitle(app_dialog_title("Developer Intake Configuration"))
        self.setMinimumSize(780, 600)
        self.resize(780, 600)
        layout = QVBoxLayout(self)
        note = QLabel("Manage registered applications and their development folders. IDs must match the source manifest exactly. This catalogue is independent of installation eligibility.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.local_table = QTableWidget(0, 3)
        self.local_table.setHorizontalHeaderLabels(["Name", "Application ID", "App Root"])
        self.local_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.local_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.local_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.local_table.setAlternatingRowColors(True)
        header = self.local_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        self.local_table.setColumnWidth(0, 200)
        self.local_table.setColumnWidth(1, 200)
        self.local_table.doubleClicked.connect(self._edit_local)
        layout.addWidget(self.local_table, 1)
        local_actions = QHBoxLayout()
        add_local = QPushButton("Add…")
        add_local.clicked.connect(self._add_local)
        self.edit_local = QPushButton("Edit…")
        self.edit_local.clicked.connect(self._edit_local)
        self.remove_local = QPushButton("Remove")
        self.remove_local.clicked.connect(self._remove_local)
        local_actions.addWidget(add_local)
        local_actions.addWidget(self.edit_local)
        local_actions.addWidget(self.remove_local)
        local_actions.addStretch(1)
        layout.addLayout(local_actions)
        self.local_table.itemSelectionChanged.connect(self._update_actions)
        self._rebuild_local_table()

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _rebuild_local_table(self, select_id: str | None = None) -> None:
        self.local_table.setRowCount(0)
        for component in sorted(self.local_components, key=lambda item: (item.name.casefold(), item.component_id)):
            row = self.local_table.rowCount()
            self.local_table.insertRow(row)
            root = self.app_roots.get(component.component_id, "")
            values = (component.name, component.component_id, root or "Not configured")
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.local_table.setItem(row, column, item)
            self.local_table.item(row, 0).setData(Qt.ItemDataRole.UserRole, component.component_id)
            if component.component_id == select_id:
                self.local_table.selectRow(row)
        self._update_actions()

    def _selected_local(self) -> LocalDeveloperComponent | None:
        rows = self.local_table.selectionModel().selectedRows()
        if not rows:
            return None
        item = self.local_table.item(rows[0].row(), 0)
        cid = str(item.data(Qt.ItemDataRole.UserRole) or "") if item else ""
        return next((entry for entry in self.local_components if entry.component_id == cid), None)

    def _update_actions(self) -> None:
        selected = self._selected_local() is not None
        self.edit_local.setEnabled(selected)
        self.remove_local.setEnabled(selected)

    def _add_local(self) -> None:
        dialog = LocalComponentEditDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        candidate = dialog.value()
        try:
            DeveloperComponentCatalog.validate_component(candidate, existing=self.local_components)
        except ValueError as exc:
            QMessageBox.critical(self, app_dialog_title("Invalid Local Component"), str(exc))
            return
        self.local_components.append(candidate)
        self.app_roots[candidate.component_id] = dialog.root_value()
        self._rebuild_local_table(candidate.component_id)

    def _edit_local(self, *_args) -> None:
        selected = self._selected_local()
        if selected is None:
            return
        dialog = LocalComponentEditDialog(self, selected, self.app_roots.get(selected.component_id, ""))
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        candidate = dialog.value()
        others = [item for item in self.local_components if item.component_id != selected.component_id]
        try:
            DeveloperComponentCatalog.validate_component(candidate, existing=others)
        except ValueError as exc:
            QMessageBox.critical(self, app_dialog_title("Invalid Local Component"), str(exc))
            return
        index = self.local_components.index(selected)
        self.local_components[index] = candidate
        self.app_roots[candidate.component_id] = dialog.root_value()
        self._rebuild_local_table(candidate.component_id)

    def _remove_local(self) -> None:
        selected = self._selected_local()
        if selected is None:
            return
        self.local_components = [item for item in self.local_components if item.component_id != selected.component_id]
        self.app_roots.pop(selected.component_id, None)
        self._rebuild_local_table()

    def _validate_and_accept(self) -> None:
        try:
            self.apply()
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.critical(self, app_dialog_title("Developer Configuration Error"), str(exc))
            return
        self.accept()

    def apply(self) -> None:
        save_application_settings(self.config, self.local_catalog, self.local_components,
                                  self.app_roots, self._initial_ids)
        self._initial_ids = {item.component_id for item in self.local_components}


class DeveloperIntakeDialog(QDialog):
    def __init__(self, parent, config: DeveloperIntakeConfig, local_catalog: DeveloperComponentCatalog, *, open_path_callback) -> None:
        super().__init__(parent)
        self.config = config
        self.local_catalog = local_catalog
        self.open_path_callback = open_path_callback
        self.prepared: PreparedIntake | None = None
        self.extracted_folder: Path | None = None
        self.install_requested_zip: Path | None = None
        self.session_vault = DeveloperIntakeSessionVault()
        self._intake_digest = None
        self._suite_bridge = None
        self._handoff_process = None
        self.setWindowTitle(app_dialog_title("Developer Intake"))
        configure_operation_window(self)
        self.setAcceptDrops(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        suite_logo = Path(__file__).resolve().parent.parent / "assets" / "brunonlinespace.png"
        apply_operation_icon(self, suite_logo, 128)
        layout.addWidget(operation_branding_header(
            f"{APP_NAME} — Developer Intake", f"Version {__version__} • Developer Mode",
            description=(
                "Prepare a development copy from a source ZIP before installation handover. "
                "Choose or drop a source ZIP; The application validates and previews the intake first, and Action is the filesystem commit point."
            ),
            icon_path=suite_logo,
        ))
        choose_row = QHBoxLayout()
        choose_button = QPushButton("Choose ZIP…")
        choose_button.clicked.connect(self._choose_zip)
        choose_row.addWidget(choose_button)
        configure = QPushButton("Configure…")
        configure.clicked.connect(self._configure)
        choose_row.addWidget(configure)
        choose_row.addStretch(1)
        layout.addLayout(choose_row)

        layout_group = QGroupBox("Intake")
        layout_form = QFormLayout(layout_group)

        mode_row = QHBoxLayout()
        self.extract_radio = QRadioButton("Extract source")
        self.store_only_radio = QRadioButton("Store ZIP only")
        remembered_store_only = bool(self.config.data.get("store_zip_only", False))
        self.store_only_radio.setChecked(remembered_store_only)
        self.extract_radio.setChecked(not remembered_store_only)
        self.extract_radio.toggled.connect(self._sync_intake_mode_controls)
        self.store_only_radio.toggled.connect(self._sync_intake_mode_controls)
        mode_row.addWidget(self.extract_radio)
        mode_row.addWidget(self.store_only_radio)
        mode_row.addStretch(1)
        layout_form.addRow("Action:", mode_row)

        self.delete_original_box = QCheckBox("Delete original ZIP after successful intake")
        self.delete_original_box.setChecked(bool(config.data.get("delete_original_after_success", False)))
        self.delete_box = QCheckBox("Delete development ZIP after successful extraction")
        self.delete_box.setChecked(bool(config.data.get("delete_zip_after_success", False)))
        layout_form.addRow("", self.delete_original_box)
        layout_form.addRow("", self.delete_box)

        source_value = self.config.data.get("source_relative", DEFAULT_SOURCE_RELATIVE)
        notes_value = self.config.data.get("notes_relative", DEFAULT_NOTES_RELATIVE)
        self.source_edit = QLineEdit(str(source_value) if isinstance(source_value, str) else DEFAULT_SOURCE_RELATIVE)
        self.source_edit.setPlaceholderText("Blank = intake/version folder")
        self.source_edit.textChanged.connect(self._sync_intake_mode_controls)
        self.notes_edit = QLineEdit(str(notes_value) if isinstance(notes_value, str) else DEFAULT_NOTES_RELATIVE)
        self.notes_edit.setPlaceholderText("Blank = intake/version folder")
        layout_form.addRow("Source folder:", self.source_edit)
        layout_form.addRow("Notes folder:", self.notes_edit)
        layout.addWidget(layout_group)

        notes_row = QHBoxLayout()
        notes_label = QLabel("Notes file:")
        notes_font = notes_label.font(); notes_font.setBold(True); notes_label.setFont(notes_font)
        notes_row.addWidget(notes_label)
        saved_readme = self.config.data.get("readme_filename", DEFAULT_README_FILENAME)
        self.readme_filename_edit = QLineEdit(str(saved_readme) if isinstance(saved_readme, str) else DEFAULT_README_FILENAME)
        self.readme_filename_edit.setPlaceholderText(DEFAULT_README_FILENAME)
        self.readme_filename_edit.setMaximumWidth(300)
        self.readme_filename_edit.setToolTip("Filename only. Blank uses README.md. No file is written when the text area is empty.")
        notes_row.addWidget(self.readme_filename_edit)
        notes_row.addStretch(1)
        paste_button = QPushButton("Paste")
        paste_button.setToolTip("Paste clipboard text into the notes field.")
        paste_button.clicked.connect(self._paste_notes)
        notes_row.addWidget(paste_button)
        self.action_button = QPushButton("Action")
        self.action_button.setEnabled(False)
        self.action_button.clicked.connect(self._action)
        notes_row.addWidget(self.action_button)
        layout.addLayout(notes_row)
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Paste or write notes / release-note content here…")
        layout.addWidget(self.notes, 1)

        self.info_group = QGroupBox("Intake Summary")
        summary_grid = QGridLayout(self.info_group)
        summary_grid.setColumnStretch(1, 1)
        summary_grid.setHorizontalSpacing(8)
        summary_grid.setVerticalSpacing(5)

        def summary_value() -> QLabel:
            value = QLabel("—")
            value.setTextFormat(Qt.TextFormat.PlainText)
            value.setWordWrap(True)
            value.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            value.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            value.setMinimumWidth(0)
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            return value

        def add_summary_row(row: int, label_text: str, value: QLabel) -> None:
            label = QLabel(label_text)
            label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
            summary_grid.addWidget(label, row, 0, alignment=Qt.AlignmentFlag.AlignTop)
            summary_grid.addWidget(value, row, 1, alignment=Qt.AlignmentFlag.AlignTop)

        self.destination_label = summary_value()
        self.zip_label = summary_value()
        self.original_zip_label = summary_value()
        self.notes_status_label = summary_value()
        add_summary_row(0, "Version folder:", self.destination_label)
        add_summary_row(1, "Development ZIP:", self.zip_label)
        add_summary_row(2, "Original ZIP:", self.original_zip_label)
        add_summary_row(3, "Notes:", self.notes_status_label)
        layout.addWidget(self.info_group)

        self.status_label = QLabel("Choose or drop a ZIP to begin.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        actions = QHBoxLayout()
        self.reset_button = QPushButton("Clear / Reset")
        self.reset_button.clicked.connect(self.reset)
        self.open_button = QPushButton("Open Version Folder")
        self.open_button.setEnabled(False)
        self.open_button.clicked.connect(self._open_result_folder)
        self.install_button = QPushButton("Install Stored ZIP…")
        self.install_button.setEnabled(False)
        self.install_button.clicked.connect(self._request_install_stored)
        self.install_button.setToolTip("Complete Intake with a compatible Suite Pythoine installation available.")
        actions.addWidget(self.reset_button)
        actions.addStretch(1)
        actions.addWidget(self.open_button)
        actions.addWidget(self.install_button)
        layout.addLayout(actions)
        self._layout_locked = False
        # Keep the pre-Action Intake Summary truthful as the user adjusts the
        # current intake. Action/delete choices are also remembered after a
        # successful commit via _save_layout_preferences().
        self.notes_edit.textChanged.connect(self._refresh_prepared_preview)
        self.readme_filename_edit.textChanged.connect(self._refresh_prepared_preview)
        self.delete_original_box.toggled.connect(self._refresh_prepared_preview)
        self.delete_box.toggled.connect(self._refresh_prepared_preview)
        self.notes.textChanged.connect(self._refresh_prepared_preview)
        self._sync_intake_mode_controls()

    def _paste_notes(self) -> None:
        self.notes.setFocus()
        self.notes.paste()

    def _set_status(self, text: str) -> None:
        self.status_label.setText(text)
        parent = self.parent()
        if parent is not None and hasattr(parent, "_status"):
            try:
                parent._status(text)
            except Exception:
                pass

    def _set_layout_locked(self, locked: bool) -> None:
        self._layout_locked = bool(locked)
        for widget in (
            self.source_edit, self.notes_edit, self.readme_filename_edit, self.extract_radio, self.store_only_radio,
            self.delete_original_box, self.delete_box,
        ):
            widget.setEnabled(not locked)
        if not locked:
            self._sync_intake_mode_controls()

    def _sync_intake_mode_controls(self) -> None:
        if getattr(self, "_layout_locked", False):
            return
        extraction = self.extract_radio.isChecked()
        self.delete_original_box.setEnabled(True)
        self.delete_box.setVisible(extraction)
        self.delete_box.setEnabled(extraction)
        self.delete_original_box.setToolTip("The original source ZIP is deleted only after the selected intake action succeeds.")
        self.delete_box.setToolTip("Applies only to the copied ZIP inside the development environment, after successful extraction.")
        self._refresh_prepared_preview()

    def _layout_preferences(self) -> tuple[str, str, Path | None, Path | None]:
        source_text = self.source_edit.text().strip()
        notes_text = self.notes_edit.text().strip()
        source_relative = optional_relative_path(source_text, label="Source folder")
        notes_relative = optional_relative_path(notes_text, label="Notes folder")
        return source_text, notes_text, source_relative, notes_relative

    def _readme_filename(self) -> str:
        text = self.readme_filename_edit.text().strip() or DEFAULT_README_FILENAME
        if text in {".", ".."} or "/" in text or "\\" in text or "\x00" in text:
            raise ValueError("Notes filename must be a filename only, not a path.")
        if os.name == "nt":
            portable_relative(text)
        return text

    def _save_layout_preferences(self, source_text: str, notes_text: str) -> None:
        self.config.data["source_relative"] = source_text
        self.config.data["notes_relative"] = notes_text
        self.config.data["delete_zip_after_success"] = self.delete_box.isChecked()
        self.config.data["delete_original_after_success"] = self.delete_original_box.isChecked()
        self.config.data["store_zip_only"] = self.store_only_radio.isChecked()
        self.config.data["readme_filename"] = self._readme_filename()
        if not self.config.save():
            raise OSError(f"Could not save Developer Intake settings to {self.config.path}")

    def _choose_zip(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self, app_dialog_title("Developer Intake — Select Source ZIP"),
            str(Path.home()), "Source ZIP archives (*.zip)",
        )
        if selected:
            self.load_zip(Path(selected))

    def _identity_for_zip(self, path: Path) -> DeveloperIdentity:
        return self.local_catalog.identity_for_zip(path)

    def _planned_intake(
        self, path: Path, identity: DeveloperIdentity, root: Path,
    ) -> PreparedIntake:
        source_text, notes_text, source_relative, notes_relative = self._layout_preferences()
        store_zip_only = self.store_only_radio.isChecked()

        # Every intake is isolated below one mandatory ZIP-derived container.
        # Optional Source/Notes folders only add organisation *inside*
        # that intake/version boundary; blank never means the persistent app root.
        dev_folder = root / path.stem
        source_folder = dev_folder if source_relative is None else dev_folder / source_relative
        notes_folder = dev_folder if notes_relative is None else dev_folder / notes_relative
        stored_zip = source_folder / path.name
        readme_filename = self._readme_filename()
        return PreparedIntake(
            identity=identity,
            incoming_zip=path,
            configured_root=root,
            dev_folder=dev_folder,
            source_folder=source_folder,
            notes_folder=notes_folder,
            stored_zip=stored_zip,
            source_relative=source_text,
            notes_relative=notes_text,
            readme_filename=readme_filename,
            delete_zip_after_success=bool(self.delete_box.isChecked()) and not store_zip_only,
            delete_original_after_success=bool(self.delete_original_box.isChecked()),
            store_zip_only=store_zip_only,
        )

    def _set_preview_summary(self, planned: PreparedIntake) -> None:
        action = "Store ZIP only" if planned.store_zip_only else "Extract source"
        local_suffix = " [LOCAL]" if not planned.identity.official else ""
        self.info_group.setTitle(f"Intake Summary — {planned.identity.name}{local_suffix} ({action})")
        self.destination_label.setText(str(planned.dev_folder))
        if planned.delete_zip_after_success:
            self.zip_label.setText(f"Delete after extraction — {planned.stored_zip}")
        else:
            self.zip_label.setText(f"Planned: {planned.stored_zip}")
        if planned.delete_original_after_success:
            self.original_zip_label.setText(f"Delete after intake — {planned.incoming_zip}")
        else:
            self.original_zip_label.setText(str(planned.incoming_zip))
        self.notes_status_label.setText(
            "Not written" if not self.notes.toPlainText().strip()
            else f"Planned: {planned.notes_folder / planned.readme_filename}"
        )
        self.open_button.setText("Open Version Folder")

    def _refresh_prepared_preview(self) -> None:
        prepared = self.prepared
        if prepared is None or getattr(self, "_layout_locked", False):
            return
        try:
            planned = self._planned_intake(prepared.incoming_zip, prepared.identity, prepared.configured_root)
        except ValueError:
            return
        self.prepared = planned
        self._set_preview_summary(planned)

    def load_zip(self, zip_path: Path) -> bool:
        path = zip_path.expanduser().resolve(strict=False)
        try:
            if path.suffix.casefold() != ".zip" or not path.is_file():
                raise InstallError("Developer Intake accepts source ZIP archives only.")
            validate_zip(path)
            identity = self._identity_for_zip(path)
            # Validate layout now, but do not persist it or touch the development
            # filesystem. Action is the sole filesystem commit point.
            self._layout_preferences()

            root = self.config.app_root(identity.component_id)
            if root is None:
                selected = QFileDialog.getExistingDirectory(
                    self, app_dialog_title(f"Choose {identity.name} Development Root"), str(Path.home())
                )
                if not selected:
                    self._set_status(f"No development root selected for {identity.name}.")
                    return False
                root = Path(selected).expanduser().resolve(strict=False)
                self.config.set_app_root(identity.component_id, root)
                if not self.config.save():
                    raise OSError(f"Could not remember the development root in {self.config.path}")

            planned = self._planned_intake(path, identity, root)
            self.session_vault.cleanup()
            self.prepared = planned
            self.extracted_folder = None
            self.install_requested_zip = None
            self._intake_digest = None
            self._suite_bridge = None
            self.notes.clear()
            self._set_preview_summary(planned)
            self.action_button.setEnabled(True)
            self.open_button.setEnabled(False)
            self.open_button.setText("Open Version Folder")
            # A stored development copy does not exist until Action succeeds.
            self.install_button.setEnabled(False)
            self.install_button.setToolTip("Complete Intake with a compatible Suite Pythoine installation available.")
            self._set_layout_locked(False)
            mode = "store the ZIP without extraction" if planned.store_zip_only else "extract the source"
            self._set_status(
                f"Ready for {identity.name} — Action will {mode}. No development files have been copied or extracted yet."
            )
            return True
        except (InstallError, OSError, ValueError, zipfile.BadZipFile) as exc:
            QMessageBox.critical(self, app_dialog_title("Developer Intake Error"), str(exc))
            self._set_status("Developer Intake could not prepare the source ZIP.")
            return False

    def reset(self) -> None:
        self.session_vault.cleanup()
        self.prepared = None
        self.extracted_folder = None
        self.install_requested_zip = None
        self._intake_digest = None
        self._suite_bridge = None
        self.info_group.setTitle("Intake Summary")
        self.destination_label.setText("—")
        self.zip_label.setText("—")
        self.original_zip_label.setText("—")
        self.notes_status_label.setText("—")
        self.notes.clear()
        self.action_button.setEnabled(False)
        self.install_button.setEnabled(False)
        self.open_button.setEnabled(False)
        self.open_button.setText("Open Version Folder")
        self._set_layout_locked(False)
        self._set_status("Choose or drop a ZIP to begin.")

    def cleanup_session_vault(self) -> None:
        """Discard any private Intake-session ZIP retained for later install."""
        if self._handoff_process is None:
            self.session_vault.cleanup()

    def _configure(self) -> None:
        self.local_catalog.load()
        if self.local_catalog.error:
            QMessageBox.critical(self, app_dialog_title("Developer Configuration Error"), self.local_catalog.error)
            return
        dialog = DeveloperSettingsDialog(self, self.config, self.local_catalog)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.local_catalog.load()
        if self.prepared is not None:
            self._set_status("Developer settings saved. The current prepared intake keeps its existing root and layout.")
        else:
            self._set_status("Developer settings saved.")

    def _write_release_notes(self, prepared: PreparedIntake) -> Path | None:
        text = self.notes.toPlainText()
        if not text.strip():
            return None
        prepared.notes_folder.mkdir(parents=True, exist_ok=True)
        readme = prepared.notes_folder / prepared.readme_filename
        readme.write_text(text, encoding="utf-8")
        return readme

    def _action(self) -> None:
        preview = self.prepared
        if preview is None:
            return
        self._intake_digest = None
        self.install_button.setEnabled(False)
        try:
            # Revalidate immediately before committing. The selected ZIP may have
            # changed since preview, and layout/mode remain editable until Action.
            if not preview.incoming_zip.is_file():
                raise InstallError("The original source ZIP is no longer available.")
            intake_digest = file_sha256(preview.incoming_zip)
            validate_zip(preview.incoming_zip)
            identity_now = self._identity_for_zip(preview.incoming_zip)
            if identity_now.component_id != preview.identity.component_id:
                raise InstallError("The source ZIP identity changed after it was selected. Clear and choose it again.")

            source_text, notes_text, _source_relative, _notes_relative = self._layout_preferences()
            self._save_layout_preferences(source_text, notes_text)
            prepared = self._planned_intake(preview.incoming_zip, preview.identity, preview.configured_root)
            self.prepared = prepared
            action = "Store ZIP only" if prepared.store_zip_only else "Extract source"
            local_suffix = " [LOCAL]" if not prepared.identity.official else ""
            self.info_group.setTitle(f"Intake Summary — {prepared.identity.name}{local_suffix} ({action})")
            self.destination_label.setText(str(prepared.dev_folder))
            self.zip_label.setText(str(prepared.stored_zip))
            self.original_zip_label.setText(str(prepared.incoming_zip))

            root = prepared.configured_root.resolve(strict=False)
            version_root = prepared.dev_folder.resolve(strict=False)
            if version_root == root or not version_root.is_relative_to(root):
                raise InstallError("Intake version folder escapes its configured root.")
            for target in (prepared.source_folder, prepared.notes_folder, prepared.stored_zip, prepared.notes_folder / prepared.readme_filename):
                if not target.resolve(strict=False).is_relative_to(version_root):
                    raise InstallError("Intake layout escapes its version folder.")
            prepared.configured_root.mkdir(parents=True, exist_ok=True)
            if not prepared.configured_root.is_dir():
                raise OSError(f"Development root is not a folder: {prepared.configured_root}")
            prepared.source_folder.mkdir(parents=True, exist_ok=True)

            incoming = prepared.incoming_zip.resolve(strict=False)
            stored = prepared.stored_zip.resolve(strict=False)
            if stored.exists():
                if not stored.is_file() or file_sha256(stored) != file_sha256(incoming):
                    raise InstallError(f"A different source ZIP already exists at {stored}")
            elif stored != incoming:
                incoming_digest = file_sha256(incoming)
                shutil.copy2(incoming, stored)
                if file_sha256(stored) != incoming_digest:
                    raise InstallError("Stored ZIP verification failed; original retained.")
            if not stored.is_file():
                raise InstallError("Developer Intake could not create the stored development ZIP.")
            if file_sha256(stored) != intake_digest:
                raise InstallError("Source ZIP changed during Intake; original retained.")

            # Extract mode may delete the development ZIP. Preserve one private,
            # exact, SHA-256-verified copy first so normal guided installation
            # remains possible for the rest of this Intake session. This is not
            # Recovery storage and never appears in the development tree.
            self.session_vault.cleanup()
            if prepared.delete_zip_after_success:
                self.session_vault.stage_exact_copy(stored)
                if self.session_vault.digest != intake_digest:
                    raise InstallError("Source ZIP changed while retaining the Intake copy.")

            notes_target = prepared.notes_folder / prepared.readme_filename
            has_release_notes = bool(self.notes.toPlainText().strip())
            if has_release_notes and notes_target.exists():
                raise InstallError(
                    f"Developer Intake will not overwrite an existing notes file: {notes_target}. "
                    "Choose another filename/folder or move the existing file first."
                )

            if prepared.store_zip_only:
                readme = self._write_release_notes(prepared)
                original_note = ""
                if prepared.delete_original_after_success:
                    if incoming == stored:
                        original_note = " Original ZIP retained because it is already the stored development copy."
                    elif incoming.exists():
                        incoming.unlink()
                        original_note = " Original ZIP deleted after successful intake."
                self.extracted_folder = prepared.dev_folder
                self.action_button.setEnabled(False)
                self.open_button.setText("Open Version Folder")
                self.open_button.setEnabled(True)
                self.install_button.setEnabled(False)
                self._set_layout_locked(True)
                self.zip_label.setText(str(stored) if stored.is_file() else "Not retained")
                self.original_zip_label.setText("Deleted after intake" if prepared.delete_original_after_success and incoming != stored and not incoming.exists() else str(incoming))
                self.notes_status_label.setText(str(readme) if readme is not None else "Not written")
                notes_note = f" Notes saved to {readme}." if readme is not None else " No notes were written."
                self._set_status(f"Done — source ZIP retained without extraction.{notes_note}{original_note}")
                self._enable_install(stored, intake_digest)
                return

            extraction = prepared.source_folder
            protected_items = [stored]
            if has_release_notes and notes_target.parent == extraction:
                protected_items.append(notes_target)
            count = safe_extract_zip(
                stored, extraction,
                protected_paths=tuple(protected_items), refuse_existing=True,
            )
            if file_sha256(stored) != intake_digest:
                raise InstallError("Source ZIP changed during extraction; installation handoff refused.")
            readme = self._write_release_notes(prepared)

            dev_zip_deleted = False
            if prepared.delete_zip_after_success and stored.exists():
                stored.unlink()
                dev_zip_deleted = True

            original_deleted = False
            original_note = ""
            if prepared.delete_original_after_success:
                if incoming == stored:
                    if dev_zip_deleted:
                        original_deleted = True
                    else:
                        original_note = " Original ZIP retained because it is also the retained development ZIP."
                elif incoming.exists():
                    incoming.unlink()
                    original_deleted = True

            self.extracted_folder = prepared.dev_folder
            self.action_button.setEnabled(False)
            self.open_button.setText("Open Version Folder")
            self.open_button.setEnabled(True)
            self.install_button.setEnabled(False)
            self._set_layout_locked(True)
            zip_note = " Development ZIP deleted after extraction." if dev_zip_deleted else " Development ZIP retained."
            if original_deleted:
                original_note = " Original ZIP deleted after successful intake."
            self.zip_label.setText("Deleted after extraction" if dev_zip_deleted else str(stored))
            self.original_zip_label.setText("Deleted after intake" if original_deleted else str(incoming))
            self.notes_status_label.setText(str(readme) if readme is not None else "Not written")
            notes_note = f" Notes saved to {readme}." if readme is not None else " No notes were written."
            self._set_status(
                f"Done — extracted {count} file{'s' if count != 1 else ''}.{notes_note}{zip_note}{original_note}"
            )
            self._enable_install(self.session_vault.archive_path if dev_zip_deleted else stored, intake_digest)
        except (InstallError, OSError, ValueError, zipfile.BadZipFile) as exc:
            self.session_vault.cleanup()
            QMessageBox.critical(self, app_dialog_title("Developer Intake Failed"), str(exc))
            self._set_status("Developer Intake Action failed; the original ZIP was retained whenever possible.")

    def _enable_install(self, archive: Path | None, digest: str) -> None:
        self.install_requested_zip = archive
        self._intake_digest = digest
        self._suite_bridge = available_bridge()
        self.install_button.setEnabled(bool(archive and self._suite_bridge))
        self.install_button.setToolTip("Open Suite Pythoine’s normal installation wizard." if self._suite_bridge
                                      else "Compatible Suite Pythoine desktop integration unavailable.")

    def done(self, result: int) -> None:
        if self._handoff_process is None:
            super().done(result)

    def _request_install_stored(self) -> None:
        if self._handoff_process is not None or not self.install_button.isEnabled():
            return
        archive = self.install_requested_zip
        try:
            if archive is None or file_sha256(archive) != self._intake_digest:
                raise OSError("The retained ZIP no longer matches the completed Intake.")
            bridge = available_bridge()
            if bridge is None:
                raise OSError("Compatible Suite Pythoine desktop integration unavailable.")
            args = handoff_arguments(archive, self._intake_digest)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, app_dialog_title("Installation Handoff"), str(exc))
            return
        process = QProcess(self)
        env = QProcessEnvironment()
        for key, value in bridge_environment().items():
            env.insert(key, value)
        process.setProcessEnvironment(env)
        process.setProcessChannelMode(QProcess.ProcessChannelMode.ForwardedChannels)
        process.finished.connect(self._handoff_finished)
        process.errorOccurred.connect(self._handoff_error)
        self._handoff_process = process
        self.setEnabled(False)
        self._set_status("Suite Pythoine installation wizard is running…")
        process.start(str(bridge), args)

    def _handoff_error(self, error) -> None:
        if error == QProcess.ProcessError.FailedToStart:
            self._handoff_finished(2, QProcess.ExitStatus.NormalExit)

    def _handoff_finished(self, code, exit_status) -> None:
        process = self._handoff_process
        if process is None:
            return
        self._handoff_process = None
        process.deleteLater()
        self.setEnabled(True)
        if exit_status != QProcess.ExitStatus.NormalExit:
            message = "Suite Pythoine closed unexpectedly; installation outcome unknown."
        elif code == 0:
            message = "Suite Pythoine completed installation successfully."
        elif code == 3:
            message = "Suite Pythoine installation cancelled."
        elif code == 1:
            message = "Suite Pythoine refused or could not complete installation."
        else:
            message = "Suite Pythoine installation handoff could not be started."
        self._set_status(message)
        self.install_button.setEnabled(bool(self.install_requested_zip and self.install_requested_zip.is_file()))

    def _open_result_folder(self) -> None:
        prepared = self.prepared
        target = prepared.dev_folder if prepared is not None else self.extracted_folder
        if target is None:
            return
        try:
            result = self.open_path_callback(target)
        except Exception as exc:
            QMessageBox.critical(self, app_dialog_title("Open Folder Failed"), str(exc))
            return
        if result is False:
            return

    def dragEnterEvent(self, event) -> None:
        urls = event.mimeData().urls() if event.mimeData() else []
        if len(urls) == 1 and urls[0].isLocalFile() and Path(urls[0].toLocalFile()).suffix.casefold() == ".zip":
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        urls = event.mimeData().urls() if event.mimeData() else []
        if len(urls) == 1 and urls[0].isLocalFile():
            if self.load_zip(Path(urls[0].toLocalFile())):
                event.acceptProposedAction()
                return
        event.ignore()
