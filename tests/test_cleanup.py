import ast
import bisect
import math
import json
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

SOURCE = Path(__file__).resolve().parents[1] / 'SketchCurveCleanerLocalizedAddIn/SketchCurveCleanerLocalizedAddIn.py'


class Collection(list):
    @property
    def count(self):
        return len(self)

    def item(self, i):
        return self[i]

    def add(self, item):
        self.append(item)


def point(x, y, z=0):
    return NS(x=x, y=y, z=z)


def line(name, a, b, constraints=()):
    return NS(entityToken=name, isValid=True, isDeletable=True,
              isFixed=False, isConstruction=False, isReference=False, isLinked=False,
              objectType='adsk::fusion::SketchLine',
              startSketchPoint=NS(geometry=point(*a)), endSketchPoint=NS(geometry=point(*b)),
              sketchDimensions=Collection(), geometricConstraints=Collection(
                  NS(objectType=t) for t in constraints))


def load():
    tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
    nodes = []
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) or (isinstance(n, ast.ClassDef) and n.name in
                ('CleanupSettings', 'CleanupPlan', 'ApplyProgress', 'ApplyCancelled', 'AnalysisCancelled', 'CachedPoint')):
            nodes.append(n)
        elif isinstance(n, ast.Assign):
            try:
                ast.literal_eval(n.value)
            except (ValueError, TypeError):
                continue
            nodes.append(n)
    api = NS(core=NS(ObjectCollection=NS(create=Collection), Point3D=NS(create=point)),
             fusion=NS(SketchLine=NS(classType=lambda: 'adsk::fusion::SketchLine')),
             doEvents=lambda: None)
    env = dict(math=math, time=time, bisect=bisect, adsk=api)
    exec(compile(ast.Module(nodes, []), str(SOURCE), 'exec'), env)
    return env


class CleanupTests(unittest.TestCase):
    def setUp(self):
        self.e = load()
        self.settings = self.e['CleanupSettings']()

    def sketch(self, curves, deletion=None):
        def delete(items):
            for c in items:
                c.isValid = False
            return True
        return NS(name='test', isComputeDeferred=False,
                  sketchCurves=NS(sketchLines=Collection(curves)),
                  parentComponent=NS(parentDesign=NS(deleteEntities=deletion or delete)))

    def plan(self, curves):
        p = self.e['CleanupPlan'](self.sketch(curves), self.settings)
        return p

    def test_bulk_partial_success_is_counted_per_curve(self):
        curves = [line(str(i), (0, 0), (1, 0)) for i in range(3)]
        def partial(items):
            items[0].isValid = False
            return True
        self.assertEqual(self.e['delete_curve_batch'](self.sketch(curves, partial), curves), (1, 2))

    def test_bulk_exception_after_partial_deletion_is_not_retried(self):
        curves = [line(str(i), (0, 0), (1, 0)) for i in range(3)]
        def partial(items):
            items[0].isValid = False
            raise RuntimeError('Fusion failure')
        self.assertEqual(self.e['delete_curve_batch'](self.sketch(curves, partial), curves), (1, 2))

    def test_cancel_between_batches_restores_compute(self):
        curves = [line(str(i), (0, 0), (1, 0)) for i in range(450)]
        p = self.plan(curves)
        p.exact_duplicates_to_delete = curves
        signal = self.e['ApplyCancelled']
        class Progress:
            def __init__(self, *args):
                self.done = 0
            def raise_if_cancelled(self):
                if self.done >= 200:
                    raise signal()
            def advance(self, count=1):
                self.done += count
            def close(self):
                pass
        self.e['ApplyProgress'] = Progress
        self.assertEqual(self.e['apply_cleanup_plan'](p), (200, 0))
        self.assertTrue(p.apply_cancelled)
        self.assertFalse(p.sketch.isComputeDeferred)
        self.assertEqual(sum(c.isValid for c in curves), 250)

    def test_creation_failure_preserves_source(self):
        c = line('source', (0, 0), (2, 0))
        p = self.plan([c])
        p.line_merge_groups = [{'source_curves': [c], 'result_curves': [{'type': 'line'}]}]
        self.e['add_result_curve_to_sketch'] = lambda *args: None
        self.assertEqual(self.e['apply_cleanup_plan'](p), (0, 0))
        self.assertTrue(c.isValid)
        self.assertEqual(p.create_failures, 1)

    def test_nonfixed_constraints_are_protected(self):
        c = line('c', (0, 0), (1, 0), ['adsk::fusion::CoincidentConstraint'])
        self.assertTrue(self.e['curve_has_dimensions_or_nonfixed_constraints'](c))
        c.geometricConstraints = Collection([NS(objectType='adsk::fusion::FixConstraint')])
        self.assertFalse(self.e['curve_has_dimensions_or_nonfixed_constraints'](c))

    def test_duplicate_freed_by_first_batch_is_removed_in_same_apply(self):
        kept = line('keep', (0, 0), (1, 0), ['adsk::fusion::CoincidentConstraint'])
        freed = line('freed', (0, 0), (1, 0), ['adsk::fusion::CoincidentConstraint'])
        first = line('first', (0, 0), (1, 0))
        self.settings.selected_curves = [kept, freed, first]
        p = self.plan(self.settings.selected_curves)
        self.e['plan_exact_duplicate_removal'](p)
        self.assertEqual(p.exact_duplicates_to_delete, [first])
        self.assertEqual(p.deferred_exact_duplicates, [(freed, kept)])
        def delete(items):
            for c in items:
                c.isValid = False
                if c is first:
                    freed.geometricConstraints = Collection()
            return True
        p.sketch.parentComponent.parentDesign.deleteEntities = delete
        self.assertEqual(self.e['apply_cleanup_plan'](p), (2, 0))
        self.assertTrue(kept.isValid)
        self.assertEqual(p.deferred_exact_deleted, 1)

    def test_deferred_duplicate_with_persistent_constraint_is_kept(self):
        kept = line('keep', (0, 0), (1, 0))
        protected = line('protected', (0, 0), (1, 0), ['adsk::fusion::TangentConstraint'])
        p = self.plan([kept, protected])
        p.deferred_exact_duplicates = [(protected, kept)]
        self.assertEqual(self.e['apply_cleanup_plan'](p), (0, 0))
        self.assertTrue(protected.isValid)

    def test_deferred_duplicate_rechecks_geometry_and_survivor(self):
        kept = line('keep', (0, 0), (1, 0))
        moved = line('moved', (0, 0), (2, 0))
        p = self.plan([kept, moved])
        p.deferred_exact_duplicates = [(moved, kept)]
        self.assertEqual(self.e['apply_cleanup_plan'](p), (0, 0))
        moved.endSketchPoint.geometry.x = 1
        kept.isValid = False
        self.assertEqual(self.e['apply_cleanup_plan'](p), (0, 0))
        self.assertTrue(moved.isValid)

    def test_slow_event_pump_does_not_trigger_immediate_repoll(self):
        clock = [10.0]
        calls = []
        self.e['time'] = NS(perf_counter=lambda: clock[0])
        def pump():
            calls.append(True)
            clock[0] += 0.4
        self.e['adsk'].doEvents = pump
        progress = self.e['ApplyProgress'](None, 1)
        progress.dialog = NS(wasCancelled=False)
        progress.cancel_requested()
        progress.cancel_requested()
        self.assertEqual(len(calls), 1)

    def test_point_merges_are_optional_and_preserve_distinct_points(self):
        a = line('a',(0,0),(1,0))
        b = line('b',(1,0),(2,0))
        def junction(x, owner):
            return NS(isValid=True,isFixed=False,isReference=False,isLinked=False,
                      geometry=point(x,0),geometricConstraints=None,sketchDimensions=None,
                      connectedEntities=Collection([owner]))
        p,q,r = junction(1,a),junction(1,b),junction(1.00001,b)
        plan = self.plan([a,b])
        plan.sketch.sketchPoints = Collection([p,q,r])
        self.e['plan_coincident_points'](plan)
        self.assertEqual(plan.point_merge_pairs,[])
        self.settings.merge_coincident_points = True
        self.e['plan_coincident_points'](plan)
        self.assertEqual(plan.point_merge_pairs,[(p,q)])

    def test_point_merge_protects_constraints_and_unselected_curves(self):
        a = line('a',(0,0),(1,0))
        p = NS(isValid=True,isFixed=False,isReference=False,isLinked=False,
               geometricConstraints=None,sketchDimensions=None,connectedEntities=Collection([a]))
        self.assertTrue(self.e['editable_line_point'](p,self.settings))
        self.settings.selected_curves = []
        self.assertFalse(self.e['editable_line_point'](p,self.settings))
        self.settings.selected_curves = None
        p.geometricConstraints = Collection([NS(objectType='adsk::fusion::CoincidentConstraint')])
        self.assertFalse(self.e['editable_line_point'](p,self.settings))

    def test_point_merge_does_not_treat_circle_centers_as_line_junctions(self):
        center = NS(isValid=True,isFixed=False,isReference=False,isLinked=False,
                    geometricConstraints=None,sketchDimensions=None,
                    connectedEntities=Collection([NS(objectType='adsk::fusion::SketchCircle')]))
        self.assertFalse(self.e['editable_line_point'](center,self.settings))

    def test_rounding_bucket_is_not_proof_of_coincidence(self):
        a = line('a',(-.00049,-.00049),(1-.00049,-.00049))
        b = line('b',(.00049,.00049),(1+.00049,.00049))
        self.assertEqual(self.e['line_signature'](a,self.settings),
                         self.e['line_signature'](b,self.settings))
        self.assertFalse(self.e['duplicate_geometry_matches'](a,b,self.settings))

    def test_diverging_long_lines_are_not_redundant(self):
        p = self.plan([line('flat', (0, 0), (100, 0)), line('slope', (0, 0), (100, .04))])
        self.e['plan_redundant_overlapping_line_deletion'](p)
        self.assertEqual(p.redundant_lines_to_delete, [])

    def test_partial_overlap_reported_when_correction_disabled(self):
        p = self.plan([line('a', (0, 0), (2, 0)), line('b', (1, 0), (3, 0))])
        self.e['plan_line_merges'](p)
        self.assertEqual(p.partial_line_overlaps, 1)
        self.assertFalse(p.line_merge_groups)

    def test_partial_overlap_trims_on_original_support(self):
        self.settings.merge_partially_overlapping_lines = True
        p = self.plan([line('a', (0, 0), (2, 0)), line('b', (1, 0), (3, 0))])
        self.e['plan_line_merges'](p)
        self.assertEqual(len(p.line_merge_groups), 1)
        r = p.line_merge_groups[0]['result_curves'][0]
        self.assertEqual((r['start'].x, r['end'].x, r['start'].y, r['end'].y), (2, 3, 0, 0))

    def test_no_bridging_a_gap(self):
        self.settings.merge_partially_overlapping_lines = True
        p = self.plan([line('a', (0, 0), (1, 0)), line('b', (1.0005, 0), (2, 0))])
        self.e['plan_line_merges'](p)
        self.assertEqual(p.line_merge_groups, [])

    def test_protected_line_is_kept_as_cover(self):
        self.settings.merge_partially_overlapping_lines = True
        protected = line('p', (0, 0), (2, 0), ['adsk::fusion::CoincidentConstraint'])
        editable = line('e', (1, 0), (3, 0))
        p = self.plan([editable, protected])
        self.e['plan_line_merges'](p)
        self.assertEqual(p.line_merge_groups[0]['source_curves'], [editable])

    def test_entire_sketch_does_not_silently_use_selection(self):
        self.e['selected_curves_from_ui'] = lambda *args: [object()]
        self.e['prepare_analysis_scope_from_selection'](None, None, self.settings)
        self.assertIsNone(self.settings.selected_curves)

    def test_no_target_does_not_fall_back_to_first_sketch(self):
        app = NS(activeEditObject=None,activeProduct=object())
        ui = NS(activeSelections=Collection())
        self.assertIsNone(self.e['get_target_sketch'](app,ui))

    def test_input_ids_and_translations(self):
        t = ast.parse(SOURCE.read_text(encoding='utf-8'))
        refs = {n.slice.value for n in ast.walk(t) if isinstance(n, ast.Subscript)
                and isinstance(n.value, ast.Name) and n.value.id == '_INPUT_IDS'
                and isinstance(n.slice, ast.Constant)}
        self.assertFalse(refs-set(self.e['_INPUT_IDS']))
        keys = {n.args[0].value for n in ast.walk(t) if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name) and n.func.id == 'tr' and n.args
                and isinstance(n.args[0], ast.Constant)}
        for language in ('en', 'fr'):
            self.assertFalse(keys-set(self.e['_STRINGS'][language]))

    def spline(self, pts, degree=2, knots=(0,0,0,1,1,1), weights=()):
        return NS(isConstruction=False, geometry=NS(getData=lambda:
            (True,[point(*p) for p in pts],degree,list(knots),bool(weights),list(weights),False)))

    def test_nurbs_signature_does_not_confuse_same_endpoints(self):
        a = self.spline([(0,0),(1,1),(2,0)])
        b = self.spline([(0,0),(1,-1),(2,0)])
        fn = self.e['nurbs_spline_signature']
        self.assertNotEqual(fn(a,self.settings),fn(b,self.settings))

    def test_nurbs_reverse_matches_without_approximating(self):
        a = self.spline([(0,0),(1,1),(2,0)])
        b = self.spline([(2,0),(1,1),(0,0)])
        fn = self.e['nurbs_spline_signature']
        self.assertEqual(fn(a,self.settings),fn(b,self.settings))

    def test_nurbs_different_weights_are_not_duplicates(self):
        pts = [(0,0),(1,1),(2,0)]
        fn = self.e['nurbs_spline_signature']
        self.assertNotEqual(fn(self.spline(pts,weights=(1,1,1)),self.settings),
                            fn(self.spline(pts,weights=(1,2,1)),self.settings))

    def test_analysis_deadline_aborts_without_mutation(self):
        curves = [line('a',(0,0),(2,0)),line('b',(1,0),(3,0))]
        p = self.plan(curves)
        p.analysis_deadline = time.perf_counter()-1
        with self.assertRaises(self.e['AnalysisCancelled']):
            self.e['plan_line_merges'](p)
        self.assertTrue(all(c.isValid for c in curves))

    def test_pb7_partial_corrections_preserve_entire_line_coverage(self):
        snapshot = SOURCE.parents[1] / 'work/pb7_batch_result.json'
        if not snapshot.exists():
            self.skipTest('Local pb7 audit fixture not available')
        rows = json.loads(snapshot.read_text())['after']
        curves = [line(str(i), c['a'], c['b']) for i, c in enumerate(rows) if 'a' in c]
        p = self.plan(curves)
        p.settings.merge_partially_overlapping_lines = True
        self.e['plan_line_merges'](p)
        self.assertEqual(p.partial_line_overlaps, 3)
        self.assertEqual(len(p.line_merge_groups), 3)
        replaced = {id(c) for g in p.line_merge_groups for c in g['source_curves']}
        segments = [(c.startSketchPoint.geometry, c.endSketchPoint.geometry)
                    for c in curves if id(c) not in replaced]
        segments += [(r['start'], r['end']) for g in p.line_merge_groups for r in g['result_curves']]
        # Prove complete interval coverage for each original, including the
        # trimmed portions now represented by a different surviving curve.
        for c in curves:
            a,b = c.startSketchPoint.geometry,c.endSketchPoint.geometry
            length = self.e['dist'](a,b)
            if length < 1e-10:
                continue
            ux,uy = (b.x-a.x)/length,(b.y-a.y)/length
            intervals = []
            for start,end in segments:
                if max(self.e['point_line_distance_xy'](start,a,b),
                       self.e['point_line_distance_xy'](end,a,b)) < 1e-8:
                    intervals.append(sorted(((start.x-a.x)*ux+(start.y-a.y)*uy,
                                             (end.x-a.x)*ux+(end.y-a.y)*uy)))
            reach = 0.
            for lo,hi in sorted(intervals):
                if lo <= reach+1e-8:
                    reach = max(reach,hi)
            self.assertGreaterEqual(reach+1e-8,length)


if __name__ == '__main__':
    unittest.main()
