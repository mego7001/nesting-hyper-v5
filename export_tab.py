# =============================================================================
#           برنامج Hyper Nesting - (الملف 6: export_tab.py)
#           (نسخة مطابقة للمواصفات - واجهة احترافية كاملة)
# =============================================================================
# الوصف:
# تم إعادة بناء هذا الملف ليطابق مواصفات الوورد (Sources 107-124).
# 1. تم بناء شريط أدوات التصدير والتقارير الجديد (3 أزرار).
# 2. تم استنساخ واجهة عرض النتائج الكاملة (جدول، شجرة، مخطط، معاينة).
# 3. تم ربط الأزرار بالنوافذ الحوارية الصحيحة من ui_components.py.
# =============================================================================

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFrame,
                             QLabel, QGroupBox, QPushButton, QGraphicsView, QFileDialog,
                             QGraphicsScene, QMessageBox, QSplitter, QTableView, QMainWindow, QDialog,
                             QAbstractItemView,
                             QHeaderView, QTreeWidget, QTreeWidgetItem)
from PyQt6.QtGui import (QFont, QColor, QBrush, QPen, QPolygonF, QStandardItemModel, 
                         QStandardItem)
from PyQt6.QtCore import Qt, QSize, QPointF
import qtawesome as qta
import json
import random, traceback

# --- استيراد النوافذ الحوارية المطلوبة من "صندوق الأدوات" ---
try:
    from ui_components import (DxfExportDialog, SummaryReportViewer, DetailedReportViewer)
except ImportError:
    print("خطأ فادح: لا يمكن العثور على ملف ui_components.py")
    class DxfExportDialog(QDialog): pass
    class SummaryReportViewer(QMainWindow): pass
    class DetailedReportViewer(QMainWindow): pass


class ExportTab(QWidget):
    def __init__(self, main_window_instance): # main_window_instance هو NestingMainWindow
        super().__init__()
        self.main_window = main_window_instance
        self.current_selected_result_data = None # لتخزين بيانات الصف المختار

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)

        # --- 1. بناء شريط أدوات التصدير (الجديد) ---
        toolbar = self.create_export_toolbar()
        main_layout.addWidget(toolbar)
        
        line = QFrame(); line.setFrameShape(QFrame.Shape.HLine); line.setFrameShadow(QFrame.Shadow.Sunken)
        main_layout.addWidget(line)

        # --- 2. بناء منطقة النتائج السفلية (المستنسخة من NestingTab) ---
        results_splitter = QSplitter(Qt.Orientation.Vertical)
        
        self.setup_results_table() 
        results_splitter.addWidget(self.results_table_view)

        bottom_panel = QWidget()
        bottom_layout = QHBoxLayout(bottom_panel)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        
        details_splitter = QSplitter(Qt.Orientation.Horizontal)

        left_details_panel = QFrame()
        left_details_layout = QVBoxLayout(left_details_panel)
        self.setup_placed_parts_tree() 
        self.setup_efficiency_graph() 
        left_details_layout.addWidget(QLabel("Placed Parts in Selected Layout:"))
        left_details_layout.addWidget(self.placed_parts_tree)
        left_details_layout.addWidget(QLabel("Layout Efficiency:"))
        left_details_layout.addWidget(self.efficiency_view)
        left_details_layout.setStretchFactor(self.placed_parts_tree, 2)
        left_details_layout.setStretchFactor(self.efficiency_view, 1)

        right_details_panel = QFrame()
        right_details_layout = QVBoxLayout(right_details_panel)
        self.setup_layout_preview() 
        right_details_layout.addWidget(QLabel("Current Layout Preview:"))
        right_details_layout.addWidget(self.layout_preview_view)
        
        details_splitter.addWidget(left_details_panel)
        details_splitter.addWidget(right_details_panel)
        details_splitter.setSizes([400, 700]) 

        bottom_layout.addWidget(details_splitter)
        results_splitter.addWidget(bottom_panel)
        results_splitter.setSizes([200, 700]) 

        main_layout.addWidget(results_splitter)
        
    def create_tool_button(self, text, icon_name, function_to_connect):
        """وظيفة مساعدة لإنشاء الأزرار (من V5)"""
        button = QPushButton(f"\n{text}")
        button.setIcon(qta.icon(icon_name, color='#333'))
        button.setIconSize(QSize(32, 32))
        button.setFixedSize(QSize(120, 80))
        button.setStyleSheet("QPushButton { border: none; font-size: 9pt; } QPushButton:hover { background-color: #e0e0e0; }")
        button.clicked.connect(function_to_connect)
        return button

    def create_export_toolbar(self):
        """(جديد كلياً) بناء شريط أدوات التصدير المطابق للمواصفات."""
        toolbar_frame = QFrame()
        toolbar_layout = QHBoxLayout(toolbar_frame)
        toolbar_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        # ربط الأزرار بالوظائف الحقيقية لفتح النوافذ
        toolbar_layout.addWidget(self.create_tool_button("DXF/DWG\nExport", "fa5s.file-export", self.open_dxf_export_dialog))
        toolbar_layout.addWidget(self.create_tool_button("Summary\nReport", "fa5s.file-alt", self.open_summary_report))
        toolbar_layout.addWidget(self.create_tool_button("Detailed\nReport", "fa5s.file-invoice", self.open_detailed_report))
        
        toolbar_layout.addStretch()
        return toolbar_frame

    # --- (جديد) دوال الربط لفتح النوافذ الحوارية (منطق حقيقي) ---
    
    def open_dxf_export_dialog(self):
        """(منطق حقيقي) فتح نافذة إعدادات تصدير DXF المتقدمة."""
        if not self.current_selected_result_data:
            QMessageBox.warning(self, "No Result Selected", "Please run a nest and select a result from the table first.")
            return

        dialog = DxfExportDialog(self)
        if dialog.exec():
            settings = dialog.get_settings()
            print("--- DXF Export Settings Applied ---")
            # print(json.dumps(settings, indent=2))

            # 1. طلب مسار الحفظ من المستخدم
            filepath, _ = QFileDialog.getSaveFileName(self, "Save Layout as DXF", "", "DXF Files (*.dxf)")
            if not filepath:
                return # ألغى المستخدم العملية

            # 2. استدعاء وظيفة التصدير الحقيقية في main_window
            try:
                layout_data = self.current_selected_result_data['layout']
                self.main_window.export_layout_to_dxf(layout_data, settings, filepath)
                QMessageBox.information(self, "Export Successful", f"Layout successfully exported to:\n{filepath}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"An error occurred during DXF export:\n{e}\n\n{traceback.format_exc()}")

    def open_summary_report(self):
        """(منطق حقيقي) فتح عارض التقرير الموجز بالبيانات الوهمية (كما في الهيكل)."""
        if not self.main_window.nesting_results:
            QMessageBox.warning(self, "No Results", "No nesting results available to report.")
            return
            
        # TODO: تجميع البيانات الحقيقية من "nesting_results" وإرسالها للعارض
        # (حالياً نرسل بيانات وهمية كما في ملف الهيكل الأصلي)
        mock_data = {
            "job_summary": { "nests": len(self.main_window.nesting_results), "efficiency": self.main_window.nesting_results[0]['util'] },
            "sheet_requirements": [], 
            "parts_list": []
        }
        self.summary_viewer = SummaryReportViewer(mock_data, self)
        self.summary_viewer.show()

    def open_detailed_report(self):
        """(منطق حقيقي) فتح عارض التقرير المفصل."""
        if not self.current_selected_result_data:
            QMessageBox.warning(self, "No Result Selected", "Please select a result from the table to view its detailed report.")
            return

        # إرسال بيانات الحل المحدد حالياً إلى العارض
        # (العارض في ui_components ما زال يستخدم بيانات وهمية جزئياً)
        self.detailed_viewer = DetailedReportViewer([self.current_selected_result_data], self) # إرساله كقائمة
        self.detailed_viewer.show()

    # =========================================================================
    # --- (مستنسخ) دوال بناء الواجهة السفلية وعرض النتائج ---
    # (هذه الدوال مطابقة للتي في nesting_tab.py)
    # =========================================================================

    def setup_results_table(self):
        self.results_table_view = QTableView()
        self.results_model = QStandardItemModel()
        self.results_table_view.setModel(self.results_model)
        headers = ['Rank', 'Efficiency (%)', 'Parts Nested', 'Sheets Used', 'Time (s)']
        self.results_model.setHorizontalHeaderLabels(headers)
        self.results_table_view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.results_table_view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.results_table_view.selectionModel().selectionChanged.connect(self.on_result_selected)
        self.results_table_view.setMinimumHeight(100) 

    def setup_placed_parts_tree(self): 
        self.placed_parts_tree = QTreeWidget()
        self.placed_parts_tree.setHeaderLabels(["Placed Parts & Layouts", "Details"])
        self.placed_parts_tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)

    def setup_efficiency_graph(self): 
        self.efficiency_scene = QGraphicsScene()
        self.efficiency_view = QGraphicsView(self.efficiency_scene)
        self.efficiency_view.setMaximumHeight(80) 
        self.show_placeholder_graph(0) 

    def setup_layout_preview(self): 
        self.layout_preview_scene = QGraphicsScene()
        self.layout_preview_view = QGraphicsView(self.layout_preview_scene)
        self.layout_preview_view.setBackgroundBrush(QBrush(QColor("#FFFFFF")))
        self.layout_preview_view.setRenderHint(self.layout_preview_view.renderHints().Antialiasing)
        self.show_nesting_placeholder()

    def show_nesting_placeholder(self):
        self.layout_preview_scene.clear()
        text_item = self.layout_preview_scene.addText("Select a result from the table", QFont("Arial", 12))
        text_item.setDefaultTextColor(QColor("gray"))
        
    def show_placeholder_graph(self, efficiency_val):
        self.efficiency_scene.clear()
        w = self.efficiency_view.width() - 20
        if w <= 0: w = 200
        h = 30
        self.efficiency_scene.addRect(10, 10, w, h, QPen(QColor("lightgray")), QBrush(QColor("#f0f0f0")))
        if efficiency_val > 0:
            fill_width = (efficiency_val / 100.0) * w
            self.efficiency_scene.addRect(10, 10, fill_width, h, QPen(QColor("darkgreen")), QBrush(QColor("green")))
        text = self.efficiency_scene.addText(f"{efficiency_val:.2f}%")
        text.setDefaultTextColor(QColor("black"))
        text.setPos((w/2), 15)

    def update_results(self, results_data):
        """
        (وظيفة الاستقبال الرئيسية)
        يتم استدعاؤها بواسطة main_app.py لنقل النتائج لهذا التبويب.
        """
        self.results_model.removeRows(0, self.results_model.rowCount())
        if not results_data:
            self.show_nesting_placeholder()
            self.show_placeholder_graph(0)
            self.placed_parts_tree.clear()
            return

        for i, res in enumerate(results_data):
            row = [
                QStandardItem(str(i + 1)), # Rank
                QStandardItem(f"{res['util']:.2f}"),
                QStandardItem(res['parts_nested']),
                QStandardItem("1"), 
                QStandardItem(res['time'])
            ]
            self.results_model.appendRow(row)

        if self.results_model.rowCount() > 0:
            self.results_table_view.selectRow(0)

    def on_result_selected(self, selected, deselected):
        """
        (وظيفة العرض)
        عند اختيار نتيجة من الجدول، يتم عرضها في باقي المكونات.
        """
        indexes = selected.indexes()
        if not indexes: 
            self.current_selected_result_data = None
            return
        
        try:
            selected_row = indexes[0].row()
            self.main_window.set_active_result_index(selected_row, 'export')
            # تخزين بيانات الصف المختار لاستخدامها في التقارير
            self.current_selected_result_data = self.main_window.nesting_results[selected_row] 
            
            layout_info = self.current_selected_result_data['layout']
            efficiency = self.current_selected_result_data['util']
            sheet_poly = layout_info['sheet_poly']
            placed_parts = layout_info['placed_parts_geometries']

            # 1. تحديث شجرة الأجزاء (بنفس المنطق الوهمي المؤقت من NestingTab)
            self.placed_parts_tree.clear()
            sheet_item = QTreeWidgetItem(self.placed_parts_tree, [f"Layout 1 (Active)", f"{efficiency:.2f}% Util."])
            sheet_item.setExpanded(True)
            parts_summary = {}
            original_parts = self.main_window.get_parts()

            # (منطق حقيقي) حساب عدد القطع الفعلية من كل نوع
            for placed_geom in placed_parts:
                found_match = False
                for original_part in original_parts:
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

            # 3. تحديث المعاينة الرئيسية (بالمنطق الحقيقي)
            self.update_layout_preview(sheet_poly, placed_parts)

        except Exception as e:
            self.current_selected_result_data = None
            print(f"Error displaying selected result in Export tab: {e}")

    def update_layout_preview(self, sheet_poly, placed_parts):
        self.layout_preview_scene.clear()
        q_poly_sheet = self.shapely_to_qpolygonf(sheet_poly.exterior)
        self.layout_preview_scene.addPolygon(q_poly_sheet, QPen(QColor("#AAAAAA"), 2, Qt.PenStyle.DashLine), QBrush(Qt.GlobalColor.transparent))
        for interior_hole in sheet_poly.interiors:
            self.layout_preview_scene.addPolygon(self.shapely_to_qpolygonf(interior_hole), QPen(QColor("#AAAAAA"), 1, Qt.PenStyle.DotLine), QBrush(QColor("#f0f0f0")))
        
        part_pen = QPen(QColor("#333333"), 1)
        part_brush = QBrush(QColor(52, 152, 219, 150)) 
        hole_brush = QBrush(Qt.GlobalColor.white) 

        for placed_poly in placed_parts:
            self.layout_preview_scene.addPolygon(self.shapely_to_qpolygonf(placed_poly.exterior), part_pen, part_brush)
            for interior_hole in placed_poly.interiors:
                self.layout_preview_scene.addPolygon(self.shapely_to_qpolygonf(interior_hole), part_pen, hole_brush)

        self.layout_preview_view.fitInView(q_poly_sheet.boundingRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def shapely_to_qpolygonf(self, shapely_line_or_poly):
        return QPolygonF([QPointF(x, y) for x, y in shapely_line_or_poly.coords])

    def sync_selection(self, index: int):
        self.results_model.blockSignals(True)
        self.results_table_view.selectRow(index)
        self.results_model.blockSignals(False)