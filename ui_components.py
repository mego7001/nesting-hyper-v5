# =============================================================================
#           برنامج Hyper Nesting - (الملف 2: ui_components.py)
#           (v6.0 - Refactored - مصحح بالكامل)
# =============================================================================
# الوصف:
# 1. تم إضافة "بلوك الاستيراد الرئيسي" لإصلاح كل أخطاء NameError.
# 2. (الأهم) تم إعادة كتابة CadImporterDialog بالكامل ليعمل بالمنطق الحقيقي
#    الموجود في main_app.py (تنفيذاً لخطة إعادة الهيكلة).
# =============================================================================

import sys
from datetime import datetime
import random
import json
import qtawesome as qta
import os
from typing import List
import ezdxf # مطلوب للمعاينة الحقيقية

# =============================================================================
# --- (جديد) بلوك الاستيراد الرئيسي (يصلح كل أخطاء NameError) ---
# =============================================================================
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, 
    QLabel, QFrame, QStackedWidget, QTabWidget, QListWidget, QTableView, 
    QAbstractItemView, QGroupBox, QHeaderView, QTableWidget, QTableWidgetItem, 
    QFileDialog, QDialog, QDialogButtonBox, QGraphicsView, QGraphicsScene, 
    QComboBox, QCheckBox, QGridLayout, QTextEdit, QSplitter, QLineEdit, 
    QFormLayout, QDoubleSpinBox, QRadioButton, QTreeWidget, QTreeWidgetItem, 
    QSpinBox, QToolBar, QScrollArea, QToolButton, QMenu, QInputDialog, QMessageBox,
    QGraphicsPathItem  # <-- إضافة مهمة للمعاينة الحقيقية
)
from PyQt6.QtGui import (
    QStandardItemModel, QStandardItem, QBrush, QColor, QPen, QFont, QPolygonF, QAction
)
from PyQt6.QtCore import Qt, QSize, QPointF, pyqtSignal, QObject, QRunnable, QThreadPool
# --- نهاية البلوك ---


# =============================================================================
# --- القسم 1: النوافذ الحوارية (Dialogs) & عارضي التقارير (Viewers) ---
# =============================================================================

# --- 1.1: نافذة الوصلات الدقيقة (Auto Joint Dialog) ---
# (بدون تغيير)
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
# (بدون تغيير)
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
        except ValueError: pass 
        self.accept()
    def get_new_sheets(self): return self.new_sheets_data

# =============================================================================
# --- 1.3: (جديد كلياً) نافذة مستورد ملفات الكاد (CAD Importer Dialog) ---
# (تمت إعادة كتابته بالكامل ليعمل بالمنطق الحقيقي v6.0)
# =============================================================================
class CadImporterDialog(QDialog):
    def __init__(self, filepaths, main_controller, parent=None):
        """
        تم تعديل البنّاء (constructor) ليستقبل المتحكم الرئيسي (main_controller)
        لكي يتمكن من استدعاء دالة التحليل "analyze_dxf_file".
        """
        super().__init__(parent)
        self.setWindowTitle("CAD File Importer (Real Engine)")
        self.setMinimumSize(1200, 800)
        self.main_controller = main_controller  # <-- مرجع للمتحكم الرئيسي
        self.current_file_data = {}             # <-- لتخزين بيانات الملف المحدد حالياً (الحقيقية)
        
        main_layout = QGridLayout(self)
        self.create_file_list_panel(main_layout)
        self.create_original_preview_panel(main_layout)
        self.create_imported_preview_panel(main_layout)
        self.create_layer_assignments_panel(main_layout)
        self.create_parts_grid_panel(main_layout)
        self.create_settings_panel(main_layout)
        self.create_action_buttons(main_layout)
        
        self.file_list_widget.addItems(filepaths)
        self.file_list_widget.currentItemChanged.connect(self.on_file_selected_real) # <-- ربط بالدالة الحقيقية
        
        # تحميل الملف الأول تلقائياً
        if self.file_list_widget.count() > 0:
            self.file_list_widget.setCurrentRow(0)

    # --- دوال بناء الواجهة (كما هي من الهيكل) ---
    def create_file_list_panel(self, layout):
        panel = QFrame();panel_layout = QVBoxLayout(panel);buttons_layout = QHBoxLayout()
        # --- (تم الإصلاح) ربط الأزرار بالوظائف الجديدة ---
        import_btn = QPushButton(qta.icon("fa5s.plus"), " Import CAD");remove_btn = QPushButton(qta.icon("fa5s.trash-alt"), " Remove Selected")
        import_btn.clicked.connect(self.add_more_files)
        remove_btn.clicked.connect(self.remove_selected_file)
        buttons_layout.addWidget(import_btn);buttons_layout.addWidget(remove_btn)
        self.file_list_widget = QListWidget();panel_layout.addLayout(buttons_layout);panel_layout.addWidget(self.file_list_widget);layout.addWidget(panel, 0, 0, 2, 1)
    def create_original_preview_panel(self, layout):
        panel = QFrame();panel.setFrameShape(QFrame.Shape.StyledPanel);panel_layout = QVBoxLayout(panel);panel_layout.addWidget(QLabel("Original CAD File (Raw View)"));self.original_scene = QGraphicsScene();self.original_view = QGraphicsView(self.original_scene);self.original_view.setBackgroundBrush(QBrush(QColor("black")));panel_layout.addWidget(self.original_view);layout.addWidget(panel, 0, 1)
    def create_imported_preview_panel(self, layout):
        panel = QFrame();panel.setFrameShape(QFrame.Shape.StyledPanel);panel_layout = QVBoxLayout(panel);panel_layout.addWidget(QLabel("Imported Parts (Processed View)"));self.imported_scene = QGraphicsScene();self.imported_view = QGraphicsView(self.imported_scene);panel_layout.addWidget(self.imported_view);layout.addWidget(panel, 0, 2)
    def create_layer_assignments_panel(self, layout):
        panel = QFrame();panel_layout = QVBoxLayout(panel);panel_layout.addWidget(QLabel("Layer/Color Assignments"));self.layers_table = QTableWidget();self.layers_table.setColumnCount(3);self.layers_table.setHorizontalHeaderLabels(["", "Layer/Color", "Assignment"]);self.layers_table.setColumnWidth(0, 30);header = self.layers_table.horizontalHeader();header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch);panel_layout.addWidget(self.layers_table);layout.addWidget(panel, 1, 1)
    def create_parts_grid_panel(self, layout):
        panel = QFrame();panel_layout = QVBoxLayout(panel);panel_layout.addWidget(QLabel("Parts Grid (Found Parts)"));self.parts_grid_table = QTableWidget();self.parts_grid_table.setColumnCount(6);self.parts_grid_table.setHorizontalHeaderLabels(["", "Name", "X Dim (mm)", "Y Dim (mm)", "Quantity", "Use"]);header = self.parts_grid_table.horizontalHeader();header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch);panel_layout.addWidget(self.parts_grid_table);layout.addWidget(panel, 1, 2)
    def create_settings_panel(self, layout):
        panel = QFrame();panel_layout = QVBoxLayout(panel);self.status_log = QTextEdit();self.status_log.setReadOnly(True);panel_layout.addWidget(QLabel("Status Log:"));panel_layout.addWidget(self.status_log);layout.addWidget(panel, 2, 0, 1, 2)
    def create_action_buttons(self, layout):
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok);self.button_box.button(QDialogButtonBox.StandardButton.Ok).setText("Submit");self.button_box.accepted.connect(self.on_submit);self.button_box.rejected.connect(self.reject);layout.addWidget(self.button_box, 2, 2)

    # --- (جديد) دوال الربط للأزرار العلوية ---
    def add_more_files(self):
        """يفتح نافذة لاختيار ملفات إضافية وإضافتها للقائمة."""
        filepaths, _ = QFileDialog.getOpenFileNames(self, "Import More DXF/DWG Files", "", "CAD Files (*.dxf *.dwg)")
        if filepaths:
            self.file_list_widget.addItems(filepaths)

    def remove_selected_file(self):
        """يزيل الملف المحدد حالياً من القائمة بعد التأكيد."""
        current_item = self.file_list_widget.currentItem()
        if not current_item:
            QMessageBox.warning(self, "No Selection", "Please select a file from the list to remove.")
            return

        reply = QMessageBox.question(self, "Confirm Removal", f"Are you sure you want to remove '{current_item.text()}' from the list?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            row = self.file_list_widget.row(current_item)
            self.file_list_widget.takeItem(row)

    # --- (جديد) الدوال الحقيقية للمعالجة والعرض ---

    def on_file_selected_real(self, current_item, previous_item):
        """(منطق حقيقي) يتم استدعاؤها عند اختيار ملف من القائمة."""
        if not current_item:
            self.clear_all_views()
            return
            
        filepath = current_item.text()
        self.clear_all_views(clear_log=False)
        self.status_log.append(f"--- Analyzing: {os.path.basename(filepath)} ---")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        
        # استدعاء دالة التحليل الحقيقية من main_app
        self.current_file_data = self.main_controller.analyze_dxf_file(filepath)
        
        QApplication.restoreOverrideCursor()

        if self.current_file_data.get("error"):
            self.status_log.append(f"Error: {self.current_file_data['error']}")
            QMessageBox.critical(self, "Import Error", f"Failed to analyze file: {os.path.basename(filepath)}\n\nError: {self.current_file_data['error']}")
            return

        self.status_log.append("Success - File analyzed.")
        self.populate_layers_table(self.current_file_data.get("layers", {}))
        self.populate_parts_grid(self.current_file_data.get("processed_parts", []))
        self.update_real_previews(
            self.current_file_data.get("raw_geometries", []),
            self.current_file_data.get("processed_parts", [])
        )

    def populate_layers_table(self, layers_data):
        """(منطق حقيقي) ملء جدول الطبقات بالبيانات الحقيقية."""
        self.layers_table.setRowCount(0)
        for name, data in layers_data.items():
            if not data["entities"]: continue # تجاهل الطبقات الفارغة
            
            row_count = self.layers_table.rowCount()
            self.layers_table.insertRow(row_count)
            color_item = QTableWidgetItem()
            rgb = data['color'] if data['color'] else (255,255,255) # الافتراضي أبيض
            color_item.setBackground(QColor(rgb[0], rgb[1], rgb[2]))
            self.layers_table.setItem(row_count, 0, color_item)
            
            self.layers_table.setItem(row_count, 1, QTableWidgetItem(f"{name} ({len(data['entities'])} entities)"))
            combo = QComboBox()
            combo.addItems(["Cut", "Attach", "Ignore"])
            # (منطق بسيط لتخمين الاختيار)
            if "DIM" in name.upper() or "TEXT" in name.upper() or "DEF" in name.upper():
                combo.setCurrentText("Ignore")
            else:
                combo.setCurrentText("Cut")
            self.layers_table.setCellWidget(row_count, 2, combo)

    def populate_parts_grid(self, parts_list):
        """(منطق حقيقي) ملء جدول الأجزاء بالبيانات الحقيقية."""
        self.parts_grid_table.setRowCount(0)
        for part in parts_list:
            bounds = part.geometry.bounds
            width = bounds[2] - bounds[0]
            height = bounds[3] - bounds[1]
            
            row_count = self.parts_grid_table.rowCount()
            self.parts_grid_table.insertRow(row_count)
            color_item = QTableWidgetItem()
            color_item.setBackground(QColor("#ff6347")) # لون الطماطم
            self.parts_grid_table.setItem(row_count, 0, color_item)
            
            self.parts_grid_table.setItem(row_count, 1, QTableWidgetItem(part.name))
            self.parts_grid_table.setItem(row_count, 2, QTableWidgetItem(f"{width:.2f}"))
            self.parts_grid_table.setItem(row_count, 3, QTableWidgetItem(f"{height:.2f}"))
            self.parts_grid_table.setItem(row_count, 4, QTableWidgetItem(str(part.quantity)))
            
            checkbox = QCheckBox(); checkbox.setChecked(True)
            cell_widget = QWidget(); chk_layout = QHBoxLayout(cell_widget)
            chk_layout.addWidget(checkbox); chk_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chk_layout.setContentsMargins(0,0,0,0)
            self.parts_grid_table.setCellWidget(row_count, 5, cell_widget)

    def update_real_previews(self, raw_entities, processed_parts):
        """(منطق حقيقي) عرض المعاينات الحقيقية."""
        self.original_scene.clear()
        self.imported_scene.clear()

        # 1. عرض المعاينة الأصلية (Raw Geometries)
        for entity in raw_entities:
            try:
                # --- (تم الإصلاح مرة أخرى) استخدام الطريقة الصحيحة لرسم مسارات ezdxf ---
                # المشكلة: كائن ezdxf.path.Path لا يحتوي على دالة 'vertices'.
                # الحل: استخدام دالة 'flattening' لتحويل المنحنيات إلى سلسلة من النقاط.
                path = ezdxf.path.make_path(entity)
                points = [QPointF(v.x, v.y) for v in path.flattening(distance=0.1)]
                if len(points) > 1:
                    q_poly = QPolygonF(points)
                    # --- (تم الإصلاح النهائي) تصحيح اسم الدالة ---
                    # المشكلة: لا توجد دالة اسمها 'addPolyline'. الاسم الصحيح هو 'addPolygon'.
                    self.original_scene.addPolygon(q_poly, QPen(QColor(Qt.GlobalColor.white), 0))
            except Exception as e:
                self.status_log.append(f"Warning: Skipping an entity in raw preview. Reason: {e}")

        # 2. عرض معاينة الأجزاء المعالجة (Shapely)
        part_pen = QPen(Qt.GlobalColor.black)
        part_brush = QBrush(QColor("#ff6347")) # لون الطماطم
        hole_brush = QBrush(QColor("#FFFFFF")) # أبيض للثقوب
        
        for part in processed_parts:
            try:
                if part.geometry.geom_type == 'Polygon':
                    q_poly_ext = QPolygonF([QPointF(x, y) for x, y in part.geometry.exterior.coords])
                    self.imported_scene.addPolygon(q_poly_ext, part_pen, part_brush)
                    for interior in part.geometry.interiors:
                        q_poly_int = QPolygonF([QPointF(x, y) for x, y in interior.coords])
                        self.imported_scene.addPolygon(q_poly_int, part_pen, hole_brush)
                elif part.geometry.geom_type == 'LineString':
                     q_line = QPolygonF([QPointF(x, y) for x, y in part.geometry.coords])
                     self.imported_scene.addPolyline(q_line, part_pen)
            except Exception as e:
                 print(f"Skipping part in preview: {e}")

        imported_rect = self.imported_scene.itemsBoundingRect()
        if imported_rect.isValid():
            # إضافة هامش 10%
            imported_rect.adjust(-imported_rect.width() * 0.1, -imported_rect.height() * 0.1, 
                                 imported_rect.width() * 0.1, imported_rect.height() * 0.1)
            self.imported_view.fitInView(imported_rect, Qt.AspectRatioMode.KeepAspectRatio)

        # --- (تم الإصلاح) ضبط عرض المعاينة الأصلية الخام ---
        original_rect = self.original_scene.itemsBoundingRect()
        if original_rect.isValid():
            self.original_view.fitInView(original_rect, Qt.AspectRatioMode.KeepAspectRatio)

    def on_submit(self):
        """
        (تم التعديل)
        عند الضغط على "Submit"، يتم تجميع الأجزاء المختارة من كل الملفات.
        """
        self.all_final_parts = []
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for i in range(self.file_list_widget.count()):
                item = self.file_list_widget.item(i)
                filepath = item.text()
                self.status_log.append(f"--- Processing for submission: {os.path.basename(filepath)} ---")
                
                # تحليل الملف (أو استخدام البيانات المخزنة مؤقتاً إذا أردنا تحسين الأداء)
                analysis_result = self.main_controller.analyze_dxf_file(filepath)
                if analysis_result.get("error"):
                    self.status_log.append(f"Skipping due to error: {analysis_result['error']}")
                    continue

                # ملء جدول الأجزاء (بشكل غير مرئي) للحصول على اختيارات المستخدم
                self.populate_parts_grid(analysis_result.get("processed_parts", []))
                
                # تجميع الأجزاء المختارة من الجدول الحالي
                parts_from_this_file = self.get_final_parts_from_grid(analysis_result.get("processed_parts", []))
                self.all_final_parts.extend(parts_from_this_file)
                self.status_log.append(f"Collected {len(parts_from_this_file)} part(s) from this file.")
        finally:
            QApplication.restoreOverrideCursor()

        self.accept()

    def get_final_parts(self) -> List: # هذه الدالة ستُستدعى من الخارج
        return getattr(self, 'all_final_parts', [])

    def get_final_parts_from_grid(self, all_parts_from_file: List) -> List:
        """
        (جديد) يقرأ جدول الأجزاء الحالي ويجمع الأجزاء التي تم تحديدها فقط.
        """
        final_parts = []
        for row in range(self.parts_grid_table.rowCount()):
            checkbox = self.parts_grid_table.cellWidget(row, 5).findChild(QCheckBox)
            if checkbox and checkbox.isChecked() and row < len(all_parts_from_file):
                part_to_add = all_parts_from_file[row]
                try: # تحديث الكمية من الجدول
                    part_to_add.quantity = int(self.parts_grid_table.item(row, 4).text())
                except (ValueError, AttributeError):
                    part_to_add.quantity = 1
                final_parts.append(part_to_add)
        return final_parts

    def clear_all_views(self, clear_log=True):
        self.original_scene.clear(); self.imported_scene.clear()
        self.layers_table.clearContents(); self.layers_table.setRowCount(0)
        self.parts_grid_table.clearContents(); self.parts_grid_table.setRowCount(0)
        self.current_file_data = {}
        if clear_log: self.status_log.clear()


# --- 1.4: نافذة تصدير الكاد (DXF Export Dialog) ---
# (بدون تغيير)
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
# (بدون تغيير)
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
# (بدون تغيير)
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
            "placed_parts": [ {'x': 10+i*210, 'y': 10, 'w': 200, 'h': 100} for i in range(5) ] 
        }
        parts_list = []
        if 'layout' in mock_data and 'placed_parts' in mock_data['layout'][0]:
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
        layout.addWidget(view);self.report_layout.addWidget(preview_frame); view.fitInView(scene.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio) 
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

# --- 1.7: نافذة إضافة الأشكال ---
# (بدون تغيير)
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
                return { 'type': 'Rectangle', 'width': float(self.rect_width_input.text()), 'height': float(self.rect_height_input.text()), 'quantity': quantity }
            else: # Circle
                return { 'type': 'Circle', 'radius': float(self.circle_radius_input.text()), 'quantity': quantity }
        except ValueError:
            return None 

# --- 1.8: نافذة تعديل اللوح المحدد ---
# (بدون تغيير، كما تم إضافته سابقاً)
class EditSheetDialog(QDialog):
    def __init__(self, sheet_data: dict, is_remnant: bool = False, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Sheet Dimensions")
        self.setMinimumWidth(350)
        main_layout = QVBoxLayout(self)
        preview_label = QLabel() 
        preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_label.setMinimumSize(200, 100)
        preview_label.setStyleSheet("background-color: #7f8c8d; color: white; border: 1px solid black;")
        preview_layout = QVBoxLayout()
        preview_layout.addWidget(QLabel("Length"), 0, Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(preview_label)
        main_layout.addLayout(preview_layout)
        main_layout.addSpacing(10)
        form_layout = QFormLayout()
        self.length_input = QLineEdit(str(sheet_data.get('height', 0))) 
        self.width_input = QLineEdit(str(sheet_data.get('width', 0))) 
        self.name_input = QLineEdit(str(sheet_data.get('name', '')))
        self.quantity_input = QSpinBox()
        self.quantity_input.setRange(1, 9999)
        self.quantity_input.setValue(int(sheet_data.get('quantity', 1)))
        self.priority_input = QSpinBox()
        self.priority_input.setRange(1, 100)
        self.priority_input.setValue(int(sheet_data.get('priority', 1)))
        form_layout.addRow("Length (mm):", self.length_input)
        form_layout.addRow("Width (mm):", self.width_input)
        form_layout.addRow("Sheet Name (optional):", self.name_input)
        if is_remnant:
            self.length_input.setReadOnly(True)
            self.width_input.setReadOnly(True)
            self.length_input.setStyleSheet("background-color: #eeeeee;")
            self.width_input.setStyleSheet("background-color: #eeeeee;")
        main_layout.addLayout(form_layout)
        extra_form_layout = QFormLayout()
        extra_form_layout.addRow("Quantity:", self.quantity_input)
        extra_form_layout.addRow("Priority:", self.priority_input)
        main_layout.addLayout(extra_form_layout)
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        main_layout.addWidget(button_box)
    def get_updated_data(self):
        try:
            width = float(self.width_input.text())
            height = float(self.length_input.text())
            if width <= 0 or height <= 0: return None 
            return {
                "name": self.name_input.text(),
                "width": width, "height": height,
                "quantity": self.quantity_input.value(),
                "priority": self.priority_input.value()
            }
        except ValueError:
            return None

# =============================================================================
# --- القسم 2: الصفحات الرئيسية (خارج مساحة العمل) ---
# =============================================================================

# --- 2.1: صفحة التفضيلات (PreferencesPage) ---
# (بدون تغيير)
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
# (بدون تغيير)
class WelcomePage(QWidget):
    """
    (تمت إعادة تصميمه بالكامل)
    صفحة ترحيب احترافية جديدة مع شريط جانبي ومساحة محتوى.
    """
    def __init__(self, main_window_controller):
        super().__init__()
        self.main_window = main_window_controller
        
        # 1. تغيير التخطيط الرئيسي إلى أفقي
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 2. إنشاء الشريط الجانبي الأيسر
        sidebar = self.create_sidebar()
        main_layout.addWidget(sidebar)

        # 3. إنشاء لوحة المحتوى اليمنى
        content_area = self.create_content_area()
        main_layout.addWidget(content_area)

    def create_sidebar_button(self, text, icon_name, function_to_connect, is_enabled=True):
        """وظيفة مساعدة لإنشاء أزرار الشريط الجانبي."""
        button = QPushButton(f"  {text}")
        button.setIcon(qta.icon(icon_name, color='white'))
        button.setIconSize(QSize(20, 20))
        button.setFixedHeight(45)
        button.setStyleSheet("""
            QPushButton {
                color: white;
                background-color: #004a99;
                border: none;
                text-align: left;
                padding-left: 20px;
                font-size: 11pt;
            }
            QPushButton:hover {
                background-color: #005cb3;
            }
            QPushButton:disabled {
                color: #7f8c8d;
                background-color: #003d7a;
            }
        """)
        button.setEnabled(is_enabled)
        if function_to_connect:
            button.clicked.connect(function_to_connect)
        return button

    def create_sidebar(self):
        """إنشاء الشريط الجانبي الأيسر مع كل الأزرار."""
        sidebar_frame = QFrame()
        sidebar_frame.setFixedWidth(250)
        sidebar_frame.setStyleSheet("background-color: #004a99;")
        
        sidebar_layout = QVBoxLayout(sidebar_frame)
        sidebar_layout.setContentsMargins(0, 20, 0, 20)
        sidebar_layout.setSpacing(5)

        title = QLabel("Hyper Nesting")
        title.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        title.setStyleSheet("color: white; padding: 20px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addWidget(title)

        # 4. ربط الأزرار بالوظائف الصحيحة
        sidebar_layout.addWidget(self.create_sidebar_button("Welcome", "fa5s.home", None))
        sidebar_layout.addWidget(self.create_sidebar_button("New Project", "fa5s.file-alt", self.main_window.new_project))
        sidebar_layout.addWidget(self.create_sidebar_button("Open Project", "fa5s.folder-open", self.main_window.open_project))
        sidebar_layout.addWidget(self.create_sidebar_button("Save", "fa5s.save", None, is_enabled=False))
        sidebar_layout.addWidget(self.create_sidebar_button("Save As...", "fa5s.save", None, is_enabled=False))
        sidebar_layout.addSpacing(20)
        sidebar_layout.addWidget(self.create_sidebar_button("Preferences", "fa5s.cog", self.main_window.show_preferences_page)) # <-- ربط موجود
        sidebar_layout.addWidget(self.create_sidebar_button("Licensing", "fa5s.id-card", self.main_window.show_licensing_info))
        sidebar_layout.addWidget(self.create_sidebar_button("Updates", "fa5s.download", self.main_window.show_updates_info))
        sidebar_layout.addWidget(self.create_sidebar_button("Technical Support", "fa5s.headset", self.main_window.show_support_info))
        sidebar_layout.addWidget(self.create_sidebar_button("About", "fa5s.info-circle", self.main_window.show_about_info))
        
        sidebar_layout.addStretch()
        sidebar_layout.addWidget(self.create_sidebar_button("Exit", "fa5s.sign-out-alt", self.main_window.close))
        
        return sidebar_frame

    def create_content_area(self):
        """إنشاء منطقة المحتوى اليمنى مع العناصر النائبة."""
        content_frame = QFrame()
        content_frame.setStyleSheet("background-color: #f0f0f0;")
        content_layout = QVBoxLayout(content_frame)
        content_layout.setContentsMargins(40, 40, 40, 40)

        # عنصر نائب للملفات الأخيرة
        recent_files_group = QGroupBox("Recent Files")
        recent_files_group.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        recent_layout = QVBoxLayout(recent_files_group)
        recent_layout.addWidget(QLabel("Project1.json - C:/.../Project1.json"))
        recent_layout.addWidget(QLabel("Project2.json - C:/.../Project2.json"))
        recent_layout.addStretch()
        
        # عنصر نائب لفيديو البدء
        getting_started_group = QGroupBox("Getting Started")
        getting_started_group.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        video_layout = QVBoxLayout(getting_started_group)
        video_placeholder = QLabel("▶\n\n(Video Placeholder)")
        video_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        video_placeholder.setFont(QFont("Arial", 20))
        video_placeholder.setStyleSheet("background-color: black; color: white;")
        video_placeholder.setMinimumHeight(200)
        video_layout.addWidget(video_placeholder)

        content_layout.addWidget(recent_files_group, 1)
        content_layout.addWidget(getting_started_group, 2)

        return content_frame