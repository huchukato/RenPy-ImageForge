"""Settings panel: target resolution, crop, AI upscale, output.

Organizzato come pipeline numerata top-down che rispecchia l'ordine
reale di elaborazione: crop -> upscale AI -> resize finale al target.
"""

from __future__ import annotations

from typing import Tuple

from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QComboBox, QSpinBox, QCheckBox,
    QSlider, QLabel, QPushButton, QGridLayout, QGroupBox, QLineEdit,
    QFileDialog, QHBoxLayout, QButtonGroup, QToolButton, QRadioButton,
)

from ..cropper import CropSettings, Anchor, ASPECT_PRESETS
from ..upscaler import (
    UpscaleSettings, MODELS, MODELS_ONLY_4X, VALID_SCALES, status_message
)
from ..i18n import tr
from .. import theme

TARGET_PRESETS = {
    "1080p": (1920, 1080),
    "1440p": (2560, 1440),
    "4k": (3840, 2160),
}


class AnchorGrid(QWidget):
    """Rettangolo compatto con 9 punti di ancoraggio cliccabili."""

    changed = Signal()

    _POSITIONS = [
        [Anchor.TOP_LEFT, Anchor.TOP, Anchor.TOP_RIGHT],
        [Anchor.LEFT, Anchor.CENTER, Anchor.RIGHT],
        [Anchor.BOTTOM_LEFT, Anchor.BOTTOM, Anchor.BOTTOM_RIGHT],
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(120, 76)
        self._value = Anchor.CENTER
        self.setToolTip("Anchor")

    def value(self) -> Anchor:
        return self._value

    def set_value(self, anchor: Anchor):
        if anchor != self._value:
            self._value = anchor
            self.update()
            self.changed.emit()

    def _point_rects(self):
        """Rettangoli hotspot per i 9 punti, in coordinate widget."""
        from PySide6.QtCore import QRectF
        m_x, m_y = 14, 10
        w, h = self.width() - 2 * m_x, self.height() - 2 * m_y
        rects = {}
        for row in range(3):
            for col in range(3):
                cx = m_x + w * col / 2
                cy = m_y + h * row / 2
                rects[self._POSITIONS[row][col]] = QRectF(cx - 12, cy - 12, 24, 24)
        return rects

    def mousePressEvent(self, e):
        from PySide6.QtCore import QPointF
        pos = QPointF(e.position())
        for anchor, r in self._point_rects().items():
            if r.contains(pos):
                self.set_value(anchor)
                return
        # click fuori dai punti: aggancia al piu' vicino
        best, best_d = None, None
        for anchor, r in self._point_rects().items():
            d = (r.center() - pos).manhattanLength()
            if best_d is None or d < best_d:
                best, best_d = anchor, d
        if best is not None:
            self.set_value(best)

    def paintEvent(self, e):
        from PySide6.QtGui import QPainter, QColor, QPen, QBrush
        from PySide6.QtCore import QRectF
        from .. import theme

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        m_x, m_y = 14, 10
        w, h = self.width() - 2 * m_x, self.height() - 2 * m_y
        rect = QRectF(m_x, m_y, w, h)

        # rettangolo "immagine"
        painter.setPen(QPen(QColor(theme.BORDER), 1))
        painter.setBrush(QBrush(QColor(theme.BASE)))
        painter.drawRoundedRect(rect, 4, 4)

        # terzi, tratteggiati e dim
        pen = QPen(QColor(theme.BORDER), 1)
        pen.setStyle(Qt.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        for i in (1, 2):
            x = m_x + w * i / 3
            painter.drawLine(int(x), int(m_y + 3), int(x), int(m_y + h - 3))
            y = m_y + h * i / 3
            painter.drawLine(int(m_x + 3), int(y), int(m_x + w - 3), int(y))

        # punti di ancoraggio
        dim = not self.isEnabled()
        for anchor, r in self._point_rects().items():
            c = r.center()
            if anchor == self._value:
                col_sel = theme.TEAL_DARK if dim else theme.TEAL
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor(col_sel)))
                painter.drawEllipse(c, 7, 7)
                painter.setPen(QPen(QColor(theme.ON_ACCENT), 1.5))
                painter.setBrush(Qt.NoBrush)
                painter.drawEllipse(c, 3, 3)
            else:
                painter.setPen(Qt.NoPen)
                col = theme.BORDER if dim else theme.TEXT_DIM
                painter.setBrush(QBrush(QColor(col)))
                painter.drawEllipse(c, 4, 4)
        painter.end()

class SettingsPanel(QWidget):
    """Complete settings panel. Emits `changed` on every modification."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()
        self._wire_signals()
        self._on_aspect_changed()
        self._on_upscale_toggled(False)
        self.retranslate_ui()
        self._update_summary()

    # ---- UI ----
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        # --- TARGET resolution ---
        self.target_group = QGroupBox()
        target_layout = QVBoxLayout(self.target_group)

        self._target_group = QButtonGroup(self)
        self._target_group.setExclusive(True)
        self.target_buttons = {}

        # Riga AI: upscale puro senza resize finale
        ai_row = QHBoxLayout()
        ai_row.setSpacing(4)
        self._ai_label = QLabel()
        ai_row.addWidget(self._ai_label)
        for key in ("x2", "x4"):
            b = QPushButton(key)
            b.setCheckable(True)
            b.setProperty("choice", True)
            b.setProperty("target", key)
            self._target_group.addButton(b)
            ai_row.addWidget(b)
            self.target_buttons[key] = b
        ai_row.addStretch()
        target_layout.addLayout(ai_row)

        # Riga fit: bounding box (Ren'Py) + originale/custom
        btn_row = QHBoxLayout()
        btn_row.setSpacing(4)
        self._fit_label = QLabel()
        btn_row.addWidget(self._fit_label)
        for key, label in (("1080p", "1080p"), ("1440p", "1440p"),
                           ("4k", "4K"), ("orig", "Original"), ("custom", "Custom")):
            b = QPushButton(label)
            b.setCheckable(True)
            b.setProperty("choice", True)
            b.setProperty("target", key)
            self._target_group.addButton(b)
            btn_row.addWidget(b)
            self.target_buttons[key] = b
        self.target_buttons["1080p"].setChecked(True)
        target_layout.addLayout(btn_row)

        size_row = QHBoxLayout()
        size_row.setContentsMargins(0, 0, 0, 0)
        self.resize_w = QSpinBox()
        self.resize_w.setRange(1, 32767)
        self.resize_w.setValue(1920)
        self.resize_w.setSpecialValueText("auto")
        self.resize_h = QSpinBox()
        self.resize_h.setRange(1, 32767)
        self.resize_h.setValue(1080)
        self.resize_h.setSpecialValueText("auto")
        size_row.addWidget(self.resize_w)
        size_row.addWidget(QLabel("x"))
        size_row.addWidget(self.resize_h)
        self.resize_lock = QCheckBox()
        self.resize_lock.setChecked(True)
        size_row.addWidget(self.resize_lock)
        size_row.addStretch()
        target_layout.addLayout(size_row)
        self.resize_w.setEnabled(False)
        self.resize_h.setEnabled(False)
        root.addWidget(self.target_group)

        # --- 1. CROP ---
        self.crop_group = QGroupBox()
        crop_layout = QFormLayout(self.crop_group)

        self.aspect_combo = QComboBox()
        self.aspect_combo.addItem("", "none")
        for name in ASPECT_PRESETS:
            self.aspect_combo.addItem(name, name)
        self.aspect_combo.addItem("", "custom")
        self.aspect_combo.setCurrentText("16:9")
        self._aspect_label = QLabel()
        crop_layout.addRow(self._aspect_label, self.aspect_combo)

        self.custom_w = QSpinBox()
        self.custom_w.setRange(1, 9999)
        self.custom_w.setValue(16)
        self.custom_h = QSpinBox()
        self.custom_h.setRange(1, 9999)
        self.custom_h.setValue(9)
        custom_row = QHBoxLayout()
        custom_row.setContentsMargins(0, 0, 0, 0)
        custom_row.addWidget(self.custom_w)
        custom_row.addWidget(QLabel(":"))
        custom_row.addWidget(self.custom_h)
        custom_row.addStretch()
        self.custom_widget = QWidget()
        self.custom_widget.setLayout(custom_row)
        self._custom_label = QLabel()
        crop_layout.addRow(self._custom_label, self.custom_widget)

        self.anchor_grid = AnchorGrid()
        self._anchor_label = QLabel()
        crop_layout.addRow(self._anchor_label, self.anchor_grid)

        root.addWidget(self.crop_group)

        # --- 2. AI UPSCALE ---
        self.up_group = QGroupBox()
        up_layout = QFormLayout(self.up_group)

        self.upscale_check = QCheckBox()
        up_layout.addRow(self.upscale_check)

        self.scale_combo = QComboBox()
        for s in VALID_SCALES:
            self.scale_combo.addItem(f"x{s}", s)
        self._scale_label = QLabel()
        up_layout.addRow(self._scale_label, self.scale_combo)

        self.model_combo = QComboBox()
        for mid in MODELS:
            self.model_combo.addItem(mid, mid)
        self.model_combo.setCurrentIndex(self.model_combo.findData("realesr-animevideov3"))
        self._model_label = QLabel()
        up_layout.addRow(self._model_label, self.model_combo)

        # Advanced (collassabile): tile size, TTA, stato binario
        self.adv_btn = QToolButton()
        self.adv_btn.setCheckable(True)
        self.adv_btn.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.adv_btn.setArrowType(Qt.RightArrow)
        self.adv_btn.setStyleSheet(
            f"QToolButton{{background:transparent;border:none;color:{theme.TEXT_DIM};"
            f"font-size:11px;font-weight:normal;}}")
        up_layout.addRow(self.adv_btn)

        self.adv_widget = QWidget()
        adv_layout = QFormLayout(self.adv_widget)
        adv_layout.setContentsMargins(0, 0, 0, 0)

        self.tile_spin = QSpinBox()
        self.tile_spin.setRange(0, 4096)
        self.tile_spin.setValue(0)
        self.tile_spin.setSpecialValueText("auto")
        self.tile_spin.setToolTip(
            "0 = automatico: il programma sceglie un tile size grande "
            "in base alla dimensione dell'immagine per evitare cuciture."
        )
        self._tile_label = QLabel()
        adv_layout.addRow(self._tile_label, self.tile_spin)

        self.tta_check = QCheckBox()
        adv_layout.addRow(self.tta_check)

        self.upscale_status = QLabel(status_message())
        self.upscale_status.setWordWrap(True)
        self.upscale_status.setStyleSheet(f"color: {theme.TEXT_DIM}; font-size: 10px;")
        adv_layout.addRow(self.upscale_status)

        self.adv_widget.setVisible(False)
        up_layout.addRow(self.adv_widget)

        root.addWidget(self.up_group)

        # --- 3. OUTPUT ---
        self.out_group = QGroupBox()
        out_layout = QVBoxLayout(self.out_group)

        self.inplace_radio = QRadioButton()
        self.folder_radio = QRadioButton()
        self.folder_radio.setChecked(True)
        self._out_mode_group = QButtonGroup(self)
        self._out_mode_group.addButton(self.inplace_radio)
        self._out_mode_group.addButton(self.folder_radio)
        out_layout.addWidget(self.inplace_radio)
        out_layout.addWidget(self.folder_radio)

        # Box in-place: nota backup + export zip
        self.inplace_box = QWidget()
        ip_layout = QVBoxLayout(self.inplace_box)
        ip_layout.setContentsMargins(20, 2, 0, 2)
        ip_layout.setSpacing(4)
        self.backup_label = QLabel()
        self.backup_label.setWordWrap(True)
        self.backup_label.setStyleSheet(f"color:{theme.TEXT_DIM};font-size:10px;")
        ip_layout.addWidget(self.backup_label)
        self.exportzip_btn = QPushButton()
        self.exportzip_btn.setProperty("flat", True)
        ip_layout.addWidget(self.exportzip_btn)
        out_layout.addWidget(self.inplace_box)

        # Box cartella: formato, qualita', suffix, destinazione
        self.folder_box = QWidget()
        fb_layout = QFormLayout(self.folder_box)
        fb_layout.setContentsMargins(20, 2, 0, 2)

        self.format_combo = QComboBox()
        for f in ("webp", "png", "jpg"):
            self.format_combo.addItem(f, f)
        self.format_combo.addItem("", "original")
        self._format_label = QLabel()
        fb_layout.addRow(self._format_label, self.format_combo)

        self.quality_slider = QSlider(Qt.Horizontal)
        self.quality_slider.setRange(1, 100)
        self.quality_slider.setValue(98)
        self.quality_label = QLabel("98")
        qh = QHBoxLayout()
        qh.setContentsMargins(0, 0, 0, 0)
        qh.addWidget(self.quality_slider)
        qh.addWidget(self.quality_label)
        q_widget = QWidget()
        q_widget.setLayout(qh)
        self._quality_label = QLabel()
        fb_layout.addRow(self._quality_label, q_widget)

        self.suffix_edit = QLineEdit()
        self._suffix_label = QLabel()
        fb_layout.addRow(self._suffix_label, self.suffix_edit)

        self.outdir_edit = QLineEdit()
        self.browse_btn = QPushButton()
        self.browse_btn.clicked.connect(self._pick_outdir)
        oh = QHBoxLayout()
        oh.setContentsMargins(0, 0, 0, 0)
        oh.addWidget(self.outdir_edit)
        oh.addWidget(self.browse_btn)
        oh_widget = QWidget()
        oh_widget.setLayout(oh)
        self.outdir_row = oh_widget
        self._dest_label = QLabel()
        fb_layout.addRow(self._dest_label, oh_widget)
        out_layout.addWidget(self.folder_box)

        root.addWidget(self.out_group)

        # --- Pipeline summary ---
        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        self.summary_label.setStyleSheet(
            f"QLabel{{color:{theme.TEAL};font-size:11px;padding:6px;"
            f"background:{theme.BASE};border:1px solid {theme.BORDER};border-radius:4px;}}")
        root.addWidget(self.summary_label)

        self.inplace_box.setVisible(False)
        root.addStretch()

    def retranslate_ui(self):
        """Update all translatable strings."""
        self.target_group.setTitle(tr("target_group"))
        self._ai_label.setText(tr("target_ai_row"))
        self._fit_label.setText(tr("target_fit_row"))
        self.target_buttons["x2"].setToolTip(tr("target_x2_tip"))
        self.target_buttons["x4"].setToolTip(tr("target_x4_tip"))
        self.target_buttons["1080p"].setToolTip(tr("target_1080p_tip"))
        self.target_buttons["1440p"].setToolTip(tr("target_1440p_tip"))
        self.target_buttons["4k"].setToolTip(tr("target_4k_tip"))
        self.target_buttons["orig"].setText(tr("target_orig"))
        self.target_buttons["orig"].setToolTip(tr("target_orig_tip"))
        self.target_buttons["custom"].setText(tr("target_custom"))
        self.target_buttons["custom"].setToolTip(tr("target_custom_tip"))
        self.resize_lock.setText(tr("keep_ratio_lock"))

        self.crop_group.setTitle(tr("step_crop"))
        self.aspect_combo.setItemText(0, tr("aspect_none"))
        self.aspect_combo.setItemText(self.aspect_combo.count() - 1, tr("aspect_custom"))
        self._aspect_label.setText(tr("aspect_ratio"))
        self._custom_label.setText(tr("custom_wh"))
        self._anchor_label.setText(tr("anchor_pos"))

        self.up_group.setTitle(tr("step_upscale"))
        self.upscale_check.setText(tr("enable_upscale"))
        self._scale_label.setText(tr("scale"))
        self._model_label.setText(tr("model"))
        for i in range(self.model_combo.count()):
            mid = self.model_combo.itemData(i)
            tip = tr(f"model_{mid.replace('-', '_')}")
            self.model_combo.setItemData(i, tip, Qt.ToolTipRole)
        self._tile_label.setText(tr("tile_size"))
        self.tta_check.setText(tr("tta"))
        self.adv_btn.setText(tr("advanced"))

        self.out_group.setTitle(tr("step_output"))
        self.inplace_radio.setText(tr("out_inplace"))
        self.inplace_radio.setToolTip(tr("inplace_tip"))
        self.folder_radio.setText(tr("out_folder"))
        self.backup_label.setText(tr("backup_label"))
        self.exportzip_btn.setText(tr("exportzip_btn"))
        self.exportzip_btn.setToolTip(tr("exportzip_tip"))
        self._format_label.setText(tr("format"))
        self.format_combo.setItemText(3, tr("format_original"))
        self._quality_label.setText(tr("quality"))
        self._suffix_label.setText(tr("suffix_name"))
        self.suffix_edit.setPlaceholderText(tr("suffix_placeholder"))
        self.outdir_edit.setPlaceholderText(tr("dest_placeholder"))
        self.browse_btn.setText(tr("browse"))
        self._dest_label.setText(tr("destination"))
        self._update_summary()

    # --- Signals ---
    def _wire_signals(self):
        for key, btn in self.target_buttons.items():
            btn.clicked.connect(lambda _c, k=key: self._on_target_selected(k))
        self.resize_w.valueChanged.connect(self._on_resize_w_changed)
        self.resize_h.valueChanged.connect(self._on_resize_h_changed)
        self.resize_lock.toggled.connect(self.changed)
        self.aspect_combo.currentIndexChanged.connect(self._on_aspect_changed)
        self.custom_w.valueChanged.connect(self.changed)
        self.custom_h.valueChanged.connect(self.changed)
        self.anchor_grid.changed.connect(self.changed)
        self.upscale_check.toggled.connect(self._on_upscale_toggled)
        self.upscale_check.toggled.connect(self.changed)
        self.scale_combo.currentIndexChanged.connect(self._on_scale_changed)
        self.scale_combo.currentIndexChanged.connect(self.changed)
        self.model_combo.currentIndexChanged.connect(self._on_model_changed)
        self.model_combo.currentIndexChanged.connect(self.changed)
        self.tile_spin.valueChanged.connect(self.changed)
        self.tta_check.toggled.connect(self.changed)
        self.adv_btn.toggled.connect(self._on_adv_toggled)
        self.format_combo.currentIndexChanged.connect(self._on_format_changed)
        self.quality_slider.valueChanged.connect(self._on_quality_changed)
        self.suffix_edit.textChanged.connect(self.changed)
        self.outdir_edit.textChanged.connect(self.changed)
        self.inplace_radio.toggled.connect(self._on_output_mode_changed)
        self.changed.connect(self._update_summary)

    # --- Target ---
    def _on_target_selected(self, key):
        if key in ("orig", "x2", "x4"):
            self.resize_w.setEnabled(False)
            self.resize_h.setEnabled(False)
            if key in ("x2", "x4"):
                # upscale puro: niente crop, formato = sorgente
                self.aspect_combo.setCurrentIndex(0)
                idx = self.format_combo.findData("original")
                if idx >= 0:
                    self.format_combo.setCurrentIndex(idx)
                # attiva AI con la scala richiesta
                factor = int(key[1])
                self.upscale_check.setChecked(True)
                idx = self.scale_combo.findData(factor)
                if idx >= 0:
                    self.scale_combo.setCurrentIndex(idx)
            self.changed.emit()
            return
        if key in TARGET_PRESETS:
            if self.aspect_combo.currentData() == "none":
                idx = self.aspect_combo.findData("16:9")
                if idx >= 0:
                    self.aspect_combo.setCurrentIndex(idx)
            w, h = TARGET_PRESETS[key]
            for spin in (self.resize_w, self.resize_h):
                spin.blockSignals(True)
            self.resize_w.setValue(w)
            self.resize_h.setValue(h)
            for spin in (self.resize_w, self.resize_h):
                spin.blockSignals(False)
            self.resize_w.setEnabled(False)
            self.resize_h.setEnabled(False)
        else:
            self.resize_w.setEnabled(True)
            self.resize_h.setEnabled(True)
        self.changed.emit()

    def _on_adv_toggled(self, on):
        self.adv_widget.setVisible(on)
        self.adv_btn.setArrowType(Qt.DownArrow if on else Qt.RightArrow)

    def _on_aspect_changed(self):
        is_custom = self.aspect_combo.currentData() == "custom"
        self.custom_widget.setEnabled(is_custom)
        self.anchor_grid.setEnabled(self.aspect_combo.currentData() != "none")
        self.changed.emit()

    def _on_resize_w_changed(self, val):
        if self.resize_lock.isChecked() and val != 0:
            ar = self.aspect_ratio()
            if ar is not None:
                self.resize_h.blockSignals(True)
                self.resize_h.setValue(int(round(val * ar[1] / ar[0])))
                self.resize_h.blockSignals(False)
        self.changed.emit()

    def _on_resize_h_changed(self, val):
        if self.resize_lock.isChecked() and val != 0:
            ar = self.aspect_ratio()
            if ar is not None:
                self.resize_w.blockSignals(True)
                self.resize_w.setValue(int(round(val * ar[0] / ar[1])))
                self.resize_w.blockSignals(False)
        self.changed.emit()

    def _on_format_changed(self):
        self.quality_slider.setEnabled(
            self.format_combo.currentData() in ("jpg", "webp", "original"))
        self.changed.emit()

    def _on_quality_changed(self, val):
        self.quality_label.setText(str(val))
        self.changed.emit()

    def _on_upscale_toggled(self, on):
        for w in (self.scale_combo, self.model_combo, self.adv_btn):
            w.setEnabled(on)
        self.adv_widget.setVisible(on and self.adv_btn.isChecked())
        self.changed.emit()

    def _on_scale_changed(self):
        # I modelli x4plus richiedono scala 4: se scale cambia a !=4,
        # switchiamo automaticamente su realesr-animevideov3.
        scale = self.scale_combo.currentData()
        model = self.model_combo.currentData()
        if scale != 4 and model in MODELS_ONLY_4X:
            idx = self.model_combo.findData("realesr-animevideov3")
            if idx >= 0:
                self.model_combo.blockSignals(True)
                self.model_combo.setCurrentIndex(idx)
                self.model_combo.blockSignals(False)

    def _on_model_changed(self):
        # Se si seleziona un modello x4plus, forziamo la scala a 4.
        model = self.model_combo.currentData()
        if model in MODELS_ONLY_4X:
            idx = self.scale_combo.findData(4)
            if idx >= 0:
                self.scale_combo.blockSignals(True)
                self.scale_combo.setCurrentIndex(idx)
                self.scale_combo.blockSignals(False)

    def _on_output_mode_changed(self):
        inplace = self.inplace_radio.isChecked()
        self.inplace_box.setVisible(inplace)
        self.folder_box.setVisible(not inplace)
        self.changed.emit()

    def _pick_outdir(self):
        d = QFileDialog.getExistingDirectory(self, tr("select_dest_folder"))
        if d:
            self.outdir_edit.setText(d)

    # --- Pipeline summary ---
    def _target(self) -> str:
        btn = self._target_group.checkedButton()
        return btn.property("target") if btn is not None else "1080p"

    def _update_summary(self):
        ar = self.aspect_ratio()
        if ar is None:
            crop_txt = tr("sum_no_crop")
        else:
            crop_txt = tr("sum_crop", ar=f"{ar[0]}:{ar[1]}")
        parts = [crop_txt]
        if self.upscale_check.isChecked():
            parts.append(tr("sum_upscale", s=self.scale_combo.currentData()))
        if self._target() in ("orig", "x2", "x4"):
            parts.append(tr("sum_orig_size"))
            self.summary_label.setText(" \u2192 ".join(parts))
            return
        w = self.resize_w.value()
        h = self.resize_h.value()
        w_txt = str(w) if w > self.resize_w.minimum() else "auto"
        h_txt = str(h) if h > self.resize_h.minimum() else "auto"
        if self.inplace_radio.isChecked():
            fmt_txt = tr("sum_orig_format")
        elif self.format_combo.currentData() == "original":
            fmt_txt = tr("sum_orig_format")
        else:
            fmt_txt = self.format_combo.currentText()
        parts.append(f"{w_txt}x{h_txt} {fmt_txt}")
        self.summary_label.setText(" \u2192 ".join(parts))

    # --- Public API ---
    def set_output_mode(self, mode: str):
        """Imposta la modalita' output: 'inplace' o 'folder'."""
        if mode == "inplace":
            self.inplace_radio.setChecked(True)
        else:
            self.folder_radio.setChecked(True)

    def in_place(self) -> bool:
        return self.inplace_radio.isChecked()

    def aspect_ratio(self) -> Tuple[int, int] | None:
        data = self.aspect_combo.currentData()
        if data == "none":
            return None
        if data == "custom":
            return (self.custom_w.value(), self.custom_h.value())
        return ASPECT_PRESETS[data]

    def crop_settings(self) -> CropSettings:
        ar = self.aspect_ratio()
        if self._target() in ("orig", "x2", "x4"):
            resize_after = None
        else:
            w = self.resize_w.value()
            h = self.resize_h.value()
            resize_after = (
                w if w != self.resize_w.minimum() else None,
                h if h != self.resize_h.minimum() else None,
            )
        return CropSettings(
            aspect_ratio=ar,
            anchor=self.anchor_grid.value(),
            resize_after=resize_after,
            output_format=self.format_combo.currentData(),
            output_quality=self.quality_slider.value(),
        )

    def upscale_settings(self) -> UpscaleSettings:
        return UpscaleSettings(
            enabled=self.upscale_check.isChecked(),
            scale=self.scale_combo.currentData(),
            model=self.model_combo.currentData(),
            tile_size=self.tile_spin.value(),
            output_format="png",
            tta=self.tta_check.isChecked(),
        )

    def output_dir(self) -> str:
        return self.outdir_edit.text().strip()

    def suffix(self) -> str:
        return self.suffix_edit.text().strip()
