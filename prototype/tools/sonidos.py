"""Prepares the sounds of the test map: python3 prototype/tools/sonidos.py

- Field recordings of Bogotá (art/sound/originals, see CREDITS.md) become loops:
  one stretch each, its end blended into its start, all equally loud.
- Steps, doors, cars, bus, shutter, the infected, the weapons and the engines are
  cut out of real recordings (CC0).
- Only the wind and the far alarm are made here, with no samples.

Every loop file goes on for one second after its length, so that the player can
repeat it from inside and never plays the silence that mp3 adds at both ends.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "art/sound/originals"
OUT = ROOT / "prototype/public/sonido"
RATE = 44100
BLEND = 3.0
LOUDNESS = -24.0
rng = np.random.default_rng(23)

# file, start and end in seconds. Chosen from loudness and spectrum, not by ear.
STRETCHES = {
    "chapinero": ("444964_9220981.mp3", 40, 97),
    "plaza": ("152906_2773002.mp3", 10, 57),
    "voces": ("840234_5036757.mp3", 15, 75),
    "flores": ("840235_5036757.mp3", 3, 67),
}


# Steps: where each one starts, in seconds, how long it lasts and how to clean it.
# Chosen among those with no other noise near, and with a similar tone.
STEPS = {
    "street": ("272259.mp3", [2.285, 4.525, 6.85, 9.83, 11.195, 22.615, 27.285, 35.405], 0.34, ""),
    "inside": ("272259.mp3", [5.285, 7.615, 9.105, 11.935, 12.625, 14.095, 21.905, 34.795], 0.32, "lowpass=f=5200"),
    "wood": ("613723.mp3", [4.695, 7.485, 8.495, 9.455, 10.415, 11.385, 12.275, 14.985], 0.32, "afftdn=nr=20:nf=-52"),
    "metal": ("451864.mp3", [1.025, 4.455, 5.275, 6.075, 7.925, 11.855], 0.34, "afftdn=nr=14:nf=-48"),
}
# name: file, start, end, seconds of fade at its end, loudest peak
CUTS = {
    "puerta_abre_0": ("555815.mp3", 0.0, 1.38, 0.1, 0.55),
    "puerta_abre_1": ("555815.mp3", 1.88, 3.62, 0.1, 0.55),
    "puerta_abre_2": ("555815.mp3", 4.11, 5.02, 0.1, 0.55),
    "puerta_cierra_0": ("555815.mp3", 6.02, 6.78, 0.1, 0.7),
    "puerta_cierra_1": ("555815.mp3", 7.265, 7.95, 0.1, 0.7),
    "puerta_cierra_2": ("555815.mp3", 8.43, 9.34, 0.1, 0.7),
    "porton_abre": ("395753.mp3", 1.26, 2.72, 0.25, 0.6),
    "porton_cierra": ("395753.mp3", 4.46, 6.05, 0.4, 0.8),
    "mueble_abre": ("555815.mp3", 4.11, 4.46, 0.18, 0.4),
    "mueble_cierra": ("555815.mp3", 7.57, 7.95, 0.15, 0.5),
    "carro_abre": ("556689.mp3", 0.6, 1.4, 0.3, 0.6),
    "carro_cierra": ("556689.mp3", 3.04, 3.86, 0.3, 0.8),
    "bus_abre": ("379372.mp3", 0.08, 2.0, 0.2, 0.6),
    "bus_cierra": ("379374.mp3", 0.1, 1.92, 0.2, 0.6),
    "persiana_mueve": ("557377.mp3", 9.7, 12.2, 0.8, 0.55),
    "persiana": ("557377.mp3", 21.4, 23.5, 0.5, 0.5),
    "cae": ("272259.mp3", 42.635, 43.05, 0.2, 0.85),
    "salta": ("272259.mp3", 5.28, 5.68, 0.15, 0.4),
}

# The tower, Day 0, the hill and what is far away. `sonidos.py nuevos` makes only these.
LATER = {
    "cucu": ("371784.mp3", 0.0, 3.7, 0.2, 0.6),
    "timbre": ("514865.mp3", 0.0, 1.45, 0.4, 0.5),
    "risa_0": ("461790.mp3", 0.0, 1.15, 0.2, 0.5),
    "risa_1": ("461790.mp3", 2.3, 3.6, 0.3, 0.5),
    "tos": ("466874.mp3", 0.0, 1.2, 0.2, 0.6),
    "quejido": ("498703.mp3", 1.95, 3.4, 0.3, 0.5),
    "campana": ("207439.mp3", 40.0, 63.0, 6.0, 0.7),
    "vidrio": ("273647.mp3", 0.56, 1.4, 0.3, 0.8),
    "ladra_0": ("849570.mp3", 13.0, 15.7, 0.4, 0.5),
    "ladra_1": ("849570.mp3", 16.9, 19.1, 0.4, 0.5),
    "trueno": ("574386.mp3", 7.6, 22.0, 6.0, 0.8),
    "cruje_0": ("710043.mp3", 1.2, 2.8, 0.3, 0.5),
    "cruje_1": ("710043.mp3", 5.0, 6.8, 0.3, 0.5),
    "cruje_2": ("710043.mp3", 7.5, 9.3, 0.4, 0.5),
    "cruje_3": ("460505.mp3", 77.0, 81.0, 1.2, 0.5),
}
# Over and over: file, start, end, seconds in which its end turns into its beginning.
# cumbia, salsa and vallenato are custom Suno tracks placed directly in public/sonido/.
TUNES = {"estatica": ("717474.mp3", 0.1, 10.7, 1.5)}
HOLDS = {
    "ascensor": ("138268.mp3", 17.0, 38.0, 3),
    "silbido": ("202519.mp3", 8.0, 62.0, 3),
    "neon": ("454098.mp3", 10.0, 30.0, 3),
    "latido": ("152388.mp3", 3.0, 44.0, 1, "atempo=2,atempo=2,lowpass=f=420"),    # it was slowed down four times
}

# The infected, by what they do: file, start, end, seconds of fade, what cleans it.
HUM = "highpass=f=110,afftdn=nr=16:nf=-46"
CRIES = {
    "vaga": [("769200.mp3", 0.58, 1.3, 0.2, ""), ("769200.mp3", 16.8, 17.85, 0.25, ""), ("769200.mp3", 28.58, 30.05, 0.3, ""), ("847400.mp3", 5.12, 7.25, 0.4, HUM), ("847400.mp3", 14.44, 15.95, 0.3, HUM)],
    "sospecha": [("754438.mp3", 0.12, 0.96, 0.2, ""), ("880223.mp3", 0.03, 1.3, 0.3, HUM), ("880223.mp3", 2.1, 4.5, 0.6, HUM)],
    "persigue": [("769200.mp3", start, end, 0.15, "") for start, end in [(2.24, 3.85), (4.96, 6.5), (8.76, 10.25), (11.82, 13.28), (14.48, 15.65), (21.36, 22.98), (24.02, 25.12), (26.18, 27.56)]],
    "agarra": [("213509.mp3", 3.56, 5.34, 0.25, "highpass=f=90"), ("213509.mp3", 5.62, 7.76, 0.35, "highpass=f=90")],
    "empujado": [("769200.mp3", 18.86, 19.95, 0.25, "")],
    "cae": [("614064.mp3", 0.0, 1.0, 0.4, "")],
}

# Weapons: file, start, end, seconds of fade. A blow on a body is a slap with the
# weight of a fall under it, both recorded.
THUD = ("614064.mp3", 0.0, 0.42)
FIGHT = {
    "sarten": [("390000.mp3", start, start + 0.95, 0.5) for start in (0.25, 1.066, 1.467, 1.883, 2.334)] + [("184343.mp3", 0.0, 0.369, 0.1)],
    "golpe": [("540752.mp3", start, start + 0.3, 0.12) for start in (0.0, 0.995, 1.995, 2.995, 3.995, 7.995)],
    "aire": [("60013.mp3", 0.0, 0.42, 0.12)],
    "revolver": [("163456.mp3", 0.0, 0.46, 0.2)],
    "pistola": [("402789.mp3", 1.25, 2.5, 0.7)],
    "escopeta": [("148841.mp3", start, start + 1.5, 0.9) for start in (0.755, 6.143, 9.177)],
    "escopeta_doble": [("486055.mp3", 0.22, 3.2, 1.6)],
    "bombeo": [("370344.mp3", 0.04, 0.95, 0.15), ("370344.mp3", 1.5, 2.13, 0.1), ("370344.mp3", 7.42, 8.12, 0.12)],
    "cartucho": [("370344.mp3", 6.73, 6.93, 0.06), ("370344.mp3", 3.3, 3.52, 0.06)],
    "recarga": [("787669.mp3", 0.0, 0.856, 0.08)],
}


# Engines at a steady speed: file, start, end, and between which pitches (Hz) to look
# for their firing. The game plays them faster or slower and blends one into another.
MOTORS = {
    "moto_quieta": ("119455.mp3", 2.0, 9.0, 15, 23),
    "moto_media": ("450020.mp3", 21.5, 23.5, 28, 76),
    "moto_alta": ("450020.mp3", 24.2, 27.5, 52, 84),
    "carro_quieto": ("405322.mp3", 3.2, 10.2, 42, 57),
    "chica_media": ("574322.mp3", 18.25, 20.4, 26, 44),
    "camioneta_quieta": ("433866.mp3", 4.2, 6.2, 36, 58),
    "buseta_quieta": ("500193.mp3", 4.0, 10.2, 25, 36),
    "bus_quieto": ("418436.mp3", 0.4, 7.6, 25, 36),
}
# What a vehicle does once: file, start, end, seconds of fade, loudest point.
ROAD = {
    "moto_arranca": ("450020.mp3", 12.1, 13.55, 0.45, 0.6),
    "carro_arranca": ("405322.mp3", 0.1, 3.2, 0.5, 0.75),
    "carro_apaga": ("405322.mp3", 10.6, 12.0, 0.3, 0.5),
    "frena": ("536769.mp3", 0.13, 1.68, 0.3, 0.55),
    "choca": ("237375.mp3", 0.42, 3.2, 0.9, 0.95),
    "bocina": ("434878.mp3", 0.0, 0.62, 0.12, 0.8),
    "chica_arranca": ("574322.mp3", 11.3, 12.9, 0.4, 0.6),
    "diesel_arranca": ("500193.mp3", 0.8, 3.0, 0.6, 0.7),
    "diesel_apaga": ("500193.mp3", 15.9, 17.4, 0.4, 0.5),
    "bici_pedales": ("185633.mp3", 1.0, 5.0, 0.4, 0.6),
    "bici_pinon": ("494328.mp3", 3.0, 6.0, 0.6, 0.5),
}


def read(path: Path, start: float, end: float, wash: str = "anull") -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(end - start), "-i", str(path), "-af", wash, "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"],
        capture_output=True, check=True, stdin=subprocess.DEVNULL,
    ).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def write(name: str, sound: np.ndarray, quality: str) -> None:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", str(sound.shape[1]), "-ar", str(RATE), "-i", "-", "-c:a", "libmp3lame", "-b:a", quality, str(OUT / f"{name}.mp3")],
        input=sound.astype(np.float32).tobytes(), check=True,
    )


def loudness(sound: np.ndarray) -> float:
    said = subprocess.run(
        ["ffmpeg", "-nostats", "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-i", "-", "-af", "ebur128", "-f", "null", "-"],
        input=sound.astype(np.float32).tobytes(), capture_output=True, check=True,
    ).stderr.decode()
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", said)[-1])


def even(sound: np.ndarray) -> np.ndarray:
    louder = sound * 10 ** ((LOUDNESS - loudness(sound)) / 20)
    return np.tanh(louder / 0.85) * 0.85  # only touches the loudest peaks


def loop(sound: np.ndarray) -> np.ndarray:
    """Its last seconds turn into its first ones."""
    n = int(BLEND * RATE)
    share = np.linspace(0, np.pi / 2, n)[:, None]
    joined = sound[-n:] * np.cos(share) + sound[:n] * np.sin(share)
    return np.concatenate([sound[n:-n], joined])


def save_loop(name: str, sound: np.ndarray) -> float:
    write(name, np.concatenate([sound, sound[:RATE]]), "96k")
    return len(sound) / RATE


# --- made here ---

def time(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * RATE)) / RATE


def band(sound: np.ndarray, low: float, high: float) -> np.ndarray:
    """Keeps what lies between two pitches, with soft edges."""
    pitch = np.fft.rfftfreq(len(sound), 1 / RATE)
    keep = 1 / (1 + (low / np.maximum(pitch, 1e-3)) ** 4) / (1 + (pitch / high) ** 4)
    return np.fft.irfft(np.fft.rfft(sound) * keep, len(sound))


def noise(t: np.ndarray, low: float, high: float) -> np.ndarray:
    made = band(rng.standard_normal(len(t)), low, high)
    return made / np.abs(made).max()


def single(file: str, start: float, end: float, clean: str = "", low: int = 55) -> np.ndarray:
    """One noise out of a recording, without the rumble below it."""
    wash = f"highpass=f={low},highpass=f={low}" + (f",{clean}" if clean else "")
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(SOURCE / file), "-af", wash, "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"],
        capture_output=True, check=True, stdin=subprocess.DEVNULL,
    ).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)[int(start * RATE) : int(end * RATE)]


def ends(sound: np.ndarray, fade: float) -> np.ndarray:
    into, out = int(0.003 * RATE), int(fade * RATE)
    sound = sound.copy()
    sound[:into] *= np.linspace(0, 1, into)
    sound[-out:] *= np.cos(np.linspace(0, np.pi / 2, out)) ** 2
    return sound


def steps(floor: str) -> int:
    """All the steps of a floor, equally strong, so that none stands out."""
    file, starts, long, clean = STEPS[floor]
    for i, start in enumerate(starts):
        foot = ends(single(file, start, start + long, clean), long * 0.6)
        body = band(foot, 90, 6500)[: int(0.14 * RATE)]
        foot *= 0.13 / np.sqrt((body**2).mean())
        write(f"paso_{floor}_{i}", (np.tanh(foot / 0.8) * 0.8)[:, None], "96k")
    return len(starts)


def cries() -> dict[str, int]:
    """Every voice equally strong: how far away it is does the rest."""
    for name, voices in CRIES.items():
        for i, (file, start, end, fade, clean) in enumerate(voices):
            voice = ends(single(file, start, end, clean), fade)
            n = int(0.05 * RATE)
            parts = np.sort((voice[: len(voice) // n * n].reshape(-1, n) ** 2).mean(1))[::-1]
            voice *= 0.16 / np.sqrt(parts[: max(4, len(parts) // 3)].mean())
            write(f"infectado_{name}_{i}", (np.tanh(voice / 0.85) * 0.85)[:, None], "96k")
    return {name: len(voices) for name, voices in CRIES.items()}


def fight() -> dict[str, int]:
    """The noise of each weapon, as loud as it goes: the game sets the levels."""
    under = band(single(*THUD), 40, 420)
    for name, noises in FIGHT.items():
        for i, (file, start, end, fade) in enumerate(noises):
            sound = ends(single(file, start, end), fade)
            sound /= np.abs(sound).max()
            if name == "golpe":
                sound = np.pad(sound * 0.6, (0, max(0, len(under) - len(sound))))
                sound[: len(under)] += ends(under / np.abs(under).max(), 0.15)[: len(sound)]
            # A shot is a very short peak: bending it lets the rest be heard.
            sound = np.tanh(sound / np.abs(sound).max() * 1.8) / np.tanh(1.8) * 0.92
            write(f"arma_{name}_{i}", sound[:, None], "96k")
    return {name: len(noises) for name, noises in FIGHT.items()}


def firing(sound: np.ndarray, low: float, high: float) -> np.ndarray:
    """The pitch of an engine ten times a second: where its harmonics line up,
    followed without jumps."""
    long, hop, size = int(0.3 * RATE), int(0.1 * RATE), 1 << 18
    grid = np.geomspace(low, high, 240)
    pitch = np.fft.rfftfreq(size, 1 / RATE)
    keep = pitch < 1200
    rows = []
    for at in range(0, len(sound) - long, hop):
        line = np.log(np.abs(np.fft.rfft(sound[at : at + long] * np.hanning(long), size))[keep] + 1e-4)
        rows.append(sum(np.interp(grid * h, pitch[keep], line) / np.sqrt(h) for h in range(1, 9)))
    best, came = rows[0], []
    step = 0.06 * np.abs(np.arange(len(grid))[:, None] - np.arange(len(grid)))
    for row in rows[1:]:
        ways = best[None, :] - step
        came.append(ways.argmax(1))
        best = row + ways.max(1)
    way = [int(best.argmax())]
    for back in reversed(came):
        way.append(int(back[way[-1]]))
    return grid[way[::-1]]


def motor(name: str) -> dict[str, float]:
    """A stretch of engine brought to one pitch, whose end runs into its start."""
    file, start, end, low, high = MOTORS[name]
    sound = single(file, start, end, "", 26)
    found = firing(sound, low, high)
    smooth = np.convolve(np.pad(found, 2, "edge"), np.ones(5) / 5, "valid")
    curve = np.interp(np.arange(len(sound)) / RATE, 0.15 + 0.1 * np.arange(len(smooth)), smooth)
    even_pitch = float(np.exp(np.log(curve).mean()))
    turns = np.concatenate([[0], np.cumsum(curve / even_pitch)[:-1]])
    sound = np.interp(np.arange(int(turns[-1])), turns, sound)
    # The same strength all along, slowly, so that the beat of the engine stays.
    n = int(0.25 * RATE)
    strength = np.sqrt(np.convolve(np.pad(sound**2, n, "reflect"), np.ones(2 * n + 1) / (2 * n + 1), "valid"))
    sound = sound / strength * 0.17
    # The end falls on its start where both beat together.
    blend = int(0.35 * RATE)
    head = sound[:blend]
    reach = int(2.5 * RATE / even_pitch)
    ends_at = [len(sound) - k for k in range(reach)]
    alike = [float((head * sound[e - blend : e]).sum()) for e in ends_at]
    end_at = ends_at[int(np.argmax(alike))]
    share = np.linspace(0, 1, blend)
    joined = sound[end_at - blend : end_at] * np.sqrt(1 - share) + head * np.sqrt(share)
    sound = np.concatenate([joined, sound[blend : end_at - blend]])
    sound = np.tanh(sound / 0.9) * 0.9
    write(name, np.concatenate([sound, sound[:RATE]])[:, None], "112k")
    print(f"  {name}: {found.min():.0f} to {found.max():.0f} Hz brought to {even_pitch:.1f}, {len(sound) / RATE:.2f} s, joins {max(alike) / (head**2).sum():.2f}")
    return {"seconds": round(len(sound) / RATE, 4), "pitch": round(even_pitch, 2)}


def shot(name: str, sound: np.ndarray, peak: float) -> None:
    n = int(0.004 * RATE)
    sound = sound - sound.mean()
    sound[:n] *= np.linspace(0, 1, n)
    sound[-n * 4 :] *= np.linspace(1, 0, n * 4)
    write(name, (sound / np.abs(sound).max() * peak)[:, None], "96k")


def room(sound: np.ndarray, seconds: float, share: float) -> np.ndarray:
    """What comes back from far walls."""
    n = int(seconds * RATE)
    tail = rng.standard_normal(n) * np.exp(-np.arange(n) / RATE / (seconds / 5))
    size = len(sound) + n
    wet = np.fft.irfft(np.fft.rfft(sound, size) * np.fft.rfft(tail, size), size)
    dry = np.concatenate([sound, np.zeros(n)])
    return dry * (1 - share) + wet / np.abs(wet).max() * np.abs(sound).max() * share


def wind(seconds: float) -> np.ndarray:
    """Three layers of noise that swell on their own. Everything in it repeats
    exactly after `seconds`, so the loop has no seam."""
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    def swell(low: float, power: float) -> np.ndarray:
        wave = sum(np.sin(2 * np.pi * k * t / seconds + rng.uniform(0, 6.28)) / k ** 0.6 for k in range(1, 8))
        wave = (wave - wave.min()) / (wave.max() - wave.min())
        return low + (1 - low) * wave ** power
    sides = []
    gust, whistle = swell(0.25, 1.6), swell(0, 3.5)
    for _ in range(2):
        deep = noise(t, 60, 230) * (0.55 + 0.45 * gust)
        body = noise(t, 240, 760) * gust * 0.6
        air = noise(t, 1500, 5200) * gust ** 2 * 0.1
        eaves = noise(t, 640, 760) * whistle * 0.3
        sides.append(deep + body + air + eaves)
    return np.stack(sides, 1)


def alarm() -> np.ndarray:
    """A car alarm several blocks away: only its middle tones arrive."""
    t = time(7)
    pitch = np.where((t % 1.4) < 0.7, 640 + 520 * ((t % 0.7) / 0.7), np.where((t % 0.24) < 0.12, 960, 760))
    tone = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(pitch) / RATE)) * np.minimum(1, np.minimum(t / 0.6, (7 - t) / 0.9))
    return room(band(tone, 420, 1250), 2.6, 0.72)


def again(name: str, file: str, start: float, end: float, blend: float, wash: str = "anull") -> float:
    """A loop as loud as the others."""
    global BLEND
    sound, BLEND = read(SOURCE / file, start, end, wash), blend or BLEND
    made = save_loop(name, even(loop(sound) if blend else sound))
    BLEND = 3.0
    return round(made, 4)


def later() -> dict[str, dict[str, float]]:
    for name, (file, start, end, fade, peak) in LATER.items():
        shot(name, ends(single(file, start, end, "afftdn=nr=18:nf=-46" if name.startswith("risa") else ""), fade), peak)
    return {"tunes": {name: again(f"radio_{name}", *what) for name, what in TUNES.items()}, "holds": {name: again(name, *what) for name, what in HOLDS.items()}}


def main() -> None:
    if sys.argv[1:] == ["nuevos"]:
        kept = json.loads((OUT / "loops.json").read_text())
        (OUT / "loops.json").write_text(json.dumps(kept | later()))
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.mp3"):
        old.unlink()
    loops = {name: save_loop(name, even(loop(read(SOURCE / file, start, end)))) for name, (file, start, end) in STRETCHES.items()}
    loops["viento"] = save_loop("viento", even(wind(40)))
    counts = {floor: steps(floor) for floor in STEPS}
    for name, (file, start, end, fade, peak) in CUTS.items():
        sound = ends(single(file, start, end), fade)
        write(name, (sound / np.abs(sound).max() * peak)[:, None], "96k")
    for name, (file, start, end, fade, peak) in ROAD.items():
        sound = ends(single(file, start, end, "", 35), fade)
        write(name, (sound / np.abs(sound).max() * peak)[:, None], "96k")
    shot("alarma", alarm(), 0.5)
    (OUT / "loops.json").write_text(json.dumps({name: round(seconds, 4) for name, seconds in loops.items()} | {"steps": counts, "cries": cries(), "fight": fight(), "motors": {name: motor(name) for name in MOTORS}} | later()))
    size = sum(file.stat().st_size for file in OUT.glob("*.mp3"))
    print(loops, f"{len(list(OUT.glob('*.mp3')))} files, {size / 1e6:.1f} MB")


main()
