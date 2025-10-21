# =============================================================================
# برنامج Hyper Nesting - (الملف 5: nesting_tab.py)
# (نسخة مطابقة للمواصفات - واجهة احترافية كاملة)
# =============================================================================

# الوصف:
# تم إعادة بناء هذا الملف بالكامل ليطابق مواصفات الوورد (Sources 81-99).
# 1. تم بناء الريبون العلوي المعقد.
# 2. تم بناء واجهة النتائج المقسمة (جدول، شجرة، مخطط، معاينة).
# 3. تم دمج المنطق الحقيقي من (v5) داخل الواجهة الجديدة.
# =============================================================================

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFrame,
                             QLabel, QGroupBox, QFormLayout, QDoubleSpinBox, QPushButton,
                             QGraphicsView, QGraphicsScene, QComboBox, QSpinBox, QMessageBox, QProgressBar,
                             QSplitter, QTableView, QHeaderView, QTreeWidget, QTreeWidgetItem, QRadioButton,
                             QAbstractItemView)
from PyQt6.QtGui import (QFont, QColor, QBrush, QPen, QPolygonF, QStandardItemModel,
                         QStandardItem)
from PyQt6.QtCore import Qt, QSize, QPointF
import qtawesome as qta
import traceback
from shapely.geometry import box
import random # (مؤقتاً لمخطط الكفاءة الوهمي)

class NestingTab(QWidget):
    def __init__(self, main_window_instance): # main_window_instance هو NestingMainWindow
        super().__init__()
        self.main_window = main_window_instance
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        # --- 1. بناء شريط الأدوات العلوي (الريبون) ---
        toolbar = self.create_full_toolbar()
        main_layout.addWidget(toolbar)
        line = QFrame(); line.setFrameShape(QFrame.Shape.HLine); line.setFrameShadow(QFrame.Shadow.Sunken)
        main_layout.addWidget(line)
        # --- 2. بناء منطقة النتائج السفلية (المقسمة) ---
        results_splitter = QSplitter(Qt.Orientation.Vertical)
        self.setup_results_table() # إنشاء جدول النتائج
        results_splitter.addWidget(self.results_table_view)
        # لوحة سفلية تحتوي على باقي التفاصيل
        bottom_panel = QWidget()
        bottom_layout = QHBoxLayout(bottom_panel)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        # مقسم أفقي (التفاصيل يسار، المعاينة يمين)
        details_splitter = QSplitter(Qt.Orientation.Horizontal)
        # اللوحة اليسرى (تحتوي على الشجرة والمخطط)
        left_details_panel = QFrame()
        left_details_layout = QVBoxLayout(left_details_panel)
        self.setup_placed_parts_tree() # إنشاء شجرة الأجزاء
        self.setup_efficiency_graph() # إنشاء مخطط الكفاءة
        left_details_layout.addWidget(QLabel("Placed Parts in Selected Layout:"))
        left_details_layout.addWidget(self.placed_parts_tree)
        left_details_layout.addWidget(QLabel("Layout Efficiency:"))
        left_details_layout.addWidget(self.efficiency_view)
        left_details_layout.setStretchFactor(self.placed_parts_tree, 2) # الشجرة تأخذ ضعف مساحة المخطط
        left_details_layout.setStretchFactor(self.efficiency_view, 1)
        # اللوحة اليمنى (المعاينة الكبيرة)
        right_details_panel = QFrame()
        right_details_layout = QVBoxLayout(right_details_panel)
        self.setup_layout_preview() # إنشاء واجهة المعاينة
        right_details_layout.addWidget(QLabel("Current Layout Preview:"))
        right_details_layout.addWidget(self.layout_preview_view)
        details_splitter.addWidget(left_details_panel)
        details_splitter.addWidget(right_details_panel)
        details_splitter.setSizes([400, 700]) # حجم مبدئي (التفاصيل أصغر من المعاينة)
        bottom_layout.addWidget(details_splitter)
        results_splitter.addWidget(bottom_panel)
        results_splitter.setSizes([200, 700]) # الجدول يأخذ مساحة أقل من باقي التفاصيل
        main_layout.addWidget(results_splitter)
        self.refresh_sheets_combo() # تحديث قائمة الألواح عند البدء

    def create_separator(self):
        sep = QFrame();sep.setFrameShape(QFrame.Shape.VLine);sep.setFrameShadow(QFrame.Shadow.Sunken);return sep

    def create_full_toolbar(self):
        """(جديد كلياً) بناء الريبون العلوي المعقد المطابق للمواصفات."""
        toolbar_frame = QFrame()
        toolbar_layout = QHBoxLayout(toolbar_frame)
        toolbar_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        # --- 1. مجموعة التشغيل والألواح ---
        action_group = QGroupBox("Nesting Actions")
        action_layout = QVBoxLayout(action_group)
        self.start_button = QPushButton(" Start Nesting"); self.start_button.setIcon(qta.icon("fa5s.play-circle", color='green')); self.start_button.setIconSize(QSize(24, 24)); self.start_button.setMinimumHeight(40); self.start_button.clicked.connect(self.start_nesting)
        self.stop_button = QPushButton(" Stop Process"); self.stop_button.setIcon(qta.icon("fa5s.stop-circle", color='red')); self.stop_button.setIconSize(QSize(24, 24)); self.stop_button.setMinimumHeight(40); self.stop_button.setEnabled(False); self.stop_button.clicked.connect(self.stop_nesting)
        self.remnant_button = QPushButton(" Save Remnant"); self.remnant_button.setIcon(qta.icon("fa5s.save", color='blue')); self.remnant_button.setIconSize(QSize(24, 24)); self.remnant_button.setMinimumHeight(40); self.remnant_button.clicked.connect(self.save_remnant)
        self.sheet_combo = QComboBox()
        # الربط مع تبويب الألواح (سيتم تفعيله عند تحميل الواجهة بالكامل)
        try:
            if hasattr(self.main_window, 'sheets_tab'):
                model = self.main_window.sheets_tab.sheets_model
                model.rowsInserted.connect(self.refresh_sheets_combo)
                model.rowsRemoved.connect(self.refresh_sheets_combo)
                model.dataChanged.connect(self.refresh_sheets_combo)
        except Exception as e:
            print(f"Could not connect sheet signals yet: {e}")
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_status_label = QLabel("Ready to start nesting...")
        action_layout.addWidget(self.sheet_combo)
        action_layout.addWidget(self.progress_bar)
        action_layout.addWidget(self.progress_status_label)
        action_layout.addWidget(self.start_button)
        action_layout.addWidget(self.stop_button)
        action_layout.addWidget(self.remnant_button)
        toolbar_layout.addWidget(action_group)
        # --- 2. مجموعة المسافات (Spacing) ---
        spacing_group = QGroupBox("Spacing")
        spacing_grid = QFormLayout(spacing_group)
        self.part_spacing_spin = QDoubleSpinBox(); self.part_spacing_spin.setValue(10.0)
        self.top_spacing_spin = QDoubleSpinBox(); self.top_spacing_spin.setValue(5.0)
        self.left_spacing_spin = QDoubleSpinBox(); self.left_spacing_spin.setValue(5.0)
        self.right_spacing_spin = QDoubleSpinBox(); self.right_spacing_spin.setValue(5.0)
        self.bottom_spacing_spin = QDoubleSpinBox(); self.bottom_spacing_spin.setValue(5.0)
        spacing_grid.addRow(QLabel("Part-Part Spacing:"), self.part_spacing_spin)
        spacing_grid.addRow(QLabel("Sheet Margin Top:"), self.top_spacing_spin)
        spacing_grid.addRow(QLabel("Sheet Margin Left:"), self.left_spacing_spin)
        spacing_grid.addRow(QLabel("Sheet Margin Bottom:"), self.bottom_spacing_spin)
        spacing_grid.addRow(QLabel("Sheet Margin Right:"), self.right_spacing_spin)
        toolbar_layout.addWidget(spacing_group)
        # --- 3. مجموعة إعدادات المحرك (Engine Settings) ---
        engine_group = QGroupBox("Engine Settings")
        engine_layout = QVBoxLayout(engine_group)
        ga_form = QFormLayout()
        self.population_spin = QSpinBox(); self.population_spin.setRange(10, 200); self.population_spin.setValue(20); self.population_spin.setSingleStep(10)
        self.generations_spin = QSpinBox(); self.generations_spin.setRange(10, 1000); self.generations_spin.setValue(50); self.generations_spin.setSingleStep(10)
        ga_form.addRow("Population Size:", self.population_spin)
        ga_form.addRow("Generations:", self.generations_spin)
        engine_layout.addLayout(ga_form)
        repeats_group = QGroupBox("Nesting Repeats Strategy")
        repeats_layout = QVBoxLayout(repeats_group)
        self.eff_radio = QRadioButton("Best Efficiency"); self.eff_radio.setChecked(True)
        self.bal_radio = QRadioButton("Balanced Repeats")
        self.rep_radio = QRadioButton("Prefer Repeats")
        repeats_layout.addWidget(self.eff_radio)
        repeats_layout.addWidget(self.bal_radio)
        repeats_layout.addWidget(self.rep_radio)
        engine_layout.addWidget(repeats_group)
        toolbar_layout.addWidget(engine_group)
        # --- 4. مجموعات إضافية (وهمية حالياً) ---
        direction_group = QGroupBox("Nesting Direction")
        direction_label = QLabel("[Direction Control Placeholder]")
        direction_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        direction_layout = QVBoxLayout(direction_group); direction_layout.addWidget(direction_label)
        toolbar_layout.addWidget(direction_group)
        cost_group = QGroupBox("Costing")
        cost_btn = QPushButton(qta.icon("fa5s.calculator"), " Estimate Cost")
        cost_layout = QVBoxLayout(cost_group); cost_layout.addWidget(cost_btn)
        toolbar_layout.addWidget(cost_group)
        toolbar_layout.addStretch()
        return toolbar_frame

    def setup_results_table(self):
        self.results_table_view = QTableView()
        self.results_model = QStandardItemModel()
        self.results_table_view.setModel(self.results_model)
        headers = ['Rank', 'Efficiency (%)', 'Parts Nested', 'Sheets Used', 'Time (s)']
        self.results_model.setHorizontalHeaderLabels(headers)
        self.results_table_view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.results_table_view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.results_table_view.selectionModel().selectionChanged.connect(self.on_result_selected)
        self.results_table_view.setMinimumHeight(100) # ضمان حد أدنى للارتفاع

    def setup_placed_parts_tree(self):
        self.placed_parts_tree = QTreeWidget()
        self.placed_parts_tree.setHeaderLabels(["Placed Parts & Layouts", "Details"])
        self.placed_parts_tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)

    def setup_efficiency_graph(self):
        self.efficiency_scene = QGraphicsScene()
        self.efficiency_view = QGraphicsView(self.efficiency_scene)
        self.efficiency_view.setMaximumHeight(80) # المخطط يكون صغير
        self.show_placeholder_graph(0) # عرض مخطط فارغ

    def setup_layout_preview(self):
        self.layout_preview_scene = QGraphicsScene()
        self.layout_preview_view = QGraphicsView(self.layout_preview_scene)
        self.layout_preview_view.setBackgroundBrush(QBrush(QColor("#FFFFFF")))
        self.layout_preview_view.setRenderHint(self.layout_preview_view.renderHints().Antialiasing)
        self.show_nesting_placeholder()

    def refresh_sheets_combo(self):
        current_id = self.sheet_combo.currentData()
        self.sheet_combo.clear()
        sheets = self.main_window.get_sheets()
        if not sheets:
            self.sheet_combo.addItem("No sheets available. Add sheets.", userData=None)
        for sheet in sheets:
            sheet_type = "Remnant" if sheet.geometry.geom_type != 'Polygon' or not sheet.geometry.equals(box(0,0,sheet.width,sheet.height)) else "Sheet"
            self.sheet_combo.addItem(f"{sheet.name} ({sheet.width:.0f}x{sheet.height:.0f} - {sheet_type})", userData=sheet.id)
        if current_id:
            index = self.sheet_combo.findData(current_id)
            if index != -1: self.sheet_combo.setCurrentIndex(index)

    def get_params(self):
        """(محدث) تجميع كل الإعدادات (من الريبون الجديد) لإرسالها إلى المحرك."""
        strategy = 'efficiency'
        if self.bal_radio.isChecked():
            strategy = 'balanced'
        elif self.rep_radio.isChecked():
            strategy = 'repeats'

        return {
            'part_spacing': self.part_spacing_spin.value(),
            # (تم الربط) مسافات الحواف
            'sheet_margin_top': self.top_spacing_spin.value(),
            'sheet_margin_bottom': self.bottom_spacing_spin.value(),
            'sheet_margin_left': self.left_spacing_spin.value(),
            'sheet_margin_right': self.right_spacing_spin.value(),
            'population_size': self.population_spin.value(),
            'generations': self.generations_spin.value(),
            'allowed_rotations': [0, 90, 180, 270],
            'nesting_strategy': strategy, # (تم الربط) استراتيجية التكرار
        }

    def start_nesting(self):
        """(وظيفة حقيقية) إرسال أمر البدء إلى المتحكم الرئيسي."""
        sheet_id = self.sheet_combo.currentData()
        if not sheet_id:
            QMessageBox.warning(self, "Error", "Please add and select a sheet or remnant to nest on."); return
        # تنظيف الواجهة قبل البدء
        self.results_model.removeRows(0, self.results_model.rowCount())
        self.placed_parts_tree.clear()
        self.show_nesting_placeholder()
        self.show_placeholder_graph(0)
        self.main_window.start_nesting(self.get_params(), sheet_id)

    def stop_nesting(self):
        self.main_window.cancel_nesting()

    def save_remnant(self):
        if not self.main_window.nesting_results:
            QMessageBox.warning(self, "No Result", "You must run a nest before you can save a remnant.")
            return

        if not self.main_window.nesting_results[0]['layout']['placed_parts_geometries']:
            QMessageBox.information(self, "No Parts Placed", "No parts were placed. Cannot save a remnant.")
            return

        layout_data = self.main_window.nesting_results[0]['layout']
        self.main_window.save_remnant_from_layout(layout_data)

    def toggle_buttons(self, is_running):
        self.start_button.setEnabled(not is_running)
        self.remnant_button.setEnabled(not is_running)
        self.stop_button.setEnabled(is_running)

    def show_nesting_placeholder(self):
        self.layout_preview_scene.clear()
        text_item = self.layout_preview_scene.addText("Nesting results will be displayed here", QFont("Arial", 12))
        text_item.setDefaultTextColor(QColor("gray"))

    def show_placeholder_graph(self, efficiency_val):
        self.efficiency_scene.clear()
        w = self.efficiency_view.width() - 20 # عرض النافذة
        if w <= 0: w = 200 # قيمة افتراضية
        h = 30
        self.efficiency_scene.addRect(10, 10, w, h, QPen(QColor("lightgray")), QBrush(QColor("#f0f0f0")))
        if efficiency_val > 0:
            fill_width = (efficiency_val / 100.0) * w
            self.efficiency_scene.addRect(10, 10, fill_width, h, QPen(QColor("darkgreen")), QBrush(QColor("green")))
        text = self.efficiency_scene.addText(f"{efficiency_val:.2f}%")
        text.setDefaultTextColor(QColor("black"))
        text.setPos((w/2), 15)

    def update_progress(self, value: int, message: str):
        """(وظيفة جديدة) تحديث شريط التقدم وحالة العملية."""
        self.progress_bar.setValue(value)
        self.progress_status_label.setText(message)
        QApplication.processEvents() # ضمان تحديث الواجهة

    def update_results(self, results_data):
        """
        (وظيفة محدثة)
        هذه الدالة هي النقطة المركزية لاستقبال النتائج من المحرك.
        تقوم الآن بملء الجدول، ثم تستدعي تحديد أول صف، والذي بدوره
        سيقوم بتحديث باقي المكونات (الشجرة، المخطط، المعاينة).
        """
        self.results_model.removeRows(0, self.results_model.rowCount())
        if not results_data:
            self.show_nesting_placeholder()
            self.show_placeholder_graph(0)
            self.placed_parts_tree.clear()
            return
        # (حالياً المحرك يرجع حل واحد فقط، لكننا سنجهزه لعدة حلول)
        for i, res in enumerate(results_data):
            row = [
                QStandardItem(str(i + 1)), # Rank
                QStandardItem(f"{res['util']:.2f}"),
                QStandardItem(res['parts_nested']),
                QStandardItem("1"), # (قيمة ثابتة حالياً)
                QStandardItem(res['time'])
            ]
            self.results_model.appendRow(row)
        # تحديد الصف الأول في الجدول تلقائياً، هذا سيطلق إشارة on_result_selected
        if self.results_model.rowCount() > 0:
            self.results_table_view.selectRow(0)

    def on_result_selected(self, selected, deselected):
        """
        (وظيفة جديدة)
        يتم إطلاق هذه الدالة عندما يضغط المستخدم على صف في جدول النتائج.
        تقوم بتحديث جميع العروض الأخرى (الشجرة، المخطط، المعاينة) بناءً على هذا الاختيار.
        """
        indexes = selected.indexes()
        if not indexes: return
        try:
            selected_row = indexes[0].row()
            self.main_window.set_active_result_index(selected_row, 'nesting')
            result_data = self.main_window.nesting_results[selected_row]
            layout_info = result_data['layout']
            efficiency = result_data['util']
            sheet_poly = layout_info['sheet_poly']
            placed_parts = layout_info['placed_parts_geometries']
            # 1. تحديث شجرة الأجزاء
            self.placed_parts_tree.clear()
            sheet_item = QTreeWidgetItem(self.placed_parts_tree, [f"Layout 1 (Active)", f"{efficiency:.2f}% Util."])
            sheet_item.setToolTip(1, "Overall material utilization for this layout.")
            sheet_item.setExpanded(True)
            
            # (منطق حقيقي) حساب عدد القطع الفعلية من كل نوع
            parts_summary = {}
            original_parts = self.main_window.get_parts()

            for placed_geom in placed_parts:
                found_match = False
                for original_part in original_parts:
                    # المقارنة الهندسية هي الطريقة الأكثر دقة
                    if original_part.geometry.equals(placed_geom):
                        parts_summary[original_part.name] = parts_summary.get(original_part.name, 0) + 1
                        found_match = True
                        break
                if not found_match:
                    parts_summary["Unknown Part"] = parts_summary.get("Unknown Part", 0) + 1

            for name, qty in parts_summary.items():
                part_item = QTreeWidgetItem(sheet_item, [f"- {name}", f"x{qty}"])
                part_item.setToolTip(0, f"Part '{name}' was placed {qty} time(s) in this layout.")

            # 2. تحديث مخطط الكفاءة
            self.show_placeholder_graph(efficiency)
            # 3. تحديث المعاينة الرئيسية (باستخدام الكود الحقيقي من V5)
            self.update_layout_preview(sheet_poly, placed_parts)
        except Exception as e:
            print(f"Error displaying selected result: {e}")
            print(traceback.format_exc()) # طباعة الخطأ الكامل
            self.show_nesting_placeholder()
            self.show_placeholder_graph(0)
            self.placed_parts_tree.clear()

    def update_layout_preview(self, sheet_poly, placed_parts):
        """(منطق V5 الحقيقي) رسم المعاينة التفصيلية في المكان المخصص لها."""
        self.layout_preview_scene.clear()
        # 1. رسم حدود اللوح/البقايا
        q_poly_sheet = self.shapely_to_qpolygonf(sheet_poly.exterior)
        self.layout_preview_scene.addPolygon(q_poly_sheet, QPen(QColor("#AAAAAA"), 2, Qt.PenStyle.DashLine), QBrush(Qt.GlobalColor.transparent))
        # 2. رسم ثقوب البقايا (إن وجدت)
        for interior_hole in sheet_poly.interiors:
            q_poly_hole = self.shapely_to_qpolygonf(interior_hole)
            self.layout_preview_scene.addPolygon(q_poly_hole, QPen(QColor("#AAAAAA"), 1, Qt.PenStyle.DotLine), QBrush(QColor("#f0f0f0")))
        # 3. رسم القطع التي تم تعشيشها (مع ثقوبها)
        part_pen = QPen(QColor("#333333"), 1)
        part_brush = QBrush(QColor(52, 152, 219, 150)) # أزرق شبه شفاف
        hole_brush = QBrush(Qt.GlobalColor.white)
        for placed_poly in placed_parts:
            self.layout_preview_scene.addPolygon(self.shapely_to_qpolygonf(placed_poly.exterior), part_pen, part_brush)
            for interior_hole in placed_poly.interiors:
                self.layout_preview_scene.addPolygon(self.shapely_to_qpolygonf(interior_hole), part_pen, hole_brush)
        self.layout_preview_view.fitInView(q_poly_sheet.boundingRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def shapely_to_qpolygonf(self, shapely_line_or_poly):
        """(وظيفة مساعدة من V5)"""
        return QPolygonF([QPointF(x, y) for x, y in shapely_line_or_poly.coords])

    def sync_selection(self, index: int):
        self.results_model.blockSignals(True)
        self.results_table_view.selectRow(index)
        self.results_model.blockSignals(False)
