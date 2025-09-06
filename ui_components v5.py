# =============================================================================
#           برنامج Hyper Nesting - النسخة النهائية المدمجة (v5.0)
#           الملف 2: ui_components.py (صندوق أدوات الواجهة)
# =============================================================================
# الوصف:
# هذا الملف هو "صندوق الأدوات" ويحتوي على جميع فئات الواجهة المساعدة:
# 1. جميع النوافذ الحوارية (استيراد، تصدير، إضافة ألواح، وصلات دقيقة).
# 2. جميع عارضي التقارير (الموجز والمفصل).
# 3. الصفحات المستقلة (الترحيب، التفضيلات).
#
# هذا الملف لا يُشغل مباشرة، بل يتم استيراده بواسطة main_app.py والتبويبات الأخرى.
# =============================================================================

import sys
from datetime import datetime
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, 
                             QVBoxLayout, QPushButton, QLabel, QFrame, QStackedWidget,
                             QListWidget, QTableView, QAbstractItemView, QGroupBox,
                             QHeaderView, QTableWidget, QTableWidgetItem, QFileDialog,
                             QDialog, QDialogButtonBox, QGraphicsView, QGraphicsScene,
                             QComboBox, QCheckBox, QGridLayout, QTextEdit, QSplitter,
                             QLineEdit, QFormLayout, QDoubleSpinBox, QRadioButton,
                             QTreeWidget, QTreeWidgetItem, QSpinBox, QToolBar, QScrollArea)
from PyQt6.QtGui import QStandardItemModel, QStandardItem, QBrush, QColor, QPen, QFont
from PyQt6.QtCore import Qt, QSize
import qtawesome as qta
import random
import json

# =============================================================================
# --- القسم 1: النوافذ الحوارية (Dialogs) & عارضي التقارير (Viewers) ---
# --- (مأخوذة مباشرة من "هيكل.py" الخاص بك) ---
# =============================================================================

# --- 1.1: نافذة الوصلات الدقيقة (Auto Joint Dialog) ---
class AutoJointDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent);self.setWindowTitle("Auto Joint");self.setMinimumWidth(500);main_layout = QVBoxLayout(self)
        description_label = QLabel("This function is used to prevent the pattern from falling in the cutting process.\nThe micro connect place will not be cut.")
        main_layout.addWidget(description_label);grid_layout = QGridLayout();style_group = QGroupBox("Style");style_layout = QVBoxLayout()
        self.by_count_radio = QRadioButton("Joint By Count");self.by_distance_radio = QRadioButton("Joint By Distance");self.by_count_radio.setChecked(True)
        style_layout.addWidget(self.by_count_radio);style_layout.addWidget(self.by_distance_radio);style_group.setLayout(style_layout);grid_layout.addWidget(style_group, 0, 0)
        special_group = QGroupBox("Special");special_layout = QVBoxLayout();self.no_joint_start_check = QCheckBox("No Joint at Start");self.corner_not_mic_check = QCheckBox("Corner is not mic")
        self.no_joint_start_check.setChecked(True);self.corner_not_mic_check.setChecked(True);special_layout.addWidget(self.no_joint_start_check);special_layout.addWidget(self.corner_not_mic_check)
        special_group.setLayout(special_layout);grid_layout.addWidget(special_group, 1, 0);settings_layout = QFormLayout();self.count_spin = QSpinBox();self.count_spin.setValue(4)
        self.length_combo = QComboBox();self.length_combo.addItems(["0.4mm", "0.5mm", "1.0mm", "2.0mm"]);self.apply_to_combo = QComboBox()
        self.apply_to_combo.addItems(["Apply to All Graphics", "Apply to Selected Graphics"]);settings_layout.addRow("Count:", self.count_spin);settings_layout.addRow("Length:", self.length_combo)
        settings_layout.addRow(self.apply_to_combo);grid_layout.addLayout(settings_layout, 0, 1);size_filter_group = QGroupBox("Size filter");size_filter_layout = QFormLayout()
        self.min_size_check = QCheckBox("Min-size:");self.max_size_check = QCheckBox("Max-size:");self.min_size_combo = QComboBox();self.min_size_combo.addItems(["10mm", "20mm", "50mm"])
        self.max_size_combo = QComboBox();self.max_size_combo.addItems(["100mm", "200mm", "500mm"]);size_filter_layout.addRow(self.min_size_check, self.min_size_combo)
        size_filter_layout.addRow(self.max_size_check, self.max_size_combo);size_filter_group.setLayout(size_filter_layout);grid_layout.addWidget(size_filter_group, 1, 1, Qt.AlignmentFlag.AlignTop)
        main_layout.addLayout(grid_layout);button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept);button_box.rejected.connect(self.reject);main_layout.addWidget(button_box)
    def get_settings(self):
        return {'style': 'By Count' if self.by_count_radio.isChecked() else 'By Distance','no_joint_at_start': self.no_joint_start_check.isChecked(),'corner_is_not_mic': self.corner_not_mic_check.isChecked(),'count': self.count_spin.value(),'length': self.length_combo.currentText(),'apply_to': self.apply_to_combo.currentText(),'use_min_filter': self.min_size_check.isChecked(),'min_size': self.min_size_combo.currentText() if self.min_size_check.isChecked() else None,'use_max_filter': self.max_size_check.isChecked(),'max_size': self.max_size_combo.currentText() if self.max_size_check.isChecked() else None}

# --- 1.2: نافذة إضافة الألواح (Add Sheets Dialog) ---
class AddSheetsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent);self.setWindowTitle("Add Sheets");self.setMinimumWidth(400);self.new_sheets_data = [];main_layout = QVBoxLayout(self)
        standard_group = QGroupBox("Choose Standard Sheet Sizes");standard_layout = QVBoxLayout();self.standard_sheets_checkboxes = []
        standard_sizes = ["2500x1250", "3000x1500", "1000x2000"];self.all_sheets_checkbox = QCheckBox("All Sheets");standard_layout.addWidget(self.all_sheets_checkbox)
        for size in standard_sizes: checkbox = QCheckBox(size);self.standard_sheets_checkboxes.append(checkbox);standard_layout.addWidget(checkbox)
        standard_group.setLayout(standard_layout);main_layout.addWidget(standard_group);self.all_sheets_checkbox.stateChanged.connect(self.toggle_all_sheets)
        custom_group = QGroupBox("Add a Custom Sheet Size");custom_layout = QFormLayout();self.length_input = QLineEdit();self.width_input = QLineEdit();self.quantity_input = QLineEdit("1")
        custom_layout.addRow("Length (mm):", self.length_input);custom_layout.addRow("Width (mm):", self.width_input);custom_layout.addRow("Quantity:", self.quantity_input)
        custom_group.setLayout(custom_layout);main_layout.addWidget(custom_group)
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel);button_box.accepted.connect(self.on_submit);button_box.rejected.connect(self.reject);main_layout.addWidget(button_box)
    def toggle_all_sheets(self, state): [cb.setChecked(state == Qt.CheckState.Checked.value) for cb in self.standard_sheets_checkboxes]
    def on_submit(self):
        self.new_sheets_data.clear()
        for checkbox in self.standard_sheets_checkboxes:
            if checkbox.isChecked(): dims = checkbox.text().split('x');self.new_sheets_data.append({'name': f"Standard {checkbox.text()}",'width': float(dims[0]), 'height': float(dims[1]),'quantity': 1, 'priority': 1})
        try:
            length = float(self.length_input.text());width = float(self.width_input.text());quantity = int(self.quantity_input.text())
            if length > 0 and width > 0 and quantity > 0: self.new_sheets_data.append({'name': f"Custom {length}x{width}",'width': length, 'height': width,'quantity': quantity, 'priority': 1})
        except ValueError: pass # تجاهل إذا كانت الحقول المخصصة فارغة أو غير صالحة
        self.accept()
    def get_new_sheets(self): return self.new_sheets_data

# --- 1.3: نافذة مستورد ملفات الكاد (CAD Importer Dialog) ---
# (ملاحظة: هذا هو الهيكل الكامل للنافذة. المنطق الحقيقي للاستيراد موجود في main_app.py وسيتم ربطه به لاحقًا)
class CadImporterDialog(QDialog):
    def __init__(self, filepaths, parent=None):
        super().__init__(parent);self.setWindowTitle("CAD File Importer");self.setMinimumSize(1200, 800);self.all_processed_parts = {};main_layout = QGridLayout(self)
        self.create_file_list_panel(main_layout);self.create_original_preview_panel(main_layout);self.create_imported_preview_panel(main_layout);self.create_layer_assignments_panel(main_layout);self.create_parts_grid_panel(main_layout);self.create_settings_panel(main_layout);self.create_action_buttons(main_layout)
        self.file_list_widget.addItems(filepaths);
        if self.file_list_widget.count() > 0: self.file_list_widget.setCurrentRow(0)
        # TODO: ربط الدالة الحقيقية من main_app.py هنا
        self.file_list_widget.currentItemChanged.connect(self.on_file_selected) 
    def create_file_list_panel(self, layout):
        panel = QFrame();panel_layout = QVBoxLayout(panel);buttons_layout = QHBoxLayout();import_btn = QPushButton(qta.icon("fa5s.plus"), " Import CAD");remove_btn = QPushButton(qta.icon("fa5s.trash-alt"), " Remove Selected");buttons_layout.addWidget(import_btn);buttons_layout.addWidget(remove_btn)
        self.file_list_widget = QListWidget();panel_layout.addLayout(buttons_layout);panel_layout.addWidget(self.file_list_widget);layout.addWidget(panel, 0, 0, 2, 1)
        # TODO: ربط أزرار الإضافة والحذف
    def create_original_preview_panel(self, layout):
        panel = QFrame();panel.setFrameShape(QFrame.Shape.StyledPanel);panel_layout = QVBoxLayout(panel);panel_layout.addWidget(QLabel("Original CAD File"));self.original_scene = QGraphicsScene();self.original_view = QGraphicsView(self.original_scene);panel_layout.addWidget(self.original_view);layout.addWidget(panel, 0, 1)
    def create_imported_preview_panel(self, layout):
        panel = QFrame();panel.setFrameShape(QFrame.Shape.StyledPanel);panel_layout = QVBoxLayout(panel);panel_layout.addWidget(QLabel("Imported Parts"));self.imported_scene = QGraphicsScene();self.imported_view = QGraphicsView(self.imported_scene);panel_layout.addWidget(self.imported_view);layout.addWidget(panel, 0, 2)
    def create_layer_assignments_panel(self, layout):
        panel = QFrame();panel_layout = QVBoxLayout(panel);panel_layout.addWidget(QLabel("Layer/Color Assignments"));self.layers_table = QTableWidget();self.layers_table.setColumnCount(3);self.layers_table.setHorizontalHeaderLabels(["", "Layer/Color", "Assignment"]);self.layers_table.setColumnWidth(0, 30);header = self.layers_table.horizontalHeader();header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch);panel_layout.addWidget(self.layers_table);layout.addWidget(panel, 1, 1)
    def create_parts_grid_panel(self, layout):
        panel = QFrame();panel_layout = QVBoxLayout(panel);panel_layout.addWidget(QLabel("Parts Grid"));self.parts_grid_table = QTableWidget();self.parts_grid_table.setColumnCount(6);self.parts_grid_table.setHorizontalHeaderLabels(["", "Name", "X Dim (mm)", "Y Dim (mm)", "Quantity", "Use"]);header = self.parts_grid_table.horizontalHeader();header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch);panel_layout.addWidget(self.parts_grid_table);layout.addWidget(panel, 1, 2)
    def create_settings_panel(self, layout):
        panel = QFrame();panel_layout = QVBoxLayout(panel);self.status_log = QTextEdit();self.status_log.setReadOnly(True);panel_layout.addWidget(QLabel("Status Log:"));panel_layout.addWidget(self.status_log);layout.addWidget(panel, 2, 0, 1, 2)
    def create_action_buttons(self, layout):
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok);self.button_box.button(QDialogButtonBox.StandardButton.Ok).setText("Submit");self.button_box.accepted.connect(self.on_submit);self.button_box.rejected.connect(self.reject);layout.addWidget(self.button_box, 2, 2)
    
    # --- الدوال الوهمية (سيتم استبدالها بالمنطق الحقيقي) ---
    def on_file_selected(self, current_item, previous_item):
        """دالة وهمية لمحاكاة معالجة الملف."""
        if not current_item: self.clear_all_views();return
        self.simulate_file_processing(current_item.text())
    def simulate_file_processing(self, filename):
        """محاكاة ما يحدث عند تحميل ملف DXF حقيقي."""
        self.clear_all_views(clear_log=False);self.status_log.append(f"--- Loading: {filename} ---");simulated_layers = [{"name": "0 (CONTINUOUS)", "color": "#ffffff"},{"name": "OUTLINE (RED)", "color": "#ff0000"}]
        for layer in simulated_layers:
            row_count = self.layers_table.rowCount();self.layers_table.insertRow(row_count);color_item = QTableWidgetItem();color_item.setBackground(QColor(layer["color"]));self.layers_table.setItem(row_count, 0, color_item)
            self.layers_table.setItem(row_count, 1, QTableWidgetItem(layer["name"]));combo = QComboBox();combo.addItems(["Cut", "Attach", "Ignore"]);self.layers_table.setCellWidget(row_count, 2, combo)
        part_data = {'name': filename.split('.')[0], 'width': float(random.randint(100, 200)),'height': float(random.randint(50, 100)), 'quantity': 1, 'rotation': 90, 'tilt': 0.0, 'mirror': 'Normal', 'priority': 1}
        self.all_processed_parts[filename] = [part_data];self.update_parts_grid([part_data]);self.update_previews(part_data);self.status_log.append("Success - Drawing loaded.")
    def update_parts_grid(self, parts_list):
        self.parts_grid_table.setRowCount(0)
        for part in parts_list:
            row_count = self.parts_grid_table.rowCount();self.parts_grid_table.insertRow(row_count);color_item = QTableWidgetItem();color_item.setBackground(QColor("#ff6347"));self.parts_grid_table.setItem(row_count, 0, color_item)
            self.parts_grid_table.setItem(row_count, 1, QTableWidgetItem(part['name']));self.parts_grid_table.setItem(row_count, 2, QTableWidgetItem(f"{part['width']:.2f}"));self.parts_grid_table.setItem(row_count, 3, QTableWidgetItem(f"{part['height']:.2f}"))
            self.parts_grid_table.setItem(row_count, 4, QTableWidgetItem(str(part['quantity'])));checkbox = QCheckBox();checkbox.setChecked(True);cell_widget = QWidget();chk_layout = QHBoxLayout(cell_widget);chk_layout.addWidget(checkbox);chk_layout.setAlignment(Qt.AlignmentFlag.AlignCenter);self.parts_grid_table.setCellWidget(row_count, 5, cell_widget)
    def update_previews(self, part_data):
        w, h = part_data['width'], part_data['height'];self.original_scene.addRect(0, 0, w, h);self.imported_scene.addRect(0, 0, w, h, QPen(Qt.GlobalColor.black), QBrush(QColor("#ff6347")))
        self.original_view.fitInView(self.original_scene.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio);self.imported_view.fitInView(self.imported_scene.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio)
    def on_submit(self): self.accept()
    def get_imported_parts(self): 
        """تجميع كل الأجزاء المعالجة لإرسالها إلى البرنامج الرئيسي."""
        final_parts = [];[final_parts.extend(parts) for parts in self.all_processed_parts.values()];return final_parts
    def clear_all_views(self, clear_log=True):
        self.original_scene.clear();self.imported_scene.clear();self.layers_table.clearContents();self.layers_table.setRowCount(0);self.parts_grid_table.clearContents();self.parts_grid_table.setRowCount(0)
        if clear_log: self.status_log.clear()

# --- 1.4: نافذة تصدير الكاد (DXF Export Dialog) ---
class DxfExportDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent);self.setWindowTitle("Export Nest");self.setMinimumSize(800, 600)
        main_layout = QGridLayout(self);main_layout.setColumnStretch(0, 1);main_layout.setColumnStretch(1, 2)
        settings_panel = self.create_settings_panel();main_layout.addWidget(settings_panel, 0, 0)
        preview_panel = self.create_preview_panel();main_layout.addWidget(preview_panel, 0, 1)
        self.button_box = QDialogButtonBox();self.export_button = self.button_box.addButton("Export", QDialogButtonBox.ButtonRole.AcceptRole)
        self.button_box.addButton(QDialogButtonBox.StandardButton.Cancel);self.export_button.clicked.connect(self.accept);self.button_box.rejected.connect(self.reject)
        main_layout.addWidget(self.button_box, 1, 0, 1, 2)
    def create_settings_panel(self):
        panel = QFrame();layout = QVBoxLayout(panel);layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self.create_output_parts_group());layout.addWidget(self.create_output_sheets_group());layout.addWidget(self.create_compatibility_group())
        layout.addStretch();return panel
    def create_output_parts_group(self):
        group = QGroupBox("Output Nested Parts");layout = QGridLayout();self.parts_on_single_layer_check = QCheckBox("Parts on Single Layer")
        self.parts_layer_name_input = QLineEdit("NesterParts");self.nest_orientation_check = QCheckBox("Nest Orientation")
        self.orientation_combo = QComboBox();self.orientation_combo.addItems(["0", "90", "180", "270"]);self.add_part_labels_check = QCheckBox("Add Part Labels")
        self.add_nest_stats_check = QCheckBox("Add Nest Statistics");layout.addWidget(self.parts_on_single_layer_check, 0, 0)
        layout.addWidget(self.parts_layer_name_input, 0, 1);layout.addWidget(self.nest_orientation_check, 1, 0);layout.addWidget(self.orientation_combo, 1, 1)
        layout.addWidget(self.add_part_labels_check, 2, 0);layout.addWidget(self.add_nest_stats_check, 3, 0);group.setLayout(layout);return group
    def create_output_sheets_group(self):
        group = QGroupBox("Also Output Sheets?");layout = QVBoxLayout();self.output_sheets_check = QCheckBox("Yes, Output Sheets")
        self.sheet_layer_name_input = QLineEdit("sheet");self.output_single_file_radio = QRadioButton("Output to Single File")
        self.output_multiple_files_radio = QRadioButton("Output to Multiple Files");self.output_multiple_files_radio.setChecked(True)
        sheet_layout = QHBoxLayout();sheet_layout.addWidget(self.output_sheets_check);sheet_layout.addWidget(QLabel("Sheet Layer Name:"));sheet_layout.addWidget(self.sheet_layer_name_input)
        layout.addLayout(sheet_layout);layout.addWidget(self.output_single_file_radio);layout.addWidget(self.output_multiple_files_radio);group.setLayout(layout);return group
    def create_compatibility_group(self):
        group = QGroupBox("Compatibility Options");layout = QFormLayout();self.export_using_combo = QComboBox()
        self.export_using_combo.addItems(["Basic Lines/Arcs", "Polylines"]);self.export_as_blocks_check = QCheckBox("Export Parts as Blocks");self.export_as_blocks_check.setChecked(True)
        self.remove_common_edges_check = QCheckBox("Remove Common Edges");self.outers_direction_combo = QComboBox();self.outers_direction_combo.addItems(["Counter-Clockwise", "Clockwise"])
        self.inners_direction_combo = QComboBox();self.inners_direction_combo.addItems(["Counter-Clockwise", "Clockwise"]);units_layout = QHBoxLayout()
        self.inches_radio = QRadioButton("Inches");self.mm_radio = QRadioButton("Millimeters");self.mm_radio.setChecked(True);units_layout.addWidget(self.inches_radio); units_layout.addWidget(self.mm_radio)
        self.dxf_version_combo = QComboBox();versions = ["AutoCAD 2018", "AutoCAD 2013", "AutoCAD 2010", "AutoCAD 2007", "AutoCAD 2004", "AutoCAD R12"];self.dxf_version_combo.addItems(versions)
        layout.addRow("Export Using:", self.export_using_combo);layout.addRow(self.export_as_blocks_check);layout.addRow(self.remove_common_edges_check)
        layout.addRow("Loop Direction (Outers):", self.outers_direction_combo);layout.addRow("Loop Direction (Inners):", self.inners_direction_combo)
        layout.addRow("Export Units:", units_layout);layout.addRow("Dxf Version:", self.dxf_version_combo);group.setLayout(layout);return group
    def create_preview_panel(self):
        panel = QFrame();layout = QVBoxLayout(panel);layout.addWidget(QLabel("Preview"));self.preview_scene = QGraphicsScene()
        self.preview_view = QGraphicsView(self.preview_scene);self.preview_view.setBackgroundBrush(QBrush(Qt.GlobalColor.black));pen = QPen(Qt.GlobalColor.white)
        # --- Preview وهمي ---
        for i in range(10): self.preview_scene.addRect(20, 20 + i * 50, 400, 40, pen); self.preview_scene.addRect(250, 25 + i * 50, 150, 10, pen)
        layout.addWidget(self.preview_view);preview_controls = QHBoxLayout();self.show_preview_check = QCheckBox("Show Preview");self.show_preview_check.setChecked(True)
        self.show_preview_check.setStyleSheet("color: black;");self.prev_button = QPushButton("<");self.page_label = QLabel("1 of 2");self.next_button = QPushButton(">")
        preview_controls.addWidget(self.show_preview_check);preview_controls.addStretch();preview_controls.addWidget(self.prev_button)
        preview_controls.addWidget(self.page_label);preview_controls.addWidget(self.next_button);layout.addLayout(preview_controls);return panel
    def get_settings(self):
        return {"output_parts": {"single_layer": self.parts_on_single_layer_check.isChecked(),"layer_name": self.parts_layer_name_input.text(),
            "use_orientation": self.nest_orientation_check.isChecked(),"orientation": self.orientation_combo.currentText(),"add_labels": self.add_part_labels_check.isChecked(),
            "add_stats": self.add_nest_stats_check.isChecked(),},"output_sheets": {"enabled": self.output_sheets_check.isChecked(),"layer_name": self.sheet_layer_name_input.text(),
            "file_mode": "single" if self.output_single_file_radio.isChecked() else "multiple",},"compatibility": {"export_using": self.export_using_combo.currentText(),
            "export_as_blocks": self.export_as_blocks_check.isChecked(),"remove_common_edges": self.remove_common_edges_check.isChecked(),
            "outers_direction": self.outers_direction_combo.currentText(),"inners_direction": self.inners_direction_combo.currentText(),
            "units": "mm" if self.mm_radio.isChecked() else "inches","dxf_version": self.dxf_version_combo.currentText(),}}

# --- 1.5: عارض التقرير الموجز (Summary Report Viewer) ---
class SummaryReportViewer(QMainWindow):
    def __init__(self, report_data, parent=None):
        super().__init__(parent);self.setWindowTitle("Report Viewer");self.setGeometry(150, 150, 900, 700)
        toolbar = self.create_toolbar();self.addToolBar(toolbar);scroll_area = QScrollArea();scroll_area.setWidgetResizable(True)
        self.report_widget = QWidget();self.report_layout = QVBoxLayout(self.report_widget);self.report_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.create_header();self.job_summary_frame = self.create_group_frame();self.sheet_req_frame = self.create_group_frame();self.parts_list_frame = self.create_group_frame()
        self.report_layout.addWidget(self.job_summary_frame);self.report_layout.addWidget(self.sheet_req_frame);self.report_layout.addWidget(self.parts_list_frame)
        self.report_layout.addStretch();self.set_report_data(report_data);scroll_area.setWidget(self.report_widget);self.setCentralWidget(scroll_area)
    def create_toolbar(self):
        toolbar = QToolBar("Report Controls");toolbar.setIconSize(QSize(24, 24));toolbar.addAction(qta.icon("fa5s.save", color="blue"), "Save Report")
        toolbar.addAction(qta.icon("fa5s.print", color="blue"), "Print Report");toolbar.addSeparator();toolbar.addAction(qta.icon("fa5s.search-plus", color="blue"), "Zoom In")
        toolbar.addAction(qta.icon("fa5s.search-minus", color="blue"), "Zoom Out");return toolbar
    def create_header(self):
        header_layout = QHBoxLayout();title = QLabel("Summary Report");title.setFont(QFont("Arial", 18, QFont.Weight.Bold));title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        timestamp = QLabel(datetime.now().strftime("%Y/%m/%d %H:%M:%S"));header_layout.addStretch();header_layout.addWidget(title);header_layout.addStretch()
        header_layout.addWidget(timestamp);self.report_layout.addLayout(header_layout);line = QFrame();line.setFrameShape(QFrame.Shape.HLine);line.setFrameShadow(QFrame.Shadow.Sunken)
        self.report_layout.addWidget(line)
    def create_group_frame(self):
        frame = QFrame();frame.setFrameShape(QFrame.Shape.StyledPanel);frame.setLayout(QVBoxLayout());return frame
    def set_report_data(self, data):
        self.populate_job_summary(data.get("job_summary", {}));self.populate_sheet_requirements(data.get("sheet_requirements", []));self.populate_parts_list(data.get("parts_list", []))
    def populate_job_summary(self, summary_data):
        layout = self.job_summary_frame.layout();layout.addWidget(QLabel("<b>Job Summary</b>"));grid = QGridLayout()
        grid.addWidget(QLabel("<b>No. of Nests:</b>"), 0, 0); grid.addWidget(QLabel(str(summary_data.get("nests", 0))), 0, 1)
        grid.addWidget(QLabel("<b>No. of Sheets:</b>"), 1, 0); grid.addWidget(QLabel(str(summary_data.get("sheets", 0))), 1, 1)
        grid.addWidget(QLabel("<b>Parts Nested:</b>"), 2, 0); grid.addWidget(QLabel(summary_data.get("parts_nested", "0 / 0")), 2, 1)
        grid.addWidget(QLabel("<b>Nesting Efficiency:</b>"), 0, 3); grid.addWidget(QLabel(f"{summary_data.get('efficiency', 0):.2f}%"), 0, 4)
        grid.addWidget(QLabel("<b>Sheet Utilization:</b>"), 1, 3); grid.addWidget(QLabel(f"{summary_data.get('utilization', 0):.2f}%"), 1, 4)
        grid.addWidget(QLabel("<b>Extras Nested:</b>"), 2, 3); grid.addWidget(QLabel(str(summary_data.get("extras", 0))), 2, 4)
        grid.addWidget(QLabel("<b>Area (Sheets):</b>"), 0, 5); grid.addWidget(QLabel(f"{summary_data.get('area_sheets', 0):.4f}"), 0, 6)
        grid.addWidget(QLabel("<b>Area (Parts):</b>"), 1, 5); grid.addWidget(QLabel(f"{summary_data.get('area_parts', 0):.4f}"), 1, 6)
        grid.setColumnStretch(2, 1);grid.setColumnStretch(4, 1);layout.addLayout(grid)
    def populate_sheet_requirements(self, sheets_data):
        layout = self.sheet_req_frame.layout();layout.addWidget(QLabel("<b>Sheet Requirements</b>"));table = QTableWidget(len(sheets_data), 5)
        table.setHorizontalHeaderLabels(["Sheet Name", "Qty Needed", "X Dim", "Y Dim", "Area"])
        for row, sheet in enumerate(sheets_data):
            table.setItem(row, 0, QTableWidgetItem(sheet.get("name", "")));table.setItem(row, 1, QTableWidgetItem(str(sheet.get("qty", 0))))
            table.setItem(row, 2, QTableWidgetItem(f"{sheet.get('x_dim', 0):.2f}"));table.setItem(row, 3, QTableWidgetItem(f"{sheet.get('y_dim', 0):.2f}"))
            table.setItem(row, 4, QTableWidgetItem(f"{sheet.get('area', 0):.4f}"))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);table.setFixedHeight(table.verticalHeader().length() + table.horizontalHeader().height());layout.addWidget(table)
    def populate_parts_list(self, parts_data):
        layout = self.parts_list_frame.layout();layout.addWidget(QLabel("<b>Parts List</b>"));table = QTableWidget(len(parts_data), 7)
        headers = ["Nested Part Name", "Nested Qty", "Req Qty", "Diff To Req", "X Dim", "Y Dim", "Area"];table.setHorizontalHeaderLabels(headers)
        for row, part in enumerate(parts_data):
            table.setItem(row, 0, QTableWidgetItem(part.get("name", "")));table.setItem(row, 1, QTableWidgetItem(str(part.get("nested_qty", 0))))
            table.setItem(row, 2, QTableWidgetItem(str(part.get("req_qty", 0))));table.setItem(row, 3, QTableWidgetItem(str(part.get("diff", 0))))
            table.setItem(row, 4, QTableWidgetItem(f"{part.get('x_dim', 0):.2f}"));table.setItem(row, 5, QTableWidgetItem(f"{part.get('y_dim', 0):.2f}"))
            table.setItem(row, 6, QTableWidgetItem(f"{part.get('area', 0):.4f}"))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);table.setFixedHeight(table.verticalHeader().length() + table.horizontalHeader().height() + 5);layout.addWidget(table)

# --- 1.6: عارض التقرير المفصل (Detailed Report Viewer) ---
class DetailedReportViewer(QMainWindow):
    def __init__(self, report_data, parent=None):
        super().__init__(parent);self.setWindowTitle("Report Viewer - Detailed");self.setGeometry(150, 150, 950, 800)
        toolbar = self.create_toolbar();self.addToolBar(toolbar);scroll_area = QScrollArea();scroll_area.setWidgetResizable(True)
        self.report_widget = QWidget();self.report_layout = QVBoxLayout(self.report_widget);self.report_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.set_report_data(report_data);scroll_area.setWidget(self.report_widget);self.setCentralWidget(scroll_area)
    def create_toolbar(self):
        toolbar = QToolBar("Report Controls");toolbar.setIconSize(QSize(20, 20));toolbar.addAction(qta.icon("fa5s.save"), "Save")
        toolbar.addAction(qta.icon("fa5s.print"), "Print");toolbar.addSeparator();toolbar.addWidget(QCheckBox("Part Label"))
        toolbar.addWidget(QCheckBox("ID Number"));toolbar.addWidget(QCheckBox("Show File Path"));return toolbar
    def set_report_data(self, data):
        # البيانات الوهمية من الهيكل الخاص بك
        mock_data = data[0] if data else {}
        header_summary = {
            "nest_no": f"1 of {len(data)}",
            "sheet_name": mock_data.get('layout', [{}])[0].get('name', 'N/A'),
            "quantity": 1,
            "efficiency": mock_data.get('util', 0),
            "utilization": mock_data.get('util', 0) 
        }
        main_preview = {
            "sheet_width": mock_data.get('layout', [{}])[0].get('width', 2500),
            "sheet_height": mock_data.get('layout', [{}])[0].get('height', 1250),
            "placed_parts": [ {'x': 10+i*210, 'y': 10, 'w': 200, 'h': 100} for i in range(5) ] # Preview وهمي
        }
        parts_list = [
            {'name': p['name'], 'width': 100, 'length': 200, 'cut_length': 600, 'area': 20000, 'qty_in_nest': p['quantity'], 'prod_by_nest': p['quantity'], 'total_in_job': p['quantity']}
            for p in mock_data.get('layout', [{}])[0].get('placed_parts', [])
        ]
        footer = {"timestamp": datetime.now().strftime("%Y/%m/%d %H:%M:%S"), "page_num": 1, "total_pages": len(data)}

        self.populate_header(header_summary);self.populate_main_preview(main_preview)
        self.populate_parts_table(parts_list);self.populate_footer(footer)
    
    def populate_header(self, header_data):
        header_widget = QWidget();header_layout = QHBoxLayout(header_widget);header_layout.setContentsMargins(10, 10, 10, 10)
        header_layout.addWidget(QLabel(f"<b>Nest No:</b> {header_data.get('nest_no', 'N/A')}"));header_layout.addWidget(QLabel(f"<b>Sheet:</b> {header_data.get('sheet_name', 'N/A')}"))
        header_layout.addWidget(QLabel(f"<b>Quantity:</b> {header_data.get('quantity', 0)}"));header_layout.addStretch()
        header_layout.addWidget(QLabel(f"<b>Nest Efficiency:</b> {header_data.get('efficiency', 0):.2f}%"));header_layout.addWidget(QLabel(f"<b>Sheet Utilization:</b> {header_data.get('utilization', 0):.2f}%"))
        self.report_layout.addWidget(header_widget)
    def populate_main_preview(self, preview_data):
        preview_frame = QFrame();preview_frame.setFrameShape(QFrame.Shape.StyledPanel);preview_frame.setMinimumHeight(300);layout = QVBoxLayout(preview_frame)
        scene = QGraphicsScene();view = QGraphicsView(scene);sheet_w = preview_data.get('sheet_width', 1000);sheet_h = preview_data.get('sheet_height', 2000)
        scene.addRect(0, 0, sheet_w, sheet_h, QPen(QColor("#cccccc")))
        for part in preview_data.get('placed_parts', []): scene.addRect(part['x'], part['y'], part['w'], part['h'], QPen(Qt.GlobalColor.black), QBrush(QColor("#ffe4e1")))
        layout.addWidget(view);self.report_layout.addWidget(preview_frame); view.fitInView(scene.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio) # تأكد من احتواء المعاينة
    def populate_parts_table(self, parts_data):
        table = QTableWidget(len(parts_data), 10);headers = ["ID", "Preview", "Part Name", "Width", "Length", "Cut Length", "Area", "Qty in Nest", "Prod by Nest", "Total in Job"];table.setHorizontalHeaderLabels(headers)
        for row, part in enumerate(parts_data):
            table.setItem(row, 0, QTableWidgetItem(str(row + 1)));preview_widget = self.create_part_preview_widget(part);table.setCellWidget(row, 1, preview_widget)
            table.setItem(row, 2, QTableWidgetItem(part.get("name", "")));table.setItem(row, 3, QTableWidgetItem(f"{part.get('width', 0):.2f}"))
            table.setItem(row, 4, QTableWidgetItem(f"{part.get('length', 0):.2f}"));table.setItem(row, 5, QTableWidgetItem(f"{part.get('cut_length', 0):.2f}"))
            table.setItem(row, 6, QTableWidgetItem(f"{part.get('area', 0):.5f}"));table.setItem(row, 7, QTableWidgetItem(str(part.get("qty_in_nest", 0))))
            table.setItem(row, 8, QTableWidgetItem(str(part.get("prod_by_nest", 0))));table.setItem(row, 9, QTableWidgetItem(str(part.get("total_in_job", 0))))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents);table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setDefaultSectionSize(60);table.setFixedHeight(table.verticalHeader().length() + table.horizontalHeader().height() + 5);self.report_layout.addWidget(table)
    def create_part_preview_widget(self, part_data):
        scene = QGraphicsScene();view = QGraphicsView(scene);view.setFixedSize(80, 55);view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        w, h = part_data.get('width', 100), part_data.get('length', 50);scene.addRect(0, 0, w, h, QPen(Qt.GlobalColor.black));view.fitInView(scene.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio);return view
    def populate_footer(self, footer_data):
        footer_layout = QHBoxLayout();footer_layout.addWidget(QLabel(footer_data.get("timestamp", "")));footer_layout.addStretch()
        footer_layout.addWidget(QLabel(f"Page {footer_data.get('page_num', 1)} of {footer_data.get('total_pages', 1)}"));self.report_layout.addLayout(footer_layout)


# --- إضافة نافذة إضافة الأشكال (من النسخة v4.4) ---
class AddShapeDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Basic Shape")
        self.layout = QVBoxLayout(self)
        
        self.tabs = QTabWidget()
        self.rect_tab = QWidget()
        self.circle_tab = QWidget()
        
        self.setup_rect_tab()
        self.setup_circle_tab()
        
        self.tabs.addTab(self.rect_tab, "Rectangle")
        self.tabs.addTab(self.circle_tab, "Circle")
        
        self.layout.addWidget(self.tabs)
        
        self.quantity_spin = QSpinBox()
        self.quantity_spin.setMinimum(1)
        self.quantity_spin.setValue(1)
        self.form_layout_qty = QFormLayout()
        self.form_layout_qty.addRow("Quantity:", self.quantity_spin)
        self.layout.addLayout(self.form_layout_qty)

        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.layout.addWidget(self.button_box)

    def setup_rect_tab(self):
        layout = QFormLayout(self.rect_tab)
        self.rect_width_input = QLineEdit("100")
        self.rect_height_input = QLineEdit("50")
        layout.addRow("Width (mm):", self.rect_width_input)
        layout.addRow("Height (mm):", self.rect_height_input)

    def setup_circle_tab(self):
        layout = QFormLayout(self.circle_tab)
        self.circle_radius_input = QLineEdit("50")
        layout.addRow("Radius (mm):", self.circle_radius_input)

    def get_shape_data(self):
        try:
            quantity = self.quantity_spin.value()
            if self.tabs.currentIndex() == 0: # Rectangle
                return {
                    'type': 'Rectangle',
                    'width': float(self.rect_width_input.text()),
                    'height': float(self.rect_height_input.text()),
                    'quantity': quantity
                }
            else: # Circle
                return {
                    'type': 'Circle',
                    'radius': float(self.circle_radius_input.text()),
                    'quantity': quantity
                }
        except ValueError:
            return None # في حالة إدخال نص غير صالح

# =============================================================================
# --- القسم 2: الصفحات الرئيسية (خارج مساحة العمل) ---
# =============================================================================

# --- 2.1: صفحة التفضيلات (PreferencesPage) ---
class PreferencesPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent);main_layout = QVBoxLayout(self);main_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        title = QLabel("Preferences");title.setFont(QFont("Arial", 16, QFont.Weight.Bold));main_layout.addWidget(title)
        units_group = QGroupBox("Units");units_layout = QGridLayout()
        units_layout.addWidget(QLabel("Length Units:"), 0, 0);units_layout.addWidget(QRadioButton("Millimeters"), 0, 1);units_layout.addWidget(QRadioButton("Inches"), 0, 2)
        units_layout.addWidget(QLabel("Area Units:"), 1, 0);units_layout.addWidget(QRadioButton("Meters"), 1, 1);units_layout.addWidget(QRadioButton("Millimeters"), 1, 2)
        units_group.setLayout(units_layout);main_layout.addWidget(units_group)
        nesting_group = QGroupBox("Nesting Settings");nesting_layout = QFormLayout();nesting_layout.addRow("Filler Parts Strategy:", QComboBox());nesting_group.setLayout(nesting_layout);main_layout.addWidget(nesting_group)
        cad_view_group = QGroupBox("CAD View");cad_view_layout = QHBoxLayout();cad_view_layout.addWidget(QRadioButton("Move Work"));cad_view_layout.addWidget(QRadioButton("Move Camera"));cad_view_group.setLayout(cad_view_layout);main_layout.addWidget(cad_view_group)
        main_layout.addWidget(QCheckBox("Run Program with Lower CPU Priority"));main_layout.addStretch()

# --- 2.2: صفحة الترحيب (WelcomePage) ---
class WelcomePage(QWidget):
    def __init__(self, main_controller):
        super().__init__();self.main_controller = main_controller;layout = QVBoxLayout(self);layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel("Hyper Nesting");title.setFont(QFont("Arial", 28, QFont.Weight.Bold));new_button = QPushButton("  New Project")
        new_button.setIcon(qta.icon("fa5s.file-alt", color="blue"));new_button.setIconSize(QSize(24, 24));new_button.setFixedSize(200, 50)
        open_button = QPushButton("  Open Project");open_button.setIcon(qta.icon("fa5s.folder-open", color="green"));open_button.setIconSize(QSize(24, 24));open_button.setFixedSize(200, 50)
        layout.addWidget(title);layout.addWidget(new_button);layout.addWidget(open_button)
        new_button.clicked.connect(self.main_controller.show_nesting_workspace)
        open_button.clicked.connect(self.main_controller.open_project) # <-- ربط زر الفتح بالوظيفة الحقيقية