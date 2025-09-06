# =============================================================================
#           برنامج Hyper Nesting - النسخة النهائية المدمجة (v5.0)
#           الملف 4: sheets_tab.py (تبويب الألواح) - (تصحيح NameError للمرة الثانية)
# =============================================================================
# الوصف:
# (تم تصحيح خطأ NameError بإضافة QTableView, QStandardItemModel, QStandardItem, QBrush, QColor)
# =============================================================================

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QFrame,
                             QTableWidget, QHeaderView, QAbstractItemView, QTableWidgetItem,
                             QMessageBox, QTableView) # <-- تمت إضافة QTableView
from PyQt6.QtGui import QStandardItemModel, QStandardItem, QBrush, QColor # <-- تمت إضافة هذا السطر بالكامل
from PyQt6.QtCore import Qt, QSize
import qtawesome as qta

# --- استيراد النوافذ الحوارية من "صندوق الأدوات" ---
from ui_components import AddSheetsDialog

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
        
        # تحميل البيانات الأولية (إذا وجدت) عند البدء
        self.update_table_view()

    def create_toolbar(self):
        toolbar_frame = QFrame()
        toolbar_layout = QHBoxLayout(toolbar_frame)
        toolbar_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        toolbar_layout.addWidget(self.create_tool_button("Create Sheet", "fa5s.plus-square", self.create_sheet))
        toolbar_layout.addWidget(self.create_tool_button("DXF/DWG\nCreate", "fa5s.file-import", self.create_from_dxf))
        toolbar_layout.addWidget(self.create_tool_button("Remove\nSelected Sheets", "fa5s.trash-alt", self.remove_selected_sheets))
        toolbar_layout.addStretch()
        return toolbar_frame

    def setup_sheets_table(self):
        self.sheets_table_view = QTableView() # <-- هنا كان الخطأ (QTableView لم تكن مستوردة)
        self.sheets_model = QStandardItemModel() # <-- وهذا أيضًا كان سيتسبب في خطأ تالٍ
        self.sheets_table_view.setModel(self.sheets_model)
        headers = ['Name', 'X Dim (mm)', 'Y Dim (mm)', 'Quantity', 'Priority', 'Type']
        self.sheets_model.setHorizontalHeaderLabels(headers)
        self.sheets_table_view.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.sheets_table_view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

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
                # استدعاء الوظيفة الحقيقية في main_app.py
                self.main_window.add_sheets_from_data(new_sheets)

    def create_from_dxf(self):
        """(وظيفة وهمية مؤقتًا) هذه ميزة متقدمة سنضيفها لاحقًا."""
        QMessageBox.information(self, "Feature Not Implemented", "Importing sheets/remnants from DXF is a future feature.")

    def remove_selected_sheets(self):
        """(وظيفة حقيقية) إرسال أوامر الحذف إلى المتحكم الرئيسي."""
        selected_rows = self.sheets_table_view.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "No Selection", "Please select sheets to remove.")
            return
            
        indices = sorted([index.row() for index in selected_rows], reverse=True)
        # استدعاء الوظيفة الحقيقية في main_app.py
        self.main_window.remove_sheets_by_indices(indices)
    
    # --- دالة تحديث الواجهة (يتم استدعاؤها بواسطة main_app) ---

    def update_table_view(self):
        """(وظيفة حقيقية) قراءة البيانات المحدثة من main_app وإعادة بناء الجدول."""
        self.sheets_model.blockSignals(True)
        self.sheets_model.removeRows(0, self.sheets_model.rowCount())
        sheets_data = self.main_window.get_sheets()
        
        for sheet in sheets_data:
            # التحقق مما إذا كان الشكل الهندسي هو مجرد مستطيل افتراضي أم شكل مخصص (بقايا)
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
            
            # جعل جميع الخلايا غير قابلة للتعديل مباشرة (التعديل فقط عبر النوافذ)
            for item in row:
                if item: item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                
            self.sheets_model.appendRow(row)
        
        self.sheets_model.blockSignals(False)