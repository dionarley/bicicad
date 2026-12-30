#!/usr/bin/env python3
"""Núcleo de cinemática 2D de suspensão traseira e geometria de quadros.

Adaptado do projeto bike-kinematics (MIT License).
Original: https://github.com/.../bike-kinematics (pasta local:
/home/dionarley/Documentos/bike-kinematics/solver.py)

Coordenadas: x para frente da bike, y para cima, mm. Origem no BB.

Este arquivo é parte do bicicad, licenciado sob MIT.
"""

from __future__ import annotations

import copy
import json
import math
import sys
from typing import Any


def solve_linear(A: list[list[float]], b: list[float]) -> list[float]:
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-12:
            raise ValueError("singular")
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        for r in range(n):
            if r != c and M[r][c] != 0.0:
                f = M[r][c] / piv
                for k in range(c, n + 1):
                    M[r][k] -= f * M[c][k]
    return [M[i][n] / M[i][i] for i in range(n)]


class Mechanism:
    def __init__(self, design: dict[str, Any]) -> None:
        self.d = design
        self.bodies = {b["id"]: b for b in design["bodies"]}
        self.moving = [b for b in design["bodies"] if not b.get("fixed")]
        self.ref = {b["id"]: b["ref"][:] for b in design["bodies"]}

    def world(self, body_id: str, point_name: str, state: dict[str, list[float]]) -> list[float]:
        """state: dict body_id->[x,y,th] para móveis; fixo usa ref."""
        b = self.bodies[body_id]
        if b.get("fixed"):
            return b["points"][point_name][:]
        x, y, th = state[body_id]
        lx, ly = b["points"][point_name]
        c, s = math.cos(th), math.sin(th)
        return [x + lx * c - ly * s, y + lx * s + ly * c]

    def residuals(self, state_vec: list[float], shock_len: float) -> list[float]:
        state = {}
        for i, b in enumerate(self.moving):
            state[b["id"]] = state_vec[3 * i : 3 * i + 3]
        res: list[float] = []
        for j in self.d["joints"]:
            pa = self.world(j["a"]["body"], j["a"]["point"], state)
            pb = self.world(j["b"]["body"], j["b"]["point"], state)
            res += [pa[0] - pb[0], pa[1] - pb[1]]
        sh = self.d["shock"]
        pa = self.world(sh["a"]["body"], sh["a"]["point"], state)
        pb = self.world(sh["b"]["body"], sh["b"]["point"], state)
        res.append(math.hypot(pa[0] - pb[0], pa[1] - pb[1]) - shock_len)
        return res

    def shock_len(self, state: dict[str, list[float]]) -> float:
        sh = self.d["shock"]
        pa = self.world(sh["a"]["body"], sh["a"]["point"], state)
        pb = self.world(sh["b"]["body"], sh["b"]["point"], state)
        return math.hypot(pa[0] - pb[0], pa[1] - pb[1])

    def newton(
        self, vec: list[float], shock_len: float, tol: float = 1e-9, iters: int = 60
    ) -> tuple[list[float], bool]:
        vec = vec[:]
        for _ in range(iters):
            r = self.residuals(vec, shock_len)
            err = max(abs(v) for v in r)
            if err < tol:
                return vec, True
            n = len(vec)
            J = [[0.0] * n for _ in range(len(r))]
            for c in range(n):
                h = 1e-6
                v2 = vec[:]
                v2[c] += h
                r2 = self.residuals(v2, shock_len)
                for i in range(len(r)):
                    J[i][c] = (r2[i] - r[i]) / h
            lam = 1e-9
            A = [
                [
                    sum(J[k][i] * J[k][j] for k in range(len(r)))
                    + (lam if i == j else 0)
                    for j in range(n)
                ]
                for i in range(n)
            ]
            g = [sum(J[k][i] * r[k] for k in range(len(r))) for i in range(n)]
            try:
                dx = solve_linear(A, [-v for v in g])
            except ValueError:
                return vec, False
            for i in range(len(dx)):
                lim = 0.25 if (i % 3 == 2) else 40.0
                if abs(dx[i]) > lim:
                    dx[i] = math.copysign(lim, dx[i])
            vec = [v + dv for v, dv in zip(vec, dx)]
        r = self.residuals(vec, shock_len)
        return vec, max(abs(v) for v in r) < 1e-6

    def state_dict(self, vec: list[float]) -> dict[str, list[float]]:
        return {b["id"]: vec[3 * i : 3 * i + 3] for i, b in enumerate(self.moving)}

    def sweep(self, step_mm: float = 1.0) -> list[dict[str, Any]]:
        """Varre o curso do amortecedor com passo adaptativo (continuação)."""
        vec: list[float] = []
        for b in self.moving:
            vec += self.ref[b["id"]]
        st0 = self.state_dict(vec)
        L0 = self.shock_len(st0)
        max_stroke = self.d["shock"]["maxStroke"]
        rows: list[dict[str, Any]] = []

        def record(vec_: list[float], stroke: float) -> None:
            st = self.state_dict(vec_)
            rows.append(
                {
                    "stroke": stroke,
                    "shockLen": L0 - stroke,
                    "axle": self.world(
                        "rear", self.d.get("axlePoint", "axle"), st
                    ),
                    "thetaRear": st["rear"][2],
                    "state": copy.deepcopy(vec_),
                }
            )

        start = self.d["shock"].get("minStroke", 0.0)
        vec, ok = self.newton(vec, L0 - start)
        if not ok:
            return rows
        record(vec, start)
        stroke, dt = start, step_mm
        while stroke < max_stroke - 1e-9:
            dt = min(dt, max_stroke - stroke)
            v2, ok = self.newton(vec, L0 - (stroke + dt))
            if ok:
                vec = v2
                stroke += dt
                record(vec, stroke)
                dt = step_mm
            else:
                dt /= 2.0
                if dt < 0.05:
                    break
        return rows


def instant_centers(
    mech: Mechanism, rows: list[dict[str, Any]]
) -> list[list[float] | None]:
    """CI do triângulo traseiro por diferença finita entre poses vizinhas."""
    out: list[list[float] | None] = []
    n = len(rows)
    for i in range(n):
        i0, i1 = max(0, i - 1), min(n - 1, i + 1)
        if i0 == i1:
            out.append(None)
            continue
        ds = rows[i1]["stroke"] - rows[i0]["stroke"]
        if ds == 0:
            out.append(None)
            continue
        ax0, ax1 = rows[i0]["axle"], rows[i1]["axle"]
        vx, vy = (ax1[0] - ax0[0]) / ds, (ax1[1] - ax0[1]) / ds
        w = (rows[i1]["thetaRear"] - rows[i0]["thetaRear"]) / ds
        if abs(w) < 1e-9:
            out.append(None)
            continue
        ax, ay = rows[i]["axle"]
        out.append([ax - vy / w, ay + vx / w])
    return out


def perp_distance(ic: list[float], a: list[float], b: list[float]) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    return ((ic[0] - a[0]) * dy - (ic[1] - a[1]) * dx) / L


def top_tangent_line(
    c1: list[float], r1: float, c2: list[float], r2: float
) -> tuple[list[float], list[float]]:
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]
    d = math.hypot(dx, dy)
    a = math.atan2(dy, dx)
    b = math.acos(max(-1, min(1, (r1 - r2) / d)))
    ang = max((a + b, a - b), key=lambda t: math.sin(t))
    p1 = [c1[0] + r1 * math.cos(ang), c1[1] + r1 * math.sin(ang)]
    p2 = [c2[0] + r2 * math.cos(ang), c2[1] + r2 * math.sin(ang)]
    return p1, p2


def chain_length(centers_radii: list[tuple[float, float, float]]) -> float:
    total = 0.0
    for i in range(len(centers_radii) - 1):
        (x1, y1, r1), (x2, y2, r2) = centers_radii[i], centers_radii[i + 1]
        p1, p2 = top_tangent_line([x1, y1], r1, [x2, y2], r2)
        total += math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    return total


def analyze(
    design: dict[str, Any], opts: dict[str, Any]
) -> dict[str, Any]:
    """opts: bbHeight, wheelRadius, ringTeeth, cogTeeth, caliperAngleDeg, rotorDia"""
    mech = Mechanism(design)
    rows = mech.sweep(step_mm=opts.get("step", 1.0))
    ics = instant_centers(mech, rows)
    if not rows:
        return {"ok": False, "reason": "mecanismo não convergiu na pose de referência"}
    r_ring = opts["ringTeeth"] * 2.032
    r_cog = opts["cogTeeth"] * 2.032
    R_wheel = opts["wheelRadius"]
    bb = [0.0, 0.0]
    ground_y = -opts["bbHeight"]
    axle0 = rows[0]["axle"]
    idler_name = design.get("idlerPoint")
    out: list[dict[str, Any]] = []
    for i, row in enumerate(rows):
        st = mech.state_dict(row["state"])
        travel = row["axle"][1] - axle0[1]
        rearward = axle0[0] - row["axle"][0]
        stroke = row["stroke"]
        i0, i1 = max(0, i - 1), min(len(rows) - 1, i + 1)
        t0 = rows[i0]["axle"][1] - axle0[1]
        t1 = rows[i1]["axle"][1] - axle0[1]
        s0, s1 = rows[i0]["stroke"], rows[i1]["stroke"]
        lr = (t1 - t0) / (s1 - s0) if s1 > s0 else float("nan")
        ic = ics[i]
        antisquat: float | None = None
        idler_w = mech.world("rear", idler_name, st) if idler_name else None
        if ic:

            def mom(p: list[float], F: list[float]) -> float:
                return (p[0] - ic[0]) * F[1] - (p[1] - ic[1]) * F[0]

            def unit(a: list[float], b: list[float]) -> list[float]:
                dx, dy = b[0] - a[0], b[1] - a[1]
                L = math.hypot(dx, dy) or 1.0
                return [dx / L, dy / L]

            if idler_name:
                r_idl = design.get("idlerRadius", 16.0)
                rp, ip1 = top_tangent_line(bb, r_ring, idler_w, r_idl)
                ip2, cp = top_tangent_line(idler_w, r_idl, row["axle"], r_cog)
                M_ch = mom(cp, unit(cp, ip2))
                u_in = unit(ip1, rp)
                u_out = unit(ip2, cp)
                M_ch += mom(idler_w, [u_in[0] + u_out[0], u_in[1] + u_out[1]])
            else:
                rp, cp = top_tangent_line(bb, r_ring, row["axle"], r_cog)
                M_ch = mom(cp, unit(cp, rp))
            ic_h = ic[1] - ground_y
            if abs(ic_h) > 1e-6:
                antisquat = 100.0 * (R_wheel / r_cog) * M_ch / ic_h
        antirise: float | None = None
        if ic:
            antirise = 100.0 * (ic[1] - ground_y) / R_wheel
        centers = [(bb[0], bb[1], r_ring)]
        if idler_name:
            idler = mech.world("rear", idler_name, st)
            centers.append((idler[0], idler[1], design.get("idlerRadius", 16.0)))
        centers.append((row["axle"][0], row["axle"][1], r_cog))
        clen = chain_length(centers)
        rec: dict[str, Any] = {
            "stroke": stroke,
            "travel": travel,
            "rearward": rearward,
            "axle": row["axle"],
            "ic": ic,
            "leverageRatio": lr,
            "antisquat": antisquat,
            "antirise": antirise,
            "chainLength": clen,
            "idler": idler_w,
        }
        k_spring = opts.get("springRate")
        if k_spring and lr and not math.isnan(lr) and abs(lr) > 1e-6:
            s_eff = max(stroke - rows[0]["stroke"], 0.0)
            force = k_spring * s_eff
            if opts.get("bottomOutRate") and opts.get("bottomOutRamp", 0) > 0:
                span = rows[-1]["stroke"] - rows[0]["stroke"]
                xb = max(0.0, s_eff - max(span - opts["bottomOutRamp"], 0.0))
                force += opts["bottomOutRate"] * xb
            rec["shockForce"] = force
            rec["wheelRate"] = k_spring / (lr * lr)
            rec["wheelForce"] = force / lr
        out.append(rec)
    L0 = out[0]["chainLength"]
    for r in out:
        r["chainGrowth"] = r["chainLength"] - L0
        r["kickbackDeg"] = math.degrees(r["chainGrowth"] / r_ring) if r_ring else 0.0
    cum = 0.0
    for i, r in enumerate(out):
        if i > 0:
            cum += math.hypot(
                r["axle"][0] - out[i - 1]["axle"][0],
                r["axle"][1] - out[i - 1]["axle"][1],
            )
        r["pathTravel"] = cum
    for i, r in enumerate(out):
        i0, i1 = max(0, i - 1), min(len(out) - 1, i + 1)
        if i1 == i0:
            r.update(
                {"coc": None, "pathRadius": None, "pathAngleDeg": None}
            )
            continue
        ds = out[i1]["stroke"] - out[i0]["stroke"]
        vx = (out[i1]["axle"][0] - out[i0]["axle"][0]) / ds
        vy = (out[i1]["axle"][1] - out[i0]["axle"][1]) / ds
        if 0 < i < len(out) - 1:
            h = ds / 2.0
            axx = (
                out[i1]["axle"][0]
                - 2 * r["axle"][0]
                + out[i0]["axle"][0]
            ) / (h * h)
            ayy = (
                out[i1]["axle"][1]
                - 2 * r["axle"][1]
                + out[i0]["axle"][1]
            ) / (h * h)
        else:
            axx = ayy = 0.0
        sp2 = vx * vx + vy * vy
        denom = vx * ayy - vy * axx
        kappa = denom / (sp2**1.5) if sp2 > 0 else 0.0
        r["pathAngleDeg"] = math.degrees(math.atan2(vy, vx))
        if abs(kappa) > 1e-9 and sp2 > 0:
            sp = math.sqrt(sp2)
            nx, ny = -vy / sp, vx / sp
            r["coc"] = [r["axle"][0] + nx / kappa, r["axle"][1] + ny / kappa]
            r["pathRadius"] = abs(1.0 / kappa)
        else:
            r["coc"] = None
            r["pathRadius"] = None
    return {"ok": True, "rows": out, "rowsCount": len(out)}


def dynamic_fork(
    rear_axle: list[float],
    front_axle0: list[float],
    head_bottom: list[float],
    head_angle_deg: float,
    rear_r: float,
    front_r: float,
    fork_stroke: float,
) -> dict[str, Any]:
    """Referencial no solo: pitch que mantém os dois contatos no solo."""
    th = math.radians(head_angle_deg)
    axis_down = [math.cos(th), -math.sin(th)]
    af = [
        front_axle0[0] - fork_stroke * axis_down[0],
        front_axle0[1] - fork_stroke * axis_down[1],
    ]
    d = [af[0] - rear_axle[0], af[1] - rear_axle[1]]
    target = front_r - rear_r
    amp = math.hypot(d[0], d[1])
    phi = 0.0
    if amp > 1e-9:
        base = math.atan2(d[1], d[0])
        alpha = math.asin(max(-1.0, min(1.0, target / amp)))

        def norm(a: float) -> float:
            while a > math.pi:
                a -= 2 * math.pi
            while a < -math.pi:
                a += 2 * math.pi
            return a

        c1, c2 = norm(alpha - base), norm(math.pi - alpha - base)
        phi = c1 if abs(c1) <= abs(c2) else c2
    cs, sn = math.cos(phi), math.sin(phi)

    def rot(p: list[float]) -> list[float]:
        return [p[0] * cs - p[1] * sn, p[0] * sn + p[1] * cs]

    ar_r, af_r = rot(rear_axle), rot(af)
    bb = [0.0, rear_r - ar_r[1]]
    rear_w = [ar_r[0] + bb[0], ar_r[1] + bb[1]]
    front_w = [af_r[0] + bb[0], af_r[1] + bb[1]]
    hb_w = [v + bb[i] for i, v in enumerate(rot(head_bottom))]
    axis_w = rot(axis_down)
    trail: float | None = None
    if abs(axis_w[1]) > 1e-9:
        t = hb_w[1] / (-axis_w[1])
        trail = (hb_w[0] + t * axis_w[0]) - front_w[0]
    return {
        "pitchDeg": math.degrees(phi),
        "bbWorld": bb,
        "rearAxleWorld": rear_w,
        "frontAxleWorld": front_w,
        "headBottomWorld": hb_w,
        "frontAxleLocal": af,
        "wheelbase": front_w[0] - rear_w[0],
        "bbHeight": bb[1],
        "headAngleEff": head_angle_deg + math.degrees(phi),
        "trailEff": trail,
        "forkStroke": fork_stroke,
    }


if __name__ == "__main__":
    data = json.load(
        open(sys.argv[1] if len(sys.argv) > 1 else "presets.json")
    )
    opts = {
        "bbHeight": 340,
        "wheelRadius": 367,
        "ringTeeth": 32,
        "cogTeeth": 10,
        "caliperAngleDeg": 160,
        "rotorDia": 203,
        "step": 2.0,
    }
    for cog in (10, 28, 50):
        opts["cogTeeth"] = cog
        print(f"\n=== cog {cog}t ===")
        for design in data:
            res = analyze(design, opts)
            if not res["ok"]:
                print(design["name"], "FALHOU", res.get("reason"))
                continue
            rows = res["rows"]

            def at(frac: float) -> dict[str, Any]:
                return rows[min(len(rows) - 1, int(frac * (len(rows) - 1)))]

            r0, rm, r1 = at(0), at(0.5), at(1)
            print(
                f"{design['name']:28s} passos={len(rows):3d} curso={r1['travel']:6.1f}mm "
                f"trás={r1['rearward']:6.1f} LR {r0['leverageRatio']:.2f}/{rm['leverageRatio']:.2f}/{r1['leverageRatio']:.2f} "
                f"AS {r0['antisquat'] if r0['antisquat'] is None else round(r0['antisquat'])}"
                f"/{round(rm['antisquat']) if rm['antisquat'] else '-'}/"
                f"{round(r1['antisquat']) if r1['antisquat'] else '-'} "
                f"AR {round(r0['antirise']) if r0['antirise'] else '-'}/{round(rm['antirise']) if rm['antirise'] else '-'}/{round(r1['antirise']) if r1['antirise'] else '-'} "
                f"mud={r1['chainGrowth']:.1f}mm kick={r1['kickbackDeg']:.1f}°"
            )
