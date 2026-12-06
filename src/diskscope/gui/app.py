"""PySide6 main window tying the scanner to a simple desktop interface."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..formatting import human_size
from ..scanner import ScanProgress
from ..stats import largest_dirs, largest_files, size_by_extension
from .worker import ScanResult, ScanWorker


class MainWindow(QMainWindow):
    """A window that scans a chosen folder on a background thread and shows results."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("DiskScope")
        self.resize(960, 620)
        self._worker: ScanWorker | None = None

        self._choose_button = QPushButton("Choose folder and scan")
        self._choose_button.clicked.connect(self._choose_folder)
        self._cancel_button = QPushButton("Cancel")
        self._cancel_button.clicked.connect(self._cancel_scan)
        self._cancel_button.setEnabled(False)

        self._status = QLabel("Choose a folder to begin.")
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)
        self._progress.hide()

        self._files_table = self._make_table(["Size", "Path"])
        self._dirs_table = self._make_table(["Size", "Files", "Path"])
        self._ext_table = self._make_table(["Extension", "Size", "Files"])
        self._dupes_table = self._make_table(["Copies", "Each", "Reclaimable", "Example"])

        self._tabs = QTabWidget()
        self._tabs.addTab(self._files_table, "Largest files")
        self._tabs.addTab(self._dirs_table, "Largest directories")
        self._tabs.addTab(self._ext_table, "By extension")
        self._tabs.addTab(self._dupes_table, "Duplicates")

        controls = QHBoxLayout()
        controls.addWidget(self._choose_button)
        controls.addWidget(self._cancel_button)
        controls.addStretch(1)

        layout = QVBoxLayout()
        layout.addLayout(controls)
        layout.addWidget(self._status)
        layout.addWidget(self._progress)
        layout.addWidget(self._tabs)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    @staticmethod
    def _make_table(headers: list[str]) -> QTableWidget:
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setStretchLastSection(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        return table

    def _choose_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select a folder to scan")
        if path:
            self._start_scan(path)

    def _start_scan(self, path: str) -> None:
        self._set_scanning(True)
        self._status.setText(f"Scanning {path} ...")
        worker = ScanWorker(path)
        worker.progressed.connect(self._on_progress)
        worker.finished_ok.connect(self._on_finished)
        worker.failed.connect(self._on_failed)
        worker.cancelled.connect(self._on_cancelled)
        worker.finished.connect(lambda: self._set_scanning(False))
        self._worker = worker
        worker.start()

    def _cancel_scan(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
            self._status.setText("Cancelling ...")

    def _set_scanning(self, scanning: bool) -> None:
        self._choose_button.setEnabled(not scanning)
        self._cancel_button.setEnabled(scanning)
        self._progress.setVisible(scanning)

    def _on_progress(self, progress: ScanProgress) -> None:
        self._status.setText(
            f"Scanning ... {progress.files_seen} files, {human_size(progress.bytes_seen)} so far"
        )

    def _on_finished(self, result: ScanResult) -> None:
        root = result.root
        self._status.setText(
            f"{root.path} - {human_size(root.total_size)} "
            f"across {root.file_count} files in {root.dir_count} directories"
        )
        self._fill(
            self._files_table, [(human_size(f.size), f.path) for f in largest_files(root, 50)]
        )
        self._fill(
            self._dirs_table,
            [(human_size(d.total_size), str(d.file_count), d.path) for d in largest_dirs(root, 50)],
        )
        self._fill(
            self._ext_table,
            [
                (s.extension, human_size(s.total_size), str(s.file_count))
                for s in size_by_extension(root, 50)
            ],
        )
        self._fill(
            self._dupes_table,
            [
                (str(g.count), human_size(g.size), human_size(g.wasted_bytes), g.paths[0])
                for g in result.duplicates
            ],
        )

    def _on_failed(self, message: str) -> None:
        self._status.setText(f"Scan failed: {message}")

    def _on_cancelled(self) -> None:
        self._status.setText("Scan cancelled.")

    @staticmethod
    def _fill(table: QTableWidget, rows: list[tuple[str, ...]]) -> None:
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                table.setItem(r, c, QTableWidgetItem(value))


def run() -> int:
    """Create the application, show the main window and run the event loop."""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
