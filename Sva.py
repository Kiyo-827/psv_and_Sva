#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Calculate ABSOLUTE velocity response spectrum (Sva) from K-NET CSV.

Unlike eqsig.sdof.true_response_spectra(), whose velocity is RELATIVE,
this computes v_absolute(t) = v_relative(t) + v_ground(t) then takes max(abs()).
The ground velocity is integrated from baseline-corrected, high-pass filtered
acceleration with zero initial velocity by default.

Requires psv.py in the SAME directory (shared CSV I/O and preprocessing).
Example:
    python Sva.py ".\\input\\KNG00220110311144721\\KNG00220110311144721\\knet\\csv\\KNG0021103111446.csv"
"""

from pathlib import Path
import numpy as np
from scipy.integrate import cumulative_trapezoid
from psv import COMPONENTS, get_periods, make_parser, read_and_preprocess, save_spectrum


def main():
    parser = make_parser()
    parser.description = "K-NET CSV -> absolute velocity response spectra (Sva)"
    parser.add_argument("--initial-ground-velocity-cm-s", type=float, default=0.0,
                        help="assumed ground velocity at first sample (cm/s; default: 0)")
    args = parser.parse_args()
    try:
        from eqsig.sdof import response_series
    except ImportError as exc:
        raise SystemExit("eqsig is required. Install it with: python -m pip install eqsig") from exc

    path = args.csv_file.expanduser()
    acc, dt = read_and_preprocess(path, args.baseline_seconds, args.highpass_hz)
    periods = get_periods(args, dt)
    selected = COMPONENTS if args.component == "ALL" else (args.component,)
    results = {}
    for c in selected:
        a = acc[:, COMPONENTS.index(c)]
        # SI units [m/s], with selected initial-velocity assumption.
        v_ground = cumulative_trapezoid(a, dx=dt, initial=0.0)
        v_ground += args.initial_ground_velocity_cm_s / 100.0

        # eqsig outputs RELATIVE displacement and RELATIVE velocity (m/s).
        # Vectorize over all periods: shape = (n_periods, n_samples).
        u_rel, v_rel, a_resp = response_series(a, dt, periods, args.damping)
        v_absolute = v_rel + v_ground[np.newaxis, :]
        results[c] = np.max(np.abs(v_absolute), axis=1)
        del u_rel, v_rel, a_resp, v_absolute
        print(f"  {c}: final integrated ground velocity = {100*v_ground[-1]:+.3g} cm/s "
              "(sensitive to baseline correction)")

    output_dir = args.output_dir or path.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    prefix = output_dir / path.stem
    save_spectrum(prefix, "Sva", periods, results, args.damping, args.no_plot)
    print(f"Input: {path.name} | dt={dt:.5g}s ({1/dt:.4g} Hz), N={len(acc)}, "
          f"baseline={args.baseline_seconds:g}s, high-pass={args.highpass_hz:g}Hz")
    print("NOTE: Sva assumes the specified initial ground velocity. Compare different baseline/high-pass "
          "choices before interpreting the absolute-velocity spectrum.")
    mask = (periods >= 6 - 1e-6) & (periods <= 10 + 1e-6)
    if mask.any():
        for c in selected:
            print(f"  {c} mean Sva (6–10 s): {100 * results[c][mask].mean():.4g} cm/s")


if __name__ == "__main__":
    main()
