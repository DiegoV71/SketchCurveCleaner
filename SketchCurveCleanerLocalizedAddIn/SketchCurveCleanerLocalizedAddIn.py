# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-only
#
# Sketch Curve Cleaner for Autodesk Fusion 360
# Copyright (C) 2026 RICHARD Francois
#
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License version 3 only,
# as published by the Free Software Foundation.
#
"""Sketch Curve Cleaner 3.0: analyze and clean native or imported sketch curves.

Includes exact NURBS comparison, conservative line overlap trimming, batched
deletion and optional exact line-junction point merging. UI: French/English.
Fusion API operations run on its main thread; cancellation is cooperative.
"""

import math
import time
import traceback

import adsk.core
import adsk.fusion


# -----------------------------------------------------------------------------
# Developer documentation note
# -----------------------------------------------------------------------------
#
# This file intentionally contains detailed docstrings for most functions and
# classes. They describe the purpose of each unit, the parameters expected by
# Fusion 360 or by the cleaner itself, and the returned values when applicable.
# The comments are written in English so that the add-in can be maintained and
# shared more easily, while the command UI remains localized at runtime.
#

# -----------------------------------------------------------------------------
# Add-in identity
# -----------------------------------------------------------------------------

ADDIN_NAME = "Sketch Curve Cleaner"
ADDIN_VERSION = "3.0.0"
ADDIN_AUTHOR = "RICHARD Francois"
ADDIN_LICENSE = "GPL-3.0-only"
ADDIN_COPYRIGHT = "Copyright (C) 2026 RICHARD Francois"
CMD_ID = "FRI2_SketchCurveCleaner_LocalizedPreview_v2"
CMD_NAME_KEY = "cmd_name"
CMD_DESCRIPTION_KEY = "cmd_description"

# Fusion API uses centimeters internally.
# 0.001 cm = 0.01 mm.
DEFAULT_TOLERANCE_CM = 0.001
# Performance guardrails for very dense imported SVG sketches.
MAX_SVG_SPLINES_TO_ANALYZE = 300
MAX_SPLINE_DEFINITION_POINTS = 24
# Hard fail-fast limits used before any expensive Fusion API iteration.
MAX_SAFE_TOTAL_CURVES = 5000
MAX_SAFE_LINES = 5000
MAX_SAFE_SPLINES = 150

# Try these panel IDs first. Fusion internal IDs can vary, so the add-in also
# falls back to known Scripts/Add-Ins panels when needed.
PANEL_CANDIDATES = [
    "SketchModifyPanel",
    "SolidModifyPanel",
    "SurfaceModifyPanel",
    "FormModifyPanel",
]

FALLBACK_PANEL_CANDIDATES = [
    "SolidScriptsAddinsPanel",
    "ToolsAddinsPanel",
]

WORKSPACE_CANDIDATES = [
    "FusionSolidEnvironment",
    "FusionSketchEnvironment",
    "FusionSurfaceEnvironment",
    "FusionFormEnvironment",
]

_handlers = []
_added_controls = []
_added_command_definition = None


# -----------------------------------------------------------------------------
# Localization
# -----------------------------------------------------------------------------

_STRINGS = {'en': {'advanced': 'Advanced options',
        'simple_intro': 'Remove duplicate curves. Analyze first, then apply.',
        'simple_scope': 'Selection only',
        'simple_partial': 'Correct partial overlaps',
        'simple_fixed': 'Clean fixed curves too',
        'merge_points': 'Merge coincident line points',
        'points_planned': 'Coincident points to merge',
        'points_merged': 'Points merged',
        'simple_tolerance': 'Tolerance',
        'simple_hint': 'Click Analyze to see the proposed changes. The original contour is preserved.',
        'simple_analyze': 'Analyze',
        'simple_summary': 'Result',
        'simple_partial_count': 'Partial line overlaps detected',
        'simple_partial_pending': 'Enable partial overlap correction to treat them.',
        'simple_partial_protected': 'Some overlaps are protected by constraints or reference geometry.',
        'simple_ignored': 'Curves outside the analysis scope',
        'simple_failures': 'Operations that failed',
        'simple_protected': 'Protected curves skipped',
        'simple_deferred': 'Additional duplicates, only if their constraints disappear',
        'simple_deferred_deleted': 'Additional duplicates removed after constraint recheck',
        'analysis_count': '{stage}: {count}/{total} curves read. Cancel remains available.',
        'analysis_duplicates': 'Duplicates',
        'analysis_lines': 'Overlapping lines',
        'simple_large_guard': 'This sketch contains {count} curves. Analysis may take a minute. Enable large '
                              'sketches under Advanced options, then click Analyze.',
        'analysis_title': 'Analyzing sketch',
        'analysis_working': 'Reading and comparing curves. Cancel stops analysis without changing the '
                            'sketch.',
        'analysis_cancelled': 'Analysis stopped. No cleanup was applied.',
        'cmd_name': 'Clean Sketch Overlaps',
        'cmd_description': 'Analyze and clean duplicate or overlapping sketch curves.',
        'version_label': 'Version',
        'no_sketch': 'No active or selected sketch was found.\n'
                     '\n'
                     'Edit a sketch, or select a sketch in the Fusion browser, then run the command again.',
        'selected_only': 'Selected geometry only',
        'selected_none': 'Selected geometry only is enabled, but no supported sketch curves are selected. '
                         'Select a few curves in the target sketch, then click Test again.',
        'clean_fixed_duplicates': 'Clean fixed/green duplicate copies safely',
        'merge_lines': 'Merge partially overlapping straight lines (advanced)',
        'allow_large': 'Large sketches',
        'allow_reference': 'Projected curves',
        'allow_constrained': 'Constrained/dimensioned curves',
        'tolerance': 'Tolerance (cm)',
        'test': 'Test',
        'apply': 'Apply',
        'cancel': 'Cancel',
        'summary': 'Preview / result summary',
        'cleanup_completed': 'Cleanup completed.',
        'cleanup_cancelled': 'Cleanup cancelled.',
        'result_sketch': 'Sketch',
        'result_exact': 'Exact duplicates to delete',
        'result_redundant_lines': 'Redundant line segments to delete',
        'result_line_create': 'Merged lines to create',
        'result_analysis_seconds': 'Analysis time',
        'result_apply_seconds': 'Apply time',
        'progress_title': 'Sketch cleanup',
        'progress_remaining': 'Remaining operations: {remaining} / {total}',
        'progress_cancel_note': 'Cancel stops the current cleanup. Already applied changes must be reverted '
                                'with Fusion Undo.',
        'progress_cancelled': 'Cleanup cancelled. Use Fusion Undo to revert already applied changes.',
        'progress_finishing': 'Finishing cleanup...',
        'result_total_delete': 'Total curves to delete/replace',
        'addin_loaded_no_panel': 'The add-in was loaded, but no suitable toolbar panel was found. The '
                                 'command definition was created, but Fusion did not expose the expected '
                                 'panels.'},
 'fr': {'advanced': 'Options avancées',
        'simple_intro': 'Supprimer les doublons. Analyser, puis appliquer.',
        'simple_scope': 'Limiter à la sélection',
        'simple_partial': 'Corriger les chevauchements',
        'simple_fixed': 'Nettoyer aussi les courbes fixées',
        'merge_points': 'Fusionner les points superposés',
        'points_planned': 'Points superposés à fusionner',
        'points_merged': 'Points fusionnés',
        'simple_tolerance': 'Tolérance',
        'simple_hint': 'Cliquez sur Analyser pour voir les modifications proposées. Le contour d’origine est '
                       'conservé.',
        'simple_analyze': 'Analyser',
        'simple_summary': 'Résultat',
        'simple_partial_count': 'Chevauchements partiels de lignes détectés',
        'simple_partial_pending': 'Activez leur correction pour les traiter.',
        'simple_partial_protected': 'Certains chevauchements sont protégés par des contraintes ou des '
                                    'références.',
        'simple_ignored': 'Courbes hors du périmètre d’analyse',
        'simple_failures': 'Opérations en échec',
        'simple_protected': 'Courbes protégées ignorées',
        'simple_deferred': 'Doublons supplémentaires, seulement si leurs contraintes disparaissent',
        'simple_deferred_deleted': 'Doublons supplémentaires supprimés après contrôle des contraintes',
        'analysis_count': '{stage} : {count}/{total} courbes lues. Annulation disponible.',
        'analysis_duplicates': 'Doublons',
        'analysis_lines': 'Chevauchements de lignes',
        'simple_large_guard': "Cette esquisse contient {count} courbes. L'analyse peut prendre une minute. "
                              'Autorisez les grandes esquisses dans Options avancées, puis cliquez sur '
                              'Analyser.',
        'analysis_title': 'Analyse de l’esquisse',
        'analysis_working': 'Lecture et comparaison des courbes. Annuler arrête l’analyse sans modifier '
                            'l’esquisse.',
        'analysis_cancelled': 'Analyse arrêtée. Aucun nettoyage n’a été appliqué.',
        'cmd_name': 'Nettoyer les superpositions d’esquisse',
        'cmd_description': 'Analyser et nettoyer les courbes dupliquées ou superposées.',
        'version_label': 'Version',
        'no_sketch': 'Aucune esquisse active ou sélectionnée n’a été trouvée.\n'
                     '\n'
                     'Édite une esquisse, ou sélectionne une esquisse dans le navigateur Fusion, puis '
                     'relance la commande.',
        'selected_only': 'Géométrie sélectionnée uniquement',
        'selected_none': 'L’option géométrie sélectionnée uniquement est activée, mais aucune courbe '
                         'd’esquisse prise en charge n’est sélectionnée. Sélectionnez quelques courbes dans '
                         'l’esquisse cible, puis cliquez à nouveau sur Test.',
        'clean_fixed_duplicates': 'Nettoyer les copies fixées/vertes en sécurité',
        'merge_lines': 'Fusionner les lignes droites partiellement superposées (avancé)',
        'allow_large': 'Grandes esquisses',
        'allow_reference': 'Courbes projetées',
        'allow_constrained': 'Courbes contraintes/cotées',
        'tolerance': 'Tolérance (cm)',
        'test': 'Test',
        'apply': 'Appliquer',
        'cancel': 'Annuler',
        'summary': 'Résumé de prévisualisation / résultat',
        'cleanup_completed': 'Nettoyage terminé.',
        'cleanup_cancelled': 'Nettoyage annulé.',
        'result_sketch': 'Esquisse',
        'result_exact': 'Doublons exacts à supprimer',
        'result_redundant_lines': 'Segments de ligne redondants à supprimer',
        'result_analysis_seconds': 'Temps d’analyse',
        'result_apply_seconds': 'Temps d’application',
        'progress_title': 'Nettoyage de l’esquisse',
        'progress_remaining': 'Opérations restantes : {remaining} / {total}',
        'progress_cancel_note': 'Annuler arrête le traitement en cours. Les modifications déjà effectuées '
                                'devront être annulées avec Undo de Fusion.',
        'progress_cancelled': 'Nettoyage annulé. Utilisez Undo de Fusion pour annuler les modifications déjà '
                              'effectuées.',
        'progress_finishing': 'Finalisation du nettoyage...',
        'result_line_create': 'Lignes fusionnées à créer',
        'result_total_delete': 'Total de courbes à supprimer/remplacer',
        'addin_loaded_no_panel': 'L’add-in est chargé, mais aucun panneau de barre d’outils adapté n’a été '
                                 'trouvé. La commande a été créée, mais Fusion n’a pas exposé les panneaux '
                                 'attendus.'}}

def detect_language():
    """Return a small language code such as 'en' or 'fr'."""
    try:
        app = adsk.core.Application.get()
        lang = app.preferences.generalPreferences.userLanguage

        # Compare with known enum names when available.
        try:
            if lang == adsk.core.UserLanguages.FrenchLanguage:
                return "fr"
            if lang == adsk.core.UserLanguages.EnglishLanguage:
                return "en"
        except:
            pass

        text = str(lang).lower()
        if "french" in text or "fran" in text or text.startswith("fr"):
            return "fr"
        if "english" in text or text.startswith("en"):
            return "en"

    except:
        pass

    return "en"


def tr(key):
    """Return the localized user-interface string for a translation key."""
    lang = detect_language()
    return _STRINGS.get(lang, _STRINGS["en"]).get(key, _STRINGS["en"].get(key, key))


# -----------------------------------------------------------------------------
# Settings and plan containers
# -----------------------------------------------------------------------------

class CleanupSettings:
    """Container for all user-selectable cleanup options."""
    def __init__(self):
        """Initialize cleanup settings with safe default values."""
        self.tolerance_cm = DEFAULT_TOLERANCE_CM
        self.delete_exact_duplicates = True
        self.delete_redundant_overlapping_lines = True
        self.clean_fixed_duplicate_geometry = True
        self.force_exact_duplicate_deletion = False
        self.merge_partially_overlapping_lines = False
        self.merge_partially_overlapping_circular_curves = False
        self.treat_near_straight_splines_as_lines = False
        self.allow_large_sketch_analysis = False
        self.selected_geometry_only = False
        self.selected_curves = None
        self.merge_coincident_points = False
        self.auto_selected_geometry_scope = False
        self.line_only_fast_mode = False
        self.ignore_fixed_geometry = True
        self.max_safe_total_curves = MAX_SAFE_TOTAL_CURVES
        self.max_safe_lines = MAX_SAFE_LINES
        self.max_safe_splines = MAX_SAFE_SPLINES
        self.max_svg_splines_to_analyze = MAX_SVG_SPLINES_TO_ANALYZE
        self.allow_reference_geometry = False
        self.allow_constrained_or_dimensioned = False
        self.merge_construction_and_normal = False


class CleanupPlan:
    """Represents the full set of changes proposed for one sketch."""
    def __init__(self, sketch, settings):
        """Create an empty cleanup plan for a sketch."""
        self.sketch = sketch
        self.settings = settings
        self.exact_duplicates_to_delete = []
        self.redundant_lines_to_delete = []
        self.line_merge_groups = []
        self.circular_merge_groups = []
        self.protected_skipped = 0
        self.constrained_groups_skipped = 0
        self.unsupported_skipped = 0
        self.svg_straight_spline_candidates = 0
        self.svg_spline_candidates_skipped = 0
        self.ignored_splines_due_to_svg_disabled = 0
        self.fixed_geometry_skipped = 0
        self.active_guard_curve_count = 0
        self.delete_failures = 0
        self.used_test_plan_for_apply = False
        self.apply_cancelled = False
        self.analysis_seconds = 0.0
        self.apply_seconds = 0.0
        self.partial_line_overlaps = 0
        self.partial_line_overlaps_protected = 0
        self.create_failures = 0
        self.point_merge_pairs = []
        self.points_merged = 0
        self.point_merge_failures = 0

    def all_curves_to_delete_or_replace(self):
        """Return every source curve affected by the plan."""
        curves = []
        curves.extend(self.exact_duplicates_to_delete)
        curves.extend(self.redundant_lines_to_delete)

        for group in self.line_merge_groups:
            curves.extend(group["source_curves"])

        for group in self.circular_merge_groups:
            curves.extend(group["source_curves"])

        # Preserve order and remove duplicates by object identity.
        result = []
        seen = set()
        for curve in curves:
            try:
                key = curve.entityToken
            except:
                key = id(curve)

            if key not in seen:
                seen.add(key)
                result.append(curve)

        return result

    def has_changes(self):
        """Check whether the plan contains any actual modification."""
        return bool(self.point_merge_pairs or self.all_curves_to_delete_or_replace())


# -----------------------------------------------------------------------------
# Geometry helpers
# -----------------------------------------------------------------------------

def tol(settings):
    """Return the active geometric tolerance."""
    return settings.tolerance_cm


def q(value, settings):
    """Quantize a floating-point value using the active tolerance."""
    return int(round(float(value) / tol(settings)))


def qpt(point, settings):
    """Quantize a Fusion Point3D into a hashable tuple."""
    return (
        q(point.x, settings),
        q(point.y, settings),
        q(point.z, settings),
    )


def make_point3d(x, y, z=0.0):
    """Create a Fusion 360 Point3D object."""
    return adsk.core.Point3D.create(float(x), float(y), float(z))


def dist(a, b):
    """Compute the 3D Euclidean distance between two Fusion points."""
    return math.sqrt(
        (a.x - b.x) ** 2 +
        (a.y - b.y) ** 2 +
        (a.z - b.z) ** 2
    )


def normalize_angle(angle):
    """Normalize an angle to the interval [0, 2*pi)."""
    two_pi = 2.0 * math.pi
    angle = angle % two_pi
    if angle < 0:
        angle += two_pi
    return angle


def angle_from_center(center, point):
    """Compute the polar angle of a point around a center."""
    return normalize_angle(math.atan2(point.y - center.y, point.x - center.x))


def make_point_on_circle(center, radius, angle):
    """Create a point on a circle at a given angle."""
    return make_point3d(
        center.x + radius * math.cos(angle),
        center.y + radius * math.sin(angle),
        center.z,
    )


def normalize_dir_xy(dx, dy, settings):
    """Normalize a 2D direction vector and force a unique orientation."""
    length = math.sqrt(dx * dx + dy * dy)
    if length <= tol(settings):
        return None

    ux = dx / length
    uy = dy / length

    if ux < -tol(settings) or (abs(ux) <= tol(settings) and uy < -tol(settings)):
        ux = -ux
        uy = -uy

    return ux, uy


def collection_count(obj):
    """Safely read the count of a Fusion collection-like object."""
    try:
        return int(obj.count)
    except:
        return 0


def safe_count_property(obj, name):
    """Safely read a collection count from an object property."""
    try:
        return collection_count(getattr(obj, name))
    except:
        return 0


def safe_bool_property(obj, name, default=False):
    """Safely read a boolean property from an object."""
    try:
        return bool(getattr(obj, name))
    except:
        return default


def is_reference_or_linked(curve):
    """Check whether a curve is projected, referenced or linked."""
    try:
        if curve.isReference:
            return True
    except:
        pass

    try:
        if curve.isLinked:
            return True
    except:
        pass

    return False


def is_deletable_candidate(curve, settings, plan=None):
    """Check whether a curve may be modified by the cleanup plan."""
    try:
        if not curve.isValid:
            return False
    except:
        pass

    if is_reference_or_linked(curve) and not settings.allow_reference_geometry:
        if plan:
            plan.protected_skipped += 1
        return False

    try:
        if not curve.isDeletable:
            return False
    except:
        pass

    return True


def curve_has_constraints_or_dimensions(curve):
    """Check whether a curve has dimensions, constraints or fixed state."""
    return (
        safe_count_property(curve, "sketchDimensions") > 0
        or safe_count_property(curve, "geometricConstraints") > 0
        or safe_bool_property(curve, "isFixed", False)
    )


def curve_has_dimensions_or_nonfixed_constraints(curve):
    """Protect dimensions and every geometric constraint except an explicit fix."""
    if safe_count_property(curve, "sketchDimensions") > 0:
        return True
    try:
        constraints = curve.geometricConstraints
        for i in range(constraints.count):
            if constraints.item(i).objectType != "adsk::fusion::FixConstraint":
                return True
    except Exception:
        # Unknown constraint types must not silently disable protection.
        return safe_count_property(curve, "geometricConstraints") > 0
    return False


def group_has_constraints_or_dimensions(curves):
    """Check whether any curve in a group is constrained or dimensioned."""
    return any(curve_has_constraints_or_dimensions(c) for c in curves)


def construction_key(curve, settings):
    """Return the construction-normal grouping key for a curve."""
    if settings.merge_construction_and_normal:
        return "mixed"
    try:
        return bool(curve.isConstruction)
    except:
        return False


def resulting_construction_state(curves):
    """If any source is normal geometry, create normal geometry; otherwise construction."""
    any_normal = False
    any_construction = False

    for c in curves:
        try:
            if c.isConstruction:
                any_construction = True
            else:
                any_normal = True
        except:
            any_normal = True

    if any_normal:
        return False
    return any_construction


def keep_score(curve):
    """Prefer keeping constrained/dimensioned curves when deleting exact duplicates."""
    score = 0
    score += safe_count_property(curve, "sketchDimensions") * 1000
    score += safe_count_property(curve, "geometricConstraints") * 100
    if safe_bool_property(curve, "isFixed", False):
        score += 20
    if safe_bool_property(curve, "isConstruction", False):
        score += 1
    return score


def delete_curve(curve):
    """Delete a Fusion sketch curve safely."""
    try:
        if curve.isValid:
            return bool(curve.deleteMe())
    except:
        pass
    return False


def curve_identity_key(curve):
    """Return a stable key for one Fusion curve during a command execution."""
    try:
        return curve.entityToken
    except:
        return id(curve)


def plan_curve_identity_key(plan, curve):
    """Read each expensive Fusion token once per plan, retaining its wrapper."""
    cache = getattr(plan, '_curve_identity_cache', None)
    if cache is None:
        cache = plan._curve_identity_cache = {}
    key = id(curve)
    if key not in cache:
        cache[key] = (curve, curve_identity_key(curve))
    return cache[key][1]


# -----------------------------------------------------------------------------
# Curve signatures for exact duplicates
# -----------------------------------------------------------------------------

def line_signature(line, settings):
    """Build a duplicate-detection signature for a sketch line."""
    p1 = line.startSketchPoint.geometry
    p2 = line.endSketchPoint.geometry

    a = qpt(p1, settings)
    b = qpt(p2, settings)

    if b < a:
        a, b = b, a

    return ("LINE", construction_key(line, settings), a, b)


def circle_signature(circle, settings):
    """Build a duplicate-detection signature for a sketch circle."""
    center = circle.centerSketchPoint.geometry
    return ("CIRCLE", construction_key(circle, settings), qpt(center, settings), q(circle.radius, settings))


def arc_signature(arc, settings):
    """Build a duplicate-detection signature for a circular arc."""
    center = arc.centerSketchPoint.geometry
    start = arc.startSketchPoint.geometry
    end = arc.endSketchPoint.geometry

    a = qpt(start, settings)
    b = qpt(end, settings)
    if b < a:
        a, b = b, a

    radius = q(dist(center, start), settings)
    length = q(getattr(arc, "length", 0.0), settings)

    return ("ARC", construction_key(arc, settings), qpt(center, settings), radius, a, b, length)


def ellipse_signature(ellipse, settings):
    """Build a duplicate-detection signature for an ellipse."""
    center = ellipse.centerSketchPoint.geometry
    axis = ellipse.majorAxis

    ax = q(axis.x, settings)
    ay = q(axis.y, settings)
    az = q(axis.z, settings)

    if (ax, ay, az) < (0, 0, 0):
        ax, ay, az = -ax, -ay, -az

    return (
        "ELLIPSE",
        construction_key(ellipse, settings),
        qpt(center, settings),
        ax,
        ay,
        az,
        q(ellipse.majorAxisRadius, settings),
        q(ellipse.minorAxisRadius, settings),
    )


def elliptical_arc_signature(arc, settings):
    """Build a duplicate-detection signature for an elliptical arc."""
    center = arc.centerSketchPoint.geometry
    start = arc.startSketchPoint.geometry
    end = arc.endSketchPoint.geometry

    a = qpt(start, settings)
    b = qpt(end, settings)
    if b < a:
        a, b = b, a

    axis = arc.majorAxis
    ax = q(axis.x, settings)
    ay = q(axis.y, settings)
    az = q(axis.z, settings)

    if (ax, ay, az) < (0, 0, 0):
        ax, ay, az = -ax, -ay, -az

    return (
        "ELLIPTICAL_ARC",
        construction_key(arc, settings),
        qpt(center, settings),
        ax,
        ay,
        az,
        q(arc.majorAxisRadius, settings),
        q(arc.minorAxisRadius, settings),
        a,
        b,
        q(getattr(arc, "length", 0.0), settings),
    )


def fitted_spline_signature(spline, settings):
    """Build an approximate duplicate signature for a fitted spline."""
    points = []

    try:
        fit_points = spline.fitPoints
        for i in range(fit_points.count):
            points.append(qpt(fit_points.item(i).geometry, settings))
    except:
        points = []

    if not points:
        try:
            bb = spline.boundingBox
            return (
                "SPLINE_FALLBACK",
                construction_key(spline, settings),
                qpt(bb.minPoint, settings),
                qpt(bb.maxPoint, settings),
                q(getattr(spline, "length", 0.0), settings),
            )
        except:
            return None

    reversed_points = list(reversed(points))
    if tuple(reversed_points) < tuple(points):
        points = reversed_points

    return ("FITTED_SPLINE", construction_key(spline, settings), tuple(points), q(getattr(spline, "length", 0.0), settings))


def generic_curve_signature(curve, settings):
    """Build a fallback duplicate signature for unsupported curve types."""
    try:
        bb = curve.boundingBox
        return (
            "GENERIC",
            curve.objectType,
            construction_key(curve, settings),
            qpt(bb.minPoint, settings),
            qpt(bb.maxPoint, settings),
            q(getattr(curve, "length", 0.0), settings),
        )
    except:
        return None


def curve_signature(curve, settings):
    """Dispatch a sketch curve to the correct signature builder."""
    try:
        ot = curve.objectType

        if is_supported_spline_curve(curve):
            return nurbs_spline_signature(curve, settings)

        line_like = line_like_segment_from_curve(curve, settings)
        if line_like:
            start, end, is_spline = line_like
            return line_like_signature(curve, start, end, is_spline, settings)

        if is_supported_spline_curve(curve):
            # Dense SVG imports may contain thousands of splines. Non-straight
            # splines are skipped by default to keep Test responsive.
            return None

        if ot == adsk.fusion.SketchCircle.classType():
            return circle_signature(curve, settings)
        if ot == adsk.fusion.SketchArc.classType():
            return arc_signature(curve, settings)
        if ot == adsk.fusion.SketchEllipse.classType():
            return ellipse_signature(curve, settings)
        if ot == adsk.fusion.SketchEllipticalArc.classType():
            return elliptical_arc_signature(curve, settings)
        if ot == adsk.fusion.SketchFittedSpline.classType():
            return fitted_spline_signature(curve, settings)

        return generic_curve_signature(curve, settings)

    except:
        return None


def nurbs_spline_signature(curve, settings):
    """Identify identical NURBS definitions without approximating their shape.

    Knot and weight vectors stay exact. Coordinate quantization is far below
    the working tolerance; degree and periodicity are part of the signature.
    Reversing every defining array identifies the same curve in reverse.
    """
    ok, points, degree, knots, rational, weights, periodic = curve.geometry.getData()
    if not ok or not points or not knots:
        return None
    quantum = min(tol(settings) / 4.0, 1e-9)
    coordinates = tuple(tuple(round(v/quantum) for v in (p.x,p.y,p.z)) for p in points)
    knots = tuple(knots)
    weights = tuple(weights)
    reversed_knots = tuple(knots[0]+knots[-1]-k for k in reversed(knots))
    definition = min((coordinates, knots, weights),
                     (coordinates[::-1], reversed_knots, weights[::-1]))
    return ('NURBS', construction_key(curve, settings), degree, rational, periodic, definition)


def duplicate_geometry_matches(first, second, settings):
    """Prove coincidence within tolerance; a hash bucket alone is insufficient."""
    try:
        if first.objectType.endswith('SketchLine') and second.objectType.endswith('SketchLine'):
            a,b = first.startSketchPoint.geometry,first.endSketchPoint.geometry
            c,d = second.startSketchPoint.geometry,second.endSketchPoint.geometry
            return min(max(dist(a,c),dist(b,d)),max(dist(a,d),dist(b,c))) <= tol(settings)
        def data(curve):
            geometry = curve.geometry
            if 'Spline' not in curve.objectType:
                geometry = geometry.asNurbsCurve
            ok,pts,degree,knots,rational,weights,periodic = geometry.getData()
            if not ok:
                raise ValueError('Unavailable NURBS geometry')
            return pts,degree,tuple(knots),rational,tuple(weights),periodic
        a,degree,knots,rational,weights,periodic = data(first)
        b,degree2,knots2,rational2,weights2,periodic2 = data(second)
        if (degree,rational,periodic,len(a)) != (degree2,rational2,periodic2,len(b)):
            return False
        for pts,ks,ws in ((b,knots2,weights2),
                          (b[::-1],tuple(knots2[0]+knots2[-1]-k for k in reversed(knots2)),weights2[::-1])):
            if ks == knots and ws == weights and all(dist(p,q) <= tol(settings) for p,q in zip(a,pts)):
                return True
    except Exception:
        return False
    return False


# -----------------------------------------------------------------------------
# SVG/imported near-straight spline support
# -----------------------------------------------------------------------------

def object_type_matches(curve, fusion_class_name):
    """Check a Fusion sketch curve object type without failing on older APIs."""
    try:
        cls = getattr(adsk.fusion, fusion_class_name)
        return curve.objectType == cls.classType()
    except:
        return False


def is_supported_spline_curve(curve):
    """Check whether a curve is a fitted or control-point spline."""
    return (
        object_type_matches(curve, "SketchFittedSpline")
        or object_type_matches(curve, "SketchControlPointSpline")
    )


def safe_sketch_point_geometry(obj, attr_name):
    """Read a SketchPoint geometry property safely."""
    try:
        sketch_point = getattr(obj, attr_name)
        if sketch_point:
            return sketch_point.geometry
    except:
        pass
    return None


def append_unique_point(points, point, settings):
    """Append a point only if it is not already present within tolerance."""
    if not point:
        return

    key = qpt(point, settings)
    for existing in points:
        if qpt(existing, settings) == key:
            return

    points.append(point)


def collection_points(collection, settings):
    """Extract point geometries from a Fusion collection."""
    points = []

    try:
        for i in range(min(collection.count, MAX_SPLINE_DEFINITION_POINTS)):
            item = collection.item(i)

            try:
                append_unique_point(points, item.geometry, settings)
                continue
            except:
                pass

            try:
                append_unique_point(points, item, settings)
            except:
                pass
    except:
        pass

    return points


def spline_definition_points(curve, settings):
    """Collect points that define an imported spline."""
    points = []

    append_unique_point(points, safe_sketch_point_geometry(curve, "startSketchPoint"), settings)

    for attr_name in ("fitPoints", "controlPoints"):
        try:
            for p in collection_points(getattr(curve, attr_name), settings):
                append_unique_point(points, p, settings)
        except:
            pass

    # Do not inspect controlFrameLines here. On dense SVG imports this can be
    # very expensive and can make Fusion look as if it is looping.

    append_unique_point(points, safe_sketch_point_geometry(curve, "endSketchPoint"), settings)

    return points


def point_line_distance_xy(point, start, end):
    """Compute the 2D perpendicular distance from a point to a line."""
    dx = end.x - start.x
    dy = end.y - start.y
    length = math.sqrt(dx * dx + dy * dy)

    if length <= 1e-12:
        return dist(point, start)

    return abs((point.x - start.x) * dy - (point.y - start.y) * dx) / length


def projected_parameter_on_segment(point, start, end):
    """Project a point on a finite segment and return its normalized parameter."""
    dx = end.x - start.x
    dy = end.y - start.y
    denom = dx * dx + dy * dy

    if denom <= 1e-24:
        return 0.0

    return ((point.x - start.x) * dx + (point.y - start.y) * dy) / denom


def near_straight_spline_as_line_segment(curve, settings):
    """Convert a near-straight imported spline to a virtual line segment."""
    if not getattr(settings, "treat_near_straight_splines_as_lines", False):
        return None

    if not is_supported_spline_curve(curve):
        return None

    points = spline_definition_points(curve, settings)
    if len(points) < 2:
        return None

    start = safe_sketch_point_geometry(curve, "startSketchPoint") or points[0]
    end = safe_sketch_point_geometry(curve, "endSketchPoint") or points[-1]

    chord = dist(start, end)
    if chord <= tol(settings):
        return None

    # Relative allowance keeps long SVG lines from being rejected because of
    # tiny imported numerical noise. The absolute tolerance still dominates for
    # normal CAD-size cleanup.
    straightness_tol = max(tol(settings), chord * 0.001)

    max_distance = 0.0
    min_param = 0.0
    max_param = 1.0

    for point in points:
        max_distance = max(max_distance, point_line_distance_xy(point, start, end))
        param = projected_parameter_on_segment(point, start, end)
        min_param = min(min_param, param)
        max_param = max(max_param, param)

    if max_distance > straightness_tol:
        return None

    # Reject splines whose definition points extend far beyond the endpoint chord.
    endpoint_slop = max(0.05, 3.0 * tol(settings) / chord)
    if min_param < -endpoint_slop or max_param > 1.0 + endpoint_slop:
        return None

    # Do not call curve.length here: it can be slow on thousands of SVG splines.

    return (start, end)


def line_like_segment_from_curve(curve, settings):
    """Return a line-like segment for SketchLine or near-straight imported spline."""
    try:
        if curve.objectType == adsk.fusion.SketchLine.classType():
            return (
                curve.startSketchPoint.geometry,
                curve.endSketchPoint.geometry,
                False,
            )
    except:
        pass

    segment = near_straight_spline_as_line_segment(curve, settings)
    if segment:
        return (segment[0], segment[1], True)

    return None


def line_like_signature(curve, start, end, is_spline, settings):
    """Build a duplicate signature for a line-like curve."""
    a = qpt(start, settings)
    b = qpt(end, settings)

    if b < a:
        a, b = b, a

    # Use "LINE" intentionally so a true SketchLine and a straight imported
    # spline with the same endpoints are considered duplicates.
    return ("LINE", construction_key(curve, settings), a, b)


def line_like_group_key(curve, start, end, settings):
    """Build a support-line grouping key for a line-like curve."""
    dx = end.x - start.x
    dy = end.y - start.y

    direction = normalize_dir_xy(dx, dy, settings)
    if direction is None:
        return None

    ux, uy = direction
    nx, ny = -uy, ux
    offset = start.x * nx + start.y * ny

    return (
        construction_key(curve, settings),
        q(ux, settings),
        q(uy, settings),
        q(offset, settings),
    )


# -----------------------------------------------------------------------------
# Exact duplicate planning
# -----------------------------------------------------------------------------

def plan_exact_duplicate_removal(plan):
    """Populate the cleanup plan with exact duplicate deletions."""
    if not plan.settings.delete_exact_duplicates:
        return

    by_sig = {}
    deletion_ids = set()
    deletion_signatures = {}
    constrained_candidates = {}
    force = getattr(plan.settings, "force_exact_duplicate_deletion", False)
    clean_fixed_duplicates = getattr(plan.settings, "clean_fixed_duplicate_geometry", False)

    for curve in curves_for_exact_duplicate_scan(plan.sketch, plan.settings, plan):
        analysis_checkpoint(plan)
        if not force:
            if not clean_fixed_duplicates and should_skip_fixed_geometry(curve, plan.settings, plan):
                continue

            if not is_deletable_candidate(curve, plan.settings, plan):
                continue
        else:
            # In force mode, keep only Fusion-invalid or truly non-deletable
            # curves out of the plan. Do not apply user safety filters here.
            try:
                if not curve.isValid:
                    continue
            except:
                pass

            try:
                if not curve.isDeletable:
                    continue
            except:
                pass

        sig = curve_signature(curve, plan.settings)
        if sig is None:
            plan.unsupported_skipped += 1
            continue

        if sig not in by_sig:
            by_sig[sig] = curve
            continue

        kept = by_sig[sig]
        candidate = curve

        if keep_score(candidate) > keep_score(kept):
            to_delete = kept
            by_sig[sig] = candidate
        else:
            to_delete = candidate

        if (
            curve_has_dimensions_or_nonfixed_constraints(to_delete)
            and not plan.settings.allow_constrained_or_dimensioned
        ):
            plan.constrained_groups_skipped += 1
            constrained_candidates[id(to_delete)] = (to_delete, sig)
            continue

        if id(to_delete) not in deletion_ids:
            deletion_ids.add(id(to_delete))
            deletion_signatures[id(to_delete)] = sig
            plan.exact_duplicates_to_delete.append(to_delete)

    # Validate against the final survivor, not an intermediate representative
    # which might itself be removed later in the scan.
    validated = []
    for curve in plan.exact_duplicates_to_delete:
        analysis_checkpoint(plan)
        kept = by_sig[deletion_signatures[id(curve)]]
        if duplicate_geometry_matches(curve, kept, plan.settings):
            validated.append(curve)
    plan.exact_duplicates_to_delete = validated
    # Some Fusion constraints disappear when their duplicate partners are
    # deleted. Recheck only these proven duplicates during Apply; do not scan
    # the entire sketch again or remove constraints explicitly.
    plan.deferred_exact_duplicates = []
    for curve, sig in constrained_candidates.values():
        kept = by_sig[sig]
        if curve is not kept and duplicate_geometry_matches(curve, kept, plan.settings):
            plan.deferred_exact_duplicates.append((curve, kept))


# -----------------------------------------------------------------------------
# Line partial merge planning
# -----------------------------------------------------------------------------


def projection_on_line(point, ux, uy):
    """Project a point onto a normalized 2D line direction."""
    return point.x * ux + point.y * uy


# -----------------------------------------------------------------------------
# Circular arc/circle partial merge planning
# -----------------------------------------------------------------------------

def is_circle(curve):
    """Check whether a curve is a Fusion sketch circle."""
    try:
        return curve.objectType == adsk.fusion.SketchCircle.classType()
    except:
        return False


def is_arc(curve):
    """Check whether a curve is a Fusion sketch arc."""
    try:
        return curve.objectType == adsk.fusion.SketchArc.classType()
    except:
        return False


def circular_group_key(curve, settings):
    """Build a grouping key for circular arcs and circles."""
    try:
        if is_circle(curve):
            center = curve.centerSketchPoint.geometry
            radius = curve.radius
        elif is_arc(curve):
            center = curve.centerSketchPoint.geometry
            start = curve.startSketchPoint.geometry
            radius = dist(center, start)
        else:
            return None
    except:
        return None

    return (
        construction_key(curve, settings),
        qpt(center, settings),
        q(radius, settings),
    )


def circle_interval():
    """Return the angular interval representing a full circle."""
    return (0.0, 2.0 * math.pi, True)


def arc_interval(arc):
    """Convert a Fusion arc to an angular interval."""
    center = arc.centerSketchPoint.geometry
    start = arc.startSketchPoint.geometry
    end = arc.endSketchPoint.geometry

    radius = dist(center, start)
    if radius <= 1e-12:
        return None

    start_angle = angle_from_center(center, start)
    end_angle = angle_from_center(center, end)

    ccw_delta = normalize_angle(end_angle - start_angle)
    cw_delta = normalize_angle(start_angle - end_angle)

    # Use the sketch arc length when available to decide which side of the circle
    # is actually covered by the arc.
    try:
        sweep_abs = abs(float(arc.length)) / radius
    except:
        sweep_abs = ccw_delta

    two_pi = 2.0 * math.pi
    if sweep_abs >= two_pi - 1e-7:
        return circle_interval()

    if abs(ccw_delta - sweep_abs) <= abs(cw_delta - sweep_abs):
        return (start_angle, start_angle + ccw_delta, False)

    # Represent clockwise coverage as the equivalent CCW interval from end to start.
    return (end_angle, end_angle + cw_delta, False)


def split_circular_interval(start, end):
    """Return one or two intervals inside [0, 2*pi]."""
    two_pi = 2.0 * math.pi
    start = normalize_angle(start)
    sweep = max(0.0, end - start)

    if sweep >= two_pi - 1e-9:
        return [(0.0, two_pi)]

    raw_end = start + sweep

    if raw_end <= two_pi:
        return [(start, raw_end)]

    return [(start, two_pi), (0.0, raw_end - two_pi)]


def merge_angular_intervals(intervals, angle_tol):
    """Merge overlapping or touching angular intervals."""
    if not intervals:
        return []

    intervals = sorted(intervals, key=lambda item: item[0])
    merged = []

    for a1, a2 in intervals:
        if a2 - a1 <= angle_tol:
            continue

        if not merged:
            merged.append([a1, a2])
            continue

        last = merged[-1]
        if a1 <= last[1] + angle_tol:
            last[1] = max(last[1], a2)
        else:
            merged.append([a1, a2])

    # Join wrap-around intervals, e.g. [0, 0.2] and [6.0, 2*pi].
    two_pi = 2.0 * math.pi
    if len(merged) > 1:
        first = merged[0]
        last = merged[-1]

        if first[0] <= angle_tol and last[1] >= two_pi - angle_tol:
            joined = [last[0], first[1] + two_pi]
            middle = merged[1:-1]
            merged = [joined] + middle

    return merged


def detect_interval_overlap_or_touch(intervals, angle_tol):
    """Detect whether angular intervals overlap or touch."""
    if len(intervals) < 2:
        return False

    sorted_intervals = sorted(intervals, key=lambda item: item[0])
    previous_end = sorted_intervals[0][1]

    for a1, a2 in sorted_intervals[1:]:
        if a1 <= previous_end + angle_tol:
            return True
        previous_end = max(previous_end, a2)

    # Wrap-around overlap/touch.
    two_pi = 2.0 * math.pi
    if sorted_intervals[0][0] <= angle_tol and sorted_intervals[-1][1] >= two_pi - angle_tol:
        return True

    return False


def plan_circular_merges(plan):
    """Find overlapping arcs/circles and plan circular replacements."""
    if not plan.settings.merge_partially_overlapping_circular_curves:
        return

    curves = []
    try:
        arcs = plan.sketch.sketchCurves.sketchArcs
        for i in range(arcs.count):
            curves.append(arcs.item(i))
    except:
        pass

    try:
        circles = plan.sketch.sketchCurves.sketchCircles
        for i in range(circles.count):
            curves.append(circles.item(i))
    except:
        pass

    groups = {}

    for curve in curves:
        if not is_deletable_candidate(curve, plan.settings, plan):
            continue

        key = circular_group_key(curve, plan.settings)
        if key is None:
            continue

        if is_circle(curve):
            interval = circle_interval()
        elif is_arc(curve):
            interval = arc_interval(curve)
        else:
            continue

        if interval is None:
            continue

        groups.setdefault(key, []).append((curve, interval))

    for key, items in groups.items():
        if len(items) < 2:
            continue

        source_curves = [item[0] for item in items]

        if group_has_constraints_or_dimensions(source_curves) and not plan.settings.allow_constrained_or_dimensioned:
            plan.constrained_groups_skipped += 1
            continue

        _construction, center_key, radius_key = key
        # Use the first source curve as geometric reference to avoid reconstructing
        # center/radius only from quantized values.
        sample = source_curves[0]

        if is_circle(sample):
            center = sample.centerSketchPoint.geometry
            radius = sample.radius
        else:
            center = sample.centerSketchPoint.geometry
            radius = dist(center, sample.startSketchPoint.geometry)

        angle_tol = max(1e-8, tol(plan.settings) / max(radius, tol(plan.settings)))

        split_intervals = []
        has_full_circle = False

        for _curve, interval in items:
            start, end, full = interval
            if full:
                has_full_circle = True
                split_intervals.append((0.0, 2.0 * math.pi))
            else:
                split_intervals.extend(split_circular_interval(start, end))

        has_overlap = has_full_circle or detect_interval_overlap_or_touch(split_intervals, angle_tol)
        merged = merge_angular_intervals(split_intervals, angle_tol)

        if not has_overlap and len(merged) >= len(items):
            continue

        out_is_construction = resulting_construction_state(source_curves)
        result_curves = []

        # If coverage is complete, create one circle.
        total_coverage = sum(max(0.0, b - a) for a, b in merged)
        if total_coverage >= 2.0 * math.pi - angle_tol:
            result_curves.append({
                "type": "circle",
                "center": make_point3d(center.x, center.y, center.z),
                "radius": radius,
                "isConstruction": out_is_construction,
            })
        else:
            for a1, a2 in merged:
                sweep = a2 - a1
                if sweep <= angle_tol:
                    continue

                # If the interval wraps beyond 2*pi, keep the sweep as-is; Fusion
                # accepts a positive sweep angle from the start point.
                start_angle = normalize_angle(a1)
                start_point = make_point_on_circle(center, radius, start_angle)

                result_curves.append({
                    "type": "arc",
                    "center": make_point3d(center.x, center.y, center.z),
                    "start": start_point,
                    "sweep": sweep,
                    "isConstruction": out_is_construction,
                })

        if result_curves:
            plan.circular_merge_groups.append({
                "source_curves": source_curves,
                "result_curves": result_curves,
            })


# -----------------------------------------------------------------------------
# Plan creation and application
# -----------------------------------------------------------------------------


# -----------------------------------------------------------------------------
# Large sketch / SVG safety guard
# -----------------------------------------------------------------------------

def safe_collection_count(sketch_curves, collection_name):
    """Return a sketch curve collection count without materializing curve objects."""
    try:
        col = getattr(sketch_curves, collection_name)
        return int(col.count)
    except:
        return 0


def sketch_curve_counts(sketch):
    """Count sketch curve collections without retrieving every entity."""
    sc = sketch.sketchCurves

    counts = {
        "sketchLines": safe_collection_count(sc, "sketchLines"),
        "sketchArcs": safe_collection_count(sc, "sketchArcs"),
        "sketchCircles": safe_collection_count(sc, "sketchCircles"),
        "sketchEllipses": safe_collection_count(sc, "sketchEllipses"),
        "sketchEllipticalArcs": safe_collection_count(sc, "sketchEllipticalArcs"),
        "sketchFittedSplines": safe_collection_count(sc, "sketchFittedSplines"),
        "sketchControlPointSplines": safe_collection_count(sc, "sketchControlPointSplines"),
    }

    counts["lines"] = counts["sketchLines"]
    counts["splines"] = counts["sketchFittedSplines"] + counts["sketchControlPointSplines"]
    counts["total"] = sum(
        counts[name]
        for name in (
            "sketchLines",
            "sketchArcs",
            "sketchCircles",
            "sketchEllipses",
            "sketchEllipticalArcs",
            "sketchFittedSplines",
            "sketchControlPointSplines",
        )
    )

    return counts


def active_curve_count_for_settings(counts, settings):
    """Count only the curve families that the current settings can actually analyze."""
    if getattr(settings, "selected_geometry_only", False):
        return 0

    if getattr(settings, "line_only_fast_mode", False):
        active = counts.get("sketchLines", 0)
        if getattr(settings, "treat_near_straight_splines_as_lines", False):
            active += counts.get("sketchFittedSplines", 0)
            active += counts.get("sketchControlPointSplines", 0)
        return active

    active = (
        counts.get("sketchLines", 0)
        + counts.get("sketchArcs", 0)
        + counts.get("sketchCircles", 0)
        + counts.get("sketchEllipses", 0)
        + counts.get("sketchEllipticalArcs", 0)
    )

    active += counts.get("sketchFittedSplines", 0)
    active += counts.get("sketchControlPointSplines", 0)

    return active


def ignored_spline_count_for_settings(counts, settings):
    """
    Count spline/SVG entities ignored by the current settings.
    """
    if not getattr(settings, "line_only_fast_mode", False):
        return 0

    return counts.get("sketchFittedSplines", 0) + counts.get("sketchControlPointSplines", 0)


def large_sketch_guard_message(sketch, settings):
    """Return a safe-mode blocking message when the active analyzable subset is too dense."""
    counts = sketch_curve_counts(sketch)
    active_count = active_curve_count_for_settings(counts, settings)
    ignored_splines = ignored_spline_count_for_settings(counts, settings)

    if getattr(settings, "allow_large_sketch_analysis", False):
        return None

    reasons = []

    if active_count > getattr(settings, "max_safe_total_curves", MAX_SAFE_TOTAL_CURVES):
        reasons.append(
            "active analyzable curves {} > safe limit {}".format(active_count, getattr(settings, "max_safe_total_curves", MAX_SAFE_TOTAL_CURVES))
        )

    if counts["lines"] > getattr(settings, "max_safe_lines", MAX_SAFE_LINES):
        reasons.append(
            "lines {} > safe limit {}".format(counts["lines"], getattr(settings, "max_safe_lines", MAX_SAFE_LINES))
        )

    if getattr(settings, "treat_near_straight_splines_as_lines", False) and counts["splines"] > getattr(settings, "max_safe_splines", MAX_SAFE_SPLINES):
        reasons.append(
            "active splines {} > safe limit {}".format(counts["splines"], getattr(settings, "max_safe_splines", MAX_SAFE_SPLINES))
        )

    if not reasons:
        return None
    return tr('simple_large_guard').format(count=active_count)

def add_result_curve_to_sketch(sketch, result):
    """Create one replacement curve in a sketch."""
    try:
        if result["type"] == "line":
            curve = sketch.sketchCurves.sketchLines.addByTwoPoints(result["start"], result["end"])
        elif result["type"] == "circle":
            curve = sketch.sketchCurves.sketchCircles.addByCenterRadius(result["center"], result["radius"])
        elif result["type"] == "arc":
            curve = sketch.sketchCurves.sketchArcs.addByCenterStartSweep(result["center"], result["start"], result["sweep"])
        else:
            return None

        try:
            curve.isConstruction = bool(result.get("isConstruction", False))
            if result.get("isFixed", False):
                curve.isFixed = True
        except:
            pass

        return curve

    except:
        return None


def count_apply_operations(plan):
    """Count delete/create operations that Apply will attempt."""
    attempted_delete_keys = set()
    total = 0

    for group in plan.line_merge_groups + plan.circular_merge_groups:
        for curve in group["source_curves"]:
            key = plan_curve_identity_key(plan, curve)
            if key in attempted_delete_keys:
                continue
            attempted_delete_keys.add(key)
            total += 1

        total += len(group["result_curves"])

    for curve in plan.exact_duplicates_to_delete + plan.redundant_lines_to_delete:
        key = plan_curve_identity_key(plan, curve)
        if key in attempted_delete_keys:
            continue
        attempted_delete_keys.add(key)
        total += 1

    total += len(getattr(plan, 'deferred_exact_duplicates', []))
    total += len(plan.point_merge_pairs)
    return total


class ApplyProgress:
    """Small wrapper around Fusion's progress dialog with safe fallbacks."""
    def __init__(self, ui, total, analysis=False):
        self.analysis = analysis
        self.ui = ui
        self.total = max(0, int(total))
        self.completed = 0
        self.dialog = None
        self.last_update_time = 0.0
        self.last_poll_time = 0.0
        self.update_step = 1 if self.total <= 200 else max(1, self.total // 100)
        self.cancelled = False

        if not ui or self.total <= 0:
            return

        try:
            self.dialog = ui.createProgressDialog()
            try:
                self.dialog.isCancelButtonShown = True
            except:
                pass
            self.dialog.show(
                tr("analysis_title") if analysis else tr("progress_title"),
                self.message_text(self.total),
                0,
                self.total,
                0,
            )
            self.update(force=True)
        except:
            self.dialog = None

    def message_text(self, remaining):
        """Build the progress message shown inside Fusion."""
        if self.analysis:
            return tr("analysis_working")
        return "{}\n\n{}".format(
            tr("progress_remaining").format(remaining=remaining, total=self.total),
            tr("progress_cancel_note"),
        )

    def cancel_requested(self):
        """Return True if the user clicked Cancel in Fusion's progress dialog."""
        if self.cancelled:
            return True

        if not self.dialog:
            return False

        now = time.perf_counter()
        if now - self.last_poll_time < 0.25:
            return self.cancelled
        if now - self.last_poll_time >= 0.25:
            try:
                adsk.doEvents()
            except Exception:
                pass
            self.last_poll_time = time.perf_counter()
        try:
            self.cancelled = bool(self.dialog.wasCancelled)
        except Exception:
            pass

        return self.cancelled

    def raise_if_cancelled(self):
        """Raise ApplyCancelled when the user has cancelled Apply."""
        if self.cancel_requested():
            raise ApplyCancelled()

    def update(self, force=False):
        """Update the visible counter without flooding Fusion's UI."""
        if not self.dialog:
            return

        now = time.perf_counter()
        if (
            not force
            and self.completed < self.total
            and now - self.last_update_time < 0.15
        ):
            return

        remaining = max(0, self.total - self.completed)

        try:
            self.dialog.progressValue = min(self.completed, self.total)
        except:
            pass

        try:
            self.dialog.message = self.message_text(remaining)
        except:
            pass

        try:
            adsk.doEvents()
        except:
            pass

        try:
            self.cancelled = bool(self.dialog.wasCancelled)
        except:
            pass

        self.last_update_time = time.perf_counter()
        self.last_poll_time = self.last_update_time

    def advance(self, amount=1):
        """Advance the progress counter."""
        self.completed = min(self.total, self.completed + int(amount))
        self.update()

    def close(self):
        """Close the progress dialog."""
        if not self.dialog:
            return

        try:
            self.completed = self.total
            self.dialog.progressValue = self.total
            self.dialog.message = tr("progress_cancelled") if self.cancelled else tr("progress_finishing")
            adsk.doEvents()
        except:
            pass

        try:
            self.dialog.hide()
        except:
            pass

        self.dialog = None


class ApplyCancelled(Exception):
    """Internal signal used to stop Apply after the user clicks Cancel."""
    pass


class AnalysisCancelled(Exception):
    """Analysis was cancelled or exceeded an explicit diagnostic deadline."""
    pass


def analysis_checkpoint(plan):
    """Cooperative cancellation; no Fusion geometry is changed during analysis."""
    deadline = getattr(plan, "analysis_deadline", None)
    if deadline is not None and time.perf_counter() >= deadline:
        raise AnalysisCancelled()
    observer = getattr(plan, "analysis_observer", None)
    if observer is not None:
        observer(plan)
    progress = getattr(plan, "analysis_progress", None)
    now = time.perf_counter()
    if progress is not None and progress.dialog and now-getattr(plan, '_last_analysis_message', 0) >= 0.5:
        plan._last_analysis_message = now
        progress.dialog.message = tr('analysis_count').format(
            stage=tr(getattr(plan, 'analysis_stage', 'analysis_duplicates')),
            count=len(getattr(plan, '_scanned_curves', [])),
            total=getattr(plan, 'active_guard_curve_count', 0))
    if progress is not None and progress.cancel_requested():
        raise AnalysisCancelled()


DELETE_BATCH_SIZE = 200


def delete_curve_batch(sketch, curves):
    """Delete one bounded batch and verify each result, including partial failure.

    Fusion's boolean means 'at least one deleted', not 'all deleted'. Never retry
    a partially completed bulk call curve by curve, which can hide failures and
    bring back the original multi-minute behavior.
    """
    pending = [c for c in curves if safe_bool_property(c, "isValid", False)]
    if not pending:
        return 0, 0
    entities = adsk.core.ObjectCollection.create()
    for curve in pending:
        entities.add(curve)
    try:
        sketch.parentComponent.parentDesign.deleteEntities(entities)
    except Exception:
        # The call can throw after deleting part of the batch.
        pass
    failed = sum(safe_bool_property(c, "isValid", True) for c in pending)
    return len(pending) - failed, failed


def editable_line_point(point, settings):
    """Accept only unconstrained line junctions, including their attached lines."""
    try:
        if not point.isValid or point.isFixed or point.isReference or point.isLinked:
            return False
        if curve_has_dimensions_or_nonfixed_constraints(point):
            return False
        connected = point.connectedEntities
        if not connected or not connected.count:
            return False
        for i in range(connected.count):
            curve = connected.item(i)
            if (curve.objectType != 'adsk::fusion::SketchLine' or curve.isFixed or
                    curve.isReference or curve.isLinked):
                return False
            if settings.selected_curves is not None and not any(curve == c for c in settings.selected_curves):
                return False
        return True
    except Exception:
        return False


def plan_coincident_points(plan):
    """Plan exact junction merges; keep centers, isolated and protected points."""
    if not plan.settings.merge_coincident_points:
        return
    groups = {}
    deleted_keys = planned_delete_key_set(plan)
    points = plan.sketch.sketchPoints
    for i in range(points.count):
        analysis_checkpoint(plan)
        point = points.item(i)
        if not editable_line_point(point, plan.settings):
            continue
        attached = point.connectedEntities
        if all(plan_curve_identity_key(plan, attached.item(j)) in deleted_keys for j in range(attached.count)):
            continue
        xyz = point.geometry
        key = tuple(round(v / 1e-9) for v in (xyz.x, xyz.y, xyz.z))
        keep = groups.get(key)
        if keep is None:
            groups[key] = point
        elif dist(keep.geometry, xyz) <= 1e-9:
            plan.point_merge_pairs.append((keep, point))


def apply_point_merges(plan, progress):
    """Recheck junctions after curve cleanup; never delete a point directly."""
    for keep, point in plan.point_merge_pairs:
        progress.raise_if_cancelled()
        if (editable_line_point(keep, plan.settings) and editable_line_point(point, plan.settings)
                and dist(keep.geometry, point.geometry) <= 1e-9):
            try:
                if keep.merge(point):
                    plan.points_merged += 1
                else:
                    plan.point_merge_failures += 1
            except Exception:
                plan.point_merge_failures += 1
        progress.advance()


def apply_cleanup_plan(plan, ui=None):
    """Apply a cleanup plan to the target sketch."""
    sketch = plan.sketch
    old_deferred = False

    try:
        old_deferred = sketch.isComputeDeferred
        sketch.isComputeDeferred = True
    except:
        pass

    deleted = 0
    created = 0
    attempted_delete_keys = set()
    progress = ApplyProgress(ui, count_apply_operations(plan))

    try:
        progress.raise_if_cancelled()

        # Finish a replacement group without cancellation in the middle. Create
        # its replacement before removing its source, so a creation failure
        # cannot leave a hole. Cancellation is checked between groups.
        for group in plan.line_merge_groups + plan.circular_merge_groups:
            progress.raise_if_cancelled()
            sources = group["source_curves"]
            if not all(safe_bool_property(c, "isValid", False) and
                       safe_bool_property(c, "isDeletable", False) for c in sources):
                plan.delete_failures += len(sources)
                progress.advance(len(sources) + len(group["result_curves"]))
                continue
            new_curves = []
            for result in group["result_curves"]:
                new_curve = add_result_curve_to_sketch(sketch, result)
                if new_curve is None:
                    break
                new_curves.append(new_curve)
            if len(new_curves) != len(group["result_curves"]):
                plan.create_failures += 1
                _removed, failed = delete_curve_batch(sketch, new_curves)
                plan.delete_failures += failed
                created += failed
            else:
                attempted_delete_keys.update(plan_curve_identity_key(plan, c) for c in sources)
                removed, failed = delete_curve_batch(sketch, sources)
                deleted += removed
                plan.delete_failures += failed
                if removed == 0:
                    _removed_new, remaining_new = delete_curve_batch(sketch, new_curves)
                    plan.delete_failures += remaining_new
                    created += remaining_new
                else:
                    created += len(new_curves)
            progress.advance(len(sources) + len(group["result_curves"]))

        # Bounded bulk calls keep cancellation available between batches.
        pending = []
        for curve in plan.exact_duplicates_to_delete + plan.redundant_lines_to_delete:
            key = plan_curve_identity_key(plan, curve)
            if key in attempted_delete_keys:
                continue
            attempted_delete_keys.add(key)
            pending.append(curve)
        for offset in range(0, len(pending), DELETE_BATCH_SIZE):
            progress.raise_if_cancelled()
            batch = pending[offset:offset + DELETE_BATCH_SIZE]
            removed, failed = delete_curve_batch(sketch, batch)
            deleted += removed
            plan.delete_failures += failed
            progress.advance(len(batch))

        deferred = list(getattr(plan, 'deferred_exact_duplicates', []))
        plan.deferred_exact_deleted = 0
        # Each round must remove a candidate, so this is bounded by the
        # original analysis. A failed deletion is never retried.
        while deferred:
            progress.raise_if_cancelled()
            eligible, still_protected = [], []
            for curve, kept in deferred:
                if not safe_bool_property(curve, 'isValid', False):
                    continue
                if not safe_bool_property(kept, 'isValid', False):
                    continue
                if curve_has_dimensions_or_nonfixed_constraints(curve):
                    still_protected.append((curve, kept))
                    continue
                if (is_deletable_candidate(curve, plan.settings) and
                        duplicate_geometry_matches(curve, kept, plan.settings)):
                    eligible.append(curve)
            if not eligible:
                break
            for offset in range(0, len(eligible), DELETE_BATCH_SIZE):
                progress.raise_if_cancelled()
                batch = eligible[offset:offset + DELETE_BATCH_SIZE]
                removed, failed = delete_curve_batch(sketch, batch)
                deleted += removed
                plan.deferred_exact_deleted += removed
                plan.delete_failures += failed
                progress.advance(len(batch))
            deferred = still_protected

        apply_point_merges(plan, progress)

    except ApplyCancelled:
        plan.apply_cancelled = True

    finally:
        progress.close()
        try:
            sketch.isComputeDeferred = old_deferred
        except:
            pass

    return deleted, created


# -----------------------------------------------------------------------------
# Result summary
# -----------------------------------------------------------------------------


def line_count_to_create(plan):
    """Count replacement line curves that would be created by line merge groups."""
    total = 0
    try:
        for group in plan.line_merge_groups:
            total += len(group.get("result_curves", []))
    except:
        pass
    return total


def build_summary(plan, title=None):
    """Keep the result understandable; show exclusions and failures when present."""
    lines = [title] if title else []
    lines.append("{}: {}".format(tr("result_sketch"), plan.sketch.name))
    lines.append("{}: {}".format(tr("result_exact"), len(plan.exact_duplicates_to_delete)))
    lines.append("{}: {}".format(tr("result_redundant_lines"), len(plan.redundant_lines_to_delete)))
    if plan.settings.merge_coincident_points:
        lines.append("{}: {}".format(tr('points_merged') if plan.apply_seconds else tr('points_planned'),
                                    plan.points_merged if plan.apply_seconds else len(plan.point_merge_pairs)))
    if getattr(plan, 'deferred_exact_duplicates', None):
        if hasattr(plan, 'deferred_exact_deleted'):
            lines.append("{}: {}".format(tr('simple_deferred_deleted'), plan.deferred_exact_deleted))
        else:
            lines.append("{}: {}".format(tr('simple_deferred'), len(plan.deferred_exact_duplicates)))
    lines.append("{}: {}".format(tr("simple_partial_count"), plan.partial_line_overlaps))
    if plan.partial_line_overlaps and not plan.settings.merge_partially_overlapping_lines:
        lines.append(tr("simple_partial_pending"))
    if plan.partial_line_overlaps_protected:
        lines.append(tr("simple_partial_protected"))
    if plan.line_merge_groups:
        lines.append("{}: {}".format(tr("result_line_create"), line_count_to_create(plan)))
    if plan.unsupported_skipped:
        lines.append("{}: {}".format(tr("simple_ignored"), plan.unsupported_skipped))
    if plan.protected_skipped or plan.constrained_groups_skipped:
        lines.append("{}: {}".format(tr("simple_protected"), max(0,plan.protected_skipped + plan.constrained_groups_skipped-getattr(plan,'deferred_exact_deleted',0))))
    failures = plan.delete_failures + plan.create_failures + plan.point_merge_failures
    if failures:
        lines.append("{}: {}".format(tr("simple_failures"), failures))
    lines.append("{}: {:.2f} s".format(tr("result_analysis_seconds"), plan.analysis_seconds))
    if plan.apply_seconds:
        lines.append("{}: {:.2f} s".format(tr("result_apply_seconds"), plan.apply_seconds))
    if plan.apply_cancelled:
        lines.append(tr("progress_cancelled"))
    return "\n".join(lines)


def set_textbox_text(textbox, text):
    """Set text in a Fusion TextBoxCommandInput safely."""
    try:
        textbox.text = text
    except:
        try:
            textbox.formattedText = text.replace("\n", "<br>")
        except:
            pass


# -----------------------------------------------------------------------------
# Fixed geometry filtering
# -----------------------------------------------------------------------------

def curve_is_fixed_or_green(curve):
    """Return True when a sketch curve appears to be fixed/green in Fusion."""
    try:
        if bool(curve.isFixed):
            return True
    except:
        pass

    # Some API objects expose fixed state only through connected sketch points.
    for point_attr in ("startSketchPoint", "endSketchPoint", "centerSketchPoint"):
        try:
            point = getattr(curve, point_attr)
            if point and bool(point.isFixed):
                return True
        except:
            pass

    return False


def should_skip_fixed_geometry(curve, settings, plan=None):
    """Decide whether a curve should be ignored because it is fixed/green."""
    if not getattr(settings, "ignore_fixed_geometry", True):
        return False

    if curve_is_fixed_or_green(curve):
        try:
            if plan:
                plan.fixed_geometry_skipped += 1
        except:
            pass
        return True

    return False


# -----------------------------------------------------------------------------
# Analysis scope and performance helpers
# -----------------------------------------------------------------------------

def is_supported_selected_curve(entity):
    """Return True when a selected Fusion entity is a supported sketch curve."""
    try:
        ot = entity.objectType
    except:
        return False

    class_names = [
        "SketchLine",
        "SketchArc",
        "SketchCircle",
        "SketchEllipse",
        "SketchEllipticalArc",
        "SketchFittedSpline",
        "SketchControlPointSpline",
    ]

    for name in class_names:
        try:
            if ot == getattr(adsk.fusion, name).classType():
                return True
        except:
            pass

    return False


def selected_curves_from_ui(ui, sketch, settings):
    """Collect selected sketch curves for selected-only analysis."""
    result = []
    seen = set()

    try:
        selections = ui.activeSelections
        count = selections.count
    except:
        return result

    for i in range(count):
        try:
            entity = selections.item(i).entity
        except:
            continue

        if not is_supported_selected_curve(entity):
            continue

        try:
            parent_sketch = entity.parentSketch
            if parent_sketch and parent_sketch != sketch:
                continue
        except:
            pass

        if not getattr(settings, "clean_fixed_duplicate_geometry", False) and should_skip_fixed_geometry(entity, settings, None):
            continue

        if getattr(settings, "line_only_fast_mode", False):
            if line_like_segment_from_curve(entity, settings) is None:
                continue

        try:
            key = entity.entityToken
        except:
            key = id(entity)

        if key in seen:
            continue

        seen.add(key)
        result.append(entity)

    return result


def is_line_only_fast_curve(curve, settings):
    """Check whether a curve can participate in line-only fast mode."""
    try:
        return line_like_segment_from_curve(curve, settings) is not None
    except:
        return False


def curves_for_exact_duplicate_scan(sketch, settings, plan=None):
    """Scan supported curves, including exact spline duplicates by default."""
    selected = getattr(settings, "selected_curves", None)
    if plan is not None:
        plan._scanned_curves = []
    if selected is not None:
        collections = [selected]
    else:
        names = ["sketchLines"] if settings.line_only_fast_mode else [
            "sketchLines", "sketchArcs", "sketchCircles", "sketchEllipses",
            "sketchEllipticalArcs", "sketchFittedSplines", "sketchControlPointSplines"]
        collections = [getattr(sketch.sketchCurves, name) for name in names]
    for collection in collections:
        # Fusion's Python iterator can query a filtered collection's count on
        # every step. Cache it once; dense sketches spend seconds enumerating
        # curves while the actual signatures take only milliseconds.
        iterator = (iter(collection) if isinstance(collection, (list, tuple)) else
                    (collection.item(i) for i in range(collection.count)))
        for curve in iterator:
            if (settings.line_only_fast_mode and not is_line_only_fast_curve(curve, settings)):
                continue
            if (not settings.force_exact_duplicate_deletion and
                not settings.clean_fixed_duplicate_geometry and
                should_skip_fixed_geometry(curve, settings, plan)):
                continue
            if plan is not None:
                plan._scanned_curves.append(curve)
            yield curve


def line_like_items_for_plan(plan, include_fixed_duplicate_candidates=False):
    """Cache coordinates for each scope for the duration of one analysis."""
    if not hasattr(plan, "_line_items_cache"):
        plan._line_items_cache = {}
    cache = plan._line_items_cache
    if include_fixed_duplicate_candidates not in cache:
        cache[include_fixed_duplicate_candidates] = [
            (curve, CachedPoint(a), CachedPoint(b), spline)
            for curve, a, b, spline in _collect_line_like_items(
                plan, include_fixed_duplicate_candidates)]
    return cache[include_fixed_duplicate_candidates]


def _collect_line_like_items(plan, include_fixed_duplicate_candidates=False):
    """Build the line-like curve list used by line merge planning."""
    items = []
    settings = plan.settings
    selected_curves = getattr(plan, "_scanned_curves", getattr(settings, "selected_curves", None))

    if selected_curves is not None:
        for curve in selected_curves:
            analysis_checkpoint(plan)
            if not include_fixed_duplicate_candidates and should_skip_fixed_geometry(curve, settings, plan):
                continue
            segment = line_like_segment_from_curve(curve, settings)
            if segment:
                start, end, is_spline = segment
                items.append((curve, start, end, is_spline))
                if is_spline:
                    plan.svg_straight_spline_candidates += 1
        return items

    sc = plan.sketch.sketchCurves

    try:
        lines_col = sc.sketchLines
        for i in range(lines_col.count):
            analysis_checkpoint(plan)
            line = lines_col.item(i)
            if not include_fixed_duplicate_candidates and should_skip_fixed_geometry(line, settings, plan):
                continue
            segment = line_like_segment_from_curve(line, settings)
            if segment:
                start, end, is_spline = segment
                items.append((line, start, end, is_spline))
    except AnalysisCancelled:
        raise
    except:
        pass

    if getattr(settings, "treat_near_straight_splines_as_lines", False):
        analyzed_svg_splines = 0
        for collection_name in ("sketchFittedSplines", "sketchControlPointSplines"):
            try:
                col = getattr(sc, collection_name)
                count = col.count

                for i in range(count):
                    if analyzed_svg_splines >= getattr(settings, "max_svg_splines_to_analyze", MAX_SVG_SPLINES_TO_ANALYZE):
                        plan.svg_spline_candidates_skipped += max(0, count - i)
                        break

                    analysis_checkpoint(plan)
                    spline = col.item(i)
                    analyzed_svg_splines += 1

                    if not include_fixed_duplicate_candidates and should_skip_fixed_geometry(spline, settings, plan):
                        continue

                    segment = line_like_segment_from_curve(spline, settings)
                    if segment:
                        start, end, is_spline = segment
                        items.append((spline, start, end, is_spline))
                        plan.svg_straight_spline_candidates += 1
            except AnalysisCancelled:
                raise
            except:
                pass

    return items


def planned_delete_key_set(plan):
    """Return identity keys for curves already planned for deletion."""
    keys = set()
    for curve in plan.exact_duplicates_to_delete:
        keys.add(plan_curve_identity_key(plan, curve))
    for curve in plan.redundant_lines_to_delete:
        keys.add(plan_curve_identity_key(plan, curve))
    return keys


def interval_contains_interval(container, contained, settings):
    """Check whether one projected line interval fully contains another."""
    c1, c2, _curve = container
    t1, t2, _candidate = contained
    tolerance = tol(settings)

    if c2 - c1 <= tolerance or t2 - t1 <= tolerance:
        return False

    if not (c1 <= t1 + tolerance and c2 >= t2 - tolerance):
        return False
    # A rounded direction is an index, not proof that two lines coincide.
    a = _curve.startSketchPoint.geometry
    b = _curve.endSketchPoint.geometry
    for point in (_candidate.startSketchPoint.geometry, _candidate.endSketchPoint.geometry):
        if point_line_distance_xy(point, a, b) > tolerance:
            return False
        if max(abs(point.z-a.z), abs(point.z-b.z)) > tolerance:
            return False
    return True


def plan_redundant_overlapping_line_deletion(plan):
    """Delete line segments that are already fully covered by another line segment."""
    if not getattr(plan.settings, "delete_redundant_overlapping_lines", True):
        return

    groups = {}
    planned_delete_keys = planned_delete_key_set(plan)
    include_fixed_duplicates = getattr(plan.settings, "clean_fixed_duplicate_geometry", False)

    for line, p1, p2, _is_spline in line_like_items_for_plan(plan, include_fixed_duplicate_candidates=include_fixed_duplicates):
        analysis_checkpoint(plan)
        key_token = plan_curve_identity_key(plan, line)
        if key_token in planned_delete_keys:
            continue

        if not is_deletable_candidate(line, plan.settings, plan):
            continue

        key = line_like_group_key(line, p1, p2, plan.settings)
        if key is None:
            continue

        _construction, ux_q, uy_q, offset_q = key
        ux = ux_q * tol(plan.settings)
        uy = uy_q * tol(plan.settings)

        length = math.sqrt(ux * ux + uy * uy)
        if length <= tol(plan.settings):
            continue

        ux /= length
        uy /= length

        t1 = projection_on_line(p1, ux, uy)
        t2 = projection_on_line(p2, ux, uy)
        if t2 < t1:
            t1, t2 = t2, t1

        if t2 - t1 <= tol(plan.settings):
            continue

        groups.setdefault(key, []).append((t1, t2, line))

    for _key, intervals in groups.items():
        if len(intervals) < 2:
            continue

        # Try deleting the least valuable curves first, so constrained or fixed
        # geometry is kept when several equivalent covering choices exist.
        candidates = sorted(
            intervals,
            key=lambda item: (
                keep_score(item[2]),
                item[1] - item[0],
                str(plan_curve_identity_key(plan, item[2])),
            )
        )

        for candidate in candidates:
            analysis_checkpoint(plan)
            candidate_curve = candidate[2]
            candidate_key = plan_curve_identity_key(plan, candidate_curve)
            if candidate_key in planned_delete_keys:
                continue

            if (
                curve_has_dimensions_or_nonfixed_constraints(candidate_curve)
                and not plan.settings.allow_constrained_or_dimensioned
            ):
                plan.constrained_groups_skipped += 1
                continue

            for other in intervals:
                analysis_checkpoint(plan)
                other_curve = other[2]
                other_key = plan_curve_identity_key(plan, other_curve)

                if other_key == candidate_key or other_key in planned_delete_keys:
                    continue

                if not interval_contains_interval(other, candidate, plan.settings):
                    continue

                plan.redundant_lines_to_delete.append(candidate_curve)
                planned_delete_keys.add(candidate_key)
                break


class CachedPoint:
    """Plain coordinates: avoid repeated Fusion property reads in inner loops."""
    __slots__ = ("x", "y", "z")

    def __init__(self, point):
        self.x, self.y, self.z = point.x, point.y, point.z


def plan_line_merges(plan):
    """Report overlaps and optionally trim only the covered portions of lines.

    Every replacement is interpolated on its original source, never on a rounded
    support line. Previously retained coverage remains represented by survivors.
    Splines and non-planar lines are not reconstructed by this operation.
    """
    groups = {}
    excluded = planned_delete_key_set(plan)
    settings = plan.settings
    for curve, a, b, is_spline in line_like_items_for_plan(
            plan, include_fixed_duplicate_candidates=settings.clean_fixed_duplicate_geometry):
        analysis_checkpoint(plan)
        if is_spline or plan_curve_identity_key(plan, curve) in excluded:
            continue
        a, b = CachedPoint(a), CachedPoint(b)
        if abs(a.z-b.z) > 1e-9:
            continue
        key = line_like_group_key(curve, a, b, settings)
        if key is not None:
            groups.setdefault(key, []).append((curve, a, b))

    for items in groups.values():
        # Protected sources are retained first so they can cover editable ones.
        def priority(item):
            curve, a, b = item
            protected = (not is_deletable_candidate(curve, settings) or
                         (curve_has_dimensions_or_nonfixed_constraints(curve) and
                          not settings.allow_constrained_or_dimensioned))
            return (not protected, -dist(a, b), -keep_score(curve))
        retained = []
        for curve, a, b in sorted(items, key=priority):
            analysis_checkpoint(plan)
            length = dist(a, b)
            if length <= tol(settings):
                retained.append((a, b))
                continue
            ux, uy = (b.x-a.x)/length, (b.y-a.y)/length
            remaining = [(0.0, length)]
            overlaps = 0
            for ca, cb in retained:
                analysis_checkpoint(plan)
                # Only genuinely collinear supports may be trimmed. Nearby,
                # slightly diverging contours must stay separate.
                if (max(abs(ca.z-a.z), abs(cb.z-a.z)) > 1e-9 or
                    max(point_line_distance_xy(ca, a, b),
                        point_line_distance_xy(cb, a, b)) > 1e-9):
                    continue
                lo, hi = sorted(((ca.x-a.x)*ux+(ca.y-a.y)*uy,
                                 (cb.x-a.x)*ux+(cb.y-a.y)*uy))
                if min(length, hi)-max(0.0, lo) <= tol(settings):
                    continue
                overlaps += 1
                pieces = []
                for start, end in remaining:
                    if hi <= start or lo >= end:
                        pieces.append((start, end))
                    else:
                        if lo > start:
                            pieces.append((start, min(end, lo)))
                        if hi < end:
                            pieces.append((max(start, hi), end))
                remaining = pieces
            if not overlaps:
                retained.append((a, b))
                continue
            # Full duplicates that are kept for their constraints are already
            # reported as protected; do not call them partial overlaps.
            if not remaining:
                retained.append((a, b))
                continue
            plan.partial_line_overlaps += overlaps
            protected = (not is_deletable_candidate(curve, settings) or
                         (curve_has_dimensions_or_nonfixed_constraints(curve) and
                          not settings.allow_constrained_or_dimensioned))
            if protected:
                plan.partial_line_overlaps_protected += overlaps
            if protected or not settings.merge_partially_overlapping_lines:
                retained.append((a, b))
                continue
            replacements = []
            for start, end in remaining:
                p = make_point3d(a.x+start*ux, a.y+start*uy, a.z)
                qpoint = make_point3d(a.x+end*ux, a.y+end*uy, a.z)
                replacements.append({'type': 'line', 'start': p, 'end': qpoint,
                                     'isConstruction': curve.isConstruction,
                                     'isFixed': curve.isFixed})
                retained.append((CachedPoint(p), CachedPoint(qpoint)))
            plan.line_merge_groups.append({'source_curves': [curve],
                                           'result_curves': replacements})


def build_cleanup_plan(sketch, settings, ui=None):
    """Analyze a sketch and build a cleanup plan with the supported 3.0 operations."""
    plan = CleanupPlan(sketch, settings)

    try:
        counts = sketch_curve_counts(sketch)
        plan.active_guard_curve_count = active_curve_count_for_settings(counts, settings)
        plan.ignored_splines_due_to_svg_disabled = ignored_spline_count_for_settings(counts, settings)
    except:
        pass

    progress = ApplyProgress(ui, 1, analysis=True) if ui is not None else None
    plan.analysis_progress = progress
    try:
        plan.analysis_stage = 'analysis_duplicates'
        plan_exact_duplicate_removal(plan)
        plan.analysis_stage = 'analysis_lines'
        plan_redundant_overlapping_line_deletion(plan)
        plan_line_merges(plan)
        plan_coincident_points(plan)
        if not getattr(settings, "line_only_fast_mode", False):
            plan_circular_merges(plan)
    finally:
        plan.analysis_progress = None
        if progress is not None:
            progress.close()

    return plan

# -----------------------------------------------------------------------------
# Command input helpers
# -----------------------------------------------------------------------------

_INPUT_IDS = {
    "intro": "introText",
    "advanced": "advancedOptions",
    "selected_only": "selectedOnly",
    "tolerance": "toleranceCm",
    "merge_lines": "mergeLines",
    "clean_fixed_duplicates": "cleanFixedDuplicateGeometry",
    "allow_reference": "allowReference",
    "allow_constrained": "allowConstrained",
    "allow_large": "allowLargeSketchAnalysis",
    "merge_points": "mergeCoincidentPoints",
    "test": "testButton",
    "summary": "summaryText",
}


def add_command_inputs(cmd):
    """Present three everyday choices and four advanced safety controls."""
    inputs = cmd.commandInputs
    cmd.setDialogInitialSize(480, 380)
    cmd.setDialogMinimumSize(420, 300)
    cmd.okButtonText = tr("apply")
    cmd.cancelButtonText = tr("cancel")
    intro = inputs.addTextBoxCommandInput(_INPUT_IDS["intro"], "", tr("simple_intro"), 2, True)
    intro.isFullWidth = True
    inputs.addBoolValueInput(_INPUT_IDS["selected_only"], tr("simple_scope"), True, "", False)
    value = adsk.core.ValueInput.createByReal(DEFAULT_TOLERANCE_CM)
    inputs.addValueInput(_INPUT_IDS["tolerance"], tr("simple_tolerance"), "mm", value)
    partial = inputs.addBoolValueInput(_INPUT_IDS["merge_lines"], tr("simple_partial"), True, "", False)
    partial.tooltip = tr("simple_partial_pending")
    advanced = inputs.addGroupCommandInput(_INPUT_IDS["advanced"], tr("advanced"))
    advanced.isExpanded = False
    children = advanced.children
    children.addBoolValueInput(_INPUT_IDS["clean_fixed_duplicates"], tr("simple_fixed"), True, "", True)
    children.addBoolValueInput(_INPUT_IDS["allow_reference"], tr("allow_reference"), True, "", False)
    children.addBoolValueInput(_INPUT_IDS["allow_constrained"], tr("allow_constrained"), True, "", False)
    children.addBoolValueInput(_INPUT_IDS["allow_large"], tr("allow_large"), True, "", False)
    children.addBoolValueInput(_INPUT_IDS["merge_points"], tr("merge_points"), True, "", False)
    analyze = inputs.addBoolValueInput(_INPUT_IDS["test"], tr("simple_analyze"), False, "", False)
    analyze.isFullWidth = True
    summary = inputs.addTextBoxCommandInput(_INPUT_IDS["summary"], tr("simple_summary"), tr("simple_hint"), 7, True)
    summary.isFullWidth = True


def get_input_by_id(inputs, input_id):
    """Find a command input by ID, including inside groups."""
    try:
        item = inputs.itemById(input_id)
        if item:
            return item
    except:
        pass

    # Search group children as a fallback.
    for i in range(inputs.count):
        try:
            item = inputs.item(i)
            if item.id == input_id:
                return item
            if hasattr(item, "children"):
                children = item.children
                for j in range(children.count):
                    child = children.item(j)
                    if child.id == input_id:
                        return child
        except:
            pass

    return None


def read_settings_from_inputs(inputs):
    """Read the compact dialog. Fusion numeric length values remain in cm."""
    settings = CleanupSettings()
    for key, attribute, default in (
        ("selected_only", "selected_geometry_only", False),
        ("merge_lines", "merge_partially_overlapping_lines", False),
        ("clean_fixed_duplicates", "clean_fixed_duplicate_geometry", True),
        ("allow_reference", "allow_reference_geometry", False),
        ("allow_constrained", "allow_constrained_or_dimensioned", False),
        ("allow_large", "allow_large_sketch_analysis", False),
        ("merge_points", "merge_coincident_points", False),
    ):
        item = get_input_by_id(inputs, _INPUT_IDS[key])
        setattr(settings, attribute, bool(item.value) if item else default)
    item = get_input_by_id(inputs, _INPUT_IDS["tolerance"])
    if item:
        settings.tolerance_cm = max(1e-7, float(item.value))
    return settings


def prepare_analysis_scope_from_selection(ui, sketch, settings):
    """Use only the explicitly chosen scope, without silently narrowing it."""
    settings.auto_selected_geometry_scope = False
    if settings.selected_geometry_only:
        settings.selected_curves = selected_curves_from_ui(ui, sketch, settings)
        if not settings.selected_curves:
            return tr("selected_none")
    else:
        settings.selected_curves = None
    return None


def get_target_sketch(app, ui):
    """Return the sketch that should be analyzed by the command."""
    try:
        active_edit = app.activeEditObject
        if active_edit and active_edit.objectType == adsk.fusion.Sketch.classType():
            return active_edit
    except:
        pass

    try:
        selections = ui.activeSelections
        for i in range(selections.count):
            try:
                entity = selections.item(i).entity

                if entity.objectType == adsk.fusion.Sketch.classType():
                    return entity

                try:
                    parent_sketch = entity.parentSketch
                    if parent_sketch:
                        return parent_sketch
                except:
                    pass
            except:
                pass
    except:
        pass

    # Never silently clean the first sketch in a document.
    return None


# -----------------------------------------------------------------------------
# Command events
# -----------------------------------------------------------------------------

class CommandState:
    """Small state holder for the active command instance."""
    def __init__(self):
        """Initialize command runtime state."""
        self.last_plan = None
        self.applied = False
        self.handlers = []


_command_state = CommandState()


class CommandInputChangedHandler(adsk.core.InputChangedEventHandler):
    """
    Fusion event handler for command input changes.

        Analyze builds a plan and displays counts without changing geometry.
    """
    def notify(self, args):
        """Handle Fusion command input change events."""
        ui = None

        try:
            app = adsk.core.Application.get()
            ui = app.userInterface
            changed = args.input
            cmd = args.firingEvent.sender
            inputs = cmd.commandInputs

            if changed.id != _INPUT_IDS["test"]:
                if changed.id not in (_INPUT_IDS["advanced"], _INPUT_IDS["summary"], _INPUT_IDS["intro"]):
                    _command_state.last_plan = None
                return

            try:
                if not changed.value:
                    return
            except:
                pass

            try:
                changed.value = False
            except:
                pass

            sketch = get_target_sketch(app, ui)
            summary_box = get_input_by_id(inputs, _INPUT_IDS["summary"])

            if not sketch:
                if summary_box:
                    set_textbox_text(summary_box, tr("no_sketch"))
                ui.messageBox(tr("no_sketch"), ADDIN_NAME)
                return

            settings = read_settings_from_inputs(inputs)

            scope_error = prepare_analysis_scope_from_selection(ui, sketch, settings)
            if scope_error:
                _command_state.last_plan = None
                if summary_box:
                    set_textbox_text(summary_box, scope_error)
                return

            if getattr(settings, "selected_geometry_only", False):
                guard = None
            else:
                guard = large_sketch_guard_message(sketch, settings)

            if guard:
                _command_state.last_plan = None
                if summary_box:
                    set_textbox_text(summary_box, guard)
                return

            start_time = time.perf_counter()
            plan = build_cleanup_plan(sketch, settings, ui)
            plan.analysis_seconds = time.perf_counter() - start_time
            _command_state.last_plan = plan

            # Analysis does not alter selection or create preview geometry.
            summary = build_summary(plan)

            if summary_box:
                set_textbox_text(summary_box, summary)

        except AnalysisCancelled:
            _command_state.last_plan = None
            if ui:
                ui.messageBox(tr("analysis_cancelled"), ADDIN_NAME)
        except:
            if ui:
                ui.messageBox("Analysis error:\n\n{}".format(traceback.format_exc()), ADDIN_NAME)


class CommandExecuteHandler(adsk.core.CommandEventHandler):
    """
    Fusion event handler for the Apply action.

        This handler rebuilds the cleanup plan from current inputs and applies it
        permanently to the target sketch.
    """
    def notify(self, args):
        """Handle Fusion command execution."""
        ui = None

        try:
            app = adsk.core.Application.get()
            ui = app.userInterface
            cmd = args.firingEvent.sender
            inputs = cmd.commandInputs

            sketch = get_target_sketch(app, ui)
            if not sketch:
                ui.messageBox(tr("no_sketch"), ADDIN_NAME)
                return


            plan = _command_state.last_plan
            if plan is not None:
                try:
                    if plan.sketch != sketch:
                        plan = None
                except:
                    plan = None

            if plan is not None:
                plan.used_test_plan_for_apply = True
                plan.delete_failures = 0
                plan.create_failures = 0
                plan.apply_cancelled = False
            else:
                settings = read_settings_from_inputs(inputs)

                scope_error = prepare_analysis_scope_from_selection(ui, sketch, settings)
                if scope_error:
                    ui.messageBox(scope_error, ADDIN_NAME)
                    return

                if getattr(settings, "selected_geometry_only", False):
                    guard = None
                else:
                    guard = large_sketch_guard_message(sketch, settings)

                if guard:
                    ui.messageBox(guard, ADDIN_NAME)
                    return

                start_time = time.perf_counter()
                plan = build_cleanup_plan(sketch, settings, ui)
                plan.analysis_seconds = time.perf_counter() - start_time
                plan.used_test_plan_for_apply = False
                plan.apply_cancelled = False

            start_time = time.perf_counter()
            deleted, created = apply_cleanup_plan(plan, ui)
            plan.apply_seconds = time.perf_counter() - start_time

            _command_state.last_plan = plan
            _command_state.applied = True

            summary_title = tr("cleanup_cancelled") if getattr(plan, "apply_cancelled", False) else tr("cleanup_completed")
            summary = build_summary(plan, summary_title)
            summary += "\n{}: {}".format(tr("result_total_delete"), deleted)

            ui.messageBox(summary, ADDIN_NAME)

        except AnalysisCancelled:
            _command_state.last_plan = None
            if ui:
                ui.messageBox(tr("analysis_cancelled"), ADDIN_NAME)
        except:
            if ui:
                ui.messageBox("Apply error:\n\n{}".format(traceback.format_exc()), ADDIN_NAME)


class CommandDestroyHandler(adsk.core.CommandEventHandler):
    """
    Fusion event handler called when the command closes.

        It releases the command plan and event handlers when the dialog closes.
    """
    def notify(self, args):
        """Handle command destruction/closing."""
        try:
            app = adsk.core.Application.get()
            ui = app.userInterface
            sketch = get_target_sketch(app, ui)

            try:
                ui.activeSelections.clear()
            except:
                pass

            _command_state.last_plan = None
            _command_state.applied = False
            _command_state.handlers = []

        except:
            pass


class CommandCreatedHandler(adsk.core.CommandCreatedEventHandler):
    """
    Fusion event handler called when the command is created.

        It adds dialog inputs and registers the input, execute and destroy handlers.
    """
    def notify(self, args):
        """Initialize the command when Fusion creates it."""
        ui = None

        try:
            app = adsk.core.Application.get()
            ui = app.userInterface
            cmd = adsk.core.Command.cast(args.command)
            _command_state.last_plan = None
            _command_state.applied = False
            add_command_inputs(cmd)

            input_changed = CommandInputChangedHandler()
            execute = CommandExecuteHandler()
            destroy = CommandDestroyHandler()

            cmd.inputChanged.add(input_changed)
            cmd.execute.add(execute)
            cmd.destroy.add(destroy)

            _command_state.handlers = [input_changed, execute, destroy]

        except:
            if ui:
                ui.messageBox("Command creation error:\n\n{}".format(traceback.format_exc()), ADDIN_NAME)


# -----------------------------------------------------------------------------
# UI installation
# -----------------------------------------------------------------------------

def get_panel_by_id(ui, panel_id):
    """Find a Fusion toolbar panel by internal ID."""
    try:
        panel = ui.allToolbarPanels.itemById(panel_id)
        if panel:
            return panel
    except:
        pass

    for workspace_id in WORKSPACE_CANDIDATES:
        try:
            workspace = ui.workspaces.itemById(workspace_id)
            if not workspace:
                continue
            panel = workspace.toolbarPanels.itemById(panel_id)
            if panel:
                return panel
        except:
            pass

    return None


def add_command_to_panel(ui, cmd_def, panel_id):
    """Add the cleaner command button to a toolbar panel."""
    panel = get_panel_by_id(ui, panel_id)
    if not panel:
        return None

    try:
        existing = panel.controls.itemById(CMD_ID)
        if existing:
            return existing
    except:
        pass

    try:
        control = panel.controls.addCommand(cmd_def)
        try:
            control.isPromoted = True
            control.isPromotedByDefault = True
        except:
            pass
        _added_controls.append(control)
        return control
    except:
        return None


def install_ui(ui):
    """Install the add-in command definition and toolbar button."""
    global _added_command_definition

    cmd_defs = ui.commandDefinitions
    cmd_def = cmd_defs.itemById(CMD_ID)

    if cmd_def:
        try:
            cmd_def.deleteMe()
        except:
            pass

    cmd_def = cmd_defs.addButtonDefinition(
        CMD_ID,
        "{} {}".format(tr(CMD_NAME_KEY), ADDIN_VERSION),
        "{}\n{}: {}".format(tr(CMD_DESCRIPTION_KEY), tr("version_label"), ADDIN_VERSION),
        "",
    )

    _added_command_definition = cmd_def

    created_handler = CommandCreatedHandler()
    cmd_def.commandCreated.add(created_handler)
    _handlers.append(created_handler)

    added_anywhere = False

    for panel_id in PANEL_CANDIDATES:
        control = add_command_to_panel(ui, cmd_def, panel_id)
        if control:
            added_anywhere = True

    if not added_anywhere:
        for panel_id in FALLBACK_PANEL_CANDIDATES:
            control = add_command_to_panel(ui, cmd_def, panel_id)
            if control:
                added_anywhere = True
                break

    if not added_anywhere:
        ui.messageBox(tr("addin_loaded_no_panel"), ADDIN_NAME)


def uninstall_ui(ui):
    """Remove toolbar controls and command definitions installed by the add-in."""
    global _added_command_definition

    for control in list(_added_controls):
        try:
            if control and control.isValid:
                control.deleteMe()
        except:
            pass

    _added_controls.clear()

    try:
        cmd_def = ui.commandDefinitions.itemById(CMD_ID)
        if cmd_def:
            cmd_def.deleteMe()
    except:
        pass

    _added_command_definition = None


# -----------------------------------------------------------------------------
# Add-in entry points
# -----------------------------------------------------------------------------

def run(context):
    """Fusion 360 add-in entry point."""
    ui = None

    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        install_ui(ui)

    except:
        if ui:
            ui.messageBox("Add-in start error:\n\n{}".format(traceback.format_exc()), ADDIN_NAME)


def stop(context):
    """Fusion 360 add-in shutdown entry point."""
    ui = None

    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        uninstall_ui(ui)

    except:
        if ui:
            ui.messageBox("Add-in stop error:\n\n{}".format(traceback.format_exc()), ADDIN_NAME)
