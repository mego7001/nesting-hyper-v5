# =============================================================================
#           برنامج Hyper Nesting - النسخة النهائية المدمجة (v5.3 - متزامن)
#           الملف 1: main_app.py (الملف الرئيسي والمحرك)
# =============================================================================
# الوصف:
# (تم التعديل النهائي)
# تم تصحيح دالة 'handle_nesting_finished' لتقوم بإرسال النتائج
# إلى كلٍ من nesting_tab و export_tab (لتفعيل الواجهة الجديدة).
# =============================================================================

import sys
import os
import copy
import csv
import time
import random
import json
import uuid
import traceback
from typing import List, Dict, Tuple

import ezdxf
from ezdxf import recover

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QMenuBar,
    QFrame, QStackedWidget, QTabWidget, QMessageBox, QFileDialog, QProgressDialog, QDialog
)
from PyQt6.QtGui import QFont, QCursor
from PyQt6.QtCore import Qt, QSize, QRunnable, QThreadPool, QObject, pyqtSignal

from shapely.geometry import Polygon, MultiPolygon, box, Point, LineString
from shapely.ops import unary_union
from shapely import wkt
from shapely.affinity import scale as shapely_scale, rotate as shapely_rotate, translate as shapely_translate

import qtawesome as qta

try:
    from parts_tab import PartsTab, CadImporterDialog
    from sheets_tab import SheetsTab
    from nesting_tab import NestingTab
    from export_tab import ExportTab
    from ui_components import (
        WelcomePage, PreferencesPage, AddShapeDialog, AddSheetsDialog,
        DxfExportDialog, SummaryReportViewer, DetailedReportViewer, EditSheetDialog
    )
except ImportError as e:
    print(f"!!! خطأ فادح: فشل في استيراد المكونات: {e}")
    print("!!! تأكد من وجود جميع الملفات (parts_tab.py, sheets_tab.py, ...) في نفس المجلد.")
    sys.exit(-1)


# =============================================================================
# --- القسم 1: نماذج البيانات (Data Models) ---
# =============================================================================

class Part:
    """Class to hold all data for a single part."""
    def __init__(self, id, geometry, name, quantity=1, rotation=0, op_type='cut'):
        self.id = id
        self.geometry = geometry  
        self.name = name
        self.quantity = quantity
        self.rotation = rotation
        self.op_type = op_type  

class Sheet:
    """Class to hold all data for a single sheet (or remnant)."""
    def __init__(self, id, width, height, name, quantity=1, priority=1, geometry=None):
        self.id = id
        self.width = width
        self.height = height
        self.name = name
        self.quantity = quantity
        self.priority = priority
        self.geometry = geometry if geometry else box(0, 0, width, height)


# =============================================================================
# --- القسم 2: إشارات التواصل (Worker Signals) ---
# =============================================================================

class WorkerSignals(QObject):
    finished = pyqtSignal(list)  
    error = pyqtSignal(str)      
    progress = pyqtSignal(int, str)  


# =============================================================================
# --- القسم 3: المحرك الحقيقي (Nesting Engine & GA Worker) ---
# =============================================================================

class NestingEngine:
    """
    محرك الرص الفعلي (Bottom-Left Fill).
    """
    def __init__(self, sheet_polygon: Polygon, spacing: float):
        self.sheet_boundary = sheet_polygon
        self.spacing = spacing
        self.placed_parts_union = Polygon()  

    def place_parts(self, parts_to_place: List[Polygon]) -> Tuple[List[Polygon], List[Polygon]]:
        placed_geometries = []
        unplaced_geometries = []

        for part_geom in parts_to_place:
            best_pos = self._find_best_position(part_geom)
            if best_pos:
                placed_geom = shapely_translate(part_geom, xoff=best_pos[0], yoff=best_pos[1])  
                placed_geometries.append(placed_geom)
                buffered_geom = placed_geom.buffer(self.spacing / 2, cap_style=3, join_style=2)
                self.placed_parts_union = unary_union([self.placed_parts_union, buffered_geom])
            else:
                unplaced_geometries.append(part_geom)
        
        return placed_geometries, unplaced_geometries

    def _find_best_position(self, part_polygon: Polygon) -> Tuple[float, float]:
        part_with_spacing = part_polygon.buffer(self.spacing / 2, cap_style=3, join_style=2)
        
        candidate_points = [(self.sheet_boundary.bounds[0], self.sheet_boundary.bounds[1])]
        if not self.placed_parts_union.is_empty:
            geoms_to_check = self.placed_parts_union.geoms if hasattr(self.placed_parts_union, 'geoms') else [self.placed_parts_union]
            for geom in geoms_to_check:
                bounds = geom.bounds
                candidate_points.append((bounds[2], bounds[1])) 
                candidate_points.append((bounds[0], bounds[3])) 

        best_pos = None
        min_score = float('inf')  

        for cx, cy in candidate_points:
            part_bounds = part_with_spacing.bounds
            trial_polygon = shapely_translate(part_with_spacing, cx - part_bounds[0], cy - part_bounds[1])  
            
            if self.sheet_boundary.contains(trial_polygon) and not self.placed_parts_union.intersects(trial_polygon):
                trial_bounds = trial_polygon.bounds
                score = trial_bounds[1] * 10000000 + trial_bounds[0]  
                if score < min_score:
                    min_score = score
                    best_pos = (cx - part_polygon.bounds[0], cy - part_polygon.bounds[1])

        return best_pos

class GeneticAlgorithmWorker(QRunnable):
    """
    المحرك الحقيقي 100%. (يعمل في خيط منفصل).
    """
    def __init__(self, parts: List[Part], sheet: Sheet, params: Dict):
        super().__init__()
        self.params = params
        self.sheet_polygon = sheet.geometry 
        self.signals = WorkerSignals()
        self.is_cancelled = False

        self.parts_pool = []
        for p in parts:
            if p.op_type == 'cut':
                for _ in range(p.quantity):
                    self.parts_pool.append({'id': p.id, 'geometry': p.geometry})
    
    def run(self):
        try:
            start_time = time.time()
            self.signals.progress.emit(0, "Starting Genetic Algorithm...")
            
            population_size = self.params.get('population_size', 20)
            generations = self.params.get('generations', 50)
            allowed_rotations = self.params.get('allowed_rotations', [0, 90, 180, 270])
            
            population = self._initialize_population(population_size, allowed_rotations)
            best_solution_overall = None
            best_fitness_overall = float('inf')

            for gen in range(generations):
                if self.is_cancelled:
                    self.signals.error.emit("Process cancelled by user.")
                    return
                
                self.signals.progress.emit(int(((gen + 1) / generations) * 100), f"Processing Generation {gen+1}/{generations}...")

                fitness_values = [self._evaluate_fitness(chromosome) for chromosome in population]
                
                best_current_idx = min(range(len(fitness_values)), key=fitness_values.__getitem__)
                if fitness_values[best_current_idx] < best_fitness_overall:
                    best_fitness_overall = fitness_values[best_current_idx]
                    best_solution_overall = population[best_current_idx]

                selected = self._selection(population, fitness_values)
                
                next_population = []
                next_population.append(best_solution_overall)  

                while len(next_population) < population_size:
                    p1, p2 = random.sample(selected, 2)
                    c1, c2 = self._crossover(p1, p2, allowed_rotations)
                    self._mutate(c1, allowed_rotations)
                    self._mutate(c2, allowed_rotations)
                    next_population.extend([c1, c2])
                
                population = next_population[:population_size]

            if best_solution_overall is None:
                 raise ValueError("No valid solution found after all generations.")

            # (منطق جديد) تطبيق هوامش اللوح على الشكل النهائي قبل التصدير
            margin_top = self.params.get('sheet_margin_top', 0)
            margin_bottom = self.params.get('sheet_margin_bottom', 0)
            margin_left = self.params.get('sheet_margin_left', 0)
            margin_right = self.params.get('sheet_margin_right', 0)
            bounds = self.sheet_polygon.bounds
            margin_box = box(bounds[0] + margin_left, bounds[1] + margin_bottom,
                             bounds[2] - margin_right, bounds[3] - margin_top)
            
            # استخدام التقاطع لضمان عمله مع البقايا المعقدة
            final_sheet_area = self.sheet_polygon.intersection(margin_box)

            self.signals.progress.emit(100, "Finalizing best solution...")
            final_engine = NestingEngine(final_sheet_area, self.params['part_spacing'])
            final_parts_geom = [shapely_rotate(self.parts_pool[gene['part_idx']]['geometry'], 
                                             gene['rotation'], 
                                             origin='centroid') for gene in best_solution_overall]
            placed, unplaced = final_engine.place_parts(final_parts_geom)
            
            total_parts_area = sum(p.area for p in placed)
            sheet_area = self.sheet_polygon.area
            efficiency = (total_parts_area / final_sheet_area.area) * 100 if final_sheet_area.area > 0 else 0
            
            end_time = time.time()
            time_taken = end_time - start_time
            
            results = [{
                'util': efficiency, 
                'parts_nested': f"{len(placed)} / {len(self.parts_pool)}", 
                'time': f"{time_taken:.2f}s", 
                'layout': {
                    'sheet_poly': self.sheet_polygon,
                    'placed_parts_geometries': placed,
                    'unplaced_parts_geometries': unplaced,
                    'efficiency': efficiency
                }
            }]
            self.signals.finished.emit(results)

        except Exception as e:
            print(traceback.format_exc()) 
            self.signals.error.emit(f"Nesting Engine Failed: {e}")

    def _initialize_population(self, size, rotations):
        population = []
        part_indices = list(range(len(self.parts_pool)))
        for _ in range(size):
            random.shuffle(part_indices)
            chromosome = [{'part_idx': i, 'rotation': random.choice(rotations)} for i in part_indices]
            population.append(chromosome)
        return population

    def _evaluate_fitness(self, chromosome):
        # (منطق جديد) تطبيق هوامش اللوح
        margin_top = self.params.get('sheet_margin_top', 0)
        margin_bottom = self.params.get('sheet_margin_bottom', 0)
        margin_left = self.params.get('sheet_margin_left', 0)
        margin_right = self.params.get('sheet_margin_right', 0)
        bounds = self.sheet_polygon.bounds
        margin_box = box(bounds[0] + margin_left, bounds[1] + margin_bottom,
                         bounds[2] - margin_right, bounds[3] - margin_top)
        
        # استخدام التقاطع لضمان عمله مع البقايا المعقدة
        nesting_area = self.sheet_polygon.intersection(margin_box)

        engine = NestingEngine(nesting_area, self.params['part_spacing'])
        parts_to_place = [shapely_rotate(self.parts_pool[gene['part_idx']]['geometry'], 
                                       gene['rotation'], 
                                       origin='centroid') for gene in chromosome]
        placed, unplaced = engine.place_parts(parts_to_place)
        
        if not placed: return float('inf')

        bounds = unary_union(placed).convex_hull.bounds
        nest_area = (bounds[2] - bounds[0]) * (bounds[3] - bounds[1])
        
        # (منطق جديد) تطبيق استراتيجية التكرار
        strategy = self.params.get('nesting_strategy', 'efficiency')
        penalty = 0
        if strategy == 'repeats':
            unique_part_ids = {self.parts_pool[gene['part_idx']]['id'] for gene in chromosome if gene['part_idx'] < len(placed)}
            penalty = len(unique_part_ids) * self.sheet_polygon.area # عقوبة كبيرة لكل نوع فريد

        return nest_area + (len(unplaced) * self.sheet_polygon.area * 10000) + penalty

    def _selection(self, population, fitness_values, k=3):
        selected = []
        for _ in range(len(population)):
            indices = random.sample(range(len(population)), k)
            best_idx_in_tournament = min(indices, key=lambda i: fitness_values[i])
            selected.append(population[best_idx_in_tournament])
        return selected

    def _crossover(self, p1, p2, rotations, rate=0.9):
        if random.random() > rate: return list(p1), list(p2)
        size = len(p1)
        p1_genes = [g['part_idx'] for g in p1]

        # اختيار نقطتين عشوائيتين للقطع
        start, end = sorted(random.sample(range(size), 2))
        
        # --- (المنطق المحسن باستخدام Sets لتحسين الأداء بشكل كبير) ---
        def create_child(parent1_genes, parent2_genes):
            child_genes = [None] * size
            # 1. نسخ المقطع من الأب الأول
            segment = parent1_genes[start:end+1]
            child_genes[start:end+1] = segment
            segment_set = set(segment)
            
            # 2. ملء الباقي من الأب الثاني بالترتيب
            current_pos = (end + 1) % size
            for gene in parent2_genes:
                if gene not in segment_set:
                    if current_pos == start: current_pos = (end + 1) % size # تخطي المقطع المنسوخ
                    child_genes[current_pos] = gene
                    current_pos = (current_pos + 1) % size
            return child_genes

        c1_final_genes = create_child(p1_genes, [g['part_idx'] for g in p2])
        c2_final_genes = create_child([g['part_idx'] for g in p2], p1_genes)

        c1 = [{'part_idx': i, 'rotation': random.choice(rotations)} for i in c1_final_genes]
        c2 = [{'part_idx': i, 'rotation': random.choice(rotations)} for i in c2_final_genes]
        return c1, c2

    def _mutate(self, chromosome, rotations, rate=0.1):
        if random.random() < rate:
            i1, i2 = random.sample(range(len(chromosome)), 2)
            chromosome[i1], chromosome[i2] = chromosome[i2], chromosome[i1]
        if random.random() < rate: 
            idx = random.randint(0, len(chromosome)-1)
            chromosome[idx]['rotation'] = random.choice(rotations)


# =============================================================================
# --- القسم 4: مساحة العمل الرئيسية (حاوية التبويبات والمنطق المركزي) ---
# =============================================================================
class NestingMainWindow(QWidget):
    """
    العقل المدبر لمساحة العمل (يخزن البيانات وينفذ العمليات).
    """
    def __init__(self, main_controller, parent=None):
        super().__init__(parent)
        self.main_controller = main_controller
        self.parts: List[Part] = []       
        self.sheets: List[Sheet] = []     
        self.nesting_results = []
        self.current_selected_result_index: int = 0
        self.threadpool = QThreadPool()
        self.worker = None

        main_layout = QVBoxLayout(self)
        main_menu_bar = QMenuBar(self)
        main_layout.addWidget(main_menu_bar)

        file_menu = main_menu_bar.addMenu("&File")
        new_action = file_menu.addAction("New Project")
        open_action = file_menu.addAction("Open Project")
        save_action = file_menu.addAction("Save Project")
        save_as_action = file_menu.addAction("Save Project As...")
        file_menu.addSeparator()
        prefs_action = file_menu.addAction("Preferences")
        file_menu.addSeparator()
        close_action = file_menu.addAction("Close Project (Back to Welcome)")
        exit_action = file_menu.addAction("Exit")

        new_action.triggered.connect(self.main_controller.new_project)
        open_action.triggered.connect(self.main_controller.open_project)
        save_action.triggered.connect(self.main_controller.save_project)
        save_as_action.triggered.connect(self.main_controller.save_project_as)
        prefs_action.triggered.connect(self.main_controller.show_preferences_page)
        close_action.triggered.connect(self.main_controller.show_welcome_page)
        exit_action.triggered.connect(self.main_controller.close)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        self.parts_tab = PartsTab(self)
        self.sheets_tab = SheetsTab(self)
        self.nesting_tab = NestingTab(self)
        self.export_tab = ExportTab(self)
        
        self.tabs.addTab(self.parts_tab, qta.icon("fa5s.puzzle-piece"), "Parts")
        self.tabs.addTab(self.sheets_tab, qta.icon("fa5s.layer-group"), "Sheets")
        self.tabs.addTab(self.nesting_tab, qta.icon("fa5s.cogs"), "Nesting")
        self.tabs.addTab(self.export_tab, qta.icon("fa5s.file-export"), "Export & Reports")

    def add_parts_from_importer(self, parts_list: List[Part]):
        """
        (وظيفة جديدة)
        تستقبل قائمة من كائنات Part الجاهزة من نافذة الاستيراد وتضيفها مباشرة.
        """
        if not parts_list: return
        self.parts.extend(parts_list)
        self.parts_tab.update_table_view()
        QMessageBox.information(self, "Import Complete", f"Successfully added {len(parts_list)} new part(s) from the importer.")

    def analyze_dxf_file(self, filepath: str) -> Dict:
        """
        (وظيفة جديدة)
        هذه هي الوظيفة المركزية لتحليل ملف DXF. يتم استدعاؤها من CadImporterDialog.
        تقوم بتحليل الملف وتجميع الأجزاء وإرجاع قاموس منظم بالنتائج.
        """
        try:
            doc, auditor = recover.readfile(filepath)
            if not doc:
                return {"error": f"Could not load '{os.path.basename(filepath)}'. It may be severely corrupted."}
            
            msp = doc.modelspace()
            
            # 1. استخراج الكيانات الخام وطبقاتها
            raw_geometries = list(msp)
            layers_data = {}
            for entity in raw_geometries:
                layer_name = entity.dxf.layer
                if layer_name not in layers_data:
                    layer = doc.layers.get(layer_name)
                    layers_data[layer_name] = {"entities": [], "color": layer.rgb}
                layers_data[layer_name]["entities"].append(entity)

            # =============================================================================
            # --- (الخوارزمية الجديدة) منطق التحليل المعتمد على الهندسة ---
            # =============================================================================
            
            # 2. استخراج كل الكيانات وتحويلها إلى أشكال Shapely
            closed_shapes = []
            open_lines = []
            query = 'LINE ARC SPLINE LWPOLYLINE POLYLINE CIRCLE' # لا نحتاج INSERT هنا
            for entity in msp.query(query):
                try:
                    if entity.dxftype() == 'CIRCLE':
                        geom = Point(entity.dxf.center).buffer(entity.dxf.radius)
                        if geom.is_valid: closed_shapes.append(geom)
                    elif entity.dxftype() in {'LWPOLYLINE', 'POLYLINE'}:
                        if entity.is_closed:
                            points = [(p[0], p[1]) for p in entity.points()]
                            if len(points) >= 3:
                                geom = Polygon(points)
                                if geom.is_valid: closed_shapes.append(geom)
                        else: # خط مفتوح
                            points = [v.xyz for v in entity.flattening(distance=0.1)]
                            if len(points) >= 2:
                                geom = LineString(points)
                                if geom.is_valid: open_lines.append(geom)
                    elif entity.dxftype() in {'LINE', 'ARC', 'SPLINE'}:
                        points = [v.xyz for v in entity.flattening(distance=0.1)]
                        if len(points) >= 2:
                            geom = LineString(points)
                            if geom.is_valid: open_lines.append(geom)
                except Exception:
                    continue # تجاهل الكيانات غير الصالحة

            if not closed_shapes:
                return {"error": "No valid closed shapes (polygons, circles) found in the file."}

            # 3. منطق التجميع الذكي
            processed_parts = []
            outer_frame = max(closed_shapes, key=lambda p: p.area)
            other_shapes = [p for p in closed_shapes if p is not outer_frame]

            # 4. البحث عن الثقوب وخطوط التعليم داخل الإطار الخارجي
            holes_coords = [h.exterior.coords for h in other_shapes if outer_frame.contains(h)]
            mark_lines = [line for line in open_lines if outer_frame.contains(line)]

            # 5. إنشاء الجزء الرئيسي (cut) مع ثقوبه
            main_part_geom = Polygon(outer_frame.exterior.coords, holes_coords)
            main_part_name = f"{os.path.splitext(os.path.basename(filepath))[0]}_Main"
            processed_parts.append(Part(id=uuid.uuid4(), geometry=main_part_geom, name=main_part_name, op_type='cut'))

            # 6. إنشاء أجزاء منفصلة لخطوط التعليم (mark)
            for i, line in enumerate(mark_lines):
                mark_part_name = f"{main_part_name}_BendLine_{i+1}"
                processed_parts.append(Part(id=uuid.uuid4(), geometry=line, name=mark_part_name, op_type='mark'))

            return {"raw_geometries": raw_geometries, "layers": layers_data, "processed_parts": processed_parts}

        except Exception as e:
            return {"error": f"An unexpected error occurred: {e}\n{traceback.format_exc()}"}

    def get_parts(self): return self.parts
    def get_sheets(self): return self.sheets

    # --- 2. منطق إدارة الأجزاء (يتم استدعاؤه بواسطة parts_tab) ---
    
    def add_shape(self, shape_data):
        geom = None
        if shape_data['type'] == 'Rectangle': geom = box(0, 0, shape_data['width'], shape_data['height'])
        elif shape_data['type'] == 'Circle': geom = Point(0, 0).buffer(shape_data['radius'])
        if geom:
            part_id = f"shape_{uuid.uuid4()}"
            part_name = f"{shape_data['type']}_{len(self.parts) + 1}"
            self.parts.append(Part(id=part_id, geometry=geom, name=part_name, quantity=shape_data['quantity'], op_type='cut'))
            self.parts_tab.update_table_view()

    def remove_parts_by_indices(self, indices):
        indices.sort(reverse=True)
        for index in indices:
            if 0 <= index < len(self.parts): del self.parts[index]
        self.parts_tab.update_table_view()
        self.parts_tab.clear_selection_and_preview()

    def update_part_data_from_table(self, row, col_name, value):
        if 0 <= row < len(self.parts):
            part = self.parts[row]
            if col_name == 'quantity': part.quantity = int(value)
            elif col_name == 'name': part.name = str(value)
            elif col_name == 'rotation': part.rotation = int(value)

    def rotate_parts_by_indices(self, indices, angle):
        for index in indices:
            if 0 <= index < len(self.parts):
                part = self.parts[index]
                if part.op_type == 'cut':
                    part.geometry = shapely_rotate(part.geometry, angle, origin='centroid')
                    part.rotation = (part.rotation + angle) % 360
        self.parts_tab.update_table_view()

    # --- 3. منطق إدارة الألواح (يتم استدعاؤه بواسطة sheets_tab) ---

    def add_sheets_from_data(self, sheets_data_list):
        for sheet_info in sheets_data_list:
            sheet_id = f"sheet_{uuid.uuid4()}"
            self.sheets.append(Sheet(id=sheet_id, 
                                     width=sheet_info['width'], 
                                     height=sheet_info['height'], 
                                     name=sheet_info['name'], 
                                     quantity=sheet_info['quantity'], 
                                     priority=sheet_info.get('priority', 1)))
        self.sheets_tab.update_table_view()
        self.nesting_tab.refresh_sheets_combo() # (إضافة): تحديث قائمة التعشيش فوراً

    def remove_sheets_by_indices(self, indices):
        indices.sort(reverse=True)
        for index in indices:
            if 0 <= index < len(self.sheets): del self.sheets[index]
        self.sheets_tab.update_table_view()
        self.nesting_tab.refresh_sheets_combo() # (إضافة): تحديث قائمة التعشيش فوراً
    
    # --- 4. منطق التعشيش وحفظ البقايا (يتم استدعاؤه بواسطة nesting_tab) ---

    def start_nesting(self, params, sheet_id):
        if not self.parts:
            QMessageBox.warning(self, "Missing Data", "Please add parts before starting.")
            return
        parts_to_nest = [p for p in self.parts if p.op_type == 'cut']
        if not parts_to_nest:
            QMessageBox.warning(self, "No Parts", "No 'CUT' type parts found to nest.")
            return

        if not sheet_id:
             QMessageBox.warning(self, "Missing Data", "Please add and select a sheet before starting.")
             return
             
        selected_sheet = next((s for s in self.sheets if s.id == sheet_id), None)
        if not selected_sheet:
             QMessageBox.critical(self, "Error", "Selected sheet not found. It may have been deleted.")
             return

        self.nesting_tab.toggle_buttons(is_running=True)
        self.worker = GeneticAlgorithmWorker(parts_to_nest, selected_sheet, params) 
        self.worker.signals.finished.connect(self.handle_nesting_finished)
        self.worker.signals.error.connect(self.handle_nesting_error)
        self.worker.signals.progress.connect(self.nesting_tab.update_progress)
        self.threadpool.start(self.worker)

    def cancel_nesting(self):
        if self.worker: self.worker.is_cancelled = True # إرسال إشارة الإلغاء
        self.nesting_tab.toggle_buttons(is_running=False)

    # =============================================================================
    # --- (التعديل الأهم: v5.3) ---
    # هذه الدالة ترسل النتائج الآن إلى كلا التبويبين (Nesting و Export)
    # =============================================================================
    def handle_nesting_finished(self, results):
        self.nesting_results = results  
        self.current_selected_result_index = 0
        
        # 1. إرسال النتائج لتبويب التعشيش (بالاسم الجديد للدالة)
        if hasattr(self.nesting_tab, 'update_results'): self.nesting_tab.update_results(results)
        
        # 2. (جديد) إرسال النتائج أيضاً لتبويب التصدير (كما اتفقنا)
        if hasattr(self.export_tab, 'update_results'): self.export_tab.update_results(results)

        # 3. إعادة تفعيل الأزرار
        self.nesting_tab.toggle_buttons(is_running=False)
        
        # (تم حذف self.export_tab.update_status() لأن update_results تقوم بالعمل)
        
        QMessageBox.information(self, "Success", "Nesting process completed.")
        
    def handle_nesting_error(self, error_message):
        self.nesting_tab.toggle_buttons(is_running=False)
        # مسح النتائج من كلا التبويبين عند حدوث خطأ
        if hasattr(self.nesting_tab, 'update_results'): self.nesting_tab.update_results([]) 
        if hasattr(self.export_tab, 'update_results'): self.export_tab.update_results([])
        QMessageBox.critical(self, "Nesting Error", f"An error occurred during nesting:\n{error_message}")

    def save_remnant_from_layout(self, layout):
        try:
            sheet_poly = layout['sheet_poly']
            placed_parts = layout['placed_parts_geometries']
            if not placed_parts:
                QMessageBox.information(self, "No Remnant", "No parts were nested, the original sheet is unused.")
                return

            spacing_to_use = self.nesting_tab.get_params().get('part_spacing', 0) / 2
            placed_union = unary_union([p.buffer(spacing_to_use, cap_style=3, join_style=2) for p in placed_parts])
            remnant_poly = sheet_poly.difference(placed_union)
            
            if remnant_poly.is_empty:
                QMessageBox.information(self, "No Remnant", "No usable remnant area was left."); return

            remnant_polygons = [remnant_poly] if remnant_poly.geom_type == 'Polygon' else list(remnant_poly.geoms)
            saved_count = 0
            for poly in remnant_polygons:
                if poly.area < 1.0: continue # تجاهل البقايا الصغيرة جداً
                
                bounds = poly.bounds
                # تحريك البقايا إلى نقطة الأصل (0,0) لجعلها لوحاً جديداً صالحاً
                translated_poly = shapely_translate(poly, xoff=-bounds[0], yoff=-bounds[1])
                
                remnant_data = {
                    'id': f"remnant_{uuid.uuid4()}",
                    'name': f"Remnant ({int(bounds[2]-bounds[0])}x{int(bounds[3]-bounds[1])})",
                    'width': bounds[2]-bounds[0],
                    'height': bounds[3]-bounds[1],
                    'quantity': 1,
                    'priority': 1,
                    'geometry': translated_poly # استخدام الشكل المنقول إلى الأصل
                }
                self.sheets.append(Sheet(**remnant_data))
                saved_count += 1

            if saved_count > 0:
                self.sheets_tab.update_table_view()
                self.nesting_tab.refresh_sheets_combo()
                QMessageBox.information(self, "Success", f"{saved_count} remnant piece(s) saved successfully.")
            else:
                QMessageBox.information(self, "No Remnant", "No usable remnant area was left after filtering small fragments.")
        
        except Exception as e:
            QMessageBox.critical(self, "Remnant Error", f"Failed to calculate remnant geometry: {e}\n\n{traceback.format_exc()}")

    def export_layout_to_dxf(self, layout_data: Dict, settings: Dict, filepath: str):
        """
        (وظيفة جديدة)
        تصدير نتيجة التعشيش المحددة إلى ملف DXF باستخدام ezdxf.
        """
        doc = ezdxf.new(settings['compatibility']['dxf_version'])
        msp = doc.modelspace()

        # استخراج البيانات من القاموس
        sheet_poly = layout_data.get('sheet_poly')
        placed_parts = layout_data.get('placed_parts_geometries', [])

        # إعدادات الطبقات
        parts_layer = settings['output_parts']['layer_name']
        sheet_layer = settings['output_sheets']['layer_name']

        doc.layers.add(name=parts_layer, color=ezdxf.colors.RED)
        if settings['output_sheets']['enabled']:
            doc.layers.add(name=sheet_layer, color=ezdxf.colors.BLUE, linetype='DASHED')

        def add_shapely_poly_to_msp(polygon, layer):
            """وظيفة مساعدة لرسم مضلع Shapely (مع ثقوبه) في ezdxf."""
            # رسم المحيط الخارجي
            msp.add_lwpolyline(list(polygon.exterior.coords), close=True, dxfattribs={'layer': layer})
            # رسم الثقوب الداخلية
            for interior in polygon.interiors:
                msp.add_lwpolyline(list(interior.coords), close=True, dxfattribs={'layer': layer})

        # 1. رسم اللوح (إذا طُلب)
        if settings['output_sheets']['enabled'] and sheet_poly:
            add_shapely_poly_to_msp(sheet_poly, sheet_layer)

        # 2. رسم الأجزاء المعشّشة
        for part_poly in placed_parts:
            add_shapely_poly_to_msp(part_poly, parts_layer)

        # 3. حفظ الملف
        try:
            doc.saveas(filepath)
        except IOError as e:
            raise IOError(f"Cannot save DXF file to '{filepath}'. Check permissions or path.") from e
        except Exception as e:
            raise Exception(f"An unexpected error occurred with ezdxf: {e}") from e


    # --- 5. منطق حفظ وتحميل المشروع (مدمج بالكامل) ---
    
    def save_project_data(self, filepath):
        """تحويل كل البيانات الحالية (بما في ذلك الأشكال الهندسية) إلى JSON"""
        try:
            project_data = {"parts": [], "sheets": []}
            for part in self.parts:
                project_data["parts"].append({
                    'name': part.name, 'quantity': part.quantity, 'rotation': part.rotation,
                    'op_type': part.op_type, 
                    'geometry_wkt': part.geometry.wkt 
                })
            for sheet in self.sheets:
                project_data["sheets"].append({
                    'name': sheet.name, 'width': sheet.width, 'height': sheet.height,
                    'quantity': sheet.quantity, 'priority': sheet.priority,
                    'is_remnant': sheet.geometry.geom_type != 'Polygon' or not sheet.geometry.equals(box(0,0,sheet.width,sheet.height)),
                    'geometry_wkt': sheet.geometry.wkt
                })
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(project_data, f, indent=4)
            QMessageBox.information(self, "Success", f"Project saved successfully to:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Save Error", f"Failed to save project file.\nError: {e}\n\n{traceback.format_exc()}")

    def load_project_data(self, filepath):
        """قراءة ملف JSON وإعادة بناء كل كائنات الأجزاء والألواح"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.parts.clear()
            self.sheets.clear()
            
            for part_data in data.get("parts", []):
                self.parts.append(Part(
                    id=f"json_part_{uuid.uuid4()}",
                    name=part_data['name'], 
                    quantity=part_data['quantity'], 
                    rotation=part_data['rotation'],
                    op_type=part_data.get('op_type', 'cut'), 
                    geometry=wkt.loads(part_data['geometry_wkt'])
                ))
            
            for sheet_data in data.get("sheets", []):
                geom = wkt.loads(sheet_data['geometry_wkt'])
                self.sheets.append(Sheet(
                    id=f"json_sheet_{uuid.uuid4()}",
                    name=sheet_data['name'], 
                    width=sheet_data['width'], 
                    height=sheet_data['height'],
                    quantity=sheet_data['quantity'], 
                    priority=sheet_data['priority'],
                    geometry=geom
                ))
                
            self.parts_tab.update_table_view()
            self.sheets_tab.update_table_view()
            self.nesting_results = []
            self.nesting_tab.update_results([]) # (استخدام الاسم الموحد الجديد)
            self.export_tab.update_results([]) # (تصفير التبويب التاني)
            
            QMessageBox.information(self, "Success", f"Project loaded successfully from:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Load Error", f"Failed to load project file. The file may be corrupt.\nError: {e}\n\n{traceback.format_exc()}")

    def set_active_result_index(self, index: int, source_tab_id: str):
        if index == self.current_selected_result_index:
            return
        self.current_selected_result_index = index
        if source_tab_id != 'nesting':
            self.nesting_tab.sync_selection(index)
        if source_tab_id != 'export':
            self.export_tab.sync_selection(index)

# =============================================================================
# --- القسم 5: المتحكم الرئيسي (النافذة الخارجية ذات الشريط الجانبي) ---
# =============================================================================
class MainApplicationWindow(QMainWindow):
    """
    النافذة الرئيسية للبرنامج (الهيكل الخارجي).
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hyper Nesting - (Final Merged Version v5.3)")
        # تم حذف منطق تحديد الحجم، سيتم التحكم به بواسطة .showMaximized()
        self.setWindowIcon(qta.icon("fa5s.cogs", color="#004a99"))
        
        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)
        
        self.setup_pages()
        self.show_welcome_page()
        
        self.current_project_path = None 

    def setup_pages(self):
        """إنشاء الصفحات الثلاث الرئيسية وإضافتها إلى الـ StackedWidget."""
        self.welcome_page = WelcomePage(self)
        self.preferences_page = PreferencesPage(self)
        self.nesting_workspace = NestingMainWindow(self, self) 
        
        self.stacked_widget.addWidget(self.welcome_page)
        self.stacked_widget.addWidget(self.nesting_workspace)
        self.stacked_widget.addWidget(self.preferences_page)

    def show_welcome_page(self): self.stacked_widget.setCurrentWidget(self.welcome_page)
    def show_preferences_page(self): self.stacked_widget.setCurrentWidget(self.preferences_page)
    def show_nesting_workspace(self): self.stacked_widget.setCurrentWidget(self.nesting_workspace)

    def new_project(self):
        reply = QMessageBox.question(self, 'New Project', 
                                     "Are you sure you want to start a new project?\nAll unsaved data will be lost.",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.nesting_workspace.parts.clear()
            self.nesting_workspace.sheets = [Sheet(id=str(uuid.uuid4()), name='Default Sheet', width=2440, height=1220, quantity=1)]
            self.nesting_workspace.nesting_results.clear()
            self.nesting_workspace.parts_tab.update_table_view()
            self.nesting_workspace.sheets_tab.update_table_view()
            self.nesting_workspace.nesting_tab.update_results([])
            self.nesting_workspace.export_tab.update_results([])
            self.current_project_path = None
            self.show_nesting_workspace()

    def open_project(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Open Project", "", "HyperNesting Project Files (*.json)")
        if filepath:
            self.nesting_workspace.load_project_data(filepath)
            self.current_project_path = filepath
            self.show_nesting_workspace()

    def save_project(self):
        if self.current_project_path:
            self.nesting_workspace.save_project_data(self.current_project_path)
        else:
            self.save_project_as()

    def save_project_as(self):
        filepath, _ = QFileDialog.getSaveFileName(self, "Save Project As", "", "HyperNesting Project Files (*.json)")
        if filepath:
            if not filepath.lower().endswith('.json'):
                filepath += '.json'
            self.current_project_path = filepath
            self.nesting_workspace.save_project_data(filepath)
            
    # --- (جديد) دوال وهمية للأزرار المعلوماتية ---
    def show_licensing_info(self):
        """(جديد) يعرض رسالة معلومات الترخيص."""
        QMessageBox.information(self, "Licensing", "Licensing feature is not implemented yet.")

    def show_updates_info(self):
        """(جديد) يعرض رسالة معلومات التحديثات."""
        QMessageBox.information(self, "Updates", "Update check feature is not implemented yet.")

    def show_support_info(self):
        """(جديد) يعرض رسالة معلومات الدعم الفني."""
        QMessageBox.information(self, "Technical Support", "Technical support feature is not implemented yet.")

    def show_about_info(self):
        """(جديد) يعرض رسالة "حول البرنامج"."""
        QMessageBox.about(self, "About Hyper Nesting", "Hyper Nesting v5.3\n\nAn advanced nesting solution.\nDeveloped by Gemini Code Assist.")

    def closeEvent(self, event):
        reply = QMessageBox.question(self, 'Exit Confirmation', "Are you sure you want to exit HyperNesting?", 
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, 
                                     QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            if hasattr(self, 'nesting_workspace') and self.nesting_workspace.worker:
                self.nesting_workspace.cancel_nesting() 
            event.accept()
        else:
            event.ignore()

# =============================================================================
# --- القسم 6: نقطة انطلاق البرنامج ---
# =============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # --- (تم التعديل) تحميل وتطبيق ورقة الأنماط المركزية ---
    try:
        with open("style.qss", "r") as f:
            stylesheet = f.read()
        app.setStyleSheet(stylesheet)
    except FileNotFoundError:
        print("Warning: style.qss not found. Running with default OS theme.")
    except Exception as e:
        print(f"Warning: Could not load or apply stylesheet. Error: {e}")

    window = MainApplicationWindow()
    # تم نقل هذا السطر إلى ما بعد إنشاء النافذة لضمان تطبيق الأنماط أولاً
    window.showMaximized()
    sys.exit(app.exec())