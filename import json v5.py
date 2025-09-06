import json
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QTableWidget, QTableWidgetItem, QHeaderView,
    QLabel, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt
import qtawesome as qta

class PartsTab(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Buttons layout
        buttons_layout = QHBoxLayout()
        
        self.import_btn = QPushButton("Import DXF")
        self.import_btn.setIcon(qta.icon('fa5s.file-import'))
        self.import_btn.clicked.connect(self.import_parts)
        
        self.add_shape_btn = QPushButton("Add Shape")
        self.add_shape_btn.setIcon(qta.icon('fa5s.shapes'))
        self.add_shape_btn.clicked.connect(self.add_shape)
        
        self.remove_btn = QPushButton("Remove Selected")
        self.remove_btn.setIcon(qta.icon('fa5s.trash'))
        self.remove_btn.clicked.connect(self.remove_selected)
        
        buttons_layout.addWidget(self.import_btn)
        buttons_layout.addWidget(self.add_shape_btn)
        buttons_layout.addWidget(self.remove_btn)
        buttons_layout.addStretch()
        
        layout.addLayout(buttons_layout)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(['Name', 'Type', 'Quantity', 'Rotation'])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)
        
        # Totals
        totals_layout = QHBoxLayout()
        self.total_parts_label = QLabel("Total Parts: 0")
        self.total_quantity_label = QLabel("Total Quantity: 0")
        totals_layout.addWidget(self.total_parts_label)
        totals_layout.addWidget(self.total_quantity_label)
        layout.addLayout(totals_layout)

    def import_parts(self):
        filepaths, _ = QFileDialog.getOpenFileNames(
            self, "Import DXF Files", "", "DXF Files (*.dxf)")
        if filepaths:
            self.main_window.import_parts_from_files(filepaths)

    def add_shape(self):
        dialog = AddShapeDialog(self)
        if dialog.exec():
            self.main_window.add_shape(dialog.get_data())

    def remove_selected(self):
        indices = [item.row() for item in self.table.selectedItems()]
        if indices:
            reply = QMessageBox.question(self, 'Confirm Deletion',
                                     f"Are you sure you want to remove {len(set(indices))} part(s)?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self.main_window.remove_parts_by_indices(list(set(indices)))

    def update_table_view(self):
        self.table.setRowCount(0)
        for i, part in enumerate(self.main_window.get_parts()):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(part.name))
            self.table.setItem(i, 1, QTableWidgetItem(part.op_type))
            self.table.setItem(i, 2, QTableWidgetItem(str(part.quantity)))
            self.table.setItem(i, 3, QTableWidgetItem(str(part.rotation)))
        self.update_totals_labels()

    def update_totals_labels(self):
        parts = self.main_window.get_parts()
        total_parts = len(parts)
        total_quantity = sum(p.quantity for p in parts)
        self.total_parts_label.setText(f"Total Parts: {total_parts}")
        self.total_quantity_label.setText(f"Total Quantity: {total_quantity}")

    def clear_selection_and_preview(self):
        self.table.clearSelection()
