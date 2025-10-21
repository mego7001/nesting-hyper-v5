# =============================================================================
#           برنامج Hyper Nesting - النسخة النهائية المدمجة (v5.1 - محدث)
#           الملف 4: sheets_tab.py (تبويب الألواح - مكتمل)
# =============================================================================
# الوصف:
# 1. تم إضافة زر "Edit Sheet" الناقص (ليطابق المواصفات).
# 2. تم ربطه بمنطق حقيقي يستدعي "EditSheetDialog" الجديدة.
# =============================================================================

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QFrame,
                             QTableWidget, QHeaderView, QAbstractItemView, QTableWidgetItem,
                             QMessageBox, QTableView, QDialog)
from PyQt6.QtGui import QStandardItemModel, QStandardItem, QBrush, QColor
from PyQt6.QtCore import Qt, QSize
import qtawesome as qta

# --- استيراد النوافذ الحوارية من "صندوق الأدوات" ---
# (تمت إضافة EditSheetDialog إلى قائمة الاستيراد)
try:
    from ui_components import AddSheetsDialog, EditSheetDialog
except ImportError:
    print("خطأ فادح: لا يمكن العثور على ملف ui_components.py")
    class AddSheetsDialog(QDialog): pass
    class EditSheetDialog(QDialog): pass

# --- استيراد وظيفة box التي نحتاجها للمقارنة ---
from shapely.geometry import box


class SheetsTab(QWidget):
    def __init__(self, main_window_instance): # main_window_instance هو NestingMainWindow
        super().__init__()
        self.main_window = main_window_instance
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        
        toolbar = self.create_toolbar()
        main_layout.addWidget(toolbar)
        
        self.setup_sheets_table()
        main_layout.addWidget(self.sheets_table_view)
        
        self.update_table_view()

    def create_toolbar(self):
        toolbar_frame = QFrame()
        toolbar_layout = QHBoxLayout(toolbar_frame)
        toolbar_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        toolbar_layout.addWidget(self.create_tool_button("Create Sheet", "fa5s.plus-square", self.create_sheet))
        toolbar_layout.addWidget(self.create_tool_button("DXF/DWG\nCreate", "fa5s.file-import", self.create_from_dxf))
        
        # --- (الزر الجديد المضاف) ---
        toolbar_layout.addWidget(self.create_tool_button("Edit\nSelected Sheet", "fa5s.edit", self.edit_selected_sheet))
        
        toolbar_layout.addWidget(self.create_tool_button("Remove\nSelected Sheets", "fa5s.trash-alt", self.remove_selected_sheets))
        
        toolbar_layout.addStretch()
        return toolbar_frame

    def setup_sheets_table(self):
        self.sheets_table_view = QTableView() 
        self.sheets_model = QStandardItemModel() 
        self.sheets_table_view.setModel(self.sheets_model)
        headers = ['Name', 'X Dim (mm)', 'Y Dim (mm)', 'Quantity', 'Priority', 'Type']
        self.sheets_model.setHorizontalHeaderLabels(headers)
        self.sheets_table_view.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.sheets_table_view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.sheets_table_view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection) # السماح باختيار لوح واحد فقط للتعديل

    def create_tool_button(self, text, icon_name, function):
        button = QPushButton(f"\n{text}")
        button.setIcon(qta.icon(icon_name, color='#333'))
        button.setIconSize(QSize(32, 32))
        button.setFixedSize(QSize(120, 80))
        button.setStyleSheet("QPushButton { border: none; font-size: 9pt; } QPushButton:hover { background-color: #e0e0e0; }")
        button.clicked.connect(function)
        return button

    # --- دوال الربط (Functions triggered by UI events) ---

    def create_sheet(self):
        """(وظيفة حقيقية) فتح نافذة إضافة الألواح وإرسال البيانات إلى المتحكم الرئيسي."""
        dialog = AddSheetsDialog(self)
        if dialog.exec():
            new_sheets = dialog.get_new_sheets()
            if new_sheets:
                self.main_window.add_sheets_from_data(new_sheets)

    def create_from_dxf(self):
        """(وظيفة وهمية مؤقتًا)"""
        QMessageBox.information(self, "Feature Not Implemented", "Importing sheets/remnants from DXF is a future feature.")

    # --- (منطق حقيقي جديد) ---
    def edit_selected_sheet(self):
        """
        (وظيفة حقيقية 100%)
        تفتح نافذة التعديل الجديدة مع ملء البيانات الحالية.
        """
        selected_rows = self.sheets_table_view.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "No Selection", "Please select a single sheet to edit.")
            return
            
        selected_index = selected_rows[0].row()
        try:
            # جلب كائن اللوح الأصلي من المصدر (main_app)
            sheet_obj = self.main_window.sheets[selected_index]
            
            # تحويل بيانات الكائن إلى قاموس (dict) لإرساله للنافذة
            current_data = {
                "name": sheet_obj.name,
                "width": sheet_obj.width,
                "height": sheet_obj.height,
                "quantity": sheet_obj.quantity,
                "priority": sheet_obj.priority
            }
            
            is_remnant = sheet_obj.geometry.geom_type != 'Polygon' or not sheet_obj.geometry.equals(box(0,0,sheet_obj.width,sheet_obj.height))

            # فتح نافذة التعديل الجديدة بالبيانات الحالية
            dialog = EditSheetDialog(current_data, is_remnant, self)
            
            if dialog.exec():
                updated_data = dialog.get_updated_data()
                if not updated_data:
                    QMessageBox.critical(self, "Input Error", "Invalid data entered (e.g., non-numeric dimensions). Changes were not saved.")
                    return

                # (منطق التحديث) تحديث الكائن الأصلي مباشرة في main_app
                sheet_obj.name = updated_data["name"]
                sheet_obj.quantity = updated_data["quantity"]
                sheet_obj.priority = updated_data["priority"]
                
                # تحديث الأبعاد والشكل الهندسي فقط إذا لم يكن بقايا معقدة
                if not is_remnant:
                    sheet_obj.width = updated_data["width"]
                    sheet_obj.height = updated_data["height"]
                    sheet_obj.geometry = box(0, 0, updated_data["width"], updated_data["height"])

                # تحديث الجدول لعرض البيانات الجديدة
                self.update_table_view()
                # تحديث القائمة المنسدلة في تبويب التعشيش أيضاً
                self.main_window.nesting_tab.refresh_sheets_combo()

        except IndexError:
             QMessageBox.critical(self, "Error", "Could not find the selected sheet data. Please refresh.")
        except Exception as e:
             QMessageBox.critical(self, "Error", f"An unexpected error occurred: {e}")


    def remove_selected_sheets(self):
        """(وظيفة حقيقية) إرسال أوامر الحذف إلى المتحكم الرئيسي."""
        selected_rows = self.sheets_table_view.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "No Selection", "Please select sheets to remove.")
            return
            
        indices = sorted([index.row() for index in selected_rows], reverse=True)
        self.main_window.remove_sheets_by_indices(indices)
    
    # --- دالة تحديث الواجهة (يتم استدعاؤها بواسطة main_app) ---

    def update_table_view(self):
        """(وظيفة حقيقية) قراءة البيانات المحدثة من main_app وإعادة بناء الجدول."""
        self.sheets_model.blockSignals(True)
        self.sheets_model.removeRows(0, self.sheets_model.rowCount())
        sheets_data = self.main_window.get_sheets()
        
        for sheet in sheets_data:
            is_remnant_geom = sheet.geometry.geom_type != 'Polygon' or not sheet.geometry.equals(box(0,0,sheet.width,sheet.height))
            sheet_type = "Remnant" if is_remnant_geom else "Standard"
            
            type_item = QStandardItem(sheet_type)
            if is_remnant_geom:
                type_item.setForeground(QBrush(QColor("#8e44ad"))) # تمييز البقايا
            
            row = [
                QStandardItem(sheet.name),
                QStandardItem(f"{sheet.width:.2f}"),
                QStandardItem(f"{sheet.height:.2f}"),
                QStandardItem(str(sheet.quantity)),
                QStandardItem(str(sheet.priority)),
                type_item
            ]
            
            for item in row:
                if item: item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                
            self.sheets_model.appendRow(row)
        
        self.sheets_model.blockSignals(False)