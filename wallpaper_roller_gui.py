#!/usr/bin/env python3
"""Simple desktop GUI for wallpaper-roller."""

import json
import os
import subprocess
import sys
from pathlib import Path


def _ensure_pyqt6() -> None:
    """Re-exec with a Python interpreter that has PyQt6 available.

    Some setups put an interpreter without PyQt6 first on PATH (e.g. a conda
    environment), even though the system Python ships it. Try the obvious
    candidates and hand over to the first one that can import PyQt6.
    """
    if os.environ.get("WALLPAPER_ROLLER_NO_REEXEC") == "1":
        return
    try:
        import PyQt6  # noqa: F401
        return
    except ImportError:
        pass

    current = os.path.realpath(sys.executable)
    candidates = [
        os.environ.get("WALLPAPER_ROLLER_PYTHON"),
        "/usr/bin/python3",
        sys.executable,
        "/usr/local/bin/python3",
        "/usr/bin/python",
    ]
    seen: set[str] = set()
    for candidate in candidates:
        if not candidate:
            continue
        real = os.path.realpath(candidate)
        if real in seen or not os.path.isfile(real):
            continue
        seen.add(real)
        if real == current:
            continue
        probe = subprocess.run(
            [real, "-c", "import PyQt6"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if probe.returncode == 0:
            env = dict(os.environ, WALLPAPER_ROLLER_NO_REEXEC="1")
            os.execve(real, [real, os.path.abspath(__file__), *sys.argv[1:]], env)

    sys.stderr.write(
        "Error: PyQt6 is not installed for any available Python interpreter.\n"
        "Install it with your package manager (e.g. 'sudo pacman -S python-pyqt6')\n"
        "or point WALLPAPER_ROLLER_PYTHON at an interpreter that has it.\n"
    )
    raise SystemExit(1)


_ensure_pyqt6()

from PyQt6.QtCore import QProcess, Qt
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

SCRIPT_DIR = Path(__file__).resolve().parent
ROLLER_SCRIPT = SCRIPT_DIR / "wallpaper-roller.sh"
CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "wallpaper-roller"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "source": "local",  # "local" or "network"
    "local_dir": str(Path.home() / "Pictures" / "Wallpapers"),
    "interval_value": 5,
    "interval_unit": "Minutes",  # "Seconds", "Minutes", "Hours"
}


def load_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            return {**DEFAULT_CONFIG, **data}
        except (json.JSONDecodeError, OSError):
            pass
    return dict(DEFAULT_CONFIG)


def save_config(cfg: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


class WallpaperRollerWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Wallpaper Roller")
        self.setMinimumWidth(520)

        self.config = load_config()
        self.roller_process: QProcess | None = None
        self.once_process: QProcess | None = None

        self._build_ui()
        self._apply_config()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(12)

        # Source group
        source_group = QGroupBox("Wallpaper Source")
        source_layout = QVBoxLayout(source_group)

        self.local_radio = QRadioButton("Local Folder")
        self.network_radio = QRadioButton("Internet (github.com/dharmx/walls)")
        self.source_buttons = QButtonGroup(self)
        self.source_buttons.addButton(self.local_radio)
        self.source_buttons.addButton(self.network_radio)

        local_row = QHBoxLayout()
        self.dir_input = QLineEdit()
        self.browse_btn = QPushButton("Browse...")
        self.browse_btn.clicked.connect(self._browse_dir)
        local_row.addWidget(self.dir_input)
        local_row.addWidget(self.browse_btn)

        network_hint = QLabel(
            "Clones/updates https://github.com/dharmx/walls.git into ~/.cache/wallpaper-roller/walls"
        )
        network_hint.setWordWrap(True)
        network_hint.setStyleSheet("color: gray; font-size: 11px;")

        source_layout.addWidget(self.local_radio)
        source_layout.addLayout(local_row)
        source_layout.addWidget(self.network_radio)
        source_layout.addWidget(network_hint)
        layout.addWidget(source_group)

        self.local_radio.toggled.connect(self._on_source_toggled)

        # Interval group
        interval_group = QGroupBox("Wallpaper Duration")
        interval_layout = QHBoxLayout(interval_group)
        interval_layout.addWidget(QLabel("Change every:"))

        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(1, 86400)

        self.unit_combo = QComboBox()
        self.unit_combo.addItems(["Seconds", "Minutes", "Hours"])

        interval_layout.addWidget(self.interval_spin)
        interval_layout.addWidget(self.unit_combo)
        interval_layout.addStretch()
        layout.addWidget(interval_group)

        # Controls
        controls_row = QHBoxLayout()
        self.start_stop_btn = QPushButton("Start")
        self.start_stop_btn.clicked.connect(self._toggle_roller)

        self.next_btn = QPushButton("Next Wallpaper Now")
        self.next_btn.clicked.connect(self._run_once)

        controls_row.addWidget(self.start_stop_btn)
        controls_row.addWidget(self.next_btn)
        layout.addLayout(controls_row)

        # Status & Log
        self.status_label = QLabel("Status: Stopped")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.status_label)

        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumHeight(160)
        layout.addWidget(self.log_box)

    def _apply_config(self) -> None:
        if self.config.get("source") == "network":
            self.network_radio.setChecked(True)
        else:
            self.local_radio.setChecked(True)
        self.dir_input.setText(self.config.get("local_dir", DEFAULT_CONFIG["local_dir"]))
        self.interval_spin.setValue(int(self.config.get("interval_value", 5)))
        unit = self.config.get("interval_unit", "Minutes")
        idx = self.unit_combo.findText(unit)
        if idx >= 0:
            self.unit_combo.setCurrentIndex(idx)
        self._on_source_toggled()

    def _on_source_toggled(self) -> None:
        is_local = self.local_radio.isChecked()
        self.dir_input.setEnabled(is_local)
        self.browse_btn.setEnabled(is_local)

    def _browse_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "Select Wallpaper Folder", self.dir_input.text() or str(Path.home())
        )
        if chosen:
            self.dir_input.setText(chosen)

    def _interval_seconds(self) -> int:
        val = self.interval_spin.value()
        unit = self.unit_combo.currentText()
        if unit == "Minutes":
            return val * 60
        if unit == "Hours":
            return val * 3600
        return val

    def _save_current_config(self) -> None:
        self.config = {
            "source": "network" if self.network_radio.isChecked() else "local",
            "local_dir": self.dir_input.text().strip() or DEFAULT_CONFIG["local_dir"],
            "interval_value": self.interval_spin.value(),
            "interval_unit": self.unit_combo.currentText(),
        }
        save_config(self.config)

    def _build_args(self, once: bool = False) -> list[str]:
        args: list[str] = []
        if self.network_radio.isChecked():
            args.append("--network")
        else:
            args.extend(
                ["--dir", self.dir_input.text().strip() or DEFAULT_CONFIG["local_dir"]]
            )
        args.extend(["--interval", str(self._interval_seconds())])
        if once:
            args.append("--once")
        return args

    def _append_log(self, text: str) -> None:
        text = text.rstrip()
        if text:
            self.log_box.appendPlainText(text)

    def _toggle_roller(self) -> None:
        if self.roller_process and self.roller_process.state() != QProcess.ProcessState.NotRunning:
            self.roller_process.terminate()
            if not self.roller_process.waitForFinished(2000):
                self.roller_process.kill()
            self.status_label.setText("Status: Stopped")
            self.start_stop_btn.setText("Start")
            self._append_log("Stopped wallpaper-roller.")
            return

        if not ROLLER_SCRIPT.exists():
            QMessageBox.critical(self, "Error", f"Script not found: {ROLLER_SCRIPT}")
            return

        self._save_current_config()
        self.roller_process = QProcess(self)
        self.roller_process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.roller_process.readyReadStandardOutput.connect(
            lambda: self._append_log(
                bytes(self.roller_process.readAllStandardOutput()).decode("utf-8", errors="replace")
            )
        )
        self.roller_process.finished.connect(self._on_roller_finished)
        self.roller_process.start(str(ROLLER_SCRIPT), self._build_args(once=False))

        self.status_label.setText("Status: Running")
        self.start_stop_btn.setText("Stop")

    def _on_roller_finished(self) -> None:
        self.status_label.setText("Status: Stopped")
        self.start_stop_btn.setText("Start")

    def _run_once(self) -> None:
        if not ROLLER_SCRIPT.exists():
            QMessageBox.critical(self, "Error", f"Script not found: {ROLLER_SCRIPT}")
            return
        self._save_current_config()
        self.next_btn.setEnabled(False)
        self.once_process = QProcess(self)
        self.once_process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.once_process.readyReadStandardOutput.connect(
            lambda: self._append_log(
                bytes(self.once_process.readAllStandardOutput()).decode("utf-8", errors="replace")
            )
        )
        self.once_process.finished.connect(lambda: self.next_btn.setEnabled(True))
        self.once_process.start(str(ROLLER_SCRIPT), self._build_args(once=True))

    def closeEvent(self, event) -> None:
        self._save_current_config()
        if self.roller_process and self.roller_process.state() != QProcess.ProcessState.NotRunning:
            self.roller_process.terminate()
            self.roller_process.waitForFinished(1500)
        super().closeEvent(event)


def main() -> int:
    app = QApplication(sys.argv)
    win = WallpaperRollerWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
