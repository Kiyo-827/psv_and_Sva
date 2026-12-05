#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Calculate 5%-damped pseudo-velocity response spectra (PSV) from a K-NET CSV.

Input:  #K-NET CSV with # metadata and five data columns:
        Time, RelativeTime(s), N-S(gal), E-W(gal), U-D(gal)
Output: <station-record>_PSV.csv, <station-record>_PSV.png

Uses eqsig.sdof.pseudo_response_spectra (Nigam–Jennings method).
Example:
    python psv.py ".\\input\\KNG00220110311144721\\KNG00220110311144721\\knet\\csv\\KNG0021103111446.csv"
"""

import argparse
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt

GAL_TO_M_S2 = 0.01
COMPONENTS = ("NS", "EW", "UD")


def make_parser():
    p = argparse.ArgumentParser(description="K-NET CSV -> pseudo-velocity response spectra (PSV)")
    p.add_argument("csv_file", type=Path, help="K-NET CSV file path")
    p.add_argument("--damping", type=float, default=0.05, help="damping ratio (default: 0.05)")
    p.add_argument("--period-min", type=float, default=0.2, help="minimum oscillator period in s (default: 0.2)")
    p.add_argument("--period-max", type=float, default=15.0, help="maximum oscillator period in s (default: 15)")
    p.add_argument("--period-step", type=float, default=0.2, help="oscillator period step in s (default: 0.2)")
    p.add_argument("--baseline-seconds", type=float, default=5.0,
                   help="subtract mean of first N seconds (default: 5; 0 disables)")
    p.add_argument("--highpass-hz", type=float, default=0.03,
                   help="4th-order zero-phase high-pass frequency in Hz (default: 0.03; 0 disables)")
    p.add_argument("--component", choices=["ALL", *COMPONENTS], default="ALL",
                   help="component to process (default: ALL)")
    p.add_argument("--output-dir", type=Path, default=None, help="destination folder (default: input folder)")
    p.add_argument("--no-plot", action="store_true", help="save CSV only")
    return p


def read_and_preprocess(path, baseline_seconds, highpass_hz):
    # All K-NET metadata and the CSV column heading begin with '#'.
    # Expected data: timestamp, relative_seconds, NS_gal, EW_gal, UD_gal.
    values = np.loadtxt(path, delimiter=",", comments="#", usecols=(1, 2, 3, 4),
                        encoding="utf-8-sig", ndmin=2)
    if values.shape[0] < 30 or not np.isfinite(values).all():
        raise ValueError("CSV has too few samples, or contains NaN/Inf values")
    seconds = values[:, 0]
    steps = np.diff(seconds)
    dt = float(np.median(steps))
    if dt <= 0 or not np.allclose(steps, dt, rtol=1e-3, atol=1e-4):
        raise ValueError("RelativeTime(s) is not uniformly spaced")

    # K-NET gal -> SI m/s^2.  Each column is a distinct component.
    acceleration = values[:, 1:] * GAL_TO_M_S2
    if baseline_seconds < 0:
        raise ValueError("--baseline-seconds must be non-negative")
    if baseline_seconds:
        n_baseline = int(round(baseline_seconds / dt))
        if not 5 <= n_baseline < len(acceleration) // 2:
            raise ValueError("Baseline window must be at least 5 samples and shorter than half the record")
        acceleration -= acceleration[:n_baseline].mean(axis=0)

    fs = 1.0 / dt
    if highpass_hz < 0 or highpass_hz >= fs / 2:
        raise ValueError("--highpass-hz must be between 0 and Nyquist frequency")
    if highpass_hz:
        sos = butter(4, highpass_hz, btype="highpass", fs=fs, output="sos")
        acceleration = sosfiltfilt(sos, acceleration, axis=0)
    return acceleration, dt


def get_periods(args, dt):
    if args.period_min <= 0 or args.period_step <= 0 or args.period_max < args.period_min:
        raise ValueError("Need 0 < period-min <= period-max and period-step > 0")
    # Nigam-Jennings accuracy recommendation: time step <= period / 20.
    if args.period_min < 20 * dt - 1e-9:
        raise ValueError(f"period-min must be >= 20*dt = {20*dt:g} s")
    if not 0 <= args.damping < 1:
        raise ValueError("--damping must be in [0, 1)")
    n = int(np.floor((args.period_max - args.period_min) / args.period_step + 1e-7)) + 1
    return args.period_min + np.arange(n, dtype=float) * args.period_step


def save_spectrum(prefix, label, periods, results, damping, no_plot):
    """results maps 'NS'/'EW'/'UD' -> 1-D spectrum values in m/s."""
    labels = list(results)
    # CSV: period in seconds and velocities in cm/s.
    arrays = [periods, *(results[c] * 100.0 for c in labels)]
    headers = ["Period_s", *(f"{label}_{c}_cm_s" for c in labels)]
    if "NS" in results and "EW" in results:
        arrays.append(np.sqrt(results["NS"] * results["EW"]) * 100.0)
        headers.append(f"{label}_Horizontal_GM_cm_s")
    out_csv = prefix.parent / f"{prefix.name}_{label}.csv"
    np.savetxt(out_csv, np.column_stack(arrays), delimiter=",", comments="",
               header=",".join(headers), fmt="%.8g")
    print(f"Saved: {out_csv}")
    if no_plot:
        return
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 5))
    for c in labels:
        ax.plot(periods, 100.0 * results[c], label=c, lw=1.6)
    ax.axvspan(6, 10, alpha=0.09, color="gray", label="6–10 s")
    ax.set(xlabel="Oscillator period T (s)", ylabel=f"{label} (cm/s)",
           title=f"{label} response spectra (damping = {damping*100:g}%)")
    ax.set_xlim(periods[0], periods[-1])
    ax.set_ylim(bottom=0)
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    out_png = prefix.parent / f"{prefix.name}_{label}.png"
    fig.savefig(out_png, dpi=160)
    plt.close(fig)
    print(f"Saved: {out_png}")


def main():
    args = make_parser().parse_args()
    try:
        from eqsig.sdof import pseudo_response_spectra
    except ImportError as exc:
        raise SystemExit("eqsig is required. Install it with: python -m pip install eqsig") from exc

    path = args.csv_file.expanduser()
    acc, dt = read_and_preprocess(path, args.baseline_seconds, args.highpass_hz)
    periods = get_periods(args, dt)
    selected = COMPONENTS if args.component == "ALL" else (args.component,)
    results = {}
    for c in selected:
        sd, psv, psa = pseudo_response_spectra(acc[:, COMPONENTS.index(c)], dt, periods, args.damping)
        results[c] = np.asarray(psv)

    output_dir = args.output_dir or path.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    prefix = output_dir / path.stem
    save_spectrum(prefix, "PSV", periods, results, args.damping, args.no_plot)
    print(f"Input: {path.name} | dt={dt:.5g}s ({1/dt:.4g} Hz), N={len(acc)}, "
          f"baseline={args.baseline_seconds:g}s, high-pass={args.highpass_hz:g}Hz")
    mask = (periods >= 6 - 1e-6) & (periods <= 10 + 1e-6)
    if mask.any():
        for c in selected:
            print(f"  {c} mean PSV (6–10 s): {100 * results[c][mask].mean():.4g} cm/s")


if __name__ == "__main__":
    main()
