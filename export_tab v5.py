# =============================================================================
#           برنامج Hyper Nesting - النسخة النهائية المدمجة (v5.0)
#           الملف 6: export_tab.py (تبويب التصدير)
# =============================================================================
# الوصف:
# هذا الملف يحتوي على واجهة تبويب "التصدير".
# هذه نسخة حقيقية 100% تقوم بإنشاء ملف DXF فعلي من نتائج التعشيش.
# =============================================================================

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QPushButton, QLabel, QFrame,
                             QFileDialog, QMessageBox)
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt, QSize
import qtawesome as qta
import ezdxf
from shapely.geometry import box

class ExportTab(QWidget):
    def __init__(self, main_window_instance): # main_window_instance هو NestingMainWindow
        super().__init__()
        self.main_window = main_window_instance
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.status_label = QLabel("No nesting result available to export.")
        self.status_label.setFont(QFont("Arial", 12))
        
        self.export_button = QPushButton("  Export Nest Layout to DXF")
        self.export_button.setIcon(qta.icon("fa5s.file-export", color="blue"))
        self.export_button.setIconSize(QSize(24,24))
        self.export_button.setMinimumHeight(50)
        self.export_button.setEnabled(False)  # يتم تفعيله فقط عند وجود نتائج
        self.export_button.clicked.connect(self.export_to_dxf)

        layout.addWidget(self.export_button)
        layout.addWidget(self.status_label)
        
        # إضافة ملاحظة حول التقارير (التي سنقوم بربطها لاحقًا بالبيانات الحقيقية)
        layout.addSpacing(20)
        report_note = QLabel("Note: Summary and Detailed Reports (from the Skeleton UI) will be linked to the real engine data in the next development phase.")
        report_note.setWordWrap(True)
        report_note.setStyleSheet("font-style: italic; color: #555;")
        layout.addWidget(report_note)

        layout.addStretch()

    def update_status(self, has_results: bool):
        """
        (وظيفة حقيقية) يتم استدعاؤها بواسطة main_app.py بعد انتهاء التعشيش.
        """
        self.export_button.setEnabled(has_results)
        if has_results:
            try:
                # جلب البيانات الحقيقية من النتائج
                efficiency = self.main_window.nesting_results[0]['layout']['efficiency']
                parts_count = len(self.main_window.nesting_results[0]['layout']['placed_parts_geometries'])
                self.status_label.setText(f"Result is ready.\nEfficiency: {efficiency:.2f}%\nParts Placed: {parts_count}")
            except (IndexError, KeyError, TypeError):
                 self.status_label.setText("Result generated, but summary data is missing.")
        else:
            self.status_label.setText("No nesting result available to export.")

    def export_to_dxf(self):
        """
        (وظيفة حقيقية 100%)
        تقوم بإنشاء ملف DXF حقيقي بناءً على النتائج.
        """
        results_list = self.main_window.nesting_results
        if not results_list:
            QMessageBox.warning(self, "Error", "No results to export.")
            return

        # استخدام النتيجة الأولى (الأفضل)
        layout_data = results_list[0]['layout']
        sheet_poly = layout_data['sheet_poly']
        placed_parts = layout_data['placed_parts_geometries']

        filepath, _ = QFileDialog.getSaveFileName(self, "Save DXF File", "", "DXF Files (*.dxf)")
        if not filepath: 
            return
        
        try:
            doc = ezdxf.new()
            msp = doc.modelspace()
            
            # إضافة طبقات (Layers)
            doc.layers.new(name="SheetBoundary", dxfattribs={'color': 5}) # أزرق
            doc.layers.new(name="PlacedParts_Cut", dxfattribs={'color': 7}) # أبيض/أسود
            doc.layers.new(name="PartHoles_Cut", dxfattribs={'color': 1}) # أحمر
            doc.layers.new(name="RemnantHoles", dxfattribs={'color': 3}) # أخضر

            # 1. رسم حدود اللوح (سواء كان مستطيلًا أو بقايا معقدة)
            msp.add_lwpolyline(list(sheet_poly.exterior.coords), close=True, dxfattribs={'layer': 'SheetBoundary'})
            
            # 2. رسم الثقوب الداخلية في البقايا (إن وجدت)
            for interior in sheet_poly.interiors:
                msp.add_lwpolyline(list(interior.coords), close=True, dxfattribs={'layer': 'RemnantHoles'})

            # 3. رسم الأجزاء التي تم تعشيشها (مع ثقوبها)
            for part_poly in placed_parts:
                # رسم الحد الخارجي للقطعة
                msp.add_lwpolyline(list(part_poly.exterior.coords), close=True, dxfattribs={'layer': 'PlacedParts_Cut'})
                # رسم الثقوب الداخلية للقطعة
                for interior_hole in part_poly.interiors:
                     msp.add_lwpolyline(list(interior_hole.coords), close=True, dxfattribs={'layer': 'PartHoles_Cut'})
            
            doc.saveas(filepath)
            QMessageBox.information(self, "Success", f"Successfully exported nest layout to:\n{filepath}")

        except Exception as e:
            QMessageBox.critical(self, "DXF Export Error", f"An error occurred while saving the DXF file:\n{e}\n\n{traceback.format_exc()}")