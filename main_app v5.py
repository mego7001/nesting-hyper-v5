# =============================================================================
#           برنامج Hyper Nesting - النسخة النهائية المدمجة (v5.2 - مصحح)
#           الملف 1: main_app.py (الملف الرئيسي والمحرك)
# =============================================================================
# الوصف:
# (تم تصحيح خطأ ModuleNotFoundError)
# تم حذف الاعتماد على ezdxf.geom واستبداله بمنطق الاستيراد "التجميع الذكي" (من v4.5)
# لحل مشكلة الثقوب والتوافق مع إصدارات ezdxf الأقدم.
# =============================================================================

import sys
import os
import copy
import csv
import time
import random
import json
import uuid
import traceback  # <-- مدمج: لاستخراج تقارير الأخطاء الكاملة
from typing import List, Dict, Tuple

# --- مكتبات مطلوبة (تأكد من تثبيتها) ---
import ezdxf
from ezdxf import recover
# (تم حذف استيراد ezdxf.geom لأنه تسبب في الانهيار)

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout,
    QVBoxLayout, QPushButton, QLabel, QFrame, QStackedWidget,
    QTabWidget, QMessageBox, QFileDialog, QProgressDialog
)
from PyQt6.QtGui import QFont, QCursor
from PyQt6.QtCore import Qt, QSize, QRunnable, QThreadPool, QObject, pyqtSignal
from shapely.geometry import Polygon, MultiPolygon, box, Point, LineString
from shapely.ops import unary_union
from shapely import wkt
from shapely.affinity import scale as shapely_scale, rotate as shapely_rotate, translate as shapely_translate  # إضافة هذا السطر
import qtawesome as qta

# --- استيراد المكونات من الملفات الـ 5 الأخرى ---
from parts_tab import PartsTab
from sheets_tab import SheetsTab
from nesting_tab import NestingTab
from export_tab import ExportTab
from ui_components import (
    WelcomePage, PreferencesPage, AddShapeDialog, AddSheetsDialog,
    DxfExportDialog, SummaryReportViewer, DetailedReportViewer
)

# =============================================================================
# --- القسم 1: نماذج البيانات (Data Models) ---
# =============================================================================

class Part:
    """Class to hold all data for a single part."""
    def __init__(self, id, geometry, name, quantity=1, rotation=0, op_type='cut'):
        self.id = id
        self.geometry = geometry  # كائن Shapely Polygon (قد يحتوي على ثقوب)
        self.name = name
        self.quantity = quantity
        self.rotation = rotation
        self.op_type = op_type  # 'cut' or 'mark'

class Sheet:
    """Class to hold all data for a single sheet (or remnant)."""
    def __init__(self, id, width, height, name, quantity=1, priority=1, geometry=None):
        self.id = id
        self.width = width
        self.height = height
        self.name = name
        self.quantity = quantity
        self.priority = priority
        # Geometry: Box(0,0,W,H) للوح العادي، أو كائن Polygon معقد للبقايا
        self.geometry = geometry if geometry else box(0, 0, width, height)


# =============================================================================
# --- القسم 2: إشارات التواصل (Worker Signals) ---
# =============================================================================

class WorkerSignals(QObject):
    """
    Defines the signals available from a running worker thread.
    """
    finished = pyqtSignal(list)  # (list) -> قائمة النتائج
    error = pyqtSignal(str)      # (str) -> رسالة الخطأ
    progress = pyqtSignal(int, str)  # (int, str) -> النسبة المئوية، رسالة الحالة


# =============================================================================
# --- القسم 3: المحرك الحقيقي (Nesting Engine & GA Worker) ---
# =============================================================================

class NestingEngine:
    """
    محرك الرص الفعلي (Bottom-Left Fill).
    هذا المحرك هو "العامل" الذي تستخدمه الخوارزمية الجينية لتقييم كل حل.
    """
    def __init__(self, sheet_polygon: Polygon, spacing: float):
        self.sheet_boundary = sheet_polygon
        self.spacing = spacing
        self.placed_parts_union = Polygon()  # اتحاد كل الأجزاء التي تم وضعها

    def place_parts(self, parts_to_place: List[Polygon]) -> Tuple[List[Polygon], List[Polygon]]:
        """محاولة وضع قائمة من الأشكال (بالترتيب) على اللوح."""
        placed_geometries = []
        unplaced_geometries = []

        for part_geom in parts_to_place:
            best_pos = self._find_best_position(part_geom)
            if best_pos:
                placed_geom = shapely_translate(part_geom, xoff=best_pos[0], yoff=best_pos[1])  # استخدام shapely_translate
                placed_geometries.append(placed_geom)
                buffered_geom = placed_geom.buffer(self.spacing / 2, cap_style=3, join_style=2)
                self.placed_parts_union = unary_union([self.placed_parts_union, buffered_geom])
            else:
                unplaced_geometries.append(part_geom)
        
        return placed_geometries, unplaced_geometries

    def _find_best_position(self, part_polygon: Polygon) -> Tuple[float, float]:
        """إيجاد أفضل موضع (أسفل اليسار) لوضع القطعة الحالية."""
        part_with_spacing = part_polygon.buffer(self.spacing / 2, cap_style=3, join_style=2)
        
        candidate_points = [(self.sheet_boundary.bounds[0], self.sheet_boundary.bounds[1])]
        if not self.placed_parts_union.is_empty:
            geoms_to_check = self.placed_parts_union.geoms if hasattr(self.placed_parts_union, 'geoms') else [self.placed_parts_union]
            for geom in geoms_to_check:
                bounds = geom.bounds
                candidate_points.append((bounds[2], bounds[1])) # أعلى اليمين
                candidate_points.append((bounds[0], bounds[3])) # أسفل اليسار

        best_pos = None
        min_score = float('inf')  

        for cx, cy in candidate_points:
            part_bounds = part_with_spacing.bounds
            trial_polygon = shapely_translate(part_with_spacing, cx - part_bounds[0], cy - part_bounds[1])  # استخدام shapely_translate
            
            if self.sheet_boundary.contains(trial_polygon) and not self.placed_parts_union.intersects(trial_polygon):
                trial_bounds = trial_polygon.bounds
                score = trial_bounds[1] * 10000000 + trial_bounds[0]  
                if score < min_score:
                    min_score = score
                    best_pos = (cx - part_polygon.bounds[0], cy - part_polygon.bounds[1])

        return best_pos

class GeneticAlgorithmWorker(QRunnable):
    """
    المحرك الحقيقي 100%.
    يعمل في خيط منفصل (Thread) لتشغيل الخوارزمية الجينية دون تجميد الواجهة.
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

            self.signals.progress.emit(100, "Finalizing best solution...")
            final_engine = NestingEngine(self.sheet_polygon, self.params['part_spacing'])
            final_parts_geom = [shapely_rotate(self.parts_pool[gene['part_idx']]['geometry'], 
                                             gene['rotation'], 
                                             origin='centroid') for gene in best_solution_overall]
            placed, unplaced = final_engine.place_parts(final_parts_geom)
            
            total_parts_area = sum(p.area for p in placed)
            sheet_area = self.sheet_polygon.area
            efficiency = (total_parts_area / sheet_area) * 100 if sheet_area > 0 else 0
            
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
        engine = NestingEngine(self.sheet_polygon, self.params['part_spacing'])
        parts_to_place = [shapely_rotate(self.parts_pool[gene['part_idx']]['geometry'], 
                                       gene['rotation'], 
                                       origin='centroid') for gene in chromosome]
        placed, unplaced = engine.place_parts(parts_to_place)
        
        if not placed: return float('inf')
        
        bounds = unary_union(placed).convex_hull.bounds
        nest_area = (bounds[2] - bounds[0]) * (bounds[3] - bounds[1])
        return nest_area + (len(unplaced) * self.sheet_polygon.area * 10000)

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
        c1_genes = [g['part_idx'] for g in p1]; c2_genes = [g['part_idx'] for g in p2]
        start, end = sorted(random.sample(range(size), 2))
        c1_middle = c1_genes[start:end+1]; c2_middle = c2_genes[start:end+1]
        c1_remaining = [g for g in c2_genes if g not in c1_middle]
        c2_remaining = [g for g in c1_genes if g not in c2_middle]
        c1_final_genes = c1_remaining[:start] + c1_middle + c1_remaining[start:]
        c2_final_genes = c2_remaining[:start] + c2_middle + c2_remaining[start:]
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
    هذه هي "مساحة العمل" التي تحتوي على التبويبات الأربعة.
    وهي أيضًا "العقل" الذي يخزن البيانات (الأجزاء، الألواح) وينفذ العمليات الرئيسية.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parts: List[Part] = []       
        self.sheets: List[Sheet] = []     
        self.nesting_results = []
        self.threadpool = QThreadPool()
        self.worker = None

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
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

    def get_parts(self): return self.parts
    def get_sheets(self): return self.sheets

    # =============================================================================
    # ---  (مدمج v4.5) منطق الاستيراد مع التجميع الذكي للثقوب ومعالجة الأخطاء  ---
    # =============================================================================
    def import_parts_from_files(self, filepaths):
        total_parts_added = 0
        QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))

        for path in filepaths:
            if not path.lower().endswith('.dxf'):
                QMessageBox.warning(self, "Invalid File Type", f"File {os.path.basename(path)} is not a DXF file.")
                continue
            
            # --- الفحص المتقدم للملف (من v4.4) ---
            try:
                try:
                    with open(path, 'rb') as f:
                        initial_bytes = f.read(22)
                    if initial_bytes.startswith(b'AutoCAD Binary DXF'):
                        raise TypeError("Binary DXF")
                    initial_bytes.decode('utf-8') 
                except (UnicodeDecodeError, TypeError):
                    QMessageBox.critical(self, "Import Error: Binary File Detected",
                                         f"The file '{os.path.basename(path)}' appears to be a Binary DXF or has an invalid encoding, which is not supported.\n\n"
                                         "Please re-save it as a text-based ASCII DXF file (e.g., AutoCAD 2013 ASCII DXF).")
                    continue

                doc, auditor = recover.readfile(path)
                if not doc:
                    QMessageBox.critical(self, "Critical DXF Error", f"Could not load '{os.path.basename(path)}'. It may be severely corrupted.")
                    continue
                if auditor.has_errors:
                    print(f"Audit report for {path}: {len(auditor.errors)} errors found and fixed/ignored.")

                # --- دالة مساعدة داخلية لمعالجة الكيانات (من v4.5) ---
                def process_entity(entity, processed_blocks=None):
                    if processed_blocks is None: processed_blocks = set()
                    try:
                        geom, op_type = None, None
                        if entity.dxftype() == 'CIRCLE':
                            center, radius = entity.dxf.center, entity.dxf.radius
                            geom, op_type = Point(center.x, center.y).buffer(radius), 'cut'
                        elif entity.dxftype() in {'LWPOLYLINE', 'POLYLINE'} and entity.is_closed:
                            points = [(p[0], p[1]) for p in entity.points()] if entity.dxftype() == 'LWPOLYLINE' else [(v.dxf.location.x, v.dxf.location.y) for v in entity.vertices]
                            if len(points) >= 3: geom, op_type = Polygon(points), 'cut'
                        elif entity.dxftype() in {'LINE', 'ARC', 'SPLINE'} or (entity.dxftype() in {'LWPOLYLINE', 'POLYLINE'} and not entity.is_closed):
                            # التسطيح (Flattening) مطلوب للتعامل مع الأقواس والخطوط المنحنية
                            points = [v.xyz for v in entity.flattening(distance=0.1)]
                            if len(points) >= 2: geom, op_type = LineString(points), 'mark'
                        elif entity.dxftype() == 'INSERT':
                            block_name = entity.dxf.name
                            if block_name in processed_blocks: return [] # منع التكرار اللانهائي
                            block = doc.blocks.get(block_name)
                            if not block: return []
                            processed_blocks.add(block_name)
                            all_geometries = [geo for sub_entity in block for geo in process_entity(sub_entity, processed_blocks)]
                            processed_blocks.remove(block_name) # السماح بإعادة استخدام البلوك
                            if not all_geometries: return []
                            
                            final_transformed_geoms = []
                            for sub_geom, sub_op_type in all_geometries:
                                if sub_geom:
                                    # تطبيق التحويلات (scale, rotation, insert) الخاصة بالبلوك
                                    if entity.dxf.hasattr('xscale'): sub_geom = shapely_scale(sub_geom, xfact=entity.dxf.xscale, yfact=entity.dxf.yscale, origin=(0, 0))
                                    if entity.dxf.hasattr('rotation'): sub_geom = shapely_rotate(sub_geom, angle=entity.dxf.rotation, origin=(0, 0))
                                    if entity.dxf.hasattr('insert'): sub_geom = shapely_translate(sub_geom, xoff=entity.dxf.insert.x, yoff=entity.dxf.insert.y)
                                    final_transformed_geoms.append((sub_geom, sub_op_type))
                            return final_transformed_geoms
                        return [(geom, op_type)] if geom else []
                    except Exception:
                        return [] # تجاهل الكيانات الفردية التي تسبب خطأ
                
                # --- منطق التجميع الذكي للثقوب (من v4.5) ---
                
                # 1. استخراج كل الأشكال الهندسية الصالحة من الملف إلى قوائم مؤقتة
                all_cut_geoms = []
                all_mark_geoms = []
                
                msp = doc.modelspace()
                query = 'LINE ARC SPLINE LWPOLYLINE POLYLINE CIRCLE INSERT' # <-- الكود الصحيح (بمسافات)
                for entity in msp.query(query):
                    processed_geometries = process_entity(entity)
                    for final_geometry, op_type in processed_geometries:
                        if final_geometry and final_geometry.is_valid:
                            if op_type == 'cut':
                                all_cut_geoms.append(final_geometry)
                            elif op_type == 'mark':
                                all_mark_geoms.append(final_geometry)

                # 2. تجميع أشكال القطع (CUT) التي بداخلها ثقوب
                ungrouped_cuts = list(all_cut_geoms)
                while ungrouped_cuts:
                    # العثور على أكبر شكل متبقي وافتراضه كحد خارجي
                    largest_geom = max(ungrouped_cuts, key=lambda g: g.area)
                    ungrouped_cuts.remove(largest_geom)
                    
                    holes = []
                    remaining_cuts = []
                    
                    # البحث عن كل الأشكال الأخرى التي تقع "بالكامل" داخل هذا الشكل
                    for geom in ungrouped_cuts:
                        if largest_geom.contains(geom):
                            holes.append(geom.exterior.coords) # إضافة الشكل الداخلي كـ "ثقب"
                        else:
                            remaining_cuts.append(geom) # الاحتفاظ به للتكرار القادم (قد يكون قطعة أخرى)
                    
                    # 3. إنشاء القطعة النهائية (بالثقوب إن وجدت)
                    final_part_geom = Polygon(largest_geom.exterior.coords, holes)
                    
                    part_name = f"{os.path.splitext(os.path.basename(path))[0]}_Part_{total_parts_added + 1}"
                    part_id = f"dxf_{part_name}_{uuid.uuid4()}"
                    self.parts.append(Part(id=part_id, geometry=final_part_geom, name=part_name, quantity=1, op_type='cut'))
                    total_parts_added += 1
                    
                    ungrouped_cuts = remaining_cuts # متابعة الحلقة بباقي الأشكال

                # 4. إضافة جميع أشكال التحديد (MARK) كقطع منفصلة
                for mark_geom in all_mark_geoms:
                    part_name = f"{os.path.splitext(os.path.basename(path))[0]}_Mark_{total_parts_added + 1}"
                    part_id = f"dxf_{part_name}_{uuid.uuid4()}"
                    self.parts.append(Part(id=part_id, geometry=mark_geom, name=part_name, quantity=1, op_type='mark'))
                    total_parts_added += 1

            except ezdxf.DXFStructureError as e:
                QMessageBox.critical(self, "Import Error: DXF Structure Problem",
                                     f"The file '{os.path.basename(path)}' has a structural problem.\n\n"
                                     f"<b>This is often caused by an unsupported DXF version or file corruption.</b>\n\n"
                                     f"<b>Recommended Solution:</b>\nOpen the file in a CAD program and 'Save As' to a standard text format like 'AutoCAD 2013 ASCII DXF'.\n\n"
                                     f"<i>Technical Details: {e}</i>")
            except Exception:
                # --- نظام تشخيص الأخطاء الكامل (Traceback) ---
                error_details = traceback.format_exc()
                print("--- UNEXPECTED IMPORT ERROR (TRACEBACK) ---")
                print(error_details)
                print("---------------------------------------------")
                QMessageBox.critical(self, "Unexpected Import Error",
                                     f"An unknown technical error occurred while processing '{os.path.basename(path)}'.\n\n"
                                     "<b>Please check the terminal (console) window for the complete technical details of the error.</b>")
        
        QApplication.restoreOverrideCursor()
        if total_parts_added > 0:
            self.parts_tab.update_table_view()
            QMessageBox.information(self, "Import Complete", f"Successfully created {total_parts_added} new parts (with smart hole detection).")
        elif filepaths:
            QMessageBox.warning(self, "Import Finished", "No new valid, closed parts could be imported.")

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
        self.parts_tab.update_totals_labels()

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

    def remove_sheets_by_indices(self, indices):
        indices.sort(reverse=True)
        for index in indices:
            if 0 <= index < len(self.sheets): del self.sheets[index]
        self.sheets_tab.update_table_view()
    
    # --- 4. منطق التعشيش وحفظ البقايا (يتم استدعاؤه بواسطة nesting_tab) ---

    def start_nesting(self, params, sheet_id):
        if not self.parts:
            QMessageBox.warning(self, "Missing Data", "Please add parts before starting.")
            return
        if not sheet_id:
             QMessageBox.warning(self, "Missing Data", "Please add and select a sheet before starting.")
             return
             
        selected_sheet = next((s for s in self.sheets if s.id == sheet_id), None)
        if not selected_sheet:
             QMessageBox.critical(self, "Error", "Selected sheet not found. It may have been deleted.")
             return

        self.nesting_tab.toggle_buttons(is_running=True)
        self.worker = GeneticAlgorithmWorker([p for p in self.parts], selected_sheet, params) 
        self.worker.signals.finished.connect(self.handle_nesting_finished)
        self.worker.signals.error.connect(self.handle_nesting_error)
        self.worker.signals.progress.connect(self.nesting_tab.update_progress)
        self.threadpool.start(self.worker)

    def cancel_nesting(self):
        if self.worker: self.worker.cancel()
        self.nesting_tab.toggle_buttons(is_running=False)

    def handle_nesting_finished(self, results):
        self.nesting_results = results  
        self.nesting_tab.update_results_tree(results)
        self.nesting_tab.toggle_buttons(is_running=False)
        self.export_tab.update_status(has_results=True)
        QMessageBox.information(self, "Success", "Nesting process completed.")
        
    def handle_nesting_error(self, error_message):
        self.nesting_tab.toggle_buttons(is_running=False)
        self.export_tab.update_status(has_results=False)
        QMessageBox.critical(self, "Nesting Error", f"An error occurred during nesting:\n{error_message}")

    def save_remnant_from_layout(self, layout):
        try:
            sheet_poly = layout['sheet_poly']
            placed_parts = layout['placed_parts_geometries']
            if not placed_parts:
                QMessageBox.information(self, "No Remnant", "No parts were nested, the original sheet is unused.")
                return

            placed_union = unary_union([p.buffer(self.nesting_tab.get_params()['part_spacing'] / 2) for p in placed_parts])
            remnant_poly = sheet_poly.difference(placed_union)
            if remnant_poly.is_empty:
                QMessageBox.information(self, "No Remnant", "No usable remnant area was left."); return

            remnant_polygons = [remnant_poly] if remnant_poly.geom_type == 'Polygon' else list(remnant_poly.geoms)
            saved_count = 0
            for poly in remnant_polygons:
                if poly.area < 1.0: continue 
                
                bounds = poly.bounds
                remnant_data = {
                    'id': f"remnant_{uuid.uuid4()}",
                    'name': f"Remnant ({int(bounds[2]-bounds[0])}x{int(bounds[3]-bounds[1])})",
                    'width': bounds[2]-bounds[0],
                    'height': bounds[3]-bounds[1],
                    'quantity': 1,
                    'priority': 1,
                    'geometry': poly 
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
            QMessageBox.critical(self, "Remnant Error", f"Failed to calculate remnant geometry: {e}")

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
            self.nesting_tab.update_results_tree([])
            self.export_tab.update_status(has_results=False)
            
            QMessageBox.information(self, "Success", f"Project loaded successfully from:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Load Error", f"Failed to load project file. The file may be corrupt.\nError: {e}\n\n{traceback.format_exc()}")


# =============================================================================
# --- القسم 5: المتحكم الرئيسي (النافذة الخارجية ذات الشريط الجانبي) ---
# =============================================================================
class MainApplicationWindow(QMainWindow):
    """
    النافذة الرئيسية للبرنامج (الهيكل الخارجي).
    تدير الشريط الجانبي وتبديل الصفحات (ترحيب، تفضيلات، مساحة العمل).
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hyper Nesting - (Final Merged Version v5.2)")
        self.setGeometry(100, 100, 1600, 900)
        self.setWindowIcon(qta.icon("fa5s.cogs", color='#004a99'))
        
        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0); main_layout.setSpacing(0)
        
        sidebar = self.create_sidebar()
        self.stacked_widget = QStackedWidget()
        
        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.stacked_widget, 1) 
        
        self.setup_pages()
        self.setCentralWidget(main_widget)
        self.show_welcome_page()
        
        self.current_project_path = None 

    def create_sidebar(self):
        """إنشاء الشريط الجانبي الأيسر بكل الأزرار."""
        sidebar = QFrame()
        sidebar.setFixedWidth(250)
        sidebar.setStyleSheet("background-color: #004a99; color: white;")
        layout = QVBoxLayout(sidebar)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.setContentsMargins(15, 20, 15, 20); layout.setSpacing(10)

        buttons_info = [
            ("Welcome", "fa5s.home", self.show_welcome_page),
            ("New Project", "fa5s.file-alt", self.new_project),
            ("Open Project", "fa5s.folder-open", self.open_project),
            ("Save Project", "fa5s.save", self.save_project),
            ("Save Project As...", "fa5s.save", self.save_project_as),
            ("Preferences", "fa5s.cog", self.show_preferences_page),
            ("About", "fa5s.info-circle", lambda: QMessageBox.information(self, "About", "Hyper Nesting v5.2\nFinal Merged Version."))
        ]
        
        for text, icon, func in buttons_info:
            layout.addWidget(self.create_sidebar_button(text, icon, func))
        
        layout.addStretch()
        layout.addWidget(self.create_sidebar_button("Exit", "fa5s.times-circle", self.close))
        return sidebar

    def create_sidebar_button(self, text, icon_name, function):
        button = QPushButton(f"  {text}")
        button.setIcon(qta.icon(icon_name, color='white'))
        button.setIconSize(QSize(20, 20))
        button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        button.setStyleSheet("""
            QPushButton { 
                background-color: transparent; border: none; color: white; 
                padding: 10px; text-align: left; font-size: 12pt;
            } 
            QPushButton:hover { background-color: #005cb3; }
        """)
        button.clicked.connect(function)
        return button

    def setup_pages(self):
        """إنشاء الصفحات الثلاث الرئيسية وإضافتها إلى الـ StackedWidget."""
        self.welcome_page = WelcomePage(self)
        self.preferences_page = PreferencesPage(self)
        self.nesting_workspace = NestingMainWindow(self) 
        
        self.stacked_widget.addWidget(self.welcome_page)
        self.stacked_widget.addWidget(self.preferences_page)
        self.stacked_widget.addWidget(self.nesting_workspace)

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
            self.nesting_workspace.nesting_tab.update_results_tree([])
            self.nesting_workspace.export_tab.update_status(False)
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
    window = MainApplicationWindow()
    window.show()
    sys.exit(app.exec())