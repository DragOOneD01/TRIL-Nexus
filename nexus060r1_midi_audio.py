"""NEXUS-060R1A: Native MIDI Musical Note/Theory Analyzer + Universal Audio (WAV/MP3/FLAC/OGG) DSP/FFT.

Reuses NEXUS-060 without modifying any prior delivered files (zero foreign LLMs, strictly read-only
on user files, zero temp files written to disk):
  1. Native Standard MIDI File (SMF Type 0 / Type 1) parser & musical analyzer (`inspect_midi_file`):
       - Parses MThd/MTrk, VLQ delta times, running status, Note On/Off, BPM tempo, time signature.
       - Extracts all notes (name, start_beat, duration_beats, velocity, channel, track), pitch range,
         max polyphony (sweep-line), and Krumhansl-Schmuckler key/scale estimation (12 Major + 12 Minor).
       - Flags real MIDI bugs: stuck notes (missing Note Off), same-pitch channel overlaps, micro-glitches
         (< 1/64 beat), and out-of-scale notes.
  2. Universal Audio DSP & 4-Band FFT Inspector (`inspect_audio_any`):
       - Supports `.wav` natively AND `.mp3`, `.flac`, `.ogg` in RAM via `miniaudio` (Peak/RMS dBFS,
         clipping, DC offset, stereo phase correlation, Sub/Bass/Mids/Highs FFT spectrum).
"""
from __future__ import annotations

import math
from pathlib import Path
import struct
import time
from typing import Any

import numpy as np

import nexus060_multimodal as mm60

NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

# Krumhansl-Schmuckler tonal hierarchy profiles (C major & C minor)
KS_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88], dtype=np.float64)
KS_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17], dtype=np.float64)
MAJOR_INTERVALS = {0, 2, 4, 5, 7, 9, 11}
MINOR_INTERVALS = {0, 2, 3, 5, 7, 8, 10}


def midi_note_name(pitch: int) -> str:
    return f"{NOTE_NAMES[pitch % 12]}{(pitch // 12) - 1}"


def _read_vlq(buf: bytes, pos: int) -> tuple[int, int]:
    val = 0
    for _ in range(4):
        if pos >= len(buf):
            break
        b = buf[pos]
        pos += 1
        val = (val << 7) | (b & 0x7F)
        if not (b & 0x80):
            break
    return val, pos


def _estimate_key_ks(pc_weights: np.ndarray) -> tuple[str, float, set[int]]:
    """Krumhansl-Schmuckler key estimation over duration-weighted pitch-class histogram."""
    if float(pc_weights.sum()) <= 1e-9:
        return "Unknown", 0.0, set()
    w = pc_weights - pc_weights.mean()
    w_norm = float(np.linalg.norm(w))
    if w_norm <= 1e-9:
        return "Unknown", 0.0, set()

    best_key = "C major"
    best_r = -2.0
    best_scale: set[int] = set(MAJOR_INTERVALS)

    for root in range(12):
        for mode_name, prof, intervals in (("major", KS_MAJOR, MAJOR_INTERVALS), ("minor", KS_MINOR, MINOR_INTERVALS)):
            rot = np.roll(prof, root)
            r_centered = rot - rot.mean()
            corr = float(np.dot(w, r_centered) / (w_norm * float(np.linalg.norm(r_centered))))
            if corr > best_r:
                best_r = corr
                best_key = f"{NOTE_NAMES[root]} {mode_name}"
                best_scale = {(root + iv) % 12 for iv in intervals}

    return best_key, round(best_r, 3), best_scale


def inspect_midi_file(target_str: str) -> dict[str, Any]:
    """Read-only native SMF Type 0 / Type 1 MIDI musical note, key & hygiene analyzer."""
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
        return {"ok": False, "error": "SMPTE timecode MIDI division is not supported (expected PPQ ticks/beat)."}
    ppq = max(1, division)

    pos = 8 + hdr_len
    notes: list[dict[str, Any]] = []
    stuck_notes: list[dict[str, Any]] = []
    overlap_count = 0
    tempos: list[tuple[int, float]] = []  # (tick, bpm)
    time_sigs: list[str] = []
    max_tick = 0

    for trk_idx in range(n_tracks):
        if pos + 8 > len(data) or data[pos: pos + 4] != b"MTrk":
            break
        trk_len = struct.unpack(">I", data[pos + 4: pos + 8])[0]
        trk_end = min(len(data), pos + 8 + trk_len)
        pos += 8

        abs_tick = 0
        running_status = 0
        active: dict[tuple[int, int], tuple[int, int]] = {}  # (ch, pitch) -> (start_tick, velocity)

        while pos < trk_end:
            delta, pos = _read_vlq(data, pos)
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

            if status == 0xFF:  # Meta event
                if pos >= trk_end:
                    break
                meta_type = data[pos]
                pos += 1
                mlen, pos = _read_vlq(data, pos)
                mdata = data[pos: pos + mlen]
                pos += mlen
                if meta_type == 0x51 and len(mdata) == 3:
                    us_per_q = (mdata[0] << 16) | (mdata[1] << 8) | mdata[2]
                    if us_per_q > 0:
                        tempos.append((abs_tick, round(60_000_000.0 / us_per_q, 2)))
                elif meta_type == 0x58 and len(mdata) >= 2:
                    time_sigs.append(f"{mdata[0]}/{2 ** mdata[1]}")
            elif status in (0xF0, 0xF7):  # SysEx
                slen, pos = _read_vlq(data, pos)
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
                        key = (ch, d1)
                        if key in active:
                            overlap_count += 1
                            st_tick, st_vel = active.pop(key)
                            notes.append({
                                "track": trk_idx, "channel": ch, "pitch": d1, "name": midi_note_name(d1),
                                "start_tick": st_tick, "end_tick": abs_tick,
                                "start_beat": round(st_tick / ppq, 3),
                                "duration_beats": round((abs_tick - st_tick) / ppq, 3),
                                "velocity": st_vel,
                            })
                        active[key] = (abs_tick, d2)
                    elif ev_type == 0x80 or (ev_type == 0x90 and d2 == 0):
                        key = (ch, d1)
                        if key in active:
                            st_tick, st_vel = active.pop(key)
                            notes.append({
                                "track": trk_idx, "channel": ch, "pitch": d1, "name": midi_note_name(d1),
                                "start_tick": st_tick, "end_tick": abs_tick,
                                "start_beat": round(st_tick / ppq, 3),
                                "duration_beats": round((abs_tick - st_tick) / ppq, 3),
                                "velocity": st_vel,
                            })
                else:
                    break

        for (ch, pitch), (st_tick, st_vel) in active.items():
            stuck_notes.append({"track": trk_idx, "channel": ch, "pitch": pitch, "name": midi_note_name(pitch), "start_beat": round(st_tick / ppq, 2)})

        pos = trk_end

    bpm = tempos[0][1] if tempos else 120.0
    time_sig = time_sigs[0] if time_sigs else "4/4"
    duration_beats = round(max_tick / ppq, 2)
    duration_sec = round(duration_beats * (60.0 / max(1.0, bpm)), 2)

    notes.sort(key=lambda n: (n["start_tick"], n["pitch"]))

    # Sweep-line max polyphony & pitch-class duration histogram (skipping GM drum channel 9 for key estimation)
    events: list[tuple[int, int]] = []
    pc_weights = np.zeros(12, dtype=np.float64)
    micro_glitches = 0
    for n in notes:
        events.append((n["start_tick"], 1))
        events.append((n["end_tick"], -1))
        if n["duration_beats"] < 0.0625:
            micro_glitches += 1
        if n["channel"] != 9:
            pc_weights[n["pitch"] % 12] += max(0.05, n["duration_beats"])

    events.sort(key=lambda e: (e[0], e[1]))
    cur_poly = max_poly = 0
    for _, delta_p in events:
        cur_poly += delta_p
        if cur_poly > max_poly:
            max_poly = cur_poly

    est_key, key_corr, scale_pcs = _estimate_key_ks(pc_weights)
    melodic_notes = [n for n in notes if n["channel"] != 9]
    off_key = [n for n in melodic_notes if (n["pitch"] % 12) not in scale_pcs] if scale_pcs else []
    off_key_pct = round(100.0 * len(off_key) / max(1, len(melodic_notes)), 1)

    pitch_min = midi_note_name(min(n["pitch"] for n in notes)) if notes else "-"
    pitch_max = midi_note_name(max(n["pitch"] for n in notes)) if notes else "-"
    mean_vel = round(sum(n["velocity"] for n in notes) / max(1, len(notes)), 1) if notes else 0.0

    findings: list[str] = []
    if not notes:
        findings.append("[HIGH][MIDI/EMPTY] No MIDI notes found in file.")
    if stuck_notes:
        sample_sn = ", ".join(f"{s['name']}@b{s['start_beat']}" for s in stuck_notes[:4])
        findings.append(f"[HIGH][MIDI/STUCK_NOTE] {len(stuck_notes)} note(s) missing Note Off ({sample_sn}).")
    if overlap_count > 0:
        findings.append(f"[MED][MIDI/OVERLAP] {overlap_count} overlapping same-pitch note(s) on the same channel (double-trigger).")
    if micro_glitches > 0:
        findings.append(f"[MED][MIDI/MICRO_GLITCH] {micro_glitches} ultra-short note(s) (< 1/64 beat) detected.")
    if off_key and off_key_pct >= 5.0:
        sample_ok = ", ".join(dict.fromkeys(n["name"] for n in off_key[:6]))
        findings.append(f"[INFO][MIDI/SCALE] {len(off_key)} melodic note(s) ({off_key_pct}%) fall outside estimated key `{est_key}` (e.g. {sample_ok}).")

    preview = [
        f"b{n['start_beat']:.2f}:{n['name']}(v{n['velocity']},{n['duration_beats']:.2f}b)"
        for n in notes[:16]
    ]

    return {
        "ok": True,
        "path": str(p),
        "format": f"SMF Type {fmt}",
        "tracks": int(n_tracks),
        "ppq": int(ppq),
        "bpm": bpm,
        "tempo_changes": len(tempos),
        "time_signature": time_sig,
        "total_notes": len(notes),
        "duration_beats": duration_beats,
        "duration_sec": duration_sec,
        "pitch_range": f"{pitch_min} .. {pitch_max}",
        "mean_velocity": mean_vel,
        "max_polyphony": int(max_poly),
        "estimated_key": est_key,
        "key_confidence_r": key_corr,
        "off_key_notes_count": len(off_key),
        "off_key_notes_pct": off_key_pct,
        "note_preview": preview,
        "findings": findings,
        "elapsed_seconds": round(time.perf_counter() - t0, 4),
    }


def _analyze_pcm_array(samples: np.ndarray, sr: int, bit_depth: int, total_frames: int, path: Path, t0: float) -> dict[str, Any]:
    """Shared DSP & 4-band FFT analysis for WAV, MP3, FLAC, OGG."""
    n_ch = samples.shape[1]
    peak = float(np.max(np.abs(samples)))
    rms = float(np.sqrt(np.mean(samples ** 2)))
    peak_dbfs = round(20.0 * math.log10(max(peak, 1e-12)), 2)
    rms_dbfs = round(20.0 * math.log10(max(rms, 1e-12)), 2)
    crest_db = round(peak_dbfs - rms_dbfs, 2)
    dc_offset = float(np.max(np.abs(np.mean(samples, axis=0))))
    clipped_samples = int(np.sum(np.abs(samples) >= 0.999))

    stereo_corr: float | None = None
    if n_ch >= 2:
        l_ch, r_ch = samples[:, 0], samples[:, 1]
        denom = float(np.linalg.norm(l_ch) * np.linalg.norm(r_ch))
        stereo_corr = round(float(np.dot(l_ch, r_ch) / denom), 3) if denom > 1e-12 else 1.0

    mono = samples.mean(axis=1)[:131072]
    win = np.hanning(len(mono))
    spec = np.abs(np.fft.rfft(mono * win)) ** 2
    freqs = np.fft.rfftfreq(len(mono), d=1.0 / sr)
    total_e = float(spec.sum()) + 1e-18
    bands = {
        "sub_20_60hz_pct": round(100.0 * float(spec[(freqs >= 20) & (freqs < 60)].sum()) / total_e, 1),
        "bass_60_250hz_pct": round(100.0 * float(spec[(freqs >= 60) & (freqs < 250)].sum()) / total_e, 1),
        "mids_250_2khz_pct": round(100.0 * float(spec[(freqs >= 250) & (freqs < 2000)].sum()) / total_e, 1),
        "highs_2k_20khz_pct": round(100.0 * float(spec[(freqs >= 2000) & (freqs <= 20000)].sum()) / total_e, 1),
    }

    findings: list[str] = []
    if peak_dbfs < -90.0:
        findings.append("[HIGH][AUDIO/SILENCE] Audio output is silent (< -90 dBFS) — check DSP routing/gain.")
    if peak_dbfs >= -0.1 or clipped_samples > 0:
        findings.append(f"[HIGH][AUDIO/CLIPPING] Digital clipping detected (peak={peak_dbfs} dBFS, {clipped_samples} clipped sample(s)).")
    if dc_offset > 0.005:
        findings.append(f"[MED][AUDIO/DC] Significant DC offset detected ({dc_offset:.4f}) — add a high-pass DC blocker (~10-20 Hz).")
    if stereo_corr is not None and stereo_corr < 0.0:
        findings.append(f"[HIGH][AUDIO/PHASE] Negative stereo correlation ({stereo_corr}) — severe phase cancellation in mono!")

    return {
        "ok": True,
        "path": str(path),
        "format": path.suffix.lower().lstrip(".").upper(),
        "sample_rate_hz": int(sr),
        "channels": int(n_ch),
        "bit_depth": int(bit_depth),
        "duration_sec": round(total_frames / max(1, sr), 2),
        "peak_dbfs": peak_dbfs,
        "rms_dbfs": rms_dbfs,
        "crest_factor_db": crest_db,
        "dc_offset": round(dc_offset, 5),
        "clipped_samples": clipped_samples,
        "stereo_correlation": stereo_corr,
        "spectral_bands": bands,
        "findings": findings,
        "elapsed_seconds": round(time.perf_counter() - t0, 4),
    }


def inspect_audio_any(target_str: str) -> dict[str, Any]:
    """Universal read-only audio DSP/FFT inspector: supports .wav natively + .mp3/.flac/.ogg via miniaudio in RAM."""
    t0 = time.perf_counter()
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists() or not p.is_file():
        return {"ok": False, "error": f"Audio file not found: {p}"}

    ext = p.suffix.lower()
    if ext == ".wav":
        return mm60.inspect_audio_wav(str(p))
    if ext in (".mid", ".midi"):
        return inspect_midi_file(str(p))

    if ext in (".mp3", ".flac", ".ogg"):
        try:
            import miniaudio
            decoded = miniaudio.decode_file(str(p), output_format=miniaudio.SampleFormat.FLOAT32)
            arr = np.frombuffer(decoded.samples, dtype=np.float32).astype(np.float64)
            n_ch = max(1, int(decoded.nchannels))
            sr = int(decoded.sample_rate)
            total_frames = len(arr) // n_ch
            # Cap at 60 seconds for crisp sub-second FFT
            cap_frames = min(total_frames, sr * 60)
            samples = arr[: cap_frames * n_ch].reshape(cap_frames, n_ch)
            return _analyze_pcm_array(samples, sr, 32, total_frames, p, t0)
        except Exception as exc:
            return {"ok": False, "error": f"Failed to decode `{p.name}` via miniaudio: {exc}"}

    return {"ok": False, "error": f"Unsupported audio format `{ext}` (supported: .wav, .mp3, .flac, .ogg, .mid, .midi)."}
