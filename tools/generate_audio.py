"""Generates ALL game audio from scratch (original sounds, no licence issues).

    python tools/generate_audio.py

Writes:
    assets/sounds/<name>.wav     8 short sound effects
    assets/music/menu.ogg        calm looping menu track
    assets/music/theme.ogg       tense-but-light looping gameplay track

Needs numpy (pip install numpy). Music is encoded to OGG with ffmpeg if it is
installed; otherwise WAV files are written instead (bigger, but they work the same).

You do NOT need to run this to play the game: the generated files are committed.
Run it only if you want to change the sounds. Every number below is easy to tweak:
change it, run the script, listen, repeat.
"""
import os
import shutil
import subprocess
import tempfile
import wave

import numpy as np

SR = 44100
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOUND_DIR = os.path.join(ROOT, "assets", "sounds")
MUSIC_DIR = os.path.join(ROOT, "assets", "music")


# --------------------------------------------------------------------------- helpers
def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tt(n):
    return np.arange(n) / SR


def fade(sig, a=0.004, r=0.012):
    """Tiny fade in/out so sounds never click."""
    sig = sig.copy()
    na, nr = int(a * SR), int(r * SR)
    if na:
        sig[:na] *= np.linspace(0, 1, na)
    if nr:
        sig[-nr:] *= np.linspace(1, 0, nr)
    return sig


def normalize(sig, peak=0.8):
    return sig * (peak / max(float(np.max(np.abs(sig))), 1e-9))


def lowpass(x, k):
    """Cheap low-pass filter (moving average of k samples)."""
    return np.convolve(x, np.ones(k) / k, mode="same")


def save_wav(path, sig):
    data = (np.clip(sig, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def reverb(buf, wet=0.3, seconds=1.8, seed=7):
    """Circular reverb (keeps loops seamless): convolve with a decaying noise burst."""
    n = len(buf)
    rng = np.random.default_rng(seed)
    n_ir = min(int(seconds * 2 * SR), n)
    t = np.arange(n_ir) / SR
    ir = rng.standard_normal(n_ir) * np.exp(-t * (6.9 / seconds))
    ir = lowpass(ir, 6)
    ir /= np.sqrt(np.sum(ir ** 2))
    rev = np.fft.irfft(np.fft.rfft(buf) * np.fft.rfft(ir, n), n)
    return buf * (1 - wet * 0.5) + rev * wet


# --------------------------------------------------------------------------- voices
def pluck(freq, dur, vel=1.0, bright=1.0):
    n = int(dur * SR)
    t = tt(n)
    out = np.zeros(n)
    for k in range(1, 9):
        if freq * k > 9000:
            break
        out += (1.0 / k ** 1.4) * np.exp(-t * (3.0 + 2.5 * k * bright)) * np.sin(2 * np.pi * freq * k * t)
    out *= 1 - np.exp(-t * 600)                      # soft attack
    return fade(out * vel)


def bass(freq, dur, vel=1.0):
    n = int(dur * SR)
    t = tt(n)
    out = (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t)) * np.exp(-t * 4.5)
    out *= 1 - np.exp(-t * 400)
    return fade(out * vel)


def pad(freq, dur, vel=1.0, attack=1.3, release=1.6):
    n = int(dur * SR)
    t = tt(n)
    sig = np.zeros(n)
    for detune in (-0.0035, 0.0, 0.0035):
        sig += np.sin(2 * np.pi * freq * (1 + detune) * t)
    sig += 0.35 * np.sin(2 * np.pi * freq * 2 * t)
    env = np.clip(np.minimum(t / attack, (dur - t) / release), 0, 1)
    return sig * env * vel / 3.5


def thud(vel=1.0, dur=0.3):
    n = int(dur * SR)
    t = tt(n)
    phase = 2 * np.pi * (45 * t + 45 * (1 - np.exp(-20 * t)) / 20)
    return fade(np.sin(phase) * np.exp(-t * 14) * vel, a=0.002)


def tick(vel=1.0, seed=3):
    n = int(0.05 * SR)
    t = tt(n)
    noise = np.random.default_rng(seed).standard_normal(n)
    return fade(np.diff(noise, prepend=0) * np.exp(-t * 90) * vel, a=0.0005, r=0.005)


def bell(freq, dur, vel=1.0):
    n = int(dur * SR)
    t = tt(n)
    out = np.zeros(n)
    for ratio, amp, decay in ((1, 1.0, 5), (2.0, 0.5, 7), (2.76, 0.35, 9), (5.4, 0.15, 14)):
        out += amp * np.exp(-t * decay) * np.sin(2 * np.pi * freq * ratio * t)
    return fade(out * vel, a=0.001)


class Track:
    """A looping piece of music laid out in beats."""

    def __init__(self, bars, bpm, tail=3.5):
        self.beat = 60.0 / bpm
        self.n = int(round(bars * 4 * self.beat * SR))
        self.tail = int(tail * SR)
        self.buf = np.zeros(self.n + self.tail)

    def add(self, sig, beat_pos, gain=1.0):
        start = int(round(beat_pos * self.beat * SR))
        end = min(start + len(sig), len(self.buf))
        if end > start:
            self.buf[start:end] += sig[: end - start] * gain

    def render(self):
        """Fold the tail back onto the start so the loop has no gap."""
        buf = self.buf.copy()
        buf[: self.tail] += buf[self.n:]
        return buf[: self.n]


# --------------------------------------------------------------------------- music
# Scale: D phrygian dominant (D Eb F# G A Bb C), warm and a little desert-like.
CHORDS = {
    "D": [50, 57, 66],        # D3 A3 F#4
    "Eb": [51, 58, 67],       # Eb3 Bb3 G4
    "C": [48, 55, 63],        # C3 G3 Eb4
    "G": [55, 62, 70],        # G3 D4 Bb4
    "Bb": [58, 62, 69],       # Bb3 D4 A4
}

MOTIF_A = [  # (beat in bar, midi note, length in beats)
    [(0, 81, 1.5), (2, 79, 1), (3, 78, 1)],
    [(0, 75, 2), (3, 74, 1)],
    [(0, 75, 1.5), (2, 78, 1), (3, 79, 1)],
    [(0, 78, 2), (2.5, 74, 1.5)],
]
MOTIF_B = [
    [(0, 79, 1.5), (2, 81, 1), (3, 82, 1)],
    [(0, 81, 2), (2, 79, 1), (3, 78, 1)],
    [(0, 75, 1), (1, 78, 1), (2, 79, 2)],
    [(0, 74, 3)],
]


def make_theme():
    """Gameplay music: soft heartbeat, plucked bass, a pad and a sparse melody. About 46 s."""
    bars, bpm = 16, 84
    tr = Track(bars, bpm)
    roots = [38, 38, 39, 38, 38, 38, 36, 38, 43, 43, 39, 38, 34, 34, 39, 38]
    for bar, root in enumerate(roots):
        b = bar * 4
        for beat, vel, length in ((0, 0.9, 1.5), (1.5, 0.45, 1.0), (2.5, 0.6, 1.0)):
            tr.add(bass(midi(root), length * tr.beat, 1.0), b + beat, vel * 0.55)
        tr.add(thud(1.0), b, 0.30)
        tr.add(thud(1.0), b + 2, 0.16)
        for beat in (0.5, 1.5, 2.5, 3.5):
            tr.add(tick(1.0, seed=bar * 8 + int(beat * 2)), b + beat, 0.07)
    for pair, name in enumerate(["D", "Eb", "D", "C", "G", "Eb", "Bb", "Eb"]):
        for note in CHORDS[name]:
            tr.add(pad(midi(note), 8 * tr.beat + 1.6, 1.0), pair * 8, 0.16)
    sections = [(MOTIF_A, 0, 0.30), (MOTIF_B, 0, 0.30), (MOTIF_A, -12, 0.26), (MOTIF_B, 0, 0.30)]
    for s, (motif, shift, vel) in enumerate(sections):
        for bar_in, notes in enumerate(motif):
            for beat, note, length in notes:
                tr.add(pluck(midi(note + shift), length * tr.beat + 0.8, 1.0), (s * 4 + bar_in) * 4 + beat, vel)
    return normalize(reverb(tr.render(), wet=0.32, seconds=1.8), 0.8)


def make_menu():
    """Menu music: slow harp arpeggios over a warm pad, no drums. About 45 s."""
    bars, bpm = 12, 64
    tr = Track(bars, bpm, tail=4.0)
    prog = ["D", "Eb", "D", "C", "G", "Eb"]
    bell_notes = [81, 79, 78, 75, 79, 74]
    pattern = [0, 1, 2, 3, 2, 1, 2, 1]                 # eight eighth-notes per bar
    for pair, name in enumerate(prog):
        chord = CHORDS[name] + [CHORDS[name][0] + 12]
        for note in CHORDS[name]:
            tr.add(pad(midi(note), 8 * tr.beat + 2.0, 1.0, attack=1.8, release=2.0), pair * 8, 0.2)
        tr.add(pad(midi(CHORDS[name][0] - 12), 8 * tr.beat + 2.0, 1.0, attack=1.8, release=2.0), pair * 8, 0.18)
        for bar_in in range(2):
            for i, idx in enumerate(pattern):
                tr.add(pluck(midi(chord[idx] + 12), 1.6, 1.0, bright=0.6), (pair * 2 + bar_in) * 4 + i * 0.5, 0.17)
        tr.add(bell(midi(bell_notes[pair]), 4.0, 1.0), pair * 8 + 0.0, 0.16)
    return normalize(reverb(tr.render(), wet=0.4, seconds=2.4, seed=11), 0.8)


# --------------------------------------------------------------------------- sound effects
def sfx_click():
    t = tt(int(0.07 * SR))
    return fade(np.sin(2 * np.pi * 1300 * t) * np.exp(-t * 70) + 0.5 * np.sin(2 * np.pi * 2600 * t) * np.exp(-t * 120))


def sfx_pickup():
    out = np.zeros(int(0.7 * SR))
    for start, freq in ((0.0, 1319), (0.08, 1760)):
        b = bell(freq, 0.6, 1.0)
        i = int(start * SR)
        out[i:i + len(b)] += b[: len(out) - i]
    return out


def sfx_alert():
    """Rising tone: the guard is getting suspicious."""
    dur = 0.3
    t = tt(int(dur * SR))
    freq = 420 + (880 - 420) * (t / dur) ** 1.5
    phase = 2 * np.pi * np.cumsum(freq) / SR
    tri = (2 / np.pi) * np.arcsin(np.sin(phase))
    return tri * np.minimum(1, t / 0.02) * np.minimum(1, (dur - t) / 0.07)


def sfx_spotted():
    """Sharp two-note stab (a minor second apart): you have been spotted!"""
    t = tt(int(0.45 * SR))
    out = np.zeros(len(t))
    for freq in (440, 466):
        for k in range(1, 7):
            out += np.sin(2 * np.pi * freq * k * t) / k
    return fade(out * np.exp(-t * 7), a=0.003)


def sfx_caught():
    """Falling tone plus a thud."""
    dur = 0.8
    t = tt(int(dur * SR))
    freq = 520 - (520 - 170) * (t / dur) ** 0.7
    phase = 2 * np.pi * np.cumsum(freq) / SR
    tone = (np.sin(phase) + 0.4 * np.sin(2 * phase)) * np.exp(-t * 2.2)
    out = tone * 0.8
    th = thud(1.4, 0.4)
    out[: len(th)] += th
    return fade(out, r=0.05)


def sfx_complete():
    """Little fanfare: C E G C then a held chord."""
    out = np.zeros(int(2.0 * SR))
    for start, note in ((0.0, 72), (0.13, 76), (0.26, 79), (0.39, 84)):
        b = bell(midi(note), 1.2, 1.0)
        i = int(start * SR)
        out[i:i + len(b)] += b[: len(out) - i] * 0.7
    for note in (72, 76, 79, 84):
        p = pluck(midi(note), 1.5, 1.0, bright=0.5)
        i = int(0.55 * SR)
        out[i:i + len(p)] += p[: len(out) - i] * 0.35
    return fade(out, r=0.1)


def sfx_door():
    """Heavy stone door: grinding noise and a thud."""
    rng = np.random.default_rng(5)
    n = int(0.8 * SR)
    t = tt(n)
    grind = lowpass(rng.standard_normal(n), 48) * (0.6 + 0.4 * np.sin(2 * np.pi * 17 * t))
    grind *= np.minimum(1, t / 0.05) * np.exp(-np.maximum(0, t - 0.35) * 5)
    grind /= max(np.max(np.abs(grind)), 1e-9)
    out = grind * 0.7
    th = thud(1.2, 0.35)
    i = int(0.45 * SR)
    out[i:i + len(th)] += th[: n - i]
    return fade(out, r=0.05)


def sfx_hide():
    """Soft whoosh."""
    rng = np.random.default_rng(9)
    n = int(0.25 * SR)
    t = tt(n)
    return fade(lowpass(rng.standard_normal(n), 30) * np.sin(np.pi * t / 0.25) ** 1.5)


SFX = {                      # name: (function, loudness 0..1)
    "click": (sfx_click, 0.45),
    "pickup": (sfx_pickup, 0.70),
    "alert": (sfx_alert, 0.55),
    "spotted": (sfx_spotted, 0.80),
    "caught": (sfx_caught, 0.85),
    "complete": (sfx_complete, 0.80),
    "door": (sfx_door, 0.75),
    "hide": (sfx_hide, 0.45),
}


# --------------------------------------------------------------------------- main
def write_music(name, sig):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        save_wav(os.path.join(MUSIC_DIR, name + ".wav"), sig)
        print(f"  {name}.wav  (ffmpeg not found, wrote WAV)")
        return
    out_path = os.path.join(MUSIC_DIR, name + ".ogg")
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = os.path.join(tmp, name + ".wav")
        save_wav(wav_path, sig)
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", wav_path, "-c:a", "libvorbis", "-q:a", "4", out_path],
                       check=True)
    for ext in (".wav",):                    # a stale WAV would be picked up first; remove it
        stale = os.path.join(MUSIC_DIR, name + ext)
        if os.path.exists(stale):
            os.remove(stale)
    print(f"  {name}.ogg  ({len(sig) / SR:.1f} s, {os.path.getsize(out_path) // 1024} KB)")


def main():
    os.makedirs(SOUND_DIR, exist_ok=True)
    os.makedirs(MUSIC_DIR, exist_ok=True)
    print("Sound effects:")
    for name, (fn, level) in SFX.items():
        sig = normalize(fn(), level)
        save_wav(os.path.join(SOUND_DIR, name + ".wav"), sig)
        print(f"  {name}.wav  ({len(sig) / SR:.2f} s)")
    print("Music:")
    write_music("menu", make_menu())
    write_music("theme", make_theme())
    print("Done.")


if __name__ == "__main__":
    main()
