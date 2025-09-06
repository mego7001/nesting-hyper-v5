# =============================================================================
#           برنامج Hyper Nesting - النسخة النهائية المدمجة (v5.0)
#           الملف 3: parts_tab.py (تبويب الأجزاء) - (تصحيح NameError)
# =============================================================================
# الوصف:
# (تم تصحيح الخطأ بإضافة QFileDialog إلى قائمة الاستيراد)
# =============================================================================

from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QPushButton,
                             QFrame, QSplitter, QLabel, QMessageBox,
                             QTableView, QHeaderView, QAbstractItemView, QGraphicsScene, 
                             QGraphicsView, QDialog, QSpinBox, QDoubleSpinBox, 
                             QFileDialog) # <-- تم إضافة QFileDialog هنا
from PyQt6.QtGui import QStandardItemModel, QStandardItem, QBrush, QColor, QPen, QFont, QPolygonF
from PyQt6.QtCore import Qt, QSize, QPointF
import qtawesome as qta

# --- استيراد النوافذ الحوارية من "صندوق الأدوات" ---
from ui_components import AutoJointDialog, CadImporterDialog, AddShapeDialog

class PartsTab(QWidget):
    def __init__(self, main_window_instance): # main_window_instance هو NestingMainWindow
        super().__init__()
        self.main_window = main_window_instance
        self.preview_brush = QBrush(QColor("#3498db"))
        self.preview_pen = QPen(QColor("#333333"), 1)
        self.hole_brush = QBrush(QColor("#FFFFFF")) # فرشاة الثقوب (بنفس لون الخلفية)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # --- 1. اللوحة اليسرى (الأدوات والجدول) ---
        left_panel = QFrame()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 5, 5, 0)
        toolbar = self.create_toolbar()
        self.setup_parts_table()
        bottom_bar = self.setup_bottom_bar()
        left_layout.addWidget(toolbar)
        left_layout.addWidget(self.parts_table_view)
        left_layout.addWidget(bottom_bar)

        # --- 2. اللوحة اليمنى (المعاينة والإحصائيات) ---
        right_panel = QFrame()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(5, 5, 0, 0)
        self.setup_preview_panel()
        self.setup_stats_panel()
        right_layout.addWidget(self.preview_panel, 3) # المعاينة تأخذ 3/4 المساحة
        right_layout.addWidget(self.stats_panel, 1) # الإحصائيات تأخذ 1/4

        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([900, 400])
        main_layout = QHBoxLayout(self)
        main_layout.addWidget(splitter)
        
        self.show_preview_placeholder() # إظهار رسالة عند البدء

    def create_toolbar(self):
        toolbar_frame = QFrame()
        toolbar_layout = QHBoxLayout(toolbar_frame)
        toolbar_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        # ربط بالوظائف الحقيقية
        toolbar_layout.addWidget(self.create_tool_button("DXF/DWG\nImport Parts", "fa5s.file-import", self.open_cad_importer))
        toolbar_layout.addWidget(self.create_tool_button("Add Basic\nShape", "fa5s.plus-square", self.add_basic_shape))
        toolbar_layout.addWidget(self.create_tool_button("Micro Joint", "fa5s.thumbtack", self.open_auto_joint_dialog))
        
        # --- (الإضافة المدمجة من v4.4) ---
        toolbar_layout.addWidget(self.create_tool_button("Remove\nSelected", "fa5s.trash-alt", self.remove_selected_parts))
        
        toolbar_layout.addStretch()
        return toolbar_frame

    def setup_parts_table(self):
        self.parts_table_view = QTableView()
        self.parts_model = QStandardItemModel()
        self.parts_table_view.setModel(self.parts_model)
        headers = ['Name', 'Dim X', 'Dim Y', 'Quantity', 'Rotation', 'Type']
        self.parts_model.setHorizontalHeaderLabels(headers)
        self.parts_table_view.selectionModel().selectionChanged.connect(self.on_selection_changed)
        
        # جعل الأعمدة تتمدد بشكل مناسب
        self.parts_table_view.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.parts_table_view.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.parts_table_view.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.parts_table_view.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.parts_table_view.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        
        # السماح بتعديل الاسم والكمية مباشرة من الجدول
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
        # يمكن إضافة المزيد من تفاصيل الإحصائيات هنا
        self.stats_label = QLabel("Select a part...")
        layout.addWidget(self.stats_label)
        layout.addStretch()

    def create_tool_button(self, text, icon_name, function):
        button = QPushButton(f"\n{text}")
        button.setIcon(qta.icon(icon_name, color='#333'))
        button.setIconSize(QSize(32, 32))
        button.setFixedSize(QSize(100, 80))
        button.setStyleSheet("QPushButton { border: none; font-size: 9pt; } QPushButton:hover { background-color: #e0e0e0; }")
        button.clicked.connect(function)
        return button

    # --- دوال الربط (Functions triggered by UI events) ---

    def open_cad_importer(self):
        """
        فتح نافذة اختيار الملفات. (هذه وظيفة وهمية الآن لأن النافذة معقدة وتحتاج ربط حقيقي)
        في الواقع، هذه ستستدعي CadImporterDialog، ولكن للتبسيط سنستخدم QFileDialog.
        """
        filepaths, _ = QFileDialog.getOpenFileNames(self, "Import DXF/DWG Files", "", "CAD Files (*.dxf *.dwg)")
        if filepaths:
            # استدعاء الوظيفة الحقيقية الموجودة في main_app.py
            self.main_window.import_parts_from_files(filepaths)
            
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
            # TODO: تطبيق هذه الإعدادات على الأجزاء المحددة

    def remove_selected_parts(self):
        """(وظيفة مدمجة) استدعاء وظيفة الحذف في المتحكم الرئيسي."""
        selected_rows = self.parts_table_view.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "No Selection", "Please select parts to remove.")
            return
            
        indices = sorted([index.row() for index in selected_rows], reverse=True)
        # استدعاء الوظيفة الحقيقية في main_app.py
        self.main_window.remove_parts_by_indices(indices)

    def on_selection_changed(self, selected, deselected):
        """(وظيفة حقيقية) تحديث المعاينة بناءً على الشكل الحقيقي (مع الثقوب)."""
        indexes = self.parts_table_view.selectionModel().selectedRows()
        if not indexes:
            self.show_preview_placeholder()
            self.stats_label.setText("Select a part...")
            return

        try:
            selected_row = indexes[0].row()
            part_data = self.main_window.parts[selected_row]
            geom = part_data.geometry
            self.preview_scene.clear()

            # 1. رسم الحد الخارجي (Exterior)
            q_poly_ext = self.shapely_to_qpolygonf(geom.exterior)
            
            # حساب الإزاحة لوضع الشكل في المنتصف
            br = q_poly_ext.boundingRect()
            center_x = -br.x() - (br.width() / 2)
            center_y = -br.y() - (br.height() / 2)
            q_poly_ext.translate(center_x, center_y)
            
            self.preview_scene.addPolygon(q_poly_ext, self.preview_pen, self.preview_brush)

            # 2. رسم الثقوب (Interiors)
            for interior_poly in geom.interiors:
                q_poly_int = self.shapely_to_qpolygonf(interior_poly)
                q_poly_int.translate(center_x, center_y)
                self.preview_scene.addPolygon(q_poly_int, self.preview_pen, self.hole_brush)

            # تحديث عرض المعاينة
            # self.preview_view.setSceneRect(self.preview_scene.itemsBoundingRect()) #<- This causes issues on centering
            self.preview_view.fitInView(self.preview_scene.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio)
            
            # تحديث الإحصائيات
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
        """تحويل إحداثيات Shapely إلى QPolygonF لرسمها."""
        return QPolygonF([QPointF(x, y) for x, y in shapely_line_or_poly.coords])

    def on_item_changed(self, item: QStandardItem):
        """تحديث البيانات في main_app عند تعديل خلية في الجدول."""
        row = item.row()
        col = item.column()
        value = item.text()
        
        if col == 0: # Name
            self.main_window.update_part_data_from_table(row, 'name', value)
        elif col == 3: # Quantity
            try:
                qty = int(value)
                if qty < 1: qty = 1; self.parts_model.item(row, col).setText("1")
                self.main_window.update_part_data_from_table(row, 'quantity', qty)
            except ValueError:
                # أعد القيمة القديمة إذا كان الإدخال غير صالح
                if row < len(self.main_window.parts): # Ensure part exists
                    old_qty = self.main_window.parts[row].quantity
                    self.parts_model.item(row, col).setText(str(old_qty))
        
        elif col == 4: # Rotation
            try:
                rot = int(value)
                self.main_window.update_part_data_from_table(row, 'rotation', rot % 360)
            except ValueError:
                if row < len(self.main_window.parts): # Ensure part exists
                    old_rot = self.main_window.parts[row].rotation
                    self.parts_model.item(row, col).setText(str(old_rot))

    # --- دوال تحديث الواجهة (يتم استدعاؤها بواسطة main_app) ---

    def update_table_view(self):
        """قراءة البيانات المحدثة من main_app وإعادة بناء الجدول بالكامل."""
        self.parts_model.blockSignals(True) # إيقاف الإشارات أثناء التحديث لمنع التكرار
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
            # جعل الأعمدة غير القابلة للتعديل (الأبعاد والنوع) غير قابلة للتحرير
            row[1].setFlags(row[1].flags() & ~Qt.ItemFlag.ItemIsEditable)
            row[2].setFlags(row[2].flags() & ~Qt.ItemFlag.ItemIsEditable)
            row[5].setFlags(row[5].flags() & ~Qt.ItemFlag.ItemIsEditable)
            
            self.parts_model.appendRow(row)
            
        self.update_totals_labels()
        self.parts_model.blockSignals(False) # إعادة تفعيل الإشارات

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
        # توسيط النص
        scene_rect = self.preview_view.rect()
        text_rect = text_item.boundingRect()
        text_item.setPos((scene_rect.width() - text_rect.width()) / 2, (scene_rect.height() - text_rect.height()) / 2)
        
    def clear_selection_and_preview(self):
        self.parts_table_view.clearSelection()
        self.show_preview_placeholder()