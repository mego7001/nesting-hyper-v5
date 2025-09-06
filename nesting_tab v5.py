# =============================================================================
#           برنامج Hyper Nesting - النسخة النهائية المدمجة (v5.0)
#           الملف 5: nesting_tab.py (تبويب التعشيش) - (نسخة مصححة)
# =============================================================================
# الوصف:
# (تم تصحيح الخطأ AttributeError بالإشارة إلى self.sheets_table_view بدلاً من self.table)
# =============================================================================

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFrame,
                             QLabel, QGroupBox, QFormLayout, QDoubleSpinBox, QPushButton,
                             QGraphicsView, QGraphicsScene, QComboBox, QSpinBox, QMessageBox)
from PyQt6.QtGui import QFont, QColor, QBrush, QPen, QPolygonF
from PyQt6.QtCore import Qt, QSize, QPointF
import qtawesome as qta
from shapely.geometry import box

class NestingTab(QWidget):
    def __init__(self, main_window_instance): # main_window_instance هو NestingMainWindow
        super().__init__()
        self.main_window = main_window_instance
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # --- 1. لوحة التحكم (اليسار) ---
        controls_panel = QFrame()
        controls_panel.setFixedWidth(400)
        controls_layout = QVBoxLayout(controls_panel)
        controls_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        controls_layout.addWidget(self.create_sheet_selection_group())
        controls_layout.addWidget(self.create_ga_params_group())
        controls_layout.addWidget(self.create_general_params_group())
        controls_layout.addStretch()
        controls_layout.addWidget(self.create_actions_group())
        
        # --- 2. لوحة عرض النتائج (اليمين) ---
        results_panel = QFrame()
        results_layout = QVBoxLayout(results_panel)
        results_layout.addWidget(QLabel("<b>Nesting Result Preview:</b>"))
        self.results_scene = QGraphicsScene()
        self.results_view = QGraphicsView(self.results_scene); 
        self.results_view.setBackgroundBrush(QBrush(QColor("#FFFFFF")))
        self.results_view.setRenderHint(self.results_view.renderHints().Antialiasing)
        results_layout.addWidget(self.results_view)
        
        main_layout.addWidget(controls_panel)
        main_layout.addWidget(results_panel)
        self.show_nesting_placeholder()

    def create_sheet_selection_group(self):
        """إنشاء القائمة المنسدلة لاختيار اللوح أو البقايا."""
        group = QGroupBox("Target Sheet / Remnant")
        layout = QVBoxLayout(group)
        self.sheet_combo = QComboBox()
        
        # ربط الإشارات: عندما يتم تحديث جدول الألواح، قم بتحديث هذه القائمة
        if hasattr(self.main_window, 'sheets_tab'):
            # =============================================================
            # ---           التصحيح (تم تغيير .table إلى .sheets_table_view)           ---
            # =============================================================
            self.main_window.sheets_tab.sheets_table_view.model().rowsInserted.connect(self.refresh_sheets_combo)
            self.main_window.sheets_tab.sheets_table_view.model().rowsRemoved.connect(self.refresh_sheets_combo)
            self.main_window.sheets_tab.sheets_table_view.model().dataChanged.connect(self.refresh_sheets_combo) # عند تعديل الاسم

        layout.addWidget(self.sheet_combo)
        self.refresh_sheets_combo() # تحميل الألواح الأولية
        return group

    def create_ga_params_group(self):
        """إنشاء إعدادات الخوارزمية الجينية الحقيقية."""
        group = QGroupBox("Genetic Algorithm Parameters")
        layout = QFormLayout(group)
        self.population_spin = QSpinBox()
        self.population_spin.setRange(10, 200); self.population_spin.setValue(20); self.population_spin.setSingleStep(10)
        self.generations_spin = QSpinBox()
        self.generations_spin.setRange(10, 1000); self.generations_spin.setValue(50); self.generations_spin.setSingleStep(10)
        layout.addRow("Population Size:", self.population_spin)
        layout.addRow("Generations:", self.generations_spin)
        return group

    def create_general_params_group(self):
        """إنشاء الإعدادات العامة للتعشيش."""
        group = QGroupBox("General Parameters")
        layout = QFormLayout(group)
        self.part_spacing_spin = QDoubleSpinBox()
        self.part_spacing_spin.setRange(0, 1000); self.part_spacing_spin.setValue(10.0)
        layout.addRow("Spacing Between Parts (mm):", self.part_spacing_spin)
        return group

    def create_actions_group(self):
        """إنشاء أزرار التحكم الرئيسية."""
        group = QGroupBox("Actions")
        layout = QVBoxLayout(group)
        self.start_button = QPushButton("  Start Nesting")
        self.start_button.setIcon(qta.icon("fa5s.play-circle", color='green')); self.start_button.setIconSize(QSize(24, 24))
        self.start_button.setMinimumHeight(40); self.start_button.clicked.connect(self.start_nesting)
        
        self.stop_button = QPushButton("  Stop Process")
        self.stop_button.setIcon(qta.icon("fa5s.stop-circle", color='red')); self.stop_button.setIconSize(QSize(24, 24))
        self.stop_button.setMinimumHeight(40); self.stop_button.setEnabled(False); self.stop_button.clicked.connect(self.stop_nesting)
        
        self.remnant_button = QPushButton("  Save Remnant")
        self.remnant_button.setIcon(qta.icon("fa5s.save", color='blue')); self.remnant_button.setIconSize(QSize(24, 24))
        self.remnant_button.setMinimumHeight(40); self.remnant_button.clicked.connect(self.save_remnant)
        
        layout.addWidget(self.start_button); layout.addWidget(self.stop_button); layout.addWidget(self.remnant_button)
        return group
    
    def refresh_sheets_combo(self):
        """(وظيفة حقيقية) تحديث القائمة المنسدلة من البيانات المركزية في main_app."""
        current_id = self.sheet_combo.currentData()
        self.sheet_combo.clear()
        for sheet in self.main_window.get_sheets():
            sheet_type = "Remnant" if sheet.geometry.geom_type != 'Polygon' or not sheet.geometry.equals(box(0,0,sheet.width,sheet.height)) else "Sheet"
            self.sheet_combo.addItem(f"{sheet.name} ({sheet.width:.0f}x{sheet.height:.0f} - {sheet_type})", userData=sheet.id)
        
        # محاولة إعادة تحديد العنصر السابق إذا كان لا يزال موجودًا
        if current_id:
            index = self.sheet_combo.findData(current_id)
            if index != -1:
                self.sheet_combo.setCurrentIndex(index)

    def get_params(self):
        """تجميع كل الإعدادات لإرسالها إلى المحرك."""
        return {
            'part_spacing': self.part_spacing_spin.value(),
            'population_size': self.population_spin.value(),
            'generations': self.generations_spin.value(),
            'allowed_rotations': [0, 90, 180, 270], # إعدادات دوران ثابتة حاليًا
        }

    def start_nesting(self):
        """(وظيفة حقيقية) إرسال أمر البدء إلى المتحكم الرئيسي."""
        sheet_id = self.sheet_combo.currentData()
        if not sheet_id: 
            QMessageBox.warning(self, "Error", "Please select a sheet or remnant to nest on."); return
        
        # استدعاء الوظيفة الحقيقية في main_app.py
        self.main_window.start_nesting(self.get_params(), sheet_id)

    def stop_nesting(self):
        """(وظيفة حقيقية) إرسال أمر الإيقاف إلى المتحكم الرئيسي."""
        self.main_window.cancel_nesting()

    def save_remnant(self):
        """(وظيفة حقيقية) إرسال أمر حفظ البقايا إلى المتحكم الرئيسي."""
        if not self.main_window.nesting_results:
             QMessageBox.warning(self, "No Result", "You must run a nest before you can save a remnant.")
             return
        # تحقق من أن النتائج ليست فارغة قبل محاولة الوصول إليها
        if not self.main_window.nesting_results[0]['layout']['placed_parts_geometries']:
            QMessageBox.information(self, "No Parts Placed", "No parts were placed on the sheet. Cannot save a remnant.")
            return

        layout_data = self.main_window.nesting_results[0]['layout'] # استخدام النتيجة الأولى
        self.main_window.save_remnant_from_layout(layout_data)

    def toggle_buttons(self, is_running):
        """تبديل حالة الأزرار أثناء تشغيل المحرك."""
        self.start_button.setEnabled(not is_running)
        self.remnant_button.setEnabled(not is_running)
        self.stop_button.setEnabled(is_running)
        
    def show_nesting_placeholder(self):
        self.results_scene.clear()
        text_item = self.results_scene.addText("Nesting results will be displayed here", QFont("Arial", 12))
        text_item.setDefaultTextColor(QColor("gray"))
        
    def update_progress(self, percentage, message):
        """تحديث واجهة المستخدم أثناء عمل الخوارزمية (يتم استدعاؤها من الخيط)."""
        # (في المستقبل، يمكننا تحديث شريط التقدم هنا إذا أضفناه)
        print(f"Progress: {percentage}% - {message}") # طباعة التقدم في التيرمنال

    def update_results_tree(self, results_data):
        """(وظيفة حقيقية) تحديث عرض النتائج بعد انتهاء التعشيش."""
        self.results_scene.clear()
        if not results_data:
            self.show_nesting_placeholder()
            return

        try:
            # نحن نعرض النتيجة الأولى (والأفضل) فقط
            result = results_data[0]
            layout = result['layout']
            sheet_poly = layout['sheet_poly'] # هذا هو الشكل الحقيقي للوح (أو البقايا)

            # 1. رسم حدود اللوح/البقايا (قد تكون معقدة)
            q_poly_sheet = self.shapely_to_qpolygonf(sheet_poly.exterior)
            self.results_scene.addPolygon(q_poly_sheet, QPen(QColor("#AAAAAA"), 2, Qt.PenStyle.DashLine), QBrush(Qt.GlobalColor.transparent))

            # 2. رسم ثقوب البقايا (إن وجدت)
            for interior_hole in sheet_poly.interiors:
                q_poly_hole = self.shapely_to_qpolygonf(interior_hole)
                self.results_scene.addPolygon(q_poly_hole, QPen(QColor("#AAAAAA"), 1, Qt.PenStyle.DotLine), QBrush(QColor("#f0f0f0")))

            # 3. رسم القطع التي تم تعشيشها (مع ثقوبها)
            part_pen = QPen(QColor("#333333"), 1)
            part_brush = QBrush(QColor(52, 152, 219, 150)) # أزرق شبه شفاف
            hole_brush = QBrush(Qt.GlobalColor.white) # أبيض معتم للثقوب

            for placed_poly in layout['placed_parts_geometries']:
                self.results_scene.addPolygon(self.shapely_to_qpolygonf(placed_poly.exterior), part_pen, part_brush)
                # رسم الثقوب الداخلية للقطعة
                for interior_hole in placed_poly.interiors:
                    self.results_scene.addPolygon(self.shapely_to_qpolygonf(interior_hole), part_pen, hole_brush)

            # 4. (اختياري) رسم القطع التي لم يتم تعشيشها
            # (يمكننا رسمها خارج اللوح إذا أردنا)

            # ضبط العرض ليناسب اللوح بالكامل
            self.results_view.fitInView(q_poly_sheet.boundingRect(), Qt.AspectRatioMode.KeepAspectRatio)
        
        except Exception as e:
            print(f"Error updating results view: {e}")
            self.show_nesting_placeholder()

    def shapely_to_qpolygonf(self, shapely_line_or_poly):
        """وظيفة مساعدة لتحويل إحداثيات Shapely إلى QPolygonF."""
        return QPolygonF([QPointF(x, y) for x, y in shapely_line_or_poly.coords])