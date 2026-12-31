"""Audio synthesizer for 3D animated films.

Generates:
1. Narration WAV via `espeak-ng` (offline, zero API keys required) or `edge-tts` (optional online).
2. Procedural ambient/cinematic music bed using NumPy + soundfile.
3. Mixed final audio track trimmed/padded to the exact film duration.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf


SAMPLE_RATE = 44100


def generate_music_bed(duration_sec: float, mood: str = "ambient", volume: float = 0.2) -> np.ndarray:
    num_samples = max(1, int(duration_sec * SAMPLE_RATE))
    if mood == "none" or volume <= 0:
        return np.zeros(num_samples, dtype=np.float32)

    t = np.linspace(0.0, duration_sec, num_samples, endpoint=False)
    if mood == "cinematic":
        freqs = (110.0, 164.81, 220.0, 261.63)
    elif mood == "upbeat":
        freqs = (261.63, 329.63, 392.0, 523.25)
    else:  # ambient
        freqs = (130.81, 196.0, 246.94, 293.66)

    pad = np.zeros(num_samples, dtype=np.float64)
    for idx, f in enumerate(freqs):
        lfo = 0.7 + 0.3 * np.sin(2.0 * np.pi * (0.18 + idx * 0.05) * t)
        pad += (0.25 / (idx + 1)) * lfo * np.sin(2.0 * np.pi * f * t)

    # Smooth fade in/out
    fade_len = min(int(0.4 * SAMPLE_RATE), num_samples // 4)
    if fade_len > 0:
        pad[:fade_len] *= np.linspace(0.0, 1.0, fade_len)
        pad[-fade_len:] *= np.linspace(1.0, 0.0, fade_len)

    peak = np.max(np.abs(pad)) or 1.0
    pad = (pad / peak) * volume
    return pad.astype(np.float32)


def synthesize_narration_espeak(text: str, out_wav: Path, voice: str = "en") -> bool:
    if not text.strip():
        return False
    espeak = shutil.which("espeak-ng") or shutil.which("espeak")
    if not espeak:
        return False
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [espeak, "-v", voice, "-s", "150", "-w", str(out_wav), text]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return res.returncode == 0 and out_wav.exists()


def load_audio_mono(path: Path, target_sr: int = SAMPLE_RATE) -> np.ndarray:
    data, sr = sf.read(str(path), dtype="float32")
    if data.ndim > 1:
        data = np.mean(data, axis=1)
    if sr != target_sr and len(data) > 0:
        old_x = np.linspace(0.0, 1.0, len(data))
        new_len = max(1, int(len(data) * (target_sr / sr)))
        new_x = np.linspace(0.0, 1.0, new_len)
        data = np.interp(new_x, old_x, data).astype(np.float32)
    return data


def build_film_audio(
    out_wav: Path,
    duration_sec: float,
    narration: str | None = None,
    start_time_sec: float = 0.2,
    voice: str = "en",
    music_mood: str = "ambient",
    music_volume: float = 0.2,
) -> Path:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    num_samples = max(1, int(duration_sec * SAMPLE_RATE))
    mix = generate_music_bed(duration_sec, mood=music_mood, volume=music_volume)

    if narration:
        narr_wav = out_wav.parent / "narration_tmp.wav"
        ok = synthesize_narration_espeak(narration, narr_wav, voice=voice)
        if ok:
            voice_data = load_audio_mono(narr_wav, target_sr=SAMPLE_RATE)
            offset = max(0, int(start_time_sec * SAMPLE_RATE))
            end = min(num_samples, offset + len(voice_data))
            if end > offset:
                # Normalize voice slightly for clarity
                v_peak = np.max(np.abs(voice_data)) or 1.0
                voice_norm = (voice_data / v_peak) * 0.85
                mix[offset:end] += voice_norm[: end - offset]
            narr_wav.unlink(missing_ok=True)

    # Soft clip protection
    peak = np.max(np.abs(mix))
    if peak > 0.98:
        mix = mix * (0.98 / peak)

    sf.write(str(out_wav), mix, SAMPLE_RATE, subtype="PCM_16")
    return out_wav
