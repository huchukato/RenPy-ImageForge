"""Main window for RenPy ImageForge."""

from __future__ import annotations

import os
import platform
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QUrl
from PySide6.QtGui import (
    QAction, QActionGroup, QDesktopServices, QDragEnterEvent, QDropEvent, QIcon, QPixmap,
)
from PySide6.QtWidgets import (
    QApplication, QDialog, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QSplitter, QListWidget, QListWidgetItem, QPushButton, QProgressBar,
    QPlainTextEdit, QLabel, QFileDialog, QMessageBox, QAbstractItemView,
    QStatusBar,
)

from .cropper import is_supported_input, SUPPORTED_INPUT_EXT
from .workers import BatchWorker, BatchJob
from .widgets import CropPreviewWidget
from .widgets.settings_panel import SettingsPanel
from .widgets.renpy_dialog import RenpyDialog
from .i18n import tr, set_language, get_language, LANGUAGES


BG_DIM_ALPHA = 105  # 0 = immagine piena, 255 = nero


class CentralWidget(QWidget):
    """Central widget che dipinge lo sfondo in modalita' cover
    (scala mantenendo le proporzioni e ritaglia l'eccesso, centrato)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        from .theme import BG_PATH
        self._bg = QPixmap(BG_PATH) if BG_PATH else QPixmap()
        self._scaled = QPixmap()
        self._scaled_size = None

    def paintEvent(self, e):
        super().paintEvent(e)
        if self._bg.isNull():
            return
        from PySide6.QtGui import QPainter
        ww, wh = self.width(), self.height()
        if self._scaled_size != (ww, wh):
            iw, ih = self._bg.width(), self._bg.height()
            scale = max(ww / iw, wh / ih)
            tw, th = max(1, int(iw * scale)), max(1, int(ih * scale))
            self._scaled = self._bg.scaled(
                tw, th, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            self._scaled_size = (ww, wh)
        p = QPainter(self)
        x = (ww - self._scaled.width()) // 2
        y = (wh - self._scaled.height()) // 2
        p.drawPixmap(x, y, self._scaled)
        # velo scuro: mantiene il file originale nitido e regola la
        # leggibilità senza derivare una versione scurita su disco
        from PySide6.QtGui import QColor
        p.fillRect(self.rect(), QColor(0, 0, 0, BG_DIM_ALPHA))
        p.end()


class FileListWidget(QListWidget):
    """QListWidget that accepts file drag & drop."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setAlternatingRowColors(True)

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.count() == 0:
            from PySide6.QtGui import QPainter, QColor
            from .i18n import tr as _tr
            from . import theme
            p = QPainter(self.viewport())
            p.setPen(QColor(theme.TEXT_DIM))
            p.drawText(self.viewport().rect(), Qt.AlignCenter,
                       _tr("empty_list_hint"))
            p.end()

    def dragEnterEvent(self, e: QDragEnterEvent):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            e.ignore()

    def dropEvent(self, e: QDropEvent):
        if not e.mimeData().hasUrls():
            e.ignore()
            return
        paths = []
        for u in e.mimeData().urls():
            p = u.toLocalFile()
            if os.path.isdir(p):
                for f in sorted(os.listdir(p)):
                    fp = os.path.join(p, f)
                    if os.path.isfile(fp) and is_supported_input(fp):
                        paths.append(fp)
            elif os.path.isfile(p) and is_supported_input(p):
                paths.append(p)
        for p in paths:
            self.add_path(p)
        e.acceptProposedAction()

    def add_path(self, path: str):
        # avoid duplicates
        for i in range(self.count()):
            if self.item(i).data(Qt.UserRole) == path:
                return
        item = QListWidgetItem(os.path.basename(path))
        item.setData(Qt.UserRole, path)
        item.setToolTip(path)
        self.addItem(item)

    def get_paths(self) -> list[str]:
        return [self.item(i).data(Qt.UserRole) for i in range(self.count())]


class InfoDialog(QDialog):
    """Dialog info: banner, versione, crediti, link GitHub + BMC."""

    def __init__(self, parent=None):
        super().__init__(parent)
        from . import __version__, theme
        from .upscaler import status_message
        self.setWindowTitle("Info")
        self.setModal(True)
        img_dir = Path(theme.BG_PATH).parent if theme.BG_PATH else (
            Path(__file__).resolve().parent.parent / "img")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        banner = QLabel()
        banner.setAlignment(Qt.AlignCenter)
        bmp = img_dir / "banner.jpeg"
        if bmp.is_file():
            pix = QPixmap(str(bmp)).scaledToWidth(520, Qt.SmoothTransformation)
            banner.setPixmap(pix)
        lay.addWidget(banner)

        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(20, 10, 20, 14)
        bl.setSpacing(4)

        title = QLabel(f"RenPy ImageForge — v{__version__}")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size:15px;font-weight:bold;")
        bl.addWidget(title)

        for txt in (tr("info_author"), tr("info_license")):
            l = QLabel(txt)
            l.setAlignment(Qt.AlignCenter)
            l.setStyleSheet(f"color:{theme.TEXT_DIM};")
            bl.addWidget(l)

        url = "https://github.com/huchukato/RenPy-ImageForge"
        link = QLabel(f'<a href="{url}" style="color:{theme.TEAL};">{url}</a>')
        link.setAlignment(Qt.AlignCenter)
        link.setOpenExternalLinks(True)
        bl.addWidget(link)

        tech = QLabel(f"Python {platform.python_version()} · {platform.machine()}"
                      f" · {status_message().splitlines()[0]}")
        tech.setAlignment(Qt.AlignCenter)
        tech.setStyleSheet(f"color:{theme.TEXT_DIM};font-size:10px;")
        tech.setWordWrap(True)
        bl.addWidget(tech)

        bmc_file = img_dir / "bmc-button.png"
        if bmc_file.is_file():
            bmc = QLabel()
            bmc.setPixmap(QPixmap(str(bmc_file)).scaledToWidth(
                170, Qt.SmoothTransformation))
            bmc.setAlignment(Qt.AlignCenter)
            bmc.setCursor(Qt.PointingHandCursor)
            bmc.mouseReleaseEvent = lambda _e: QDesktopServices.openUrl(
                QUrl("https://buymeacoffee.com/huchukato"))
            bl.addSpacing(6)
            bl.addWidget(bmc)

        close_btn = QPushButton(tr("close"))
        close_btn.setProperty("flat", True)
        close_btn.clicked.connect(self.accept)
        bl.addSpacing(8)
        bl.addWidget(close_btn, 0, Qt.AlignHCenter)
        lay.addWidget(body)
        self.adjustSize()
        self.setFixedSize(self.size())


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("RenPy ImageForge")
        self.resize(1024, 1024)
        self._worker = None
        self._thread = None
        # Window icon — saltata su macOS: non usata dal sistema e crasha
        # Qt in toCGImage su macOS recenti
        icon_path = Path(__file__).resolve().parent.parent / "img" / "icon.iconset" / "icon_256x256.png"
        if sys.platform != "darwin" and icon_path.is_file():
            self.setWindowIcon(QIcon(str(icon_path)))
        self._build_ui()
        self._build_menu()
        self._refresh_preview()
        self._retranslate_ui()

    # ---- UI ----
    def _build_ui(self):
        central = CentralWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(6, 6, 6, 6)
        outer.setSpacing(6)

        splitter = QSplitter(Qt.Horizontal)

        # Left column: sorgenti + file list
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(4)
        self.input_label = QLabel()
        ll.addWidget(self.input_label)

        # Sorgenti: file / cartella in riga, Ren'Py full-width sotto
        src_row = QHBoxLayout()
        src_row.setSpacing(4)
        self.add_btn = QPushButton()
        self.add_btn.clicked.connect(self._add_files)
        self.addfolder_btn = QPushButton()
        self.addfolder_btn.clicked.connect(self._add_folder)
        src_row.addWidget(self.add_btn)
        src_row.addWidget(self.addfolder_btn)
        ll.addLayout(src_row)
        self.renpy_btn = QPushButton()
        self.renpy_btn.setProperty("primary", True)
        self.renpy_btn.clicked.connect(self._open_renpy)
        ll.addWidget(self.renpy_btn)

        self.file_list = FileListWidget()
        self.file_list.currentRowChanged.connect(self._on_file_selected)
        ll.addWidget(self.file_list, 1)

        # Gestione lista: contatore a sinistra, azioni piccole a destra
        btn_row = QHBoxLayout()
        btn_row.setSpacing(4)
        self.count_label = QLabel("0")
        self.count_label.setStyleSheet("font-size: 11px;")
        btn_row.addWidget(self.count_label)
        btn_row.addStretch()
        self.remove_btn = QPushButton()
        self.remove_btn.setProperty("small", True)
        self.remove_btn.setProperty("flat", True)
        self.remove_btn.clicked.connect(self._remove_selected)
        self.clear_btn = QPushButton()
        self.clear_btn.setProperty("small", True)
        self.clear_btn.setProperty("flat", True)
        self.clear_btn.clicked.connect(self._clear_all)
        btn_row.addWidget(self.remove_btn)
        btn_row.addWidget(self.clear_btn)
        ll.addLayout(btn_row)
        splitter.addWidget(left)

        # Center column: preview + log
        center = QWidget()
        cl = QVBoxLayout(center)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(6)
        self.preview_label = QLabel()
        cl.addWidget(self.preview_label)
        self.preview = CropPreviewWidget()
        cl.addWidget(self.preview, 1)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(160)
        cl.addWidget(self.log)
        splitter.addWidget(center)

        # Right column: settings
        self.settings_panel = SettingsPanel()
        self.settings_panel.changed.connect(self._refresh_preview)
        self.settings_panel.exportzip_btn.clicked.connect(self._export_zip)
        splitter.addWidget(self.settings_panel)

        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        splitter.setStretchFactor(2, 2)
        splitter.setSizes([300, 560, 360])
        outer.addWidget(splitter, 1)

        # Action bar + progress
        action_row = QHBoxLayout()
        self.process_btn = QPushButton()
        self.process_btn.setProperty("primary", True)
        self.process_btn.setMinimumHeight(34)
        self.process_btn.clicked.connect(self._start_processing)
        self.cancel_btn = QPushButton()
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._cancel_processing)

        # Panic button: restore backup
        self.restore_btn = QPushButton()
        self.restore_btn.setProperty("danger", True)
        self.restore_btn.clicked.connect(self._restore_backup)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress_label = QLabel("0 / 0")
        action_row.addWidget(self.process_btn)
        action_row.addWidget(self.cancel_btn)
        action_row.addWidget(self.restore_btn)
        action_row.addWidget(self.progress, 1)
        action_row.addWidget(self.progress_label)
        self.info_btn = QPushButton("ⓘ")
        self.info_btn.setProperty("flat", True)
        self.info_btn.setFixedWidth(30)
        self.info_btn.clicked.connect(self._about)
        action_row.addWidget(self.info_btn)
        outer.addLayout(action_row)

    def _build_menu(self):
        mb = self.menuBar()
        self.file_menu = mb.addMenu("")
        self.a_add = QAction("", self)
        self.a_add.setShortcut("Ctrl+O")
        self.a_add.triggered.connect(self._add_files)
        self.file_menu.addAction(self.a_add)
        self.a_addf = QAction("", self)
        self.a_addf.setShortcut("Ctrl+Shift+O")
        self.a_addf.triggered.connect(self._add_folder)
        self.file_menu.addAction(self.a_addf)
        self.file_menu.addSeparator()
        self.a_renpy = QAction("", self)
        self.a_renpy.setShortcut("Ctrl+R")
        self.a_renpy.triggered.connect(self._open_renpy)
        self.file_menu.addAction(self.a_renpy)
        self.file_menu.addSeparator()
        self.a_clear = QAction("", self)
        self.a_clear.triggered.connect(self._clear_all)
        self.file_menu.addAction(self.a_clear)
        self.file_menu.addSeparator()
        self.a_quit = QAction("", self)
        self.a_quit.setShortcut("Ctrl+Q")
        self.a_quit.triggered.connect(self.close)
        self.file_menu.addAction(self.a_quit)

        # Language menu
        self.lang_menu = mb.addMenu("")
        self._lang_group = QActionGroup(self)
        self._lang_group.setExclusive(True)
        for code, name in LANGUAGES.items():
            a = QAction(name, self, checkable=True)
            a.setChecked(code == get_language())
            a.triggered.connect(lambda checked, c=code: self._change_language(c))
            self._lang_group.addAction(a)
            self.lang_menu.addAction(a)

        self.help_menu = mb.addMenu("")
        self.a_about = QAction("", self)
        self.a_about.triggered.connect(self._about)
        self.help_menu.addAction(self.a_about)

    def _change_language(self, code: str):
        set_language(code)
        self._retranslate_ui()

    def _retranslate_ui(self):
        """Update all translatable strings when language changes."""
        self.input_label.setText(tr("input_images"))
        self.add_btn.setText(tr("add_file"))
        self.addfolder_btn.setText(tr("add_folder"))
        self.renpy_btn.setText(tr("renpy_scan_btn"))
        self.renpy_btn.setToolTip(tr("renpy_btn_tip"))
        self.remove_btn.setText(tr("remove_selected"))
        self.clear_btn.setText(tr("clear"))
        self._update_count()
        self.preview_label.setText(tr("crop_preview"))
        self.process_btn.setText(tr("start_processing"))
        self.cancel_btn.setText(tr("cancel"))
        self.restore_btn.setText(tr("restore_backup"))
        self.restore_btn.setToolTip(tr("restore_backup_tip"))

        # Menu
        self.file_menu.setTitle(tr("menu_file"))
        self.a_add.setText(tr("menu_add_files"))
        self.a_addf.setText(tr("menu_add_folder"))
        self.a_renpy.setText(tr("menu_open_renpy"))
        self.a_clear.setText(tr("menu_clear_list"))
        self.a_quit.setText(tr("menu_quit"))
        self.lang_menu.setTitle(tr("menu_language"))
        self.help_menu.setTitle(tr("menu_help"))
        self.a_about.setText(tr("menu_about"))

        # Status bar
        self.statusBar().showMessage(tr("status_ready"))

        # Settings panel
        self.settings_panel.retranslate_ui()

    # ---- File list ops ----
    def _add_files(self):
        exts = " ".join(f"*{e}" for e in SUPPORTED_INPUT_EXT)
        files, _ = QFileDialog.getOpenFileNames(
            self, tr("select_images"), "", tr("images_filter", exts=exts))
        for f in files:
            self.file_list.add_path(f)
        self._update_count()

    def _add_folder(self):
        d = QFileDialog.getExistingDirectory(self, tr("select_folder"))
        if not d:
            return
        added = 0
        for f in sorted(os.listdir(d)):
            fp = os.path.join(d, f)
            if os.path.isfile(fp) and is_supported_input(fp):
                self.file_list.add_path(fp)
                added += 1
        self._log(tr("added_n_from_folder", n=added, path=d))
        self._update_count()

    def _remove_selected(self):
        for item in self.file_list.selectedItems():
            self.file_list.takeItem(self.file_list.row(item))
        self._update_count()
        self._refresh_preview()

    def _clear_all(self):
        self.file_list.clear()
        self.preview.clear()
        self._update_count()

    def _open_renpy(self):
        dlg = RenpyDialog(self)
        dlg.images_selected.connect(self._on_renpy_images_selected)
        dlg.exec()

    def _on_renpy_images_selected(self, paths: list):
        added = 0
        for p in paths:
            if is_supported_input(p):
                self.file_list.add_path(p)
                added += 1
        self._log(tr("added_n_from_renpy", n=added))
        self._update_count()
        if added > 0:
            self.settings_panel.set_output_mode("inplace")
        if self.file_list.count() > 0:
            self.file_list.setCurrentRow(0)

    def _update_count(self):
        n = self.file_list.count()
        self.count_label.setText(tr("images_count", n=n))
        self.file_list.viewport().update()
        self.progress_label.setText(f"0 / {n}")
        self.progress.setRange(0, max(n, 1))
        self.progress.setValue(0)

    def _on_file_selected(self, row):
        if row < 0:
            self.preview.clear()
            return
        path = self.file_list.item(row).data(Qt.UserRole)
        self.preview.set_image(path)
        self._refresh_preview()

    # ---- Preview ----
    def _refresh_preview(self):
        cs = self.settings_panel.crop_settings()
        us = self.settings_panel.upscale_settings()
        self.preview.update_overlay(
            cs.aspect_ratio, cs.anchor, cs.resize_after,
            upscale_enabled=us.enabled, upscale_scale=us.scale,
        )

    # ---- Logging ----
    def _log(self, msg: str):
        self.log.appendPlainText(msg)

    # ---- Processing ----
    def _start_processing(self):
        paths = self.file_list.get_paths()
        if not paths:
            QMessageBox.information(self, tr("no_images"), tr("no_images_msg"))
            return

        in_place = self.settings_panel.in_place()
        out_dir = self.settings_panel.output_dir()

        if in_place:
            pass
        elif out_dir:
            if not os.path.isdir(out_dir):
                QMessageBox.warning(self, tr("invalid_folder"),
                                    tr("invalid_folder_msg", path=out_dir))
                return

        job = BatchJob(
            inputs=paths,
            output_dir=out_dir,
            crop_settings=self.settings_panel.crop_settings(),
            upscale_settings=self.settings_panel.upscale_settings(),
            suffix=self.settings_panel.suffix(),
            in_place=in_place,
        )

        if in_place:
            self._log(tr("batch_start_inplace", n=len(paths)))
        elif out_dir:
            self._log(tr("batch_start_outdir", n=len(paths), path=out_dir))
        else:
            self._log(tr("batch_start_srcfolder", n=len(paths)))
        if job.upscale_settings.enabled:
            self._log(tr("upscale_info", scale=job.upscale_settings.scale,
                         model=job.upscale_settings.model))

        self._thread = QThread()
        self._worker = BatchWorker(job)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.file_done.connect(self._on_file_done)
        self._worker.log.connect(self._log)
        self._worker.error.connect(lambda m: self._log(tr("log_error", msg=m)))
        self._worker.finished.connect(self._on_finished)
        self._worker.finished.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.finished.connect(self._on_thread_finished)

        self.process_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.progress.setRange(0, len(paths))
        self.progress.setValue(0)
        self._thread.start()

    def _cancel_processing(self):
        if self._worker is not None:
            self._worker.cancel()
            self._log(tr("cancel_requested"))

    def _on_thread_finished(self):
        self._worker = None
        self._thread = None

    # ---- Export ZIP (distribuzione immagini processate) ----
    def _export_zip(self):
        import zipfile

        paths = self.file_list.get_paths()
        if not paths:
            QMessageBox.information(self, tr("no_images"), tr("no_images_msg"))
            return

        # Base relativa: la cartella game/ se le immagini vengono da un
        # gioco Ren'Py, altrimenti il prefisso comune.
        abs_paths = [os.path.abspath(p) for p in paths]
        game_dir = ""
        parts = abs_paths[0].split(os.sep)
        for i, part in enumerate(parts):
            if part == "game":
                candidate = os.sep.join(parts[:i + 1])
                if all(p.startswith(candidate + os.sep) for p in abs_paths):
                    game_dir = candidate
                break
        if game_dir:
            base = game_dir
            game_name = os.path.basename(os.path.dirname(game_dir)) or "game"
            suggested = f"{game_name}-HD.zip"
        else:
            base = os.path.commonpath(abs_paths)
            if os.path.isfile(base):
                base = os.path.dirname(base)
            suggested = "imageforge-export.zip"

        out_path, _ = QFileDialog.getSaveFileName(
            self, tr("exportzip_save"), suggested, "ZIP (*.zip)")
        if not out_path:
            return

        try:
            with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for p in abs_paths:
                    arc = os.path.relpath(p, base)
                    zf.write(p, arc)
            self._log(tr("exportzip_done", n=len(paths), path=out_path))
            QMessageBox.information(
                self, tr("exportzip_done_title"),
                tr("exportzip_done_msg", n=len(paths), path=out_path))
        except Exception as e:
            self._log(tr("restore_error", e=e))
            QMessageBox.critical(self, tr("restore_error_title"),
                                 tr("restore_error_msg", e=e))

    # ---- Restore Backup (panic button) ----
    def _restore_backup(self):
        from PySide6.QtWidgets import QFileDialog
        import zipfile

        file_path, _ = QFileDialog.getOpenFileName(
            self, tr("restore_select"), "", tr("restore_filter"))

        if not file_path:
            folder = QFileDialog.getExistingDirectory(
                self, tr("restore_or_folder"))
            if not folder:
                return
            file_path = folder

        zip_path = None
        if file_path.endswith(".app"):
            candidate = os.path.join(file_path, "Contents", "Resources",
                                     "autorun", "game", "imageforge_backup.zip")
            if os.path.isfile(candidate):
                zip_path = candidate
        elif file_path.endswith("imageforge_backup.zip"):
            zip_path = file_path
        elif os.path.isdir(file_path):
            candidate = os.path.join(file_path, "imageforge_backup.zip")
            if os.path.isfile(candidate):
                zip_path = candidate
            else:
                for root, dirs, files in os.walk(file_path):
                    if "imageforge_backup.zip" in files:
                        zip_path = os.path.join(root, "imageforge_backup.zip")
                        break

        if not zip_path or not os.path.isfile(zip_path):
            QMessageBox.warning(
                self, tr("restore_not_found"),
                tr("restore_not_found_msg", path=file_path))
            return

        extract_dir = os.path.dirname(zip_path)

        reply = QMessageBox.question(
            self, tr("restore_confirm"),
            tr("restore_confirm_msg", zip=zip_path, dest=extract_dir),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply != QMessageBox.Yes:
            return

        self._log(tr("restore_start", path=zip_path))
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = zf.namelist()
                self._log(tr("restore_extracting", n=len(names)))
                zf.extractall(extract_dir)
            self._log(tr("restore_done", n=len(names)))
            QMessageBox.information(
                self, tr("restore_done_title"),
                tr("restore_done_msg", n=len(names), zip=zip_path))
        except Exception as e:
            self._log(tr("restore_error", e=e))
            QMessageBox.critical(self, tr("restore_error_title"),
                                 tr("restore_error_msg", e=e))

    def _on_progress(self, done, total, name):
        self.progress.setRange(0, max(total, 1))
        self.progress.setValue(done)
        self.progress_label.setText(f"{done} / {total}")
        self.statusBar().showMessage(tr("status_processing", name=name, done=done, total=total))

    def _on_file_done(self, result):
        if result.status == "ok":
            w, h = result.final_size
            self._log(tr("log_ok", name=os.path.basename(result.output_path), w=w, h=h))
        else:
            self._log(tr("log_failed", name=os.path.basename(result.input_path), error=result.error))

    def _on_finished(self, results):
        ok = sum(1 for r in results if r.status == "ok")
        fail = len(results) - ok
        self._log(tr("done_ok_fail", ok=ok, fail=fail))
        self.statusBar().showMessage(tr("status_done", ok=ok, fail=fail))
        self.process_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        if fail == 0 and ok > 0:
            if self.settings_panel.in_place():
                msg = tr("done_inplace_msg", ok=ok)
            else:
                msg = tr("done_outdir_msg", ok=ok, path=self.settings_panel.output_dir())
            QMessageBox.information(self, tr("done_title"), msg)
        elif fail > 0:
            QMessageBox.warning(self, tr("done_with_errors"),
                                tr("done_with_errors_msg", ok=ok, fail=fail))

    # ---- About ----
    def _about(self):
        InfoDialog(self).exec()

    def closeEvent(self, e):
        if self._thread and self._thread.isRunning():
            if self._worker:
                self._worker.cancel()
            self._thread.quit()
            self._thread.wait(5000)
        super().closeEvent(e)


def _run_child_script():
    if len(sys.argv) > 2 and sys.argv[1] == "--run-script":
        import runpy
        script = sys.argv[2]
        sys.argv = [script] + sys.argv[3:]
        sys.path.insert(0, str(Path(script).resolve().parent))
        sys.modules["multiprocessing"] = None
        sys.modules["_multiprocessing"] = None
        runpy.run_path(script, run_name="__main__")
        return True
    return False


def _set_macos_dock_icon(icon_path: str):
    """Forza l'icona del Dock: un processo python non bundled eredita
    l'icona generica, il Dock la legge solo dal bundle .app."""
    try:
        import ctypes
        from ctypes.util import find_library
        objc = ctypes.CDLL(find_library("objc"))
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.objc_getClass.argtypes = [ctypes.c_char_p]
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]
        objc.objc_msgSend.restype = ctypes.c_void_p

        def msg(obj, sel_name, *args):
            sel = objc.sel_registerName(sel_name)
            objc.objc_msgSend.argtypes = (
                [ctypes.c_void_p, ctypes.c_void_p] + [ctypes.c_void_p] * len(args))
            return objc.objc_msgSend(obj, sel, *args)

        NSString = objc.objc_getClass(b"NSString")
        objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p]
        ns_path = objc.objc_msgSend(
            NSString, objc.sel_registerName(b"stringWithUTF8String:"),
            os.fsencode(icon_path))

        NSImage = objc.objc_getClass(b"NSImage")
        img = msg(NSImage, b"alloc")
        img = msg(img, b"initWithContentsOfFile:", ns_path)
        if not img:
            return
        NSApplication = objc.objc_getClass(b"NSApplication")
        msg(msg(NSApplication, b"sharedApplication"), b"setApplicationIconImage:", img)
    except Exception:
        pass


def main():
    if _run_child_script():
        sys.exit(0)
    app = QApplication(sys.argv)
    app.setApplicationName("RenPy ImageForge")
    app.setApplicationDisplayName("RenPy ImageForge")
    app.setStyle("Fusion")

    icon_path = Path(__file__).resolve().parent.parent / "img" / "icon.iconset" / "icon_256x256.png"
    if sys.platform == "darwin":
        _set_macos_dock_icon(str(icon_path))
    elif icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))

    # Tema centralizzato (palette dal logo)
    from .theme import apply_theme
    apply_theme(app)

    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
