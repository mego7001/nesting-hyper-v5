# =============================================================================
#           برنامج Hyper Nesting - (الملف 3: parts_tab.py)
#           (v6.0 - Refactored)
# =============================================================================
# الوصف:
# 1. (التعديل الجوهري): تم تعديل "open_cad_importer" ليتوافق مع 
#    المحرك المفصول (analyze_dxf_file) واستقبال البيانات من النافذة.
# 2. كل الأكواد الأخرى (Imports, Logic) كما هي.
# =============================================================================

import sys
import csv
import copy
import json
import os
import qtawesome as qta
from shapely.affinity import scale as shapely_scale, rotate as shapely_rotate

# --- بلوك الاستيراد الرئيسي (كما هو) ---
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, 
    QLabel, QFrame, QStackedWidget, QTabWidget, QListWidget, QTableView, 
    QAbstractItemView, QGroupBox, QHeaderView, QTableWidget, QTableWidgetItem, 
    QFileDialog, QDialog, QDialogButtonBox, QGraphicsView, QGraphicsScene,
    QComboBox, QCheckBox, QGridLayout, QTextEdit, QSplitter, QLineEdit, 
    QFormLayout, QDoubleSpinBox, QRadioButton, QTreeWidget, QTreeWidgetItem, 
    QSpinBox, QToolBar, QScrollArea, QToolButton, QMenu, QInputDialog, QMessageBox
)
from PyQt6.QtGui import (
    QStandardItemModel, QStandardItem, QBrush, QColor, QPen, QFont, QPolygonF, QAction
)
from PyQt6.QtCore import Qt, QSize, QPointF, pyqtSignal, QObject, QRunnable, QThreadPool
# --- نهاية البلوك ---


# --- استيراد النوافذ الحوارية ---
try:
    from ui_components import AutoJointDialog, CadImporterDialog, AddShapeDialog
except ImportError:
    print("خطأ فادح: لا يمكن العثور على ملف ui_components.py")
    class AutoJointDialog(QDialog): pass
    class CadImporterDialog(QDialog): pass
    class AddShapeDialog(QDialog): pass


class PartsTab(QWidget):
    def __init__(self, main_window_instance): 
        super().__init__()
        self.main_window = main_window_instance
        self.preview_brush = QBrush(QColor("#3498db"))
        self.preview_pen = QPen(QColor("#333333"), 1)
        self.hole_brush = QBrush(QColor("#FFFFFF")) 

        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        left_panel = QFrame()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 5, 5, 0)
        
        toolbar = self.create_full_toolbar() 
        
        self.setup_parts_table()
        bottom_bar = self.setup_bottom_bar()
        left_layout.addWidget(toolbar)
        left_layout.addWidget(self.parts_table_view)
        left_layout.addWidget(bottom_bar)

        right_panel = QFrame()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(5, 5, 0, 0)
        self.setup_preview_panel()
        self.setup_stats_panel()
        right_layout.addWidget(self.preview_panel, 3) 
        right_layout.addWidget(self.stats_panel, 1) 

        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([900, 400])
        main_layout = QHBoxLayout(self)
        main_layout.addWidget(splitter)
        
        self.show_preview_placeholder() 

    def create_tool_button(self, text, icon_name, function_to_connect, small=False):
        button = QPushButton(f"\n{text}")
        icon_size = QSize(20, 20) if small else QSize(32, 32)
        fixed_size = QSize(80, 70) if small else QSize(100, 80)
        font_size = "8pt" if small else "9pt"

        button.setIcon(qta.icon(icon_name, color='#333'))
        button.setIconSize(icon_size)
        button.setFixedSize(fixed_size)
        button.setStyleSheet(f"QPushButton {{ border: none; font-size: {font_size}; }} QPushButton:hover {{ background-color: #e0e0e0; }}")
        if function_to_connect:
            button.clicked.connect(function_to_connect)
        return button

    def create_full_toolbar(self):
        toolbar_frame = QFrame()
        toolbar_layout = QHBoxLayout(toolbar_frame)
        toolbar_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        toolbar_layout.addWidget(self.create_tool_button("DXF/DWG\nImport Parts", "fa5s.file-import", self.open_cad_importer))
        toolbar_layout.addWidget(self.create_tool_button("CSV\nImport Parts", "fa5s.file-csv", self.on_csv_import_parts))
        toolbar_layout.addWidget(self.create_tool_button("Add Basic\nShape", "fa5s.plus-square", self.add_basic_shape))
        toolbar_layout.addWidget(self.create_tool_button("Switch View\n(Grid)", "fa5s.th", self.on_switch_view))
        toolbar_layout.addWidget(self.create_separator())
        toolbar_layout.addWidget(self.create_tool_button("Edit\nQuantity", "fa5s.edit", self.on_edit_quantity, small=True))
        toolbar_layout.addWidget(self.create_tool_button("Edit\nRotation", "fa5s.sync-alt", self.on_edit_rotation, small=True))
        toolbar_layout.addWidget(self.create_tool_button("Edit\nTilt", "fa5s.external-link-alt", self.on_edit_tilt, small=True))
        toolbar_layout.addWidget(self.create_tool_button("Clone\nSelected", "fa5s.clone", self.on_clone_parts, small=True))
        toolbar_layout.addWidget(self.create_tool_button("Remove\nSelected", "fa5s.trash-alt", self.remove_selected_parts))
        toolbar_layout.addWidget(self.create_tool_button("Multiply\nQuantity", "fa5s.copy", self.on_multiply_quantity, small=True))

        rotate_mirror_btn = QToolButton()
        rotate_mirror_btn.setText("Rotate/Mirror")
        rotate_mirror_btn.setIcon(qta.icon("fa5s.undo", color='#333'))
        rotate_mirror_btn.setIconSize(QSize(32, 32))
        rotate_mirror_btn.setFixedSize(QSize(100, 80))
        rotate_mirror_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        rotate_mirror_btn.setStyleSheet("QToolButton { border: none; font-size: 9pt; } QToolButton:hover { background-color: #e0e0e0; }")
        
        rotate_menu = QMenu(self)
        rotate_menu.addAction(qta.icon("fa5s.redo"), "Rotate 90° CW", self.on_rotate_90_cw)
        rotate_menu.addAction(qta.icon("fa5s.undo"), "Rotate 90° CCW", self.on_rotate_90_ccw)
        rotate_menu.addSeparator()
        rotate_menu.addAction(qta.icon("fa5s.arrows-alt-h"), "Mirror Horizontal", self.on_mirror_horizontal)
        rotate_menu.addAction(qta.icon("fa5s.arrows-alt-v"), "Mirror Vertical", self.on_mirror_vertical)
        rotate_mirror_btn.setMenu(rotate_menu)
        rotate_mirror_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup) # (السطر المصحح)
        toolbar_layout.addWidget(rotate_mirror_btn)
        toolbar_layout.addWidget(self.create_separator())
        toolbar_layout.addWidget(self.create_tool_button("Micro Joint", "fa5s.thumbtack", self.open_auto_joint_dialog))
        toolbar_layout.addWidget(self.create_tool_button("CSV\nPart Data", "fa5s.file-csv", self.on_csv_export_parts))
        toolbar_layout.addWidget(self.create_tool_button("Part DXFs\nExport", "fa5s.file-export", self.on_dxf_export_parts))
        
        # --- (تم الإصلاح) إضافة addStretch في النهاية لدفع الأزرار إلى اليسار ---
        toolbar_layout.addStretch() 
        return toolbar_frame

    def create_separator(self):
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setFrameShadow(QFrame.Shadow.Sunken)
        return sep

    # =========================================================================
    # --- (تم التعديل الجوهري v6.0) ---
    # هذه الدالة تنفذ الآن الخطة الجديدة بالكامل
    # =========================================================================
    def open_cad_importer(self):
        """
        (منطق حقيقي جديد)
        1. يفتح نافذة الملفات.
        2. يرسل المسارات والـ main_controller إلى CadImporterDialog.
        3. يستقبل الأجزاء الحقيقية (المفلترة) ويرسلها للدالة الجديدة في main_app.
        """
        filepaths, _ = QFileDialog.getOpenFileNames(self, "Import DXF/DWG Files", "", "CAD Files (*.dxf *.dwg)")
        if filepaths:
            # (التعديل الأهم): نمرر المتحكم الرئيسي (main_window) للنافذة
            # لكي تستطيع النافذة استدعاء دالة التحليل "analyze_dxf_file"
            importer_dialog = CadImporterDialog(filepaths, self.main_window, self) 
            
            if importer_dialog.exec():
                # إذا ضغط المستخدم "Submit"
                # نستقبل الأجزاء الحقيقية (المفلترة) من النافذة
                final_parts = importer_dialog.get_final_parts()
                
                if final_parts:
                    # نرسل الأجزاء النظيفة إلى الدالة الجديدة في main_app
                    self.main_window.add_parts_from_importer(final_parts)
                elif importer_dialog.result() == QDialog.DialogCode.Accepted:
                    QMessageBox.warning(self, "Import Finished", "No parts were selected or created from the import process.")
            else:
                print("CAD Import process cancelled by user.")
            
    def add_basic_shape(self):
        dialog = AddShapeDialog(self)
        if dialog.exec():
            shape_data = dialog.get_shape_data()
            if shape_data:
                self.main_window.add_shape(shape_data)
            else:
                QMessageBox.warning(self, "Input Error", "Invalid dimensions entered.")

    def open_auto_joint_dialog(self):
        dialog = AutoJointDialog(self)
        if dialog.exec():
            settings = dialog.get_settings()
            print("--- Auto Joint Settings Applied ---")
            print(json.dumps(settings, indent=2))

    def remove_selected_parts(self):
        selected_rows_indices = self.get_selected_rows_indices(reverse=True)
        if not selected_rows_indices:
            QMessageBox.warning(self, "No Selection", "Please select parts to remove.")
            return
        self.main_window.remove_parts_by_indices(selected_rows_indices)

    # =========================================================================
    # --- (بدون تغيير) الدوال المنطقية للأزرار الأخرى ---
    # =========================================================================

    def get_selected_rows_indices(self, reverse=False):
        selection_model = self.parts_table_view.selectionModel()
        indices = [index.row() for index in selection_model.selectedRows()]
        unique_indices = sorted(list(set(indices)), reverse=reverse)
        return unique_indices

    def on_csv_import_parts(self):
        print("Slot: on_csv_import_parts triggered.")
        QMessageBox.information(self, "Not Implemented", "CSV Import is a complex feature. This will be implemented later.")
        pass

    def on_switch_view(self):
        print("Slot: on_switch_view triggered.")
        pass

    def on_edit_quantity(self):
        selected_rows = self.get_selected_rows_indices()
        if not selected_rows:
            QMessageBox.warning(self, "No Selection", "Please select parts to edit quantity.")
            return
        new_quantity, ok = QInputDialog.getInt(self, "Edit Quantity", "Enter new quantity for all selected parts:", 1, 1, 10000)
        if ok:
            for row in selected_rows:
                self.main_window.update_part_data_from_table(row, 'quantity', new_quantity)
            self.update_table_view()
            print(f"Set quantity to {new_quantity} for {len(selected_rows)} parts.")

    def on_edit_rotation(self):
        selected_rows = self.get_selected_rows_indices()
        if not selected_rows: return
        new_rotation, ok = QInputDialog.getInt(self, "Edit Allowed Rotation", "Enter allowed rotation (0, 90, 180, 360):", 0, 0, 360, 90)
        if ok:
            for row in selected_rows:
                self.main_window.update_part_data_from_table(row, 'rotation', new_rotation)
            self.update_table_view()
            print(f"Set rotation to {new_rotation} for {len(selected_rows)} parts.")

    def on_edit_tilt(self):
        print("Slot: on_edit_tilt triggered.")
        QMessageBox.information(self, "Not Implemented", "Tilt (free rotation) requires advanced nesting logic and will be added later.")
        pass

    def on_clone_parts(self):
        selected_rows = self.get_selected_rows_indices()
        if not selected_rows:
            QMessageBox.warning(self, "No Selection", "Please select parts to clone.")
            return
        cloned_parts_objects = []
        for row in selected_rows:
            try:
                original_part = self.main_window.parts[row]
                new_part = copy.deepcopy(original_part)
                new_part.id = f"clone_{original_part.id}_{len(self.main_window.parts) + len(cloned_parts_objects)}"
                new_part.name = original_part.name + "_clone"
                cloned_parts_objects.append(new_part)
            except Exception as e:
                print(f"Error cloning part at row {row}: {e}")
        if cloned_parts_objects:
            self.main_window.parts.extend(cloned_parts_objects) 
            self.update_table_view() 
            print(f"Cloned {len(cloned_parts_objects)} parts.")

    def on_multiply_quantity(self):
        print("Slot: on_multiply_quantity triggered.")
        pass

    def apply_geometry_transform(self, row, transform_function):
        try:
            part = self.main_window.parts[row]
            if part.op_type == 'cut': 
                part.geometry = transform_function(part.geometry)
                return True
            return False
        except Exception as e:
            print(f"Error transforming geometry at row {row}: {e}")
            return False

    def on_rotate_90_cw(self):
        selected_rows = self.get_selected_rows_indices()
        if not selected_rows: return
        self.main_window.rotate_parts_by_indices(selected_rows, -90) 
        self.update_table_view() 
        self.clear_selection_and_preview()
        print(f"Rotated {len(selected_rows)} parts 90deg CW.")

    def on_rotate_90_ccw(self):
        selected_rows = self.get_selected_rows_indices()
        if not selected_rows: return
        self.main_window.rotate_parts_by_indices(selected_rows, 90) 
        self.update_table_view()
        self.clear_selection_and_preview()
        print(f"Rotated {len(selected_rows)} parts 90deg CCW.")

    def on_mirror_horizontal(self):
        selected_rows = self.get_selected_rows_indices()
        if not selected_rows: return
        for row in selected_rows:
            self.apply_geometry_transform(row, lambda geom: shapely_scale(geom, xfact=-1, origin='centroid'))
        self.update_table_view()
        self.clear_selection_and_preview()
        print(f"Mirrored {len(selected_rows)} parts horizontally.")

    def on_mirror_vertical(self):
        selected_rows = self.get_selected_rows_indices()
        if not selected_rows: return
        for row in selected_rows:
            self.apply_geometry_transform(row, lambda geom: shapely_scale(geom, yfact=-1, origin='centroid'))
        self.update_table_view()
        self.clear_selection_and_preview()
        print(f"Mirrored {len(selected_rows)} parts vertically.")

    def on_csv_export_parts(self):
        filepath, _ = QFileDialog.getSaveFileName(self, "Save Parts List as CSV", "", "CSV Files (*.csv)")
        if not filepath:
            return
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                headers = [self.parts_model.horizontalHeaderItem(i).text() for i in range(self.parts_model.columnCount())]
                writer.writerow(headers)
                for row in range(self.parts_model.rowCount()):
                    row_data = [self.parts_model.item(row, col).text() for col in range(self.parts_model.columnCount())]
                    writer.writerow(row_data)
            QMessageBox.information(self, "Success", f"Parts list successfully exported to:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to save CSV file.\nError: {e}")

    def on_dxf_export_parts(self):
        print("Slot: on_dxf_export_parts triggered.")
        QMessageBox.information(self, "Not Implemented", "Batch DXF Export (exporting selected parts to individual files) is a complex feature that will be added later.")
        pass

    # =========================================================================
    # --- (بدون تغيير) دوال الجدول والمعاينة ---
    # =========================================================================

    def setup_parts_table(self):
        self.parts_table_view = QTableView()
        self.parts_model = QStandardItemModel()
        self.parts_table_view.setModel(self.parts_model)
        headers = ['Name', 'Dim X', 'Dim Y', 'Quantity', 'Rotation', 'Type']
        self.parts_model.setHorizontalHeaderLabels(headers)
        self.parts_table_view.selectionModel().selectionChanged.connect(self.on_selection_changed)
        self.parts_table_view.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.parts_table_view.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.parts_table_view.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.parts_table_view.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.parts_table_view.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.parts_model.itemChanged.connect(self.on_item_changed)
        self.parts_table_view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

    def setup_bottom_bar(self):
        bottom_frame = QFrame()
        bottom_layout = QHBoxLayout(bottom_frame)
        self.unique_parts_label = QLabel("<b>Unique Parts:</b> 0")
        self.total_parts_label = QLabel("<b>Total for Nesting:</b> 0")
        bottom_layout.addWidget(self.unique_parts_label)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.total_parts_label)
        return bottom_frame

    def setup_preview_panel(self):
        self.preview_panel = QFrame()
        self.preview_panel.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(self.preview_panel)
        self.preview_scene = QGraphicsScene()
        self.preview_view = QGraphicsView(self.preview_scene)
        self.preview_view.setRenderHint(self.preview_view.renderHints().Antialiasing)
        self.preview_view.setBackgroundBrush(QBrush(QColor("#FFFFFF")))
        layout.addWidget(self.preview_view)

    def setup_stats_panel(self):
        self.stats_panel = QFrame()
        self.stats_panel.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(self.stats_panel)
        layout.addWidget(QLabel("<b>Part Statistics</b> (Selected)"))
        self.stats_label = QLabel("Select a part...")
        layout.addWidget(self.stats_label)
        layout.addStretch()

    def on_selection_changed(self, selected, deselected):
        indexes = self.parts_table_view.selectionModel().selectedRows()
        if not indexes:
            self.show_preview_placeholder()
            self.stats_label.setText("Select a part...")
            return
        try:
            selected_row = indexes[0].row()
            if selected_row >= len(self.main_window.parts): return 
            part_data = self.main_window.parts[selected_row]
            geom = part_data.geometry
            self.preview_scene.clear()
            q_poly_ext = self.shapely_to_qpolygonf(geom.exterior)
            br = q_poly_ext.boundingRect()
            center_x = -br.x() - (br.width() / 2)
            center_y = -br.y() - (br.height() / 2)
            q_poly_ext.translate(center_x, center_y)
            self.preview_scene.addPolygon(q_poly_ext, self.preview_pen, self.preview_brush)
            for interior_poly in geom.interiors:
                q_poly_int = self.shapely_to_qpolygonf(interior_poly)
                q_poly_int.translate(center_x, center_y)
                self.preview_scene.addPolygon(q_poly_int, self.preview_pen, self.hole_brush)
            self.preview_view.fitInView(self.preview_scene.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio)
            bounds = geom.bounds
            self.stats_label.setText(f"Name: {part_data.name}\n"
                                     f"Type: {part_data.op_type.upper()}\n"
                                     f"Width: {bounds[2]-bounds[0]:.2f} mm\n"
                                     f"Height: {bounds[3]-bounds[1]:.2f} mm\n"
                                     f"Area: {geom.area:.2f} mm²\n"
                                     f"Holes: {len(geom.interiors)}")
        except Exception as e:
            print(f"Error in preview: {e}")
            self.show_preview_placeholder()
    
    def shapely_to_qpolygonf(self, shapely_line_or_poly):
        return QPolygonF([QPointF(x, y) for x, y in shapely_line_or_poly.coords])

    def on_item_changed(self, item: QStandardItem):
        row = item.row()
        col = item.column()
        value = item.text()
        if row >= len(self.main_window.parts): return 
        if col == 0: 
            self.main_window.update_part_data_from_table(row, 'name', value)
        elif col == 3: 
            try:
                qty = int(value)
                if qty < 1: qty = 1; self.parts_model.item(row, col).setText("1")
                self.main_window.update_part_data_from_table(row, 'quantity', qty)
                self.update_totals_labels()
            except ValueError:
                old_qty = self.main_window.parts[row].quantity
                self.parts_model.item(row, col).setText(str(old_qty))
        elif col == 4: 
            try:
                rot = int(value)
                self.main_window.update_part_data_from_table(row, 'rotation', rot % 360)
            except ValueError:
                old_rot = self.main_window.parts[row].rotation
                self.parts_model.item(row, col).setText(str(old_rot))

    def update_table_view(self):
        self.parts_model.blockSignals(True) 
        self.parts_model.removeRows(0, self.parts_model.rowCount())
        parts_data = self.main_window.get_parts()
        for part in parts_data:
            bounds = part.geometry.bounds
            row = [
                QStandardItem(part.name),
                QStandardItem(f"{bounds[2] - bounds[0]:.2f}"),
                QStandardItem(f"{bounds[3] - bounds[1]:.2f}"),
                QStandardItem(str(part.quantity)),
                QStandardItem(str(part.rotation)),
                QStandardItem(part.op_type.upper())
            ]
            row[1].setFlags(row[1].flags() & ~Qt.ItemFlag.ItemIsEditable)
            row[2].setFlags(row[2].flags() & ~Qt.ItemFlag.ItemIsEditable)
            row[5].setFlags(row[5].flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.parts_model.appendRow(row)
        self.update_totals_labels()
        self.parts_model.blockSignals(False) 

    def update_totals_labels(self):
        parts_data = self.main_window.get_parts()
        unique_count = len(parts_data)
        total_quantity = sum(p.quantity for p in parts_data if p.op_type == 'cut')
        self.unique_parts_label.setText(f"<b>Unique Parts:</b> {unique_count}")
        self.total_parts_label.setText(f"<b>Total Parts for Nesting:</b> {total_quantity}")

    def show_preview_placeholder(self):
        self.preview_scene.clear()
        font = QFont("Arial", 14)
        text_item = self.preview_scene.addText("Select a part from the table\nto view its preview", font)
        text_item.setDefaultTextColor(QColor("gray"))
        scene_rect = self.preview_view.rect()
        text_rect = text_item.boundingRect()
        text_item.setPos((scene_rect.width() - text_rect.width()) / 2, (scene_rect.height() - text_rect.height()) / 2)
        
    def clear_selection_and_preview(self):
        self.parts_table_view.clearSelection()
        self.show_preview_placeholder()