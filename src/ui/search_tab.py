"""Aba de busca global por palavras em todos os canais assinados."""

from __future__ import annotations

from typing import List, Set, Tuple

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.file_utils import format_bytes
from src.telegram_service import GlobalSearchResult
from src.ui.table_utils import enable_cell_copy_menu


class _SortableItem(QTableWidgetItem):
    """QTableWidgetItem que ordena pelo valor real (numérico/data/texto) em vez de string."""

    def __init__(self, text: str, sort_key) -> None:
        super().__init__(text)
        self._sort_key = sort_key

    def __lt__(self, other: QTableWidgetItem) -> bool:
        if isinstance(other, _SortableItem):
            try:
                return self._sort_key < other._sort_key
            except TypeError:
                pass
        return super().__lt__(other)


class SearchTab(QWidget):
    """Permite buscar arquivos por palavras em todos os canais e baixar os escolhidos."""

    search_requested = pyqtSignal(str, int)  # (query, limit_per_channel)
    download_requested = pyqtSignal(list, str)  # (List[GlobalSearchResult], dest_dir)
    dest_dir_changed = pyqtSignal(str)
    stop_requested = pyqtSignal()

    def __init__(self, default_dest_dir: str = "", parent=None) -> None:
        super().__init__(parent)
        self._results: List[GlobalSearchResult] = []
        self._selected_keys: Set[Tuple[int, int]] = set()
        self._updating_table = False
        self._build_ui(default_dest_dir)

    def _build_ui(self, default_dest_dir: str) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # --- Barra de busca ---
        search_group = QGroupBox("Buscar Arquivos em Todos os Canais Assinados")
        search_row = QHBoxLayout(search_group)
        search_row.setSpacing(8)

        search_row.addWidget(QLabel("Palavras:"))
        self.query_combo = QComboBox()
        self.query_combo.setEditable(True)
        self.query_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.query_combo.setMinimumWidth(260)
        line_edit = self.query_combo.lineEdit()
        if line_edit is not None:
            line_edit.setPlaceholderText("Ex: Duna epub  ou  Matrix 1080p")
            line_edit.returnPressed.connect(self._on_search_clicked)
        search_row.addWidget(self.query_combo, 1)

        search_row.addWidget(QLabel("Máx. resultados:"))
        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(10, 500)
        self.limit_spin.setValue(100)
        search_row.addWidget(self.limit_spin)

        self.search_btn = QPushButton("🔍  Buscar")
        self.search_btn.setObjectName("primaryButton")
        self.search_btn.clicked.connect(self._on_search_clicked)
        search_row.addWidget(self.search_btn)

        self.stop_btn = QPushButton("■  Parar")
        self.stop_btn.setObjectName("dangerButton")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_requested.emit)
        search_row.addWidget(self.stop_btn)

        layout.addWidget(search_group)

        # --- Pasta de destino ---
        dest_row = QHBoxLayout()
        dest_row.addWidget(QLabel("Pasta de destino:"))
        self.dest_dir_edit = QLineEdit(default_dest_dir)
        self.dest_dir_edit.setPlaceholderText("Escolha a pasta onde salvar os arquivos baixados...")
        self.dest_dir_edit.editingFinished.connect(
            lambda: self.dest_dir_changed.emit(self.dest_dir_edit.text().strip())
        )
        dest_row.addWidget(self.dest_dir_edit, 1)

        self.browse_btn = QPushButton("Procurar...")
        self.browse_btn.clicked.connect(self._on_browse_dest)
        dest_row.addWidget(self.browse_btn)
        layout.addLayout(dest_row)

        # --- Status e progresso ---
        status_row = QHBoxLayout()
        self.status_label = QLabel("Digite uma ou mais palavras e clique em Buscar.")
        status_row.addWidget(self.status_label, 1)

        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(240)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        status_row.addWidget(self.progress_bar)
        layout.addLayout(status_row)

        # --- Tabela de resultados ---
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["", "Canal", "ID", "Data", "Arquivo", "Ext", "Tamanho"]
        )
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSortingEnabled(True)
        self.table.verticalHeader().setVisible(False)
        self.table.itemChanged.connect(self._on_item_changed)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        enable_cell_copy_menu(self.table)
        layout.addWidget(self.table, 1)

        # --- Ações ---
        actions = QHBoxLayout()
        self.select_all_btn = QPushButton("Selecionar todos")
        self.select_all_btn.clicked.connect(self._select_all)
        actions.addWidget(self.select_all_btn)

        self.clear_btn = QPushButton("Desmarcar todos")
        self.clear_btn.clicked.connect(self._clear_selection)
        actions.addWidget(self.clear_btn)

        actions.addStretch(1)

        self.download_btn = QPushButton("⬇  Baixar selecionados (0)")
        self.download_btn.setObjectName("successButton")
        self.download_btn.setMinimumHeight(34)
        self.download_btn.setEnabled(False)
        self.download_btn.clicked.connect(self._on_download_clicked)
        actions.addWidget(self.download_btn)
        layout.addLayout(actions)

    def set_search_history(self, queries: List[str]) -> None:
        current_text = self.query_combo.currentText()
        self.query_combo.blockSignals(True)
        self.query_combo.clear()
        self.query_combo.addItems(queries)
        self.query_combo.setCurrentText(current_text)
        self.query_combo.blockSignals(False)

    def set_dest_dir(self, path: str) -> None:
        self.dest_dir_edit.setText(path)

    def _on_browse_dest(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, "Selecionar pasta de destino", self.dest_dir_edit.text().strip()
        )
        if folder:
            self.dest_dir_edit.setText(folder)
            self.dest_dir_changed.emit(folder)

    def _on_search_clicked(self) -> None:
        query = self.query_combo.currentText().strip()
        if not query:
            QMessageBox.warning(
                self, "Busca Global", "Digite ao menos uma palavra para buscar."
            )
            return
        self.search_requested.emit(query, self.limit_spin.value())

    def _on_download_clicked(self) -> None:
        dest = self.dest_dir_edit.text().strip()
        if not dest:
            QMessageBox.warning(
                self,
                "Pasta de destino",
                "Escolha a pasta de destino antes de iniciar o download.",
            )
            return
        selected = [
            r
            for r in self._results
            if (r.channel_id, r.message_id) in self._selected_keys
        ]
        if selected:
            self.dest_dir_changed.emit(dest)
            self.download_requested.emit(selected, dest)

    def set_results(self, results: List[GlobalSearchResult]) -> None:
        self._results = list(results)
        self._selected_keys.clear()
        self._render_table()
        self.status_label.setText(
            f"{len(self._results)} arquivo(s) encontrado(s). Marque os que deseja baixar."
        )
        self._update_download_button()

    def _render_table(self) -> None:
        self._updating_table = True
        was_sorting = self.table.isSortingEnabled()
        self.table.setSortingEnabled(False)
        try:
            self.table.setRowCount(len(self._results))
            for row, item in enumerate(self._results):
                key = (item.channel_id, item.message_id)
                cb = _SortableItem("", 1 if key in self._selected_keys else 0)
                cb.setFlags(
                    Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled
                )
                cb.setData(Qt.ItemDataRole.UserRole, key)
                cb.setCheckState(
                    Qt.CheckState.Checked
                    if key in self._selected_keys
                    else Qt.CheckState.Unchecked
                )
                self.table.setItem(row, 0, cb)
                self.table.setItem(
                    row, 1, _SortableItem(item.channel_name, item.channel_name.lower())
                )

                id_item = _SortableItem(str(item.message_id), int(item.message_id))
                id_item.setTextAlignment(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                )
                self.table.setItem(row, 2, id_item)
                self.table.setItem(
                    row, 3, _SortableItem(item.date_local, item.date_iso or "")
                )
                self.table.setItem(
                    row, 4, _SortableItem(item.filename, item.filename.lower())
                )
                self.table.setItem(
                    row, 5, _SortableItem(item.ext, item.ext.lower())
                )

                sz_item = _SortableItem(format_bytes(item.file_size), int(item.file_size))
                sz_item.setTextAlignment(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                )
                self.table.setItem(row, 6, sz_item)
        finally:
            self.table.setSortingEnabled(was_sorting)
            self._updating_table = False

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if self._updating_table or item.column() != 0:
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        if key is None:
            return
        if item.checkState() == Qt.CheckState.Checked:
            self._selected_keys.add(key)
        else:
            self._selected_keys.discard(key)
        self._update_download_button()

    def _select_all(self) -> None:
        self._selected_keys = {(r.channel_id, r.message_id) for r in self._results}
        self._render_table()
        self._update_download_button()

    def _clear_selection(self) -> None:
        self._selected_keys.clear()
        self._render_table()
        self._update_download_button()

    def _update_download_button(self) -> None:
        count = len(self._selected_keys)
        self.download_btn.setText(f"⬇  Baixar selecionados ({count})")
        self.download_btn.setEnabled(count > 0 and self.search_btn.isEnabled())

    def set_busy(self, busy: bool, is_active_tab_task: bool = False) -> None:
        self.search_btn.setEnabled(not busy)
        self.browse_btn.setEnabled(not busy)
        self.select_all_btn.setEnabled(not busy)
        self.clear_btn.setEnabled(not busy)
        self.stop_btn.setEnabled(busy and is_active_tab_task)
        self.download_btn.setEnabled((not busy) and len(self._selected_keys) > 0)
        if busy and is_active_tab_task:
            self.progress_bar.setRange(0, 0)
        elif not busy:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)

    def update_progress(self, current: int, total: int, label: str) -> None:
        if total > 0:
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(current)
        if label:
            self.status_label.setText(label)
