"""NEXUS-060A: 100% Native Multimodal Engine — PNG/BMP UI Vision Inspector + WAV DSP/FFT Audio Analyzer.

Zero new pip dependencies (uses only Python stdlib `zlib`/`struct`/`wave` + already-installed `numpy`),
zero foreign LLMs, strictly read-only on user files, < 0.2s latency:
  1. Vision UI / Game-Frame Inspector (`inspect_image_ui`, `compare_images_visual_diff`):
       - Native PNG (filters 0..4, Grayscale/RGB/RGBA) & 24/32-bit BMP decoder.
       - Resolution, luminance, WCAG 2.1 contrast ratio, border clipping detection (top/bottom/left/right),
         dead/blank frame detection, and exact visual regression diff (`MAE`, `PSNR`, changed bbox).
  2. Audio DSP / FFT Analyzer (`inspect_audio_wav`):
       - Native 16/24/32-bit PCM WAV reader (mono & stereo).
       - Peak dBFS (digital clipping detection), RMS dBFS, crest factor, DC offset, silence detection,
         stereo phase correlation (flags phase cancellation < 0.0), and 4-band FFT spectral balance
         (Sub-bass 20-60Hz, Bass 60-250Hz, Mids 250-2kHz, Highs 2k-20kHz).
"""
from __future__ import annotations

import math
from pathlib import Path
import struct
import time
import wave
import zlib
from typing import Any

import numpy as np


# ============================================================================
# 1. NATIVE PNG & BMP DECODERS (ZERO EXTERNAL IMAGE LIBS)
# ============================================================================

def _paeth(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    p = a + b - c
    pa = np.abs(p - a)
    pb = np.abs(p - b)
    pc = np.abs(p - c)
    return np.where((pa <= pb) & (pa <= pc), a, np.where(pb <= pc, b, c))


def _decode_png_rgb(data: bytes) -> np.ndarray:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG signature.")
    pos = 8
    w = h = bit_depth = color_type = 0
    idat_chunks: list[bytes] = []

    while pos + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[pos: pos + 8])
        chunk_data = data[pos + 8: pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            w, h, bit_depth, color_type, comp, flt, interlace = struct.unpack(">IIBBBBB", chunk_data[:13])
            if bit_depth != 8 or interlace != 0:
                raise ValueError(f"Unsupported PNG format (bit_depth={bit_depth}, interlace={interlace}); only 8-bit non-interlaced supported.")
        elif ctype == b"IDAT":
            idat_chunks.append(chunk_data)
        elif ctype == b"IEND":
            break

    bpp_map = {0: 1, 2: 3, 4: 2, 6: 4}
    if color_type not in bpp_map:
        raise ValueError(f"Unsupported PNG color_type={color_type} (indexed palettes not yet decoded natively).")
    bpp = bpp_map[color_type]
    stride = w * bpp

    raw = zlib.decompress(b"".join(idat_chunks))
    expected = h * (stride + 1)
    if len(raw) < expected:
        raise ValueError(f"Truncated PNG IDAT stream ({len(raw)} < {expected}).")

    rows = np.frombuffer(raw[:expected], dtype=np.uint8).reshape(h, stride + 1)
    out = np.zeros((h, stride), dtype=np.int32)

    for y in range(h):
        ftype = int(rows[y, 0])
        scan = rows[y, 1:].astype(np.int32)
        prior = out[y - 1] if y > 0 else np.zeros(stride, dtype=np.int32)
        if ftype == 0:
            cur = scan
        elif ftype == 1:
            cur = scan.copy()
            for x in range(bpp, stride):
                cur[x] = (cur[x] + cur[x - bpp]) & 255
        elif ftype == 2:
            cur = (scan + prior) & 255
        elif ftype == 3:
            cur = scan.copy()
            for x in range(stride):
                left = cur[x - bpp] if x >= bpp else 0
                cur[x] = (cur[x] + ((left + prior[x]) >> 1)) & 255
        elif ftype == 4:
            cur = scan.copy()
            for x in range(stride):
                a = cur[x - bpp] if x >= bpp else 0
                b = prior[x]
                c = prior[x - bpp] if x >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                cur[x] = (cur[x] + pr) & 255
        else:
            raise ValueError(f"Unknown PNG filter type {ftype}")
        out[y] = cur

    img = out.astype(np.uint8).reshape(h, w, bpp)
    if bpp == 1:
        return np.repeat(img, 3, axis=2)
    if bpp == 2:
        return np.repeat(img[:, :, :1], 3, axis=2)
    return img[:, :, :3]


def _decode_bmp_rgb(data: bytes) -> np.ndarray:
    if data[:2] != b"BM":
        raise ValueError("Invalid BMP signature.")
    pixel_offset = struct.unpack("<I", data[10:14])[0]
    w, h = struct.unpack("<ii", data[18:26])
    bpp = struct.unpack("<H", data[28:30])[0]
    if bpp not in (24, 32):
        raise ValueError(f"Unsupported BMP bpp={bpp}; only 24/32-bit supported.")
    top_down = h < 0
    h = abs(h)
    ch = bpp // 8
    row_stride = ((w * ch + 3) // 4) * 4
    arr = np.frombuffer(data[pixel_offset: pixel_offset + h * row_stride], dtype=np.uint8).reshape(h, row_stride)
    bgr = arr[:, : w * ch].reshape(h, w, ch)[:, :, :3]
    rgb = bgr[:, :, ::-1].copy()
    return rgb if top_down else rgb[::-1].copy()


def load_image_rgb(path: Path) -> np.ndarray:
    raw = path.read_bytes()
    ext = path.suffix.lower()
    if ext == ".png" or raw[:8] == b"\x89PNG\r\n\x1a\n":
        return _decode_png_rgb(raw)
    if ext == ".bmp" or raw[:2] == b"BM":
        return _decode_bmp_rgb(raw)
    raise ValueError(f"Unsupported image format `{ext}` (supported natively: .png, .bmp).")


def _relative_luminance(rgb_01: np.ndarray) -> np.ndarray:
    lin = np.where(rgb_01 <= 0.03928, rgb_01 / 12.92, ((rgb_01 + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]


def inspect_image_ui(target_str: str) -> dict[str, Any]:
    """Read-only native UI / Game-Frame visual quality & clipping audit."""
    t0 = time.perf_counter()
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists() or not p.is_file():
        return {"ok": False, "error": f"Image not found: {p}"}

    try:
        rgb = load_image_rgb(p)
    except Exception as exc:
        return {"ok": False, "error": f"Failed to decode `{p.name}`: {exc}"}

    h, w, _ = rgb.shape
    rgb_f = rgb.astype(np.float32) / 255.0
    luma = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    mean_luma = float(luma.mean())
    std_luma = float(luma.std())

    # WCAG 2.1 contrast ratio between 5th and 95th percentile relative luminance
    rel_l = _relative_luminance(rgb_f)
    l_lo = float(np.percentile(rel_l, 5))
    l_hi = float(np.percentile(rel_l, 95))
    wcag_contrast = (l_hi + 0.05) / (l_lo + 0.05)

    # Border clipping heuristic: strong edge gradient right on outer 2px border
    gx = np.abs(np.diff(luma, axis=1))
    gy = np.abs(np.diff(luma, axis=0))
    clipped_edges: list[str] = []
    if h >= 16 and w >= 16:
        if float((gx[:2, :] > 25).mean()) > 0.12:
            clipped_edges.append("top")
        if float((gx[-2:, :] > 25).mean()) > 0.12:
            clipped_edges.append("bottom")
        if float((gy[:, :2] > 25).mean()) > 0.12:
            clipped_edges.append("left")
        if float((gy[:, -2:] > 25).mean()) > 0.12:
            clipped_edges.append("right")

    findings: list[str] = []
    if mean_luma < 8.0 or std_luma < 4.0:
        findings.append("[HIGH][VISION] Near-black or flat/frozen frame detected (possible render/swapchain failure).")
    elif mean_luma > 248.0:
        findings.append("[HIGH][VISION] Near-white overexposed/blank frame detected.")
    if wcag_contrast < 3.0:
        findings.append(f"[MED][UI/CONTRAST] Low visual contrast ratio ({wcag_contrast:.2f}:1 < 3.0:1) — labels/controls may be hard to read.")
    if clipped_edges:
        findings.append(f"[MED][UI/CLIPPING] High-contrast UI/graphic activity touches outer border(s): {', '.join(clipped_edges)} — check for cut-off controls/HUD.")

    return {
        "ok": True,
        "path": str(p),
        "width": int(w),
        "height": int(h),
        "aspect_ratio": round(w / max(1, h), 3),
        "mean_luminance": round(mean_luma, 1),
        "std_luminance": round(std_luma, 1),
        "wcag_contrast_ratio": round(wcag_contrast, 2),
        "clipped_edges": clipped_edges,
        "findings": findings,
        "elapsed_seconds": round(time.perf_counter() - t0, 4),
    }


def compare_images_visual_diff(path_a: str, path_b: str) -> dict[str, Any]:
    """Exact pixel-level visual regression diff (MAE, PSNR, % changed, changed bbox)."""
    t0 = time.perf_counter()
    pa, pb = Path(path_a.strip()).expanduser(), Path(path_b.strip()).expanduser()
    if not pa.exists() or not pb.exists():
        return {"ok": False, "error": f"Image not found: {pa if not pa.exists() else pb}"}
    try:
        a = load_image_rgb(pa)
        b = load_image_rgb(pb)
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

    if a.shape != b.shape:
        return {"ok": False, "error": f"Resolution mismatch: {a.shape[1]}x{a.shape[0]} vs {b.shape[1]}x{b.shape[0]}"}

    diff = np.abs(a.astype(np.float32) - b.astype(np.float32))
    mae = float(diff.mean())
    mse = float((diff ** 2).mean())
    psnr = 99.9 if mse < 1e-9 else round(20.0 * math.log10(255.0 / math.sqrt(mse)), 2)

    changed_mask = diff.max(axis=2) > 4.0
    changed_pct = round(100.0 * float(changed_mask.mean()), 3)
    ys, xs = np.where(changed_mask)
    bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) > 0 else None

    return {
        "ok": True,
        "image_a": str(pa),
        "image_b": str(pb),
        "resolution": f"{a.shape[1]}x{a.shape[0]}",
        "mae": round(mae, 3),
        "psnr_db": psnr,
        "changed_pixels_pct": changed_pct,
        "changed_bbox_xyxy": bbox,
        "identical": changed_pct == 0.0,
        "elapsed_seconds": round(time.perf_counter() - t0, 4),
    }


# ============================================================================
# 2. NATIVE WAV AUDIO DSP & FFT SPECTRUM INSPECTOR (FOR TRANCE VST / GAMES)
# ============================================================================

def inspect_audio_wav(target_str: str) -> dict[str, Any]:
    """Read-only native DSP & FFT diagnostic audit of a PCM WAV file (16/24/32-bit, mono/stereo)."""
    t0 = time.perf_counter()
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists() or not p.is_file():
        return {"ok": False, "error": f"Audio file not found: {p}"}

    try:
        with wave.open(str(p), "rb") as wf:
            n_ch = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            sr = wf.getframerate()
            n_frames = wf.getnframes()
            # Cap at 60 seconds for crisp sub-second FFT analysis
            read_frames = min(n_frames, sr * 60)
            raw = wf.readframes(read_frames)
    except Exception as exc:
        return {"ok": False, "error": f"Failed to read WAV `{p.name}`: {exc}"}

    if read_frames == 0:
        return {"ok": False, "error": "WAV file contains 0 audio frames."}

    if sampwidth == 2:
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    elif sampwidth == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        ints = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        ints = np.where(ints & 0x800000, ints - 0x1000000, ints)
        samples = ints.astype(np.float64) / 8388608.0
    elif sampwidth == 4:
        samples = np.frombuffer(raw, dtype=np.int32).astype(np.float64) / 2147483648.0
    else:
        return {"ok": False, "error": f"Unsupported WAV sample width: {sampwidth * 8}-bit."}

    samples = samples.reshape(-1, n_ch)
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

    # 4-Band FFT Spectral Balance (mono mixdown, capped at 131,072 samples)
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
        "path": str(p),
        "sample_rate_hz": int(sr),
        "channels": int(n_ch),
        "bit_depth": int(sampwidth * 8),
        "duration_sec": round(n_frames / max(1, sr), 2),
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
