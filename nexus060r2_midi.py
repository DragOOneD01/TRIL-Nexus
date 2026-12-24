"""NEXUS-060R2A: Per-Track MIDI Musical & Drum/Rhythm Analyzer + Bass-Anchored Key Detection.

Reuses NEXUS-060R1 without modifying any prior delivered files (zero foreign LLMs, strictly read-only):
  1. Keeps `Drums` / percussion tracks FULLY inside the audit with their own per-track rhythm,
     hit count, velocity dynamics, and MIDI hygiene checks (stuck notes, overlaps, micro-glitches).
  2. Estimates musical Key & Scale strictly from pitched melodic/harmonic tracks using
     Krumhansl-Schmuckler + Bass-Track Root Weighting + Opening/Closing Tonic Chord Anchor
     (prevents dominant-5th confusion in Trance/EDM where the 5th is heavily doubled in pads/arps!).
  3. Distinguishes Harmonic Minor leading tones (e.g., E# in F# minor) from genuine off-key notes.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import struct
import time
from typing import Any

import numpy as np

import nexus060r1_midi_audio as m60r1

DRUM_TRACK_KEYWORDS = ("drum", "kick", "perc", "hat", "snare", "clap", "cymbal", "kit")
BASS_TRACK_KEYWORDS = ("bass", "sub", "808")


def _is_drum_track(name: str, channels: set[int]) -> bool:
    low = name.lower()
    if any(k in low for k in DRUM_TRACK_KEYWORDS):
        return True
    return channels == {9}


def _estimate_key_anchored(
    pc_pitched: np.ndarray,
    pc_bass: np.ndarray,
    opening_pcs: set[int],
    closing_pcs: set[int],
) -> tuple[str, float, set[int], int | None]:
    """Krumhansl-Schmuckler + Bass-Root + Tonic-Anchor key estimation for EDM/Trance & general MIDI."""
    if float(pc_pitched.sum()) <= 1e-9:
        return "Unknown", 0.0, set(), None

    # Normalize pitched and bass histograms so bass carries real harmonic-root weight
    p_norm = pc_pitched / (float(pc_pitched.sum()) + 1e-12)
    b_norm = (pc_bass / (float(pc_bass.sum()) + 1e-12)) if float(pc_bass.sum()) > 1e-9 else np.zeros(12)
    combined = p_norm + 1.35 * b_norm

    w = combined - combined.mean()
    w_mag = float(np.linalg.norm(w))
    if w_mag <= 1e-9:
        return "Unknown", 0.0, set(), None

    top_bass_pc = int(np.argmax(pc_bass)) if float(pc_bass.sum()) > 1e-9 else -1
    best_key = "C major"
    best_score = -9.0
    best_r = 0.0
    best_scale: set[int] = set(m60r1.MAJOR_INTERVALS)
    best_leading: int | None = None

    for root in range(12):
        for mode_name, prof, intervals in (
            ("major", m60r1.KS_MAJOR, m60r1.MAJOR_INTERVALS),
            ("minor", m60r1.KS_MINOR, m60r1.MINOR_INTERVALS),
        ):
            rot = np.roll(prof, root)
            rc = rot - rot.mean()
            r = float(np.dot(w, rc) / (w_mag * float(np.linalg.norm(rc))))

            # Tonic anchor bonuses (general music theory: bass root & opening/closing tonic triad)
            bonus = 0.0
            if root == top_bass_pc:
                bonus += 0.14
            triad = {root, (root + (4 if mode_name == "major" else 3)) % 12, (root + 7) % 12}
            if root in opening_pcs and len(triad & opening_pcs) >= 2:
                bonus += 0.12
            if root in closing_pcs:
                bonus += 0.06

            score = r + bonus
            if score > best_score:
                best_score = score
                best_r = r
                best_key = f"{m60r1.NOTE_NAMES[root]} {mode_name}"
                best_scale = {(root + iv) % 12 for iv in intervals}
                best_leading = ((root + 11) % 12) if mode_name == "minor" else None

    return best_key, round(best_r, 3), best_scale, best_leading


def inspect_midi_file_r2(target_str: str) -> dict[str, Any]:
    """Full per-track MIDI audit (including Drums rhythm stats) + bass-anchored key detection."""
    t0 = time.perf_counter()
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists() or not p.is_file():
        return {"ok": False, "error": f"MIDI file not found: {p}"}

    data = p.read_bytes()
    if len(data) < 14 or data[:4] != b"MThd":
        return {"ok": False, "error": f"Invalid MIDI header in `{p.name}`."}

    hdr_len = struct.unpack(">I", data[4:8])[0]
    fmt, n_tracks, division = struct.unpack(">HHH", data[8:14])
    if division & 0x8000:
        return {"ok": False, "error": "SMPTE timecode MIDI division is not supported."}
    ppq = max(1, division)

    pos = 8 + hdr_len
    notes: list[dict[str, Any]] = []
    stuck_notes: list[dict[str, Any]] = []
    overlap_count = 0
    tempos: list[tuple[int, float]] = []
    time_sigs: list[str] = []
    track_meta: list[dict[str, Any]] = []
    max_tick = 0

    for trk_idx in range(n_tracks):
        if pos + 8 > len(data) or data[pos: pos + 4] != b"MTrk":
            break
        trk_len = struct.unpack(">I", data[pos + 4: pos + 8])[0]
        trk_end = min(len(data), pos + 8 + trk_len)
        pos += 8

        abs_tick = 0
        running_status = 0
        tname = f"Track_{trk_idx}"
        t_channels: set[int] = set()
        t_notes: list[dict[str, Any]] = []
        active: dict[tuple[int, int], tuple[int, int]] = {}

        while pos < trk_end:
            delta, pos = m60r1._read_vlq(data, pos)
            abs_tick += delta
            if abs_tick > max_tick:
                max_tick = abs_tick
            if pos >= trk_end:
                break

            status = data[pos]
            if status & 0x80:
                pos += 1
                if status < 0xF0:
                    running_status = status
            else:
                status = running_status

            if status == 0xFF:
                if pos >= trk_end:
                    break
                meta_type = data[pos]
                pos += 1
                mlen, pos = m60r1._read_vlq(data, pos)
                mdata = data[pos: pos + mlen]
                pos += mlen
                if meta_type == 0x03 and mdata:
                    decoded = mdata.decode("utf-8", errors="ignore").strip()
                    if decoded:
                        tname = decoded
                elif meta_type == 0x51 and len(mdata) == 3:
                    us_per_q = (mdata[0] << 16) | (mdata[1] << 8) | mdata[2]
                    if us_per_q > 0:
                        tempos.append((abs_tick, round(60_000_000.0 / us_per_q, 2)))
                elif meta_type == 0x58 and len(mdata) >= 2:
                    time_sigs.append(f"{mdata[0]}/{2 ** mdata[1]}")
            elif status in (0xF0, 0xF7):
                slen, pos = m60r1._read_vlq(data, pos)
                pos += slen
            else:
                ev_type = status & 0xF0
                ch = status & 0x0F
                if ev_type in (0xC0, 0xD0):
                    pos += 1
                elif ev_type in (0x80, 0x90, 0xA0, 0xB0, 0xE0):
                    if pos + 2 > trk_end:
                        break
                    d1, d2 = data[pos], data[pos + 1]
                    pos += 2
                    if ev_type == 0x90 and d2 > 0:
                        t_channels.add(ch)
                        key = (ch, d1)
                        if key in active:
                            overlap_count += 1
                            st_tick, st_vel = active.pop(key)
                            rec = {
                                "track": trk_idx, "track_name": tname, "channel": ch, "pitch": d1,
                                "name": m60r1.midi_note_name(d1), "start_tick": st_tick, "end_tick": abs_tick,
                                "start_beat": round(st_tick / ppq, 3),
                                "duration_beats": round((abs_tick - st_tick) / ppq, 3), "velocity": st_vel,
                            }
                            t_notes.append(rec)
                            notes.append(rec)
                        active[key] = (abs_tick, d2)
                    elif ev_type == 0x80 or (ev_type == 0x90 and d2 == 0):
                        key = (ch, d1)
                        if key in active:
                            st_tick, st_vel = active.pop(key)
                            rec = {
                                "track": trk_idx, "track_name": tname, "channel": ch, "pitch": d1,
                                "name": m60r1.midi_note_name(d1), "start_tick": st_tick, "end_tick": abs_tick,
                                "start_beat": round(st_tick / ppq, 3),
                                "duration_beats": round((abs_tick - st_tick) / ppq, 3), "velocity": st_vel,
                            }
                            t_notes.append(rec)
                            notes.append(rec)
                else:
                    break

        for (ch, pitch), (st_tick, _) in active.items():
            stuck_notes.append({"track": trk_idx, "track_name": tname, "channel": ch, "pitch": pitch, "name": m60r1.midi_note_name(pitch), "start_beat": round(st_tick / ppq, 2)})

        is_drum = _is_drum_track(tname, t_channels)
        is_bass = any(k in tname.lower() for k in BASS_TRACK_KEYWORDS)
        t_vels = [n["velocity"] for n in t_notes]
        t_pitches = sorted({n["name"] for n in t_notes})
        track_meta.append({
            "index": trk_idx,
            "name": tname,
            "role": "DRUMS" if is_drum else ("BASS" if is_bass else ("META" if not t_notes else "PITCHED")),
            "notes": len(t_notes),
            "mean_velocity": round(sum(t_vels) / len(t_vels), 1) if t_vels else 0.0,
            "vel_range": f"{min(t_vels)}..{max(t_vels)}" if t_vels else "-",
            "unique_pitches": len(t_pitches),
            "pitch_sample": t_pitches[:6],
        })
        pos = trk_end

    drum_tracks = {tm["index"] for tm in track_meta if tm["role"] == "DRUMS"}
    bass_tracks = {tm["index"] for tm in track_meta if tm["role"] == "BASS"}

    bpm = tempos[0][1] if tempos else 120.0
    time_sig = time_sigs[0] if time_sigs else "4/4"
    duration_beats = round(max_tick / ppq, 2)
    duration_sec = round(duration_beats * (60.0 / max(1.0, bpm)), 2)
    notes.sort(key=lambda n: (n["start_tick"], n["pitch"]))

    events: list[tuple[int, int]] = []
    pc_pitched = np.zeros(12, dtype=np.float64)
    pc_bass = np.zeros(12, dtype=np.float64)
    opening_pcs: set[int] = set()
    closing_pcs: set[int] = set()
    micro_glitches = 0

    for n in notes:
        events.append((n["start_tick"], 1))
        events.append((n["end_tick"], -1))
        if n["duration_beats"] < 0.0625:
            micro_glitches += 1
        if n["track"] not in drum_tracks:
            w = max(0.05, n["duration_beats"])
            pc_pitched[n["pitch"] % 12] += w
            if n["track"] in bass_tracks or n["pitch"] < 55:
                pc_bass[n["pitch"] % 12] += w
            if n["start_beat"] < 1.0:
                opening_pcs.add(n["pitch"] % 12)
            if n["start_beat"] >= max(0.0, duration_beats - 4.0):
                closing_pcs.add(n["pitch"] % 12)

    events.sort(key=lambda e: (e[0], e[1]))
    cur_poly = max_poly = 0
    for _, dp in events:
        cur_poly += dp
        if cur_poly > max_poly:
            max_poly = cur_poly

    est_key, key_corr, scale_pcs, leading_pc = _estimate_key_anchored(pc_pitched, pc_bass, opening_pcs, closing_pcs)
    pitched_notes = [n for n in notes if n["track"] not in drum_tracks]
    drum_notes = [n for n in notes if n["track"] in drum_tracks]

    # Separate harmonic-minor leading tone from genuine out-of-scale notes
    leading_notes = [n for n in pitched_notes if leading_pc is not None and (n["pitch"] % 12) == leading_pc]
    off_key = [
        n for n in pitched_notes
        if scale_pcs and (n["pitch"] % 12) not in scale_pcs and (leading_pc is None or (n["pitch"] % 12) != leading_pc)
    ]
    off_key_pct = round(100.0 * len(off_key) / max(1, len(pitched_notes)), 1)

    pitch_min = m60r1.midi_note_name(min(n["pitch"] for n in pitched_notes)) if pitched_notes else "-"
    pitch_max = m60r1.midi_note_name(max(n["pitch"] for n in pitched_notes)) if pitched_notes else "-"
    mean_vel = round(sum(n["velocity"] for n in notes) / max(1, len(notes)), 1) if notes else 0.0

    # Drum rhythm summary (kept in full!)
    bars = max(1.0, duration_beats / 4.0)
    drum_hits_per_bar = round(len(drum_notes) / bars, 1) if drum_notes else 0.0

    findings: list[str] = []
    if not notes:
        findings.append("[HIGH][MIDI/EMPTY] No MIDI notes found in file.")
    if stuck_notes:
        sample_sn = ", ".join(f"{s['track_name']}:{s['name']}@b{s['start_beat']}" for s in stuck_notes[:4])
        findings.append(f"[HIGH][MIDI/STUCK_NOTE] {len(stuck_notes)} note(s) missing Note Off ({sample_sn}).")
    if overlap_count > 0:
        findings.append(f"[MED][MIDI/OVERLAP] {overlap_count} overlapping same-pitch note(s) on the same channel.")
    if micro_glitches > 0:
        findings.append(f"[MED][MIDI/MICRO_GLITCH] {micro_glitches} ultra-short note(s) (< 1/64 beat) detected.")
    if leading_notes and leading_pc is not None:
        findings.append(f"[INFO][MIDI/HARMONIC_MINOR] {len(leading_notes)} harmonic-minor leading-tone note(s) (`{m60r1.NOTE_NAMES[leading_pc]}`) detected — valid tension in `{est_key}`.")
    if off_key and off_key_pct >= 2.0:
        sample_ok = ", ".join(dict.fromkeys(f"{n['track_name']}:{n['name']}" for n in off_key[:6]))
        findings.append(f"[INFO][MIDI/SCALE] {len(off_key)} chromatic/out-of-scale pitched note(s) ({off_key_pct}%) outside `{est_key}` (e.g. {sample_ok}).")

    return {
        "ok": True,
        "path": str(p),
        "format": f"SMF Type {fmt}",
        "tracks": int(n_tracks),
        "track_breakdown": track_meta,
        "ppq": int(ppq),
        "bpm": bpm,
        "tempo_changes": len(tempos),
        "time_signature": time_sig,
        "total_notes": len(notes),
        "pitched_notes": len(pitched_notes),
        "drum_hits": len(drum_notes),
        "drum_hits_per_bar": drum_hits_per_bar,
        "duration_beats": duration_beats,
        "duration_sec": duration_sec,
        "pitch_range": f"{pitch_min} .. {pitch_max}",
        "mean_velocity": mean_vel,
        "max_polyphony": int(max_poly),
        "estimated_key": est_key,
        "key_confidence_r": key_corr,
        "off_key_notes_count": len(off_key),
        "off_key_notes_pct": off_key_pct,
        "findings": findings,
        "elapsed_seconds": round(time.perf_counter() - t0, 4),
    }
