# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Geometric helper functions for Manim scenes.

This module provides geometric helpers for Manim scenes:
:func:`~manim_extensions.geometry.vmobject_int` intersects any two
:class:`~manim.mobject.types.vectorized_mobject.VMobject` instances (circles,
lines, arcs, polygons, parametric curves, text, groups, ...) through their
cubic Bézier outlines, so no type-specific cases are needed;
:func:`~manim_extensions.geometry.tangent_point` finds the tangent point of a
circle through two points; and
:class:`~manim_extensions.geometry.PerpendicularLine` /
:class:`~manim_extensions.geometry.PerpendicularSign` build perpendicular
constructions as mobjects.
"""

# unlinked-class-ok: Array, Arrays, Select

from manim import (
    Angle,
    AnnularSector,
    Annulus,
    Arc,
    Circle,
    Ellipse,
    Line,
    Mobject,
    Polygon,
    Rectangle,
    RegularPolygon,
    Sector,
    Square,
    Triangle,
    VGroup,
    VMobject,
    WHITE,
)
import math
from typing import Any  # explicit-any-ok: forwarded through Manim's untyped **kwargs
import numpy as np
from manim.typing import (
    CubicBezierPoints,
    Point3D,
    Point3DLike,
    PointNDLike,
    Vector3D,
    Vector3DLike,
)


def vmobject_int(
    vmob1: VMobject,
    vmob2: VMobject,
    tolerance: float = 1e-6,
    flatness: float = 1e-6,
    max_depth: int = 32,
) -> list[Point3D]:
    r"""Compute all intersection points of two arbitrary VMobjects.

    Every :class:`~manim.mobject.types.vectorized_mobject.VMobject` stores its
    outline as a sequence of cubic Bézier curves, so this function treats the
    two inputs uniformly as families of cubic Bézier curves and intersects
    them *without* any type-specific special cases.  The algorithm is:

    * the Bézier tree of each mobject (including submobjects) is collected,
      skipping ``NaN`` path-break markers;
    * each curve pair is recursively subdivided with de Casteljau's
      algorithm, always splitting the less flat curve;
    * pairs whose control-point bounding boxes do not overlap are pruned
      immediately — a Bézier curve is always contained in the convex hull
      (and hence the bounding box) of its control points, so this never
      discards a real intersection;
    * once both sub-curves deviate from their chords by less than
      ``flatness``, they are treated as line segments and a closest-point
      test (with a distance tolerance accounting for the approximation
      error) decides whether the true curves meet;
    * coincident, overlapping curve pieces report the endpoints of their
      common interval instead of infinitely many points.

    Tangencies, crossings at curve joins and intersections in 3-D are all
    handled by the same subdivision loop.  When the same mobject is passed
    for both arguments the function reports its self-intersections (shared
    path-join anchors are filtered out).

    Parameters
    ----------
    vmob1
        The first vectorised mobject.
    vmob2
        The second vectorised mobject.
    tolerance
        Distance below which two points are considered the same intersection,
        and the base acceptance distance for the flat segment closest-point
        test.
    flatness
        Maximum allowed deviation of a Bézier sub-curve's control points
        from its chord before the sub-curve is treated as a straight
        segment.  Smaller values yield more accurate intersection points
        at the cost of more subdivision.
    max_depth
        Maximum number of recursive subdivision levels.  Guarantees
        termination for pathological configurations such as tangencies.

    Returns
    -------
        All intersection points as 3-D arrays.  An empty list is returned
        when the mobjects do not meet.  If the two outlines overlap along
        a curve segment, the endpoints of the overlapping region are
        returned.

    Examples
    --------
    .. manim:: VMobjectIntScene

       from manim import *
       from manim_extensions import vmobject_int, LabelDot

       class VMobjectIntScene(Scene):
           def construct(self):
               circle = Circle(radius=1.5, color=BLUE)
               curve = ParametricFunction(
                   lambda t: [t, 0.5 * t**2 - 1.2, 0],
                   t_range=[-2.5, 2.5],
                   color=RED,
               )
               pts = vmobject_int(circle, curve)
               self.play(Create(circle), Create(curve))
               self.play(
                   LaggedStart(
                       *[
                           GrowFromCenter(LabelDot(f"P_{i+1}", p, label_pos=UP, buff=0.15))
                           for i, p in enumerate(pts)
                       ],
                       lag_ratio=0.4,
                   )
               )
               self.wait()
    """

    def _extract_beziers(mob: Mobject) -> list[CubicBezierPoints]:
        """Collect every cubic Bézier segment in a mobject tree.

        Each VMobject stores its outline as groups of four control points
        ``[anchor, handle, handle, anchor]`` per cubic Bézier curve; this
        helper reads them through Manim's own
        ``get_cubic_bezier_tuples``
        API, so every mobject type (lines, circles, text, parametric
        curves, groups, ...) is treated identically.

        Parameters
        ----------
        mob
            The mobject to traverse.

        Returns
        -------
            Arrays of shape :math:`(4, 3)` holding the control points of each
            cubic Bézier segment.
        """
        beziers: list[CubicBezierPoints] = []
        for sub in mob.submobjects:
            beziers.extend(_extract_beziers(sub))
        pts = getattr(mob, "points", None)
        if pts is not None and len(pts) >= 4:
            getter = getattr(mob, "get_cubic_bezier_tuples", None)
            if getter is not None:
                tuples = getter()
            else:
                n_per_curve = 4
                trimmed = pts[: len(pts) - len(pts) % n_per_curve]
                tuples = [
                    trimmed[i : i + n_per_curve]
                    for i in range(0, len(trimmed), n_per_curve)
                ]
            for tup in tuples:
                if len(tup) >= 4 and not np.any(np.isnan(tup)):
                    beziers.append(np.array(tup[:4], dtype=float, copy=True))
        return beziers

    def _split_cubic(
        c: CubicBezierPoints, t: float = 0.5
    ) -> tuple[CubicBezierPoints, CubicBezierPoints]:
        """Split a cubic Bézier curve at parameter ``t`` (de Casteljau).

        Parameters
        ----------
        c
            Array of shape :math:`(4, 3)` with the control points.
        t
            Split parameter in ``[0, 1]``.

        Returns
        -------
            The two sub-curves, each of shape :math:`(4, 3)`.
        """
        p0, p1, p2, p3 = c
        a0 = p0 + t * (p1 - p0)
        a1 = p1 + t * (p2 - p1)
        a2 = p2 + t * (p3 - p2)
        b0 = a0 + t * (a1 - a0)
        b1 = a1 + t * (a2 - a1)
        c0 = b0 + t * (b1 - b0)
        left = np.array([p0, a0, b0, c0], dtype=float)
        right = np.array([c0, b1, a2, p3], dtype=float)
        return left, right

    def _flatness_sq(c: CubicBezierPoints) -> float:
        """Squared maximum distance of the inner control points to the chord.

        Parameters
        ----------
        c
            Array of shape :math:`(4, 3)` with the control points.

        Returns
        -------
            Squared flatness of the curve.
        """
        a, b = c[0], c[3]
        ab = b - a
        norm = float(np.dot(ab, ab))
        worst = 0.0
        for p in (c[1], c[2]):
            if norm < 1e-24:
                d = p - a
            else:
                t = float(np.dot(p - a, ab) / norm)
                t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
                d = p - (a + t * ab)
            dist_sq = float(np.dot(d, d))
            if dist_sq > worst:
                worst = dist_sq
        return worst

    def _bbox_overlap(c1: CubicBezierPoints, c2: CubicBezierPoints, eps: float) -> bool:
        """Check whether the control-point bounding boxes of two curves meet.

        Parameters
        ----------
        c1, c2 : numpy.ndarray
            Arrays of shape :math:`(4, 3)` with the control points.
        eps
            Absolute slack added to every axis interval.

        Returns
        -------
            ``True`` if the bounding boxes overlap (intersection possible),
            ``False`` otherwise.
        """
        for k in range(3):
            if c1[:, k].max() < c2[:, k].min() - eps:
                return False
            if c2[:, k].max() < c1[:, k].min() - eps:
                return False
        return True

    def _segment_meet(
        a0: Point3D,
        a1: Point3D,
        b0: Point3D,
        b1: Point3D,
        dist_tol: float,
    ) -> list[Point3D]:
        """Find where two (nearly flat) segments meet or overlap.

        Parameters
        ----------
        a0, a1 : numpy.ndarray
            Endpoints of the first segment.
        b0, b1 : numpy.ndarray
            Endpoints of the second segment.
        dist_tol
            Maximum distance for the segments to count as meeting.

        Returns
        -------
            One point for a crossing/touch, the two endpoints of the common
            interval for coincident overlapping segments, or an empty list.
        """
        da = a1 - a0
        db = b1 - b0
        r = b0 - a0
        A = float(np.dot(da, da))
        B = float(np.dot(da, db))
        C = float(np.dot(db, db))
        D = float(np.dot(da, r))
        E = float(np.dot(db, r))

        # Degenerate segments (single points) -------------------------------
        if A <= 1e-24 and C <= 1e-24:
            if np.linalg.norm(a0 - b0) <= dist_tol:
                return [(a0 + b0) / 2.0]
            return []
        if A <= 1e-24:
            t = min(1.0, max(0.0, float(np.dot(a0 - b0, db) / C)))
            pb = b0 + t * db
            if np.linalg.norm(a0 - pb) <= dist_tol:
                return [(a0 + pb) / 2.0]
            return []
        if C <= 1e-24:
            s = min(1.0, max(0.0, float(np.dot(b0 - a0, da) / A)))
            pa = a0 + s * da
            if np.linalg.norm(pa - b0) <= dist_tol:
                return [(pa + b0) / 2.0]
            return []

        det = A * C - B * B
        if abs(det) > 1e-14 * A * C:
            # General case: closest points of the supporting lines.
            # Solve [A, -B; B, -C] [s, t] = [D, E] (Cramer's rule).
            s = (C * D - B * E) / det
            t = (A * E - B * D) / -det
            s = min(1.0, max(0.0, s))
            t = min(1.0, max(0.0, t))
            pa = a0 + s * da
            pb = b0 + t * db
            if np.linalg.norm(pa - pb) <= dist_tol:
                return [(pa + pb) / 2.0]
            return []

        # Parallel supporting lines ----------------------------------------
        normal_offset = r - (float(np.dot(r, da)) / A) * da
        if np.linalg.norm(normal_offset) > dist_tol:
            return []
        # Coincident lines: overlap of the parameter intervals -------------
        s0 = float(np.dot(b0 - a0, da) / A)
        s1 = float(np.dot(b1 - a0, da) / A)
        lo = max(0.0, min(s0, s1))
        hi = min(1.0, max(s0, s1))
        if hi < lo - 1e-9:
            return []
        lo = max(lo, 0.0)
        hi = min(hi, 1.0)
        p_lo = a0 + lo * da
        p_hi = a0 + hi * da
        if np.linalg.norm(p_hi - p_lo) <= dist_tol:
            return [p_lo]
        return [p_lo, p_hi]

    curves1 = _extract_beziers(vmob1)
    curves2 = _extract_beziers(vmob2)
    same_object = vmob1 is vmob2

    found: list[Point3D] = []

    def _intersect_curves(
        c1: CubicBezierPoints, c2: CubicBezierPoints, depth: int
    ) -> None:
        """Recursively intersect two cubic Bézier curves."""
        if not _bbox_overlap(c1, c2, tolerance):
            return
        f1 = _flatness_sq(c1)
        f2 = _flatness_sq(c2)
        flat_tol_sq = flatness * flatness

        if f1 <= flat_tol_sq and f2 <= flat_tol_sq:
            dist_tol = tolerance + 2.0 * math.sqrt(max(f1, f2))
            found.extend(_segment_meet(c1[0], c1[3], c2[0], c2[3], dist_tol))
            return

        if depth >= max_depth:
            # Last resort: accept contact within the remaining sub-curve
            # scale (at this depth the chords are vanishingly small).
            scale = max(
                float(np.linalg.norm(c1[3] - c1[0])),
                float(np.linalg.norm(c2[3] - c2[0])),
                tolerance,
            )
            found.extend(_segment_meet(c1[0], c1[3], c2[0], c2[3], scale))
            return

        # Always subdivide the less flat curve.
        if f1 >= f2:
            left, right = _split_cubic(c1)
            _intersect_curves(left, c2, depth + 1)
            _intersect_curves(right, c2, depth + 1)
        else:
            left, right = _split_cubic(c2)
            _intersect_curves(c1, left, depth + 1)
            _intersect_curves(c1, right, depth + 1)

    for i, c1 in enumerate(curves1):
        for j, c2 in enumerate(curves2):
            if same_object and j <= i:
                continue
            _intersect_curves(c1, c2, 0)

    # Self-intersection: discard points that are just shared path joins.
    if same_object:
        junctions: list[Point3D] = []
        for i, c1 in enumerate(curves1):
            for j in range(i + 1, len(curves1)):
                c2 = curves2[j]
                for ep1 in (c1[0], c1[3]):
                    for ep2 in (c2[0], c2[3]):
                        if np.linalg.norm(ep1 - ep2) <= tolerance:
                            junctions.append(ep1)
        found = [
            p
            for p in found
            if not any(np.linalg.norm(p - q) <= tolerance for q in junctions)
        ]

    # Merge near-duplicate points produced by adjacent sub-curves.
    points: list[Point3D] = []
    for p in found:
        if all(np.linalg.norm(p - q) > tolerance for q in points):
            points.append(p)
    return points


def tangent_point(
    p1: PointNDLike,
    p2: PointNDLike,
    line_start: PointNDLike,
    line_end: PointNDLike,
) -> Point3D | None:
    """Compute the tangent point of a circle through two points and a line.

    Given two points ``p1`` and ``p2`` that lie on a circle, and a line segment
    defined by ``line_start`` and ``line_end``, this function finds the point
    on the line segment where the circle is tangent to the line.

    Parameters
    ----------
    p1
        First point on the circle, as :math:`(x, y)` or :math:`(x, y, z)`.
    p2
        Second point on the circle, as :math:`(x, y)` or :math:`(x, y, z)`.
    line_start
        Start point of the line segment, as :math:`(x, y)` or :math:`(x, y, z)`.
    line_end
        End point of the line segment, as :math:`(x, y)` or :math:`(x, y, z)`.

    Returns
    -------
        The tangent point :math:`(x, y, 0)` as a :class:`~numpy.ndarray`, or
        ``None`` if no valid tangent point exists.

    Examples
    --------
    .. manim:: TangentPointScene
       :save_last_frame:

       from manim import *
       from manim_extensions import tangent_point, LabelDot

       class TangentPointScene(Scene):
           def construct(self):
               p1, p2 = [0.5, 1.5, 0], [1.5, 0.5, 0]
               line = Line([-3, 0, 0], [3, 0, 0], color=BLUE)
               tangent = tangent_point(p1, p2, line.get_start(), line.get_end())
               circle = Circle.from_three_points(p1, p2, tangent, color=RED)
               radius = DashedLine(circle.get_center(), tangent, color=YELLOW)
               self.add(line, circle, Dot(p1, color=BLUE), Dot(p2, color=BLUE))
               self.add(radius, LabelDot("T", tangent, label_pos=UP, buff=0.15))
    """

    def to_3d(
        point: PointNDLike,
    ) -> Point3D:
        """Convert a 2-D or 3-D point into a 3-D numpy array.

        Parameters
        ----------
        point
            Point coordinates (2-D or 3-D).

        Returns
        -------
            3-D point as a ``float64`` array.  If the input is 2-D the
            z-coordinate is set to ``0.0``.
        """
        if len(point) == 2:
            return np.array([point[0], point[1], 0.0])
        return np.array(point[:3])

    p1 = to_3d(p1)
    p2 = to_3d(p2)
    line_start = to_3d(line_start)
    line_end = to_3d(line_end)

    # Compute the line direction vector
    line_direction = line_end - line_start
    line_length = np.linalg.norm(line_direction)

    # Handle degenerate line (a single point)
    if line_length < 1e-8:
        # Check whether the segment endpoint lies on the circle
        dist_p1 = np.linalg.norm(line_start - p1)
        dist_p2 = np.linalg.norm(line_start - p2)
        if abs(dist_p1 - dist_p2) < 1e-8:
            return line_start
        return None

    line_direction = line_direction / line_length

    # Compute the midpoint of segment p1-p2
    midpoint = (p1 + p2) / 2

    # Compute the direction vector of segment p1-p2
    p1p2_direction = p2 - p1
    p1p2_length = np.linalg.norm(p1p2_direction)

    if p1p2_length < 1e-8:
        # p1 and p2 coincide; a unique circle cannot be determined
        return None

    p1p2_direction = p1p2_direction / p1p2_length

    if abs(p1p2_direction[2]) < 0.9:
        up = np.array([0.0, 0.0, 1.0])
    else:
        up = np.array([1.0, 0.0, 0.0])
    perpendicular_dir = np.cross(p1p2_direction, up)
    perpendicular_dir = perpendicular_dir / np.linalg.norm(perpendicular_dir)

    # Build a linear system to solve for centre c = midpoint + t * perpendicular_dir
    cross_perp_line = np.cross(perpendicular_dir, line_direction)
    cross_mid_line = np.cross(midpoint - line_start, line_direction)

    a = np.dot(perpendicular_dir, perpendicular_dir) - np.dot(
        cross_perp_line, cross_perp_line
    )
    b = 2 * (
        np.dot(midpoint - p1, perpendicular_dir)
        - np.dot(cross_mid_line, cross_perp_line)
    )
    c = np.dot(midpoint - p1, midpoint - p1) - np.dot(cross_mid_line, cross_mid_line)

    # Special case: a is near zero (degenerate linear equation)
    if abs(a) < 1e-8:
        if abs(b) < 1e-8:
            return None  # no solution or infinitely many solutions
        t = -c / b
        centers = [midpoint + t * perpendicular_dir]
    else:
        # Compute the discriminant
        discriminant = b**2 - 4 * a * c

        if discriminant < 0:
            # No real solution
            return None

        # Solve for t
        sqrt_d = np.sqrt(discriminant)
        t1 = (-b + sqrt_d) / (2 * a)
        t2 = (-b - sqrt_d) / (2 * a)

        # Compute candidate circle centres
        centers = [midpoint + t * perpendicular_dir for t in [t1, t2]]

    # Compute corresponding tangent points (on the line)
    valid_tangents: list[Point3D] = []
    for center in centers:
        # Project vector from line_start to center onto the line direction
        projection = np.dot(center - line_start, line_direction)

        # Check whether the projection lies within [0, line_length]
        if 0 <= projection <= line_length:
            # Compute the tangent point
            tangent_point = line_start + projection * line_direction

            # Verify that the distance from centre to tangent point equals the radius
            radius = np.linalg.norm(center - p1)
            dist_to_tangent = np.linalg.norm(center - tangent_point)

            if abs(radius - dist_to_tangent) < 1e-6:
                valid_tangents.append(tangent_point)

    # Choose the solution closest to p1 and p2
    if not valid_tangents:
        return None

    # If multiple solutions exist, return the first one
    return valid_tangents[0]


class PerpendicularLine(Line):
    """A perpendicular line segment from a point to a given line.

    Computes the foot of the perpendicular from ``point`` onto ``line`` and
    creates a :class:`~manim.mobject.geometry.line.Line` from ``point`` to that foot.

    Parameters
    ----------
    point
        The point from which the perpendicular is dropped.  If an
        :class:`~manim.mobject.mobject.Mobject` is given, its centre is used.
    line
        The target line.
    **kwargs
        Additional keyword arguments forwarded to :class:`~manim.mobject.geometry.line.Line`.

    Attributes
    ----------
    point : numpy.ndarray
        The 3‑D point from which the perpendicular is drawn.
    target_line : :class:`~manim.mobject.geometry.line.Line`
        The line onto which the perpendicular is dropped.
    foot : numpy.ndarray
        The foot of the perpendicular on ``target_line``.

    Examples
    --------
    .. manim:: PerpendicularLineScene
       :save_last_frame:

       from manim import *
       from manim_extensions import PerpendicularLine

       class PerpendicularLineScene(Scene):
           def construct(self):
               base = Line(LEFT * 3, RIGHT * 3)
               point = Dot(UP * 1.5, color=RED)
               perp = PerpendicularLine(UP * 1.5, base, color=YELLOW)
               self.add(base, point)
               self.add(perp)
               self.add(Dot(perp.foot, color=YELLOW))
    """

    def __init__(
        self,
        point: Point3DLike | Mobject,
        line: Line,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        if isinstance(point, Mobject):
            self.point = point.get_center()
        else:
            self.point = np.array(point)
        self.target_line = line
        self.foot = self._compute_foot()
        super().__init__(self.point, self.foot, **kwargs)

    def _compute_foot(self) -> Point3D:
        """Compute the foot of the perpendicular from ``point`` onto ``target_line``.

        Returns
        -------
            The 3-D coordinates of the perpendicular foot.  If the target line
            is degenerate (start and end coincide), the start point is returned.
        """
        a = self.target_line.get_start()
        b = self.target_line.get_end()
        ab = b - a
        ap = self.point - a
        ab_dot_ab = np.dot(ab, ab)
        if ab_dot_ab < 1e-12:
            return a
        t = float(np.dot(ap, ab) / ab_dot_ab)
        return a + t * ab


class PerpendicularSign(VGroup):
    """A right‑angle (perpendicular) sign.

    Draws a small L‑shaped corner at the intersection of two lines to
    indicate that they are perpendicular.  The sign consists of two short
    line segments.

    Parameters
    ----------
    line1
        The first line.
    line2
        The second line.
    length
        Length of each leg of the corner.
    corner_direction
        A direction vector that selects on which side of the intersection
        the corner is drawn.  If ``None``, the side that
        points toward the nearer endpoints of the two lines is chosen
        automatically.
    **kwargs
        Additional keyword arguments forwarded to :class:`~manim.mobject.types.vectorized_mobject.VGroup`.

    Attributes
    ----------
    intersection : numpy.ndarray
        The 3‑D intersection point of the two lines.  If the lines are
        parallel this attribute is not set.

    Examples
    --------
    .. manim:: PerpendicularSignScene
       :save_last_frame:

       from manim import *
       from manim_extensions import PerpendicularLine, PerpendicularSign

       class PerpendicularSignScene(Scene):
           def construct(self):
               base = Line(LEFT * 3, RIGHT * 3)
               perp = PerpendicularLine(UP * 1.5, base, color=YELLOW)
               sign = PerpendicularSign(base, perp, length=0.25, color=WHITE)
               self.add(base, perp, sign, Dot(sign.intersection, color=RED))
    """

    def __init__(
        self,
        line1: Line,
        line2: Line,
        length: float = 0.25,
        corner_direction: Vector3DLike | None = None,
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:
        super().__init__(**kwargs)

        # Compute the intersection of the two lines
        intersection = self._compute_intersection(line1, line2)
        if intersection is None:
            return

        # Get unit direction vectors on both sides of each line
        dirs1 = self._get_both_directions(line1, intersection)
        dirs2 = self._get_both_directions(line2, intersection)

        # Select the best pair of directions
        d1, d2 = self._select_directions(dirs1, dirs2, corner_direction)

        # Three vertices of the corner
        corner1 = intersection + length * d1
        corner2 = intersection + length * d2
        # Inner vertex: move along the sum of the two directions
        inner = intersection + length * d1 + length * d2

        # Two line segments that form the corner, chained end to start so a
        # single stroke animation draws them without lifting the pen.
        leg1 = Line(corner1, inner, **kwargs)
        leg2 = Line(inner, corner2, **kwargs)

        self.add(leg1, leg2)
        self.intersection = intersection

    def _compute_intersection(self, line1: Line, line2: Line) -> Point3D | None:
        """Compute the intersection point of two lines.

        Parameters
        ----------
        line1
            First line.
        line2
            Second line.

        Returns
        -------
            The 3-D coordinates of the intersection, or ``None`` if the lines
            are parallel.
        """
        a1 = line1.get_start()
        b1 = line1.get_end()
        a2 = line2.get_start()
        b2 = line2.get_end()

        d1 = b1 - a1
        d2 = b2 - a2

        # Use full 3D vectors for cross product to avoid NumPy 2.0 deprecation
        cross = np.cross(d1, d2)
        if abs(cross[2]) < 1e-12:
            return None

        t = float(np.cross(a2 - a1, d2)[2] / cross[2])
        return a1 + t * d1

    def _get_both_directions(
        self, line: Line, point: Point3D
    ) -> tuple[Vector3D, Vector3D]:
        """Return the two unit direction vectors from ``point`` toward the line's endpoints.

        Parameters
        ----------
        line
            The geometric object involved in the operation.
        point
            The point used by the operation.

        Returns
        -------
            The two unit direction vectors toward the line endpoints.
        """
        start = line.get_start()
        end = line.get_end()
        d1 = start - point
        d2 = end - point
        d1_len = np.linalg.norm(d1)
        d2_len = np.linalg.norm(d2)

        if d1_len > 1e-12:
            d1 = d1 / d1_len
        else:
            d1 = np.array([0.0, 0.0, 0.0])

        if d2_len > 1e-12:
            d2 = d2 / d2_len
        else:
            d2 = np.array([0.0, 0.0, 0.0])

        return d1, d2

    def _select_directions(
        self,
        dirs1: tuple[Vector3D, Vector3D],
        dirs2: tuple[Vector3D, Vector3D],
        corner_direction: Vector3DLike | None,
    ) -> tuple[Vector3D, Vector3D]:
        """Select the best pair of directions based on ``corner_direction``.

        Parameters
        ----------
        dirs1
            First pair of candidate directions.
        dirs2
            Second pair of candidate directions.
        corner_direction
            Desired corner direction; pairs pointing toward it are favoured.
            When ``None`` the pair pointing toward the nearer endpoints is
            selected.

        Returns
        -------
            The chosen direction from each pair.
        """
        candidates = []
        for d1 in dirs1:
            for d2 in dirs2:
                inner_dir = d1 + d2
                norm = np.linalg.norm(inner_dir)
                if norm < 1e-12:
                    continue
                candidates.append((d1, d2, inner_dir / norm))

        if not candidates:
            return dirs1[0], dirs2[0]

        if corner_direction is None:
            # Default: choose the pair pointing toward the nearer endpoints
            # (the pair with the largest norm of inner_dir)
            best = max(candidates, key=lambda c: np.linalg.norm(c[0] + c[1]))
            return best[0], best[1]

        corner_direction = np.array(corner_direction)
        corner_direction = corner_direction / np.linalg.norm(corner_direction)

        # Select the pair with the largest dot product with corner_direction
        best = max(
            candidates,
            key=lambda c: np.dot(c[2], corner_direction),
        )
        return best[0], best[1]


_EPS = 1e-9


def _point3(point: Point3DLike) -> Point3D:
    """Coerce a 2-D or 3-D point into a 3-D array with zero ``z``.

    Parameters
    ----------
    point
        The 2-D or 3-D point to coerce.

    Returns
    -------
        The matching 3-D array.

    """
    arr = np.asarray(point, dtype=float)
    out = np.zeros(3, dtype=float)
    out[: min(3, len(arr))] = arr[:3]
    return out


def _distance(point_a: Point3D, point_b: Point3D) -> float:
    """Euclidean distance between two 3-D points.

    Parameters
    ----------
    point_a
        First 3-D point.
    point_b
        Second 3-D point.

    Returns
    -------
        The Euclidean distance.

    """
    return float(np.linalg.norm(_point3(point_a) - _point3(point_b)))


def _unit(vector: np.ndarray) -> np.ndarray:
    """Return a unit vector along ``vector``.

    Parameters
    ----------
    vector
        The input vector.

    Returns
    -------
        The normalized unit vector.

    """
    arr = _point3(vector)
    norm = float(np.linalg.norm(arr))
    return arr / norm if norm > _EPS else arr


def _side_lengths(vertices: np.ndarray) -> list[float]:
    """Side lengths around a closed vertex loop.

    Parameters
    ----------
    vertices
        The closed polygon vertices.

    Returns
    -------
        The side lengths in loop order.

    """
    count = len(vertices)
    return [_distance(vertices[i], vertices[(i + 1) % count]) for i in range(count)]


def _polygon_area(vertices: np.ndarray) -> float:
    """Shoelace area of a closed polygon.

    Parameters
    ----------
    vertices
        The closed polygon vertices.

    Returns
    -------
        The shoelace area.

    """
    doubled = 0.0
    count = len(vertices)
    for i in range(count):
        current = vertices[i]
        following = vertices[(i + 1) % count]
        doubled += current[0] * following[1] - following[0] * current[1]
    return abs(doubled) / 2.0


def _interior_angles(vertices: np.ndarray) -> list[float]:
    """Interior angles per vertex of a closed polygon.

    Parameters
    ----------
    vertices
        The closed polygon vertices.

    Returns
    -------
        The interior angles in radians, per vertex.

    """
    count = len(vertices)
    angles: list[float] = []
    for i in range(count):
        previous = vertices[(i - 1) % count]
        current = vertices[i]
        following = vertices[(i + 1) % count]
        edge_a = previous - current
        edge_b = following - current
        cosine = np.dot(edge_a, edge_b) / (
            np.linalg.norm(edge_a) * np.linalg.norm(edge_b) + _EPS
        )
        cosine = min(1.0, max(-1.0, float(cosine)))
        angles.append(float(math.acos(cosine)))
    return angles


def _is_convex(vertices: np.ndarray) -> bool:
    """Whether all turns share one orientation.

    Parameters
    ----------
    vertices
        The closed polygon vertices.

    Returns
    -------
        Whether the polygon is convex.

    """
    count = len(vertices)
    positive = False
    negative = False
    for i in range(count):
        before = vertices[(i - 1) % count]
        current = vertices[i]
        after = vertices[(i + 1) % count]
        cross = (current[0] - before[0]) * (after[1] - current[1]) - (
            current[1] - before[1]
        ) * (after[0] - current[0])
        if cross > _EPS:
            positive = True
        elif cross < -_EPS:
            negative = True
    return not (positive and negative)


def _ray_segment_intersection(
    origin: Point3D,
    direction: np.ndarray,
    segment_a: Point3D,
    segment_b: Point3D,
) -> Point3D | None:
    """Intersect a 2-D ray with a segment.

    Parameters
    ----------
    origin
        The ray origin.
    direction
        The ray direction.
    segment_a
        First segment endpoint.
    segment_b
        Second segment endpoint.

    Returns
    -------
        The hit point, or ``None`` when the ray misses the segment.

    """
    p = _point3(origin)
    d = _unit(direction)
    a = _point3(segment_a)
    b = _point3(segment_b)
    edge = b - a
    denom = d[0] * edge[1] - d[1] * edge[0]
    if abs(denom) < _EPS:
        return None
    relative = a - p
    ray_t = (relative[0] * edge[1] - relative[1] * edge[0]) / denom
    seg_t = (relative[0] * d[1] - relative[1] * d[0]) / denom
    if ray_t < -_EPS or seg_t < -_EPS or seg_t > 1 + _EPS:
        return None
    return _point3(p + ray_t * d)


class GeoLine(Line):
    """A :class:`~manim.mobject.geometry.line.Line` with geometric measurements.

    Extends Manim's line with a midpoint, equal-division points and a
    perpendicular construction, without changing the original constructor.

    Examples
    --------
    .. manim:: GeoLineScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoLine

       class GeoLineScene(Scene):
           def construct(self):
               line = GeoLine(LEFT * 2, RIGHT * 2, color=BLUE)
               mid = Dot(line.midpoint, color=YELLOW)
               perpendicular = line.perpendicular_at(line.midpoint)
               self.add(line, mid, perpendicular)
    """

    @property
    def midpoint(self) -> Point3D:
        """The midpoint of the segment.

        Returns
        -------
            The point halfway along the segment, as a 3-D array.

        Examples
        --------
        .. manim:: GeoLineMidpointScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoLine

           class GeoLineMidpointScene(Scene):
               def construct(self):
                   line = GeoLine(LEFT * 2.5, RIGHT * 2.5, color=BLUE)
                   tick = Line(line.midpoint + UP * 1.2, line.midpoint + DOWN * 1.2, color=YELLOW)
                   label = Text(f"midpoint = ({line.midpoint[0]:.2f}, {line.midpoint[1]:.2f})", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(line, tick, Dot(line.midpoint, color=YELLOW), label)
        """
        return _point3((self.get_start() + self.get_end()) / 2.0)

    def division_points(self, n: int) -> list[Point3D]:
        """Return the interior points that split the segment into equal parts.

        Parameters
        ----------
        n
            Number of equal segments.  Values below ``2`` return an empty list.

        Returns
        -------
            The division points ordered from start to end; empty when fewer
            than two parts are requested.

        Examples
        --------
        .. manim:: GeoLineDivisionPointsScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoLine

           class GeoLineDivisionPointsScene(Scene):
               def construct(self):
                   line = GeoLine(LEFT * 2.5, RIGHT * 2.5, color=BLUE)
                   tick = Line(line.midpoint + UP * 1.2, line.midpoint + DOWN * 1.2, color=YELLOW)
                   label = Text(f"division points = {len(line.division_points(4))}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(line, tick, VGroup(*[Dot(p, color=YELLOW) for p in line.division_points(4)]), label)
        """
        if n < 2:
            return []
        start = self.get_start()
        end = self.get_end()
        return [_point3(start + (end - start) * index / n) for index in range(1, n)]

    def perpendicular_at(self, point: Point3DLike) -> Line:
        """Return a line through a point perpendicular to this line.

        Parameters
        ----------
        point
            The point the perpendicular passes through.

        Returns
        -------
            A line centred on the given point, with the same length as this
            segment.

        Examples
        --------
        .. manim:: GeoLinePerpendicularAtScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoLine

           class GeoLinePerpendicularAtScene(Scene):
               def construct(self):
                   line = GeoLine(LEFT * 2.5, RIGHT * 2.5, color=BLUE)
                   self.add(line, line.perpendicular_at(line.midpoint))
        """
        anchor = _point3(point)
        direction = _unit(self.get_end() - self.get_start())
        normal = np.array([-direction[1], direction[0], 0.0])
        half = self.get_length() / 2.0
        return Line(
            anchor - normal * half,
            anchor + normal * half,
            color=self.get_stroke_color(),
            stroke_width=self.get_stroke_width(),
        )


class GeoCircle(Circle):
    """A :class:`~manim.mobject.geometry.arc.Circle` with measurements and constructions.

    Examples
    --------
    .. manim:: GeoCircleScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoCircle

       class GeoCircleScene(Scene):
           def construct(self):
               circle = GeoCircle(radius=1.5, color=BLUE)
               tangent = circle.tangent_at(PI / 4)
               self.add(circle, tangent)
    """

    @property
    def diameter(self) -> float:
        """The diameter of the circle.

        Returns
        -------
            Twice the radius, in scene units.

        Examples
        --------
        .. manim:: GeoCircleDiameterScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoCircle

           class GeoCircleDiameterScene(Scene):
               def construct(self):
                   circle = GeoCircle(radius=1.5, color=BLUE)
                   label = Text(f"diameter = {circle.diameter:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(circle, Line(circle.get_left(), circle.get_right(), color=YELLOW), label)
        """
        return 2.0 * float(self.radius)

    @property
    def circumference(self) -> float:
        """The length of the outline.

        Returns
        -------
            That outline length, in scene units.

        Examples
        --------
        .. manim:: GeoCircleCircumferenceScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoCircle

           class GeoCircleCircumferenceScene(Scene):
               def construct(self):
                   circle = GeoCircle(radius=1.5, color=BLUE)
                   label = Text(f"circumference = {circle.circumference:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(circle, label)
        """
        return 2.0 * math.pi * float(self.radius)

    @property
    def area(self) -> float:
        """The area enclosed by the circle.

        Returns
        -------
            Enclosed area, in square scene units.

        Examples
        --------
        .. manim:: GeoCircleAreaScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoCircle

           class GeoCircleAreaScene(Scene):
               def construct(self):
                   circle = GeoCircle(radius=1.5, color=BLUE)
                   label = Text(f"area = {circle.area:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(circle, label)
        """
        return math.pi * float(self.radius) ** 2

    def chord_length(self, angle_1: float, angle_2: float) -> float:
        """Return the length of the chord between two angles.

        Parameters
        ----------
        angle_1
            First angle in radians, measured from the positive ``x`` axis.
        angle_2
            Second angle in radians.

        Returns
        -------
            The straight distance between the two end points.

        Examples
        --------
        .. manim:: GeoCircleChordLengthScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoCircle

           class GeoCircleChordLengthScene(Scene):
               def construct(self):
                   circle = GeoCircle(radius=1.5, color=BLUE)
                   center = circle.get_center()
                   p1 = center + circle.radius * RIGHT
                   p2 = center + circle.radius * UP
                   chord = Line(p1, p2, color=YELLOW)
                   label = Text(f"chord length = {circle.chord_length(0, PI / 2):.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(circle, chord, label)
        """
        delta = abs(angle_2 - angle_1)
        return 2.0 * float(self.radius) * abs(math.sin(delta / 2.0))

    def chord_distance(self, chord_len: float) -> float:
        """Return the distance from the centre to a chord.

        Parameters
        ----------
        chord_len
            The chord length.

        Returns
        -------
            The perpendicular distance; clamped to zero when the chord exceeds
            the diameter.

        Examples
        --------
        .. manim:: GeoCircleChordDistanceScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoCircle

           class GeoCircleChordDistanceScene(Scene):
               def construct(self):
                   circle = GeoCircle(radius=1.5, color=BLUE)
                   center = circle.get_center()
                   p1 = center + circle.radius * RIGHT
                   p2 = center + circle.radius * UP
                   chord = Line(p1, p2, color=YELLOW)
                   label = Text(f"chord distance = {circle.chord_distance(circle.chord_length(0, PI / 2)):.2f}", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(circle, chord, label)
        """
        squared = max(0.0, float(self.radius) ** 2 - (chord_len / 2.0) ** 2)
        return math.sqrt(squared)

    def tangent_at(self, angle: float) -> Line:
        """Return the tangent at the point with the given angle.

        Parameters
        ----------
        angle
            Point angle in radians from the positive ``x`` axis.

        Returns
        -------
            A line touching the circle at that point.

        Examples
        --------
        .. manim:: GeoCircleTangentAtScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoCircle

           class GeoCircleTangentAtScene(Scene):
               def construct(self):
                   circle = GeoCircle(radius=1.5, color=BLUE)
                   self.add(circle, circle.tangent_at(PI / 4))
        """
        center = self.get_center()
        radial = np.array([math.cos(angle), math.sin(angle), 0.0])
        point = center + float(self.radius) * radial
        tangent = np.array([-radial[1], radial[0], 0.0])
        half = float(self.radius)
        return Line(
            point - tangent * half,
            point + tangent * half,
            color=self.get_stroke_color(),
            stroke_width=self.get_stroke_width(),
        )


class GeoEllipse(Ellipse):
    """An :class:`~manim.mobject.geometry.arc.Ellipse` with conic measurements.

    Examples
    --------
    .. manim:: GeoEllipseScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoEllipse

       class GeoEllipseScene(Scene):
           def construct(self):
               ellipse = GeoEllipse(width=4, height=2, color=BLUE)
               self.add(ellipse, Dot(ellipse.foci[0], color=YELLOW), Dot(ellipse.foci[1], color=YELLOW))
    """

    @property
    def semi_major(self) -> float:
        """The semi-major axis.

        Returns
        -------
            Half the width of the ellipse, in scene units.

        Examples
        --------
        .. manim:: GeoEllipseSemiMajorScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoEllipse

           class GeoEllipseSemiMajorScene(Scene):
               def construct(self):
                   ellipse = GeoEllipse(width=4, height=2, color=BLUE)
                   label = Text(f"a = {ellipse.semi_major:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(ellipse, Line(ellipse.get_left(), ellipse.get_right(), color=YELLOW), label)
        """
        return max(float(self.width), float(self.height)) / 2.0

    @property
    def semi_minor(self) -> float:
        """The semi-minor axis.

        Returns
        -------
            Half the height of the ellipse, in scene units.

        Examples
        --------
        .. manim:: GeoEllipseSemiMinorScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoEllipse

           class GeoEllipseSemiMinorScene(Scene):
               def construct(self):
                   ellipse = GeoEllipse(width=4, height=2, color=BLUE)
                   label = Text(f"b = {ellipse.semi_minor:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(ellipse, Line(ellipse.get_top(), ellipse.get_bottom(), color=YELLOW), label)
        """
        return min(float(self.width), float(self.height)) / 2.0

    @property
    def focal_distance(self) -> float:
        """The offset of the foci from the centre.

        Returns
        -------
            That offset, in scene units.

        Examples
        --------
        .. manim:: GeoEllipseFocalDistanceScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoEllipse

           class GeoEllipseFocalDistanceScene(Scene):
               def construct(self):
                   ellipse = GeoEllipse(width=4, height=2, color=BLUE)
                   label = Text(f"c = {ellipse.focal_distance:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(ellipse, VGroup(*[Dot(f, color=YELLOW) for f in ellipse.foci]), label)
        """
        return math.sqrt(max(0.0, self.semi_major**2 - self.semi_minor**2))

    @property
    def eccentricity(self) -> float:
        """The eccentricity of the ellipse.

        Returns
        -------
            The ratio between the focal distance and the semi-major axis.

        Examples
        --------
        .. manim:: GeoEllipseEccentricityScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoEllipse

           class GeoEllipseEccentricityScene(Scene):
               def construct(self):
                   ellipse = GeoEllipse(width=4, height=2, color=BLUE)
                   label = Text(f"e = {ellipse.eccentricity:.3f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(ellipse, label)
        """
        major = self.semi_major
        return self.focal_distance / major if major > _EPS else 0.0

    @property
    def foci(self) -> list[Point3D]:
        """The two focus points.

        Returns
        -------
            Both foci as 3-D arrays, ordered left to right.

        Examples
        --------
        .. manim:: GeoEllipseFociScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoEllipse

           class GeoEllipseFociScene(Scene):
               def construct(self):
                   ellipse = GeoEllipse(width=4, height=2, color=BLUE)
                   label = Text(f"foci = ({ellipse.foci[0][0]:.2f}, {ellipse.foci[0][1]:.2f}) and ({ellipse.foci[1][0]:.2f}, {ellipse.foci[1][1]:.2f})", font_size=22, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(ellipse, VGroup(*[Dot(f, color=YELLOW) for f in ellipse.foci]), label)
        """
        center = self.get_center()
        focal = self.focal_distance
        if float(self.width) >= float(self.height):
            return [
                _point3(center + np.array([-focal, 0.0, 0.0])),
                _point3(center + np.array([focal, 0.0, 0.0])),
            ]
        return [
            _point3(center + np.array([0.0, -focal, 0.0])),
            _point3(center + np.array([0.0, focal, 0.0])),
        ]

    @property
    def area(self) -> float:
        """The area enclosed by the ellipse.

        Returns
        -------
            Enclosed area, in square scene units.

        Examples
        --------
        .. manim:: GeoEllipseAreaScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoEllipse

           class GeoEllipseAreaScene(Scene):
               def construct(self):
                   ellipse = GeoEllipse(width=4, height=2, color=BLUE)
                   label = Text(f"area = {ellipse.area:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(ellipse, label)
        """
        return math.pi * self.semi_major * self.semi_minor

    @property
    def circumference_approx(self) -> float:
        """The perimeter estimated by Ramanujan's approximation.

        Returns
        -------
            The estimated perimeter, in scene units.

        Examples
        --------
        .. manim:: GeoEllipseCircumferenceApproxScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoEllipse

           class GeoEllipseCircumferenceApproxScene(Scene):
               def construct(self):
                   ellipse = GeoEllipse(width=4, height=2, color=BLUE)
                   label = Text(f"perimeter = {ellipse.circumference_approx:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(ellipse, label)
        """
        a = self.semi_major
        b = self.semi_minor
        return math.pi * (3.0 * (a + b) - math.sqrt((3.0 * a + b) * (a + 3.0 * b)))


class GeoArc(Arc):
    """An :class:`~manim.mobject.geometry.arc.Arc` with arc and sector measurements.

    Examples
    --------
    .. manim:: GeoArcScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoArc

       class GeoArcScene(Scene):
           def construct(self):
               arc = GeoArc(radius=2.0, angle=1.4, color=BLUE)
               arc.scale(2.6)
               self.add(arc)
    """

    @property
    def arc_length(self) -> float:
        """The length along the arc.

        Returns
        -------
            The arc length, in scene units.

        Examples
        --------
        .. manim:: GeoArcArcLengthScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoArc

           class GeoArcArcLengthScene(Scene):
               def construct(self):
                   arc = GeoArc(radius=2.0, angle=1.4, color=BLUE)
                   arc.scale(2.6)
                   label = Text(f"arc length = {arc.arc_length:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(arc, label)
        """
        return float(self.radius) * float(self.angle)

    @property
    def sector_area(self) -> float:
        """The area of the full sector spanned by the arc.

        Returns
        -------
            That sector area, in square scene units.

        Examples
        --------
        .. manim:: GeoArcSectorAreaScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoArc

           class GeoArcSectorAreaScene(Scene):
               def construct(self):
                   arc = GeoArc(radius=2.0, angle=1.4, color=BLUE)
                   arc.scale(2.6)
                   label = Text(f"sector area = {arc.sector_area:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(arc, label)
        """
        return 0.5 * float(self.radius) ** 2 * float(self.angle)

    @property
    def segment_area(self) -> float:
        """The area between the arc and its chord.

        Returns
        -------
            The segment area, in square scene units.

        Examples
        --------
        .. manim:: GeoArcSegmentAreaScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoArc

           class GeoArcSegmentAreaScene(Scene):
               def construct(self):
                   arc = GeoArc(radius=2.0, angle=1.4, color=BLUE)
                   arc.scale(2.6)
                   label = Text(f"segment area = {arc.segment_area:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(arc, label)
        """
        return self.sector_area - 0.5 * float(self.radius) ** 2 * math.sin(
            float(self.angle)
        )


class GeoSector(Sector):
    """A :class:`~manim.mobject.geometry.arc.Sector` with arc and area.

    Examples
    --------
    .. manim:: GeoSectorScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoSector

       class GeoSectorScene(Scene):
           def construct(self):
               sector = GeoSector(radius=1.4, angle=1.2, color=BLUE)
               sector.scale(1.9)
               self.add(sector)
    """

    @property
    def arc_length(self) -> float:
        """The length of the outer arc.

        Returns
        -------
            The arc length, in scene units.

        Examples
        --------
        .. manim:: GeoSectorArcLengthScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoSector

           class GeoSectorArcLengthScene(Scene):
               def construct(self):
                   sector = GeoSector(radius=1.4, angle=1.2, color=BLUE)
                   sector.scale(1.9)
                   label = Text(f"arc length = {sector.arc_length:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(sector, label)
        """
        return float(self.outer_radius) * float(self.angle)

    @property
    def area(self) -> float:
        """The area of the sector.

        Returns
        -------
            The sector area, in square scene units.

        Examples
        --------
        .. manim:: GeoSectorAreaScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoSector

           class GeoSectorAreaScene(Scene):
               def construct(self):
                   sector = GeoSector(radius=1.4, angle=1.2, color=BLUE)
                   sector.scale(1.9)
                   label = Text(f"area = {sector.area:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(sector, label)
        """
        return 0.5 * float(self.outer_radius) ** 2 * float(self.angle)


class GeoAnnulus(Annulus):
    """An :class:`~manim.mobject.geometry.arc.Annulus` with its area.

    Examples
    --------
    .. manim:: GeoAnnulusScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoAnnulus

       class GeoAnnulusScene(Scene):
           def construct(self):
               ring = GeoAnnulus(inner_radius=0.6, outer_radius=1.2, color=BLUE)
               self.add(ring)
    """

    @property
    def area(self) -> float:
        """The area of the ring.

        Returns
        -------
            The ring area, in square scene units.

        Examples
        --------
        .. manim:: GeoAnnulusAreaScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoAnnulus

           class GeoAnnulusAreaScene(Scene):
               def construct(self):
                   ring = GeoAnnulus(inner_radius=0.6, outer_radius=1.2, color=BLUE)
                   label = Text(f"area = {ring.area:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(ring, label)
        """
        return math.pi * (float(self.outer_radius) ** 2 - float(self.inner_radius) ** 2)


class GeoAnnularSector(AnnularSector):
    """An :class:`~manim.mobject.geometry.arc.AnnularSector` with ring-sector measurements.

    Examples
    --------
    .. manim:: GeoAnnularSectorScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoAnnularSector

       class GeoAnnularSectorScene(Scene):
           def construct(self):
               sector = GeoAnnularSector(inner_radius=0.7, outer_radius=1.4, angle=1.0, color=BLUE)
               sector.scale(2.4)
               self.add(sector)
    """

    @property
    def central_angle(self) -> float:
        """The swept central angle.

        Returns
        -------
            The angle in radians.

        Examples
        --------
        .. manim:: GeoAnnularSectorCentralAngleScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoAnnularSector

           class GeoAnnularSectorCentralAngleScene(Scene):
               def construct(self):
                   sector = GeoAnnularSector(inner_radius=0.7, outer_radius=1.4, angle=1.0, color=BLUE)
                   sector.scale(2.4)
                   label = Text(f"central angle = {sector.central_angle:.2f} rad", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(sector, label)
        """
        return float(self.angle)

    @property
    def inner_arc_length(self) -> float:
        """The length of the inner arc.

        Returns
        -------
            That arc length, in scene units.

        Examples
        --------
        .. manim:: GeoAnnularSectorInnerArcLengthScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoAnnularSector

           class GeoAnnularSectorInnerArcLengthScene(Scene):
               def construct(self):
                   sector = GeoAnnularSector(inner_radius=0.7, outer_radius=1.4, angle=1.0, color=BLUE)
                   sector.scale(2.4)
                   label = Text(f"inner arc = {sector.inner_arc_length:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(sector, label)
        """
        return float(self.inner_radius) * float(self.angle)

    @property
    def outer_arc_length(self) -> float:
        """The length of the outer arc.

        Returns
        -------
            That arc length, in scene units.

        Examples
        --------
        .. manim:: GeoAnnularSectorOuterArcLengthScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoAnnularSector

           class GeoAnnularSectorOuterArcLengthScene(Scene):
               def construct(self):
                   sector = GeoAnnularSector(inner_radius=0.7, outer_radius=1.4, angle=1.0, color=BLUE)
                   sector.scale(2.4)
                   label = Text(f"outer arc = {sector.outer_arc_length:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(sector, label)
        """
        return float(self.outer_radius) * float(self.angle)

    @property
    def area(self) -> float:
        """The area of the annular sector.

        Returns
        -------
            That area, in square scene units.

        Examples
        --------
        .. manim:: GeoAnnularSectorAreaScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoAnnularSector

           class GeoAnnularSectorAreaScene(Scene):
               def construct(self):
                   sector = GeoAnnularSector(inner_radius=0.7, outer_radius=1.4, angle=1.0, color=BLUE)
                   sector.scale(2.4)
                   label = Text(f"area = {sector.area:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(sector, label)
        """
        return (
            0.5
            * (float(self.outer_radius) ** 2 - float(self.inner_radius) ** 2)
            * float(self.angle)
        )


def _circumcenter(a: Point3D, b: Point3D, c: Point3D) -> Point3D:
    """Circumcentre of the triangle through three points.

    Parameters
    ----------
    a
        First triangle vertex.
    b
        Second triangle vertex.
    c
        Third triangle vertex.

    Returns
    -------
        The circumcentre as a 3-D point.

    """
    determinant = 2.0 * (
        a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1])
    )
    if abs(determinant) < _EPS:
        return _point3((a + b + c) / 3.0)
    ux = (
        (a[0] ** 2 + a[1] ** 2) * (b[1] - c[1])
        + (b[0] ** 2 + b[1] ** 2) * (c[1] - a[1])
        + (c[0] ** 2 + c[1] ** 2) * (a[1] - b[1])
    ) / determinant
    uy = (
        (a[0] ** 2 + a[1] ** 2) * (c[0] - b[0])
        + (b[0] ** 2 + b[1] ** 2) * (a[0] - c[0])
        + (c[0] ** 2 + c[1] ** 2) * (b[0] - a[0])
    ) / determinant
    return np.array([ux, uy, 0.0])


def _foot_of_perpendicular(
    point: Point3D, segment_a: Point3D, segment_b: Point3D
) -> Point3D:
    """Projection of ``point`` onto the segment joining two points.

    Parameters
    ----------
    point
        The external point.
    segment_a
        First segment endpoint.
    segment_b
        Second segment endpoint.

    Returns
    -------
        The perpendicular foot on the segment.

    """
    edge = segment_b - segment_a
    squared = float(np.dot(edge, edge))
    if squared < _EPS:
        return _point3(segment_a)
    projection = float(np.dot(point - segment_a, edge)) / squared
    return _point3(segment_a + projection * edge)


class GeoPolygon(Polygon):
    """A :class:`~manim.mobject.geometry.polygram.Polygon` with polygon measurements.

    Examples
    --------
    .. manim:: GeoPolygonScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoPolygon

       class GeoPolygonScene(Scene):
           def construct(self):
               polygon = GeoPolygon([-2, -1, 0], [2, -1, 0], [1, 1, 0], [-1, 1, 0], color=BLUE)
               self.add(polygon)
    """

    @property
    def vertices(self) -> np.ndarray:
        """The vertices of the polygon.

        Returns
        -------
            An array of shape ``(N, 3)``.

        Examples
        --------
        .. manim:: GeoPolygonVerticesScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoPolygon

           class GeoPolygonVerticesScene(Scene):
               def construct(self):
                   polygon = GeoPolygon([-2, -1, 0], [2, -1, 0], [1, 1, 0], [-1, 1, 0], color=BLUE)
                   label = Text(f"vertices = {len(polygon.vertices)}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, VGroup(*[Dot(v, color=YELLOW) for v in polygon.vertices]), label)
        """
        return np.asarray(self.get_vertices(), dtype=float)

    @property
    def side_lengths(self) -> list[float]:
        """The length of every side.

        Returns
        -------
            One length per side, ordered around the polygon.

        Examples
        --------
        .. manim:: GeoPolygonSideLengthsScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoPolygon

           class GeoPolygonSideLengthsScene(Scene):
               def construct(self):
                   polygon = GeoPolygon([-2, -1, 0], [2, -1, 0], [1, 1, 0], [-1, 1, 0], color=BLUE)
                   label = Text(f"side lengths = {', '.join(f'{x:.2f}' for x in polygon.side_lengths)}", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, label)
        """
        return _side_lengths(self.vertices)

    @property
    def perimeter(self) -> float:
        """The distance around the polygon.

        Returns
        -------
            The total perimeter, in scene units.

        Examples
        --------
        .. manim:: GeoPolygonPerimeterScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoPolygon

           class GeoPolygonPerimeterScene(Scene):
               def construct(self):
                   polygon = GeoPolygon([-2, -1, 0], [2, -1, 0], [1, 1, 0], [-1, 1, 0], color=BLUE)
                   label = Text(f"perimeter = {polygon.perimeter:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, label)
        """
        return sum(self.side_lengths)

    @property
    def interior_angles(self) -> list[float]:
        """The interior angle at every vertex.

        Returns
        -------
            One angle per vertex, in radians.

        Examples
        --------
        .. manim:: GeoPolygonInteriorAnglesScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoPolygon

           class GeoPolygonInteriorAnglesScene(Scene):
               def construct(self):
                   polygon = GeoPolygon([-2, -1, 0], [2, -1, 0], [1, 1, 0], [-1, 1, 0], color=BLUE)
                   label = Text(f"interior angles = {', '.join(f'{a:.2f}' for a in polygon.interior_angles)}", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, label)
        """
        return _interior_angles(self.vertices)

    @property
    def area(self) -> float:
        """The area enclosed by the polygon.

        Returns
        -------
            Enclosed area, in square scene units.

        Examples
        --------
        .. manim:: GeoPolygonAreaScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoPolygon

           class GeoPolygonAreaScene(Scene):
               def construct(self):
                   polygon = GeoPolygon([-2, -1, 0], [2, -1, 0], [1, 1, 0], [-1, 1, 0], color=BLUE)
                   label = Text(f"area = {polygon.area:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, label)
        """
        return _polygon_area(self.vertices)

    @property
    def is_convex(self) -> bool:
        """Whether the polygon is convex.

        Returns
        -------
            Convexity flag; ``True`` when every turn shares the same
            orientation.

        Examples
        --------
        .. manim:: GeoPolygonIsConvexScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoPolygon

           class GeoPolygonIsConvexScene(Scene):
               def construct(self):
                   polygon = GeoPolygon([-2, -1, 0], [2, -1, 0], [1, 1, 0], [-1, 1, 0], color=BLUE)
                   label = Text(f"convex = {polygon.is_convex}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, label)
        """
        return _is_convex(self.vertices)


class GeoTriangle(Triangle):
    """A :class:`~manim.mobject.geometry.polygram.Triangle` with triangle centres and constructions.

    Examples
    --------
    .. manim:: GeoTriangleScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoTriangle

       class GeoTriangleScene(Scene):
           def construct(self):
               triangle = GeoTriangle().scale(1.6)
               self.add(triangle, triangle.circumcircle, triangle.incircle)
    """

    @property
    def vertices(self) -> np.ndarray:
        """The three vertices of the triangle.

        Returns
        -------
            An array of shape ``(3, 3)``.

        Examples
        --------
        .. manim:: GeoTriangleVerticesScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleVerticesScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"vertices = {len(triangle.vertices)}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, VGroup(*[Dot(v, color=YELLOW) for v in triangle.vertices]), label)
        """
        return np.asarray(self.get_vertices()[:3], dtype=float)

    @property
    def side_lengths(self) -> list[float]:
        """The three side lengths.

        Returns
        -------
            One length per side, ordered opposite vertices ``A``, ``B`` and
            ``C``.

        Examples
        --------
        .. manim:: GeoTriangleSideLengthsScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleSideLengthsScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"side lengths = {', '.join(f'{x:.2f}' for x in triangle.side_lengths)}", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, label)
        """
        a, b, c = self.vertices
        return [_distance(b, c), _distance(c, a), _distance(a, b)]

    @property
    def perimeter(self) -> float:
        """The distance around the triangle.

        Returns
        -------
            The total perimeter, in scene units.

        Examples
        --------
        .. manim:: GeoTrianglePerimeterScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTrianglePerimeterScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"perimeter = {triangle.perimeter:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, label)
        """
        return sum(self.side_lengths)

    @property
    def angles(self) -> list[float]:
        """The interior angles of the triangle.

        Returns
        -------
            One angle per vertex, in radians.

        Examples
        --------
        .. manim:: GeoTriangleAnglesScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleAnglesScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"angles = {', '.join(f'{a:.2f}' for a in triangle.angles)}", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, label)
        """
        side_bc, side_ca, side_ab = self.side_lengths

        def _angle(opposite: float, adjacent_1: float, adjacent_2: float) -> float:
            """Law-of-cosines angle opposite the ``opposite`` side."""
            cosine = (adjacent_1**2 + adjacent_2**2 - opposite**2) / (
                2.0 * adjacent_1 * adjacent_2 + _EPS
            )
            cosine = min(1.0, max(-1.0, cosine))
            return float(math.acos(cosine))

        return [
            _angle(side_bc, side_ca, side_ab),
            _angle(side_ca, side_ab, side_bc),
            _angle(side_ab, side_bc, side_ca),
        ]

    @property
    def area(self) -> float:
        """The area enclosed by the triangle.

        Returns
        -------
            Enclosed area, in square scene units.

        Examples
        --------
        .. manim:: GeoTriangleAreaScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleAreaScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"area = {triangle.area:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, label)
        """
        return _polygon_area(self.vertices)

    @property
    def centroid_point(self) -> Point3D:
        """The centroid of the triangle.

        Returns
        -------
            The point where the three medians meet, as a 3-D array.

        Examples
        --------
        .. manim:: GeoTriangleCentroidPointScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleCentroidPointScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"centroid = ({triangle.centroid_point[0]:.2f}, {triangle.centroid_point[1]:.2f})", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, Dot(triangle.centroid_point, color=YELLOW), label)
        """
        return _point3(self.vertices.mean(axis=0))

    @property
    def circumcenter(self) -> Point3D:
        """The centre of the circumcircle.

        Returns
        -------
            The point equidistant from all three vertices.

        Examples
        --------
        .. manim:: GeoTriangleCircumcenterScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleCircumcenterScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"circumcenter = ({triangle.circumcenter[0]:.2f}, {triangle.circumcenter[1]:.2f})", font_size=22, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, Dot(triangle.circumcenter, color=YELLOW), label)
        """
        a, b, c = self.vertices
        return _circumcenter(a, b, c)

    @property
    def incenter(self) -> Point3D:
        """The centre of the incircle.

        Returns
        -------
            The point equidistant from all three sides.

        Examples
        --------
        .. manim:: GeoTriangleIncenterScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleIncenterScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"incenter = ({triangle.incenter[0]:.2f}, {triangle.incenter[1]:.2f})", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, Dot(triangle.incenter, color=YELLOW), label)
        """
        a, b, c = self.vertices
        side_bc, side_ca, side_ab = self.side_lengths
        total = side_bc + side_ca + side_ab
        return _point3((side_bc * a + side_ca * b + side_ab * c) / total)

    @property
    def orthocenter(self) -> Point3D:
        """The intersection of the altitudes.

        Returns
        -------
            The point where the three altitudes meet, as a 3-D array.

        Examples
        --------
        .. manim:: GeoTriangleOrthocenterScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleOrthocenterScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"orthocenter = ({triangle.orthocenter[0]:.2f}, {triangle.orthocenter[1]:.2f})", font_size=22, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, Dot(triangle.orthocenter, color=YELLOW), label)
        """
        return _point3(self.vertices.sum(axis=0) - 2.0 * self.circumcenter)

    def _cevians(self, kind: str) -> VGroup:
        """Build the requested cevian group for the three vertices.

        Parameters
        ----------
        kind
            ``median``, ``altitude``, or ``bisector``.

        Returns
        -------
            The group of constructed cevian lines.

        Raises
        ------
        ValueError
            If the cevian kind is not recognised.

        """
        vertices = self.vertices
        group = VGroup()
        for index in range(3):
            vertex = vertices[index]
            opposite = [vertices[(index + 1) % 3], vertices[(index + 2) % 3]]
            if kind == "median":
                target = (opposite[0] + opposite[1]) / 2.0
            elif kind == "altitude":
                target = _foot_of_perpendicular(vertex, opposite[0], opposite[1])
            elif kind == "bisector":
                direction = _unit(opposite[0] - vertex) + _unit(opposite[1] - vertex)
                hit = _ray_segment_intersection(
                    vertex, direction, opposite[0], opposite[1]
                )
                target = hit if hit is not None else (opposite[0] + opposite[1]) / 2.0
            else:
                raise ValueError(f"Unknown cevian kind: {kind}")
            group.add(
                Line(
                    vertex,
                    target,
                    color=self.get_stroke_color(),
                    stroke_width=self.get_stroke_width(),
                )
            )
        return group

    @property
    def medians(self) -> VGroup:
        """The three medians of the triangle.

        Returns
        -------
            One median per vertex, joining it to the opposite midpoint.

        Examples
        --------
        .. manim:: GeoTriangleMediansScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleMediansScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   self.add(triangle, triangle.medians)
        """
        return self._cevians("median")

    @property
    def angle_bisectors(self) -> VGroup:
        """The three internal angle bisectors.

        Returns
        -------
            One bisector per vertex, halving the interior angle.

        Examples
        --------
        .. manim:: GeoTriangleAngleBisectorsScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleAngleBisectorsScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   self.add(triangle, triangle.angle_bisectors)
        """
        return self._cevians("bisector")

    @property
    def altitudes(self) -> VGroup:
        """The three altitudes.

        Returns
        -------
            One altitude per vertex, dropped onto the opposite side.

        Examples
        --------
        .. manim:: GeoTriangleAltitudesScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleAltitudesScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   self.add(triangle, triangle.altitudes)
        """
        return self._cevians("altitude")

    @property
    def perpendicular_bisectors(self) -> VGroup:
        """The perpendicular bisectors of the sides.

        Returns
        -------
            One line per side, through its midpoint and normal to it.

        Examples
        --------
        .. manim:: GeoTrianglePerpendicularBisectorsScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTrianglePerpendicularBisectorsScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   self.add(triangle, triangle.perpendicular_bisectors)
        """
        vertices = self.vertices
        group = VGroup()
        half = max(self.side_lengths) / 2.0
        for index in range(3):
            start = vertices[index]
            end = vertices[(index + 1) % 3]
            midpoint = (start + end) / 2.0
            edge = _unit(end - start)
            normal = np.array([-edge[1], edge[0], 0.0])
            group.add(
                Line(
                    midpoint - normal * half,
                    midpoint + normal * half,
                    color=self.get_stroke_color(),
                    stroke_width=self.get_stroke_width(),
                )
            )
        return group

    @property
    def midsegment(self) -> VGroup:
        """The three midsegments.

        Returns
        -------
            One segment per pair of side midpoints.

        Examples
        --------
        .. manim:: GeoTriangleMidsegmentScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleMidsegmentScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   self.add(triangle, triangle.midsegment)
        """
        vertices = self.vertices
        midpoints = [
            (vertices[(index + 1) % 3] + vertices[(index + 2) % 3]) / 2.0
            for index in range(3)
        ]
        group = VGroup()
        for index in range(3):
            group.add(
                Line(
                    midpoints[index],
                    midpoints[(index + 1) % 3],
                    color=self.get_stroke_color(),
                    stroke_width=self.get_stroke_width(),
                )
            )
        return group

    @property
    def circumradius(self) -> float:
        """The radius of the circumcircle.

        Returns
        -------
            The shared distance from the circumcentre to each vertex.

        Examples
        --------
        .. manim:: GeoTriangleCircumradiusScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleCircumradiusScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"R = {triangle.circumradius:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, Dot(triangle.circumcenter, color=YELLOW), label)
        """
        side_bc, side_ca, side_ab = self.side_lengths
        area = self.area
        return side_bc * side_ca * side_ab / (4.0 * area) if area > _EPS else 0.0

    @property
    def circumcircle(self) -> Circle:
        """The circle through all three vertices.

        Returns
        -------
            The smallest circle enclosing the triangle.

        Examples
        --------
        .. manim:: GeoTriangleCircumcircleScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleCircumcircleScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   self.add(triangle, triangle.circumcircle)
        """
        circle = Circle(
            radius=self.circumradius,
            color=self.get_stroke_color() or WHITE,
            stroke_width=self.get_stroke_width(),
        )
        return circle.move_to(self.circumcenter)

    @property
    def inradius(self) -> float:
        """The radius of the incircle.

        Returns
        -------
            The perpendicular distance from the incentre to any side.

        Examples
        --------
        .. manim:: GeoTriangleInradiusScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleInradiusScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"r = {triangle.inradius:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, Dot(triangle.incenter, color=YELLOW), label)
        """
        return 2.0 * self.area / self.perimeter if self.perimeter > _EPS else 0.0

    @property
    def incircle(self) -> Circle:
        """The circle tangent to all three sides.

        Returns
        -------
            The largest circle fitting inside the triangle.

        Examples
        --------
        .. manim:: GeoTriangleIncircleScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleIncircleScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   self.add(triangle, triangle.incircle)
        """
        circle = Circle(
            radius=self.inradius,
            color=self.get_stroke_color() or WHITE,
            stroke_width=self.get_stroke_width(),
        )
        return circle.move_to(self.incenter)

    @property
    def shape_kind(self) -> str:
        """The shape classification of the triangle.

        Returns
        -------
            A pair of words such as ``acute scalene`` or ``right isosceles``.

        Examples
        --------
        .. manim:: GeoTriangleShapeKindScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoTriangle

           class GeoTriangleShapeKindScene(Scene):
               def construct(self):
                   triangle = GeoTriangle().scale(1.6)
                   label = Text(f"shape = {triangle.shape_kind}", font_size=26, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(triangle, label)
        """
        largest_angle = max(self.angles)
        if largest_angle > math.pi / 2.0 + _EPS:
            angle_kind = "obtuse"
        elif abs(largest_angle - math.pi / 2.0) <= _EPS:
            angle_kind = "right"
        else:
            angle_kind = "acute"

        sides = sorted(self.side_lengths)
        if abs(sides[0] - sides[2]) <= _EPS:
            side_kind = "equilateral"
        elif abs(sides[0] - sides[1]) <= _EPS or abs(sides[1] - sides[2]) <= _EPS:
            side_kind = "isosceles"
        else:
            side_kind = "scalene"
        return f"{angle_kind} {side_kind}"


class GeoRegularPolygon(RegularPolygon):
    """A :class:`~manim.mobject.geometry.polygram.RegularPolygon` with regular-polygon measurements.

    Examples
    --------
    .. manim:: GeoRegularPolygonScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoRegularPolygon

       class GeoRegularPolygonScene(Scene):
           def construct(self):
               polygon = GeoRegularPolygon(n=6, radius=1.3, color=BLUE)
               self.add(polygon)
    """

    @property
    def vertices(self) -> np.ndarray:
        """The vertices of the polygon.

        Returns
        -------
            An array of shape ``(N, 3)``.

        Examples
        --------
        .. manim:: GeoRegularPolygonVerticesScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRegularPolygon

           class GeoRegularPolygonVerticesScene(Scene):
               def construct(self):
                   polygon = GeoRegularPolygon(n=6, radius=1.3, color=BLUE)
                   label = Text(f"vertices = {len(polygon.vertices)}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, VGroup(*[Dot(v, color=YELLOW) for v in polygon.vertices]), label)
        """
        return np.asarray(self.get_vertices(), dtype=float)

    @property
    def circumradius(self) -> float:
        """The distance from the centre to a vertex.

        Returns
        -------
            The circumradius, in scene units.

        Examples
        --------
        .. manim:: GeoRegularPolygonCircumradiusScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRegularPolygon

           class GeoRegularPolygonCircumradiusScene(Scene):
               def construct(self):
                   polygon = GeoRegularPolygon(n=6, radius=1.3, color=BLUE)
                   label = Text(f"R = {polygon.circumradius:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, Line(polygon.get_center(), polygon.vertices[0], color=YELLOW), label)
        """
        center = self.get_center()
        return float(np.linalg.norm(self.vertices[0] - center))

    @property
    def inradius(self) -> float:
        """The distance from the centre to a side.

        Returns
        -------
            The apothem, in scene units.

        Examples
        --------
        .. manim:: GeoRegularPolygonInradiusScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRegularPolygon

           class GeoRegularPolygonInradiusScene(Scene):
               def construct(self):
                   polygon = GeoRegularPolygon(n=6, radius=1.3, color=BLUE)
                   label = Text(f"r = {polygon.inradius:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, Line(polygon.get_center(), (polygon.vertices[0] + polygon.vertices[1]) / 2, color=YELLOW), label)
        """
        count = len(self.vertices)
        return self.circumradius * math.cos(math.pi / count)

    @property
    def side_length(self) -> float:
        """The length of one side.

        Returns
        -------
            The side length, in scene units.

        Examples
        --------
        .. manim:: GeoRegularPolygonSideLengthScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRegularPolygon

           class GeoRegularPolygonSideLengthScene(Scene):
               def construct(self):
                   polygon = GeoRegularPolygon(n=6, radius=1.3, color=BLUE)
                   label = Text(f"side = {polygon.side_length:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, Line(polygon.vertices[0], polygon.vertices[1], color=YELLOW), label)
        """
        count = len(self.vertices)
        return 2.0 * self.circumradius * math.sin(math.pi / count)

    @property
    def interior_angle(self) -> float:
        """The interior angle at each vertex.

        Returns
        -------
            The angle in radians.

        Examples
        --------
        .. manim:: GeoRegularPolygonInteriorAngleScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRegularPolygon

           class GeoRegularPolygonInteriorAngleScene(Scene):
               def construct(self):
                   polygon = GeoRegularPolygon(n=6, radius=1.3, color=BLUE)
                   label = Text(f"interior angle = {polygon.interior_angle:.2f} rad", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, label)
        """
        count = len(self.vertices)
        return (count - 2.0) * math.pi / count

    @property
    def exterior_angle(self) -> float:
        """The turn between consecutive sides.

        Returns
        -------
            The exterior angle in radians.

        Examples
        --------
        .. manim:: GeoRegularPolygonExteriorAngleScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRegularPolygon

           class GeoRegularPolygonExteriorAngleScene(Scene):
               def construct(self):
                   polygon = GeoRegularPolygon(n=6, radius=1.3, color=BLUE)
                   label = Text(f"exterior angle = {polygon.exterior_angle:.2f} rad", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, label)
        """
        return 2.0 * math.pi / len(self.vertices)

    @property
    def central_angle(self) -> float:
        """The angle one side subtends at the centre.

        Returns
        -------
            The angle in radians.

        Examples
        --------
        .. manim:: GeoRegularPolygonCentralAngleScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRegularPolygon

           class GeoRegularPolygonCentralAngleScene(Scene):
               def construct(self):
                   polygon = GeoRegularPolygon(n=6, radius=1.3, color=BLUE)
                   label = Text(f"central angle = {polygon.central_angle:.2f} rad", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, VGroup(Line(polygon.get_center(), polygon.vertices[0], color=YELLOW), Line(polygon.get_center(), polygon.vertices[1], color=YELLOW)), label)
        """
        return self.exterior_angle

    @property
    def diagonal_count(self) -> int:
        """The number of diagonals.

        Returns
        -------
            The count for the current number of sides.

        Examples
        --------
        .. manim:: GeoRegularPolygonDiagonalCountScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRegularPolygon

           class GeoRegularPolygonDiagonalCountScene(Scene):
               def construct(self):
                   polygon = GeoRegularPolygon(n=6, radius=1.3, color=BLUE)
                   label = Text(f"diagonals = {polygon.diagonal_count}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, label)
        """
        count = len(self.vertices)
        return count * (count - 3) // 2

    @property
    def diagonal_lengths(self) -> list[float]:
        """The distinct diagonal lengths.

        Returns
        -------
            One length per skip distance, ordered by how many vertices each
            diagonal skips.

        Examples
        --------
        .. manim:: GeoRegularPolygonDiagonalLengthsScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRegularPolygon

           class GeoRegularPolygonDiagonalLengthsScene(Scene):
               def construct(self):
                   polygon = GeoRegularPolygon(n=6, radius=1.3, color=BLUE)
                   label = Text(f"diagonals = {', '.join(f'{x:.2f}' for x in polygon.diagonal_lengths)}", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, label)
        """
        count = len(self.vertices)
        radius = self.circumradius
        return [
            2.0 * radius * math.sin(k * math.pi / count)
            for k in range(2, count // 2 + 1)
        ]

    @property
    def area(self) -> float:
        """The area enclosed by the polygon.

        Returns
        -------
            Enclosed area, in square scene units.

        Examples
        --------
        .. manim:: GeoRegularPolygonAreaScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRegularPolygon

           class GeoRegularPolygonAreaScene(Scene):
               def construct(self):
                   polygon = GeoRegularPolygon(n=6, radius=1.3, color=BLUE)
                   label = Text(f"area = {polygon.area:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(polygon, label)
        """
        count = len(self.vertices)
        return 0.5 * count * self.circumradius**2 * math.sin(2.0 * math.pi / count)


class GeoRectangle(Rectangle):
    """A :class:`~manim.mobject.geometry.polygram.Rectangle` with diagonal and area measurements.

    Examples
    --------
    .. manim:: GeoRectangleScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoRectangle

       class GeoRectangleScene(Scene):
           def construct(self):
               rectangle = GeoRectangle(width=3.4, height=1.8, color=BLUE)
               rectangle.scale(1.25)
               self.add(rectangle)
    """

    @property
    def diagonal_length(self) -> float:
        """The length of a diagonal.

        Returns
        -------
            The diagonal length, in scene units.

        Examples
        --------
        .. manim:: GeoRectangleDiagonalLengthScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRectangle

           class GeoRectangleDiagonalLengthScene(Scene):
               def construct(self):
                   rectangle = GeoRectangle(width=3.4, height=1.8, color=BLUE)
                   rectangle.scale(1.25)
                   label = Text(f"diagonal = {rectangle.diagonal_length:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(rectangle, Line(rectangle.get_corner(UL), rectangle.get_corner(DR), color=YELLOW), label)
        """
        return math.sqrt(float(self.width) ** 2 + float(self.height) ** 2)

    @property
    def diagonal_angle(self) -> float:
        """The acute angle between the diagonals.

        Returns
        -------
            The angle in radians.

        Examples
        --------
        .. manim:: GeoRectangleDiagonalAngleScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRectangle

           class GeoRectangleDiagonalAngleScene(Scene):
               def construct(self):
                   rectangle = GeoRectangle(width=3.4, height=1.8, color=BLUE)
                   rectangle.scale(1.25)
                   label = Text(f"diagonal angle = {rectangle.diagonal_angle:.2f} rad", font_size=24, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(rectangle, VGroup(Line(rectangle.get_corner(UL), rectangle.get_corner(DR), color=YELLOW), Line(rectangle.get_corner(UR), rectangle.get_corner(DL), color=YELLOW)), label)
        """
        long_side = max(float(self.width), float(self.height))
        short_side = min(float(self.width), float(self.height))
        return 2.0 * math.atan2(short_side, long_side)

    @property
    def area(self) -> float:
        """The area of the rectangle.

        Returns
        -------
            Enclosed area, in square scene units.

        Examples
        --------
        .. manim:: GeoRectangleAreaScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoRectangle

           class GeoRectangleAreaScene(Scene):
               def construct(self):
                   rectangle = GeoRectangle(width=3.4, height=1.8, color=BLUE)
                   rectangle.scale(1.25)
                   label = Text(f"area = {rectangle.area:.2f}", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(rectangle, label)
        """
        return float(self.width) * float(self.height)


class GeoSquare(Square, GeoRectangle):
    """A :class:`~manim.mobject.geometry.polygram.Square` reusing the rectangle measurements.

    Examples
    --------
    .. manim:: GeoSquareScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoSquare

       class GeoSquareScene(Scene):
           def construct(self):
               square = GeoSquare(side_length=2.0, color=BLUE)
               square.scale(1.6)
               label = Text(f"diagonal = {square.diagonal_length:.2f}", font_size=28, font="DejaVu Sans Mono")
               label.to_edge(DOWN, buff=0.4)
               self.add(square, label)
    """


class GeoAngle(Angle):
    """An :class:`~manim.mobject.geometry.line.Angle` with angle supplements.

    Examples
    --------
    .. manim:: GeoAngleScene
       :save_last_frame:

       from manim import *
       from manim_extensions import GeoAngle

       class GeoAngleScene(Scene):
           def construct(self):
               angle = GeoAngle(Line(ORIGIN, RIGHT * 2), Line(ORIGIN, UP * 2), color=BLUE)
               angle.scale(5.0)
               self.add(angle)
    """

    @property
    def measure(self) -> float:
        """The angle between the two sides.

        Returns
        -------
            The measure in radians.

        Examples
        --------
        .. manim:: GeoAngleMeasureScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoAngle

           class GeoAngleMeasureScene(Scene):
               def construct(self):
                   angle = GeoAngle(Line(ORIGIN, RIGHT * 2), Line(ORIGIN, UP * 2), color=BLUE)
                   angle.scale(5.0)
                   label = Text(f"measure = {angle.measure:.2f} rad", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(angle, label)
        """
        return float(self.get_value())

    @property
    def supplement(self) -> float:
        """The angle that completes the measure to a straight angle.

        Returns
        -------
            The supplementary angle in radians.

        Examples
        --------
        .. manim:: GeoAngleSupplementScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoAngle

           class GeoAngleSupplementScene(Scene):
               def construct(self):
                   angle = GeoAngle(Line(ORIGIN, RIGHT * 2), Line(ORIGIN, UP * 2), color=BLUE)
                   angle.scale(5.0)
                   label = Text(f"supplement = {angle.supplement:.2f} rad", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(angle, label)
        """
        return math.pi - self.measure

    @property
    def complement(self) -> float:
        """The angle that completes the measure to a right angle.

        Returns
        -------
            The complementary angle in radians.

        Examples
        --------
        .. manim:: GeoAngleComplementScene
           :save_last_frame:

           from manim import *
           from manim_extensions import GeoAngle

           class GeoAngleComplementScene(Scene):
               def construct(self):
                   angle = GeoAngle(Line(ORIGIN, RIGHT * 2), Line(ORIGIN, UP * 2), color=BLUE)
                   angle.scale(5.0)
                   label = Text(f"complement = {angle.complement:.2f} rad", font_size=28, font="DejaVu Sans Mono").to_edge(DOWN, buff=0.4)
                   self.add(angle, label)
        """
        return math.pi / 2.0 - self.measure
