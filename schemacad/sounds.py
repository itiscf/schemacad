"""Suoni del livello Scuola elementare (SPEC §5.4).

- esplosione: una volta, quando c'è un cortocircuito;
- cicalino: tono continuo e morbido finché almeno un cicalino è acceso;
- campanello: "din" (nota acuta) quando arriva la corrente, "don" (grave) quando manca.

I suoni sono generati al primo uso (modulo wave, nessun file esterno) e salvati nella
cartella temporanea; la riproduzione usa QSoundEffect, che mescola più suoni insieme.
Lo stato logico (cicalino acceso, numero di esplosioni) è aggiornato anche quando i
suoni sono disattivati o l'audio non è disponibile, così i test possono verificarlo.
"""
import math
import os
import random
import struct
import tempfile
import wave

RATE = 22050

_enabled = True
_effects = {}          # nome -> QSoundEffect (creati al primo uso)
_failed = False        # audio non disponibile: si resta muti senza errori

buzzer_on = False      # stato logico del cicalino
explosions = 0         # numero di esplosioni richieste
chimes = []            # suoni del campanello richiesti, in ordine ("din" / "don")


def set_enabled(on):
    global _enabled
    _enabled = bool(on)
    if not _enabled:
        for e in _effects.values():
            e.stop()
    elif buzzer_on:
        _play("buzzer", loop=True)


def enabled():
    return _enabled


# ---------------------------------------------------------------------------
# Generazione dei suoni
# ---------------------------------------------------------------------------

def _buzzer_samples():
    """1 s di tono a 392 Hz (sol) con un leggero tremolo: si ripete senza scatti."""
    out = []
    for i in range(RATE):
        t = i / RATE
        tone = (math.sin(2 * math.pi * 392 * t) + 0.25 * math.sin(2 * math.pi * 784 * t)
                + 0.08 * math.sin(2 * math.pi * 1176 * t))
        trem = 0.80 + 0.20 * math.sin(2 * math.pi * 6 * t)
        out.append(0.22 * trem * tone / 1.33)
    return out


def _explosion_samples():
    """Botto: rumore filtrato che si spegne, più un tonfo grave che scende di tono."""
    rnd = random.Random(7)
    n = int(RATE * 1.6)
    out = []
    lp = 0.0
    phase = 0.0
    for i in range(n):
        t = i / RATE
        env = (1 - math.exp(-t / 0.004)) * math.exp(-t / 0.35)
        a = 0.08 + 0.55 * math.exp(-t / 0.12)          # filtro che si chiude: il botto diventa cupo
        lp += a * (rnd.uniform(-1, 1) - lp)
        crack = rnd.uniform(-1, 1) * math.exp(-t / 0.03)
        phase += 2 * math.pi * (35 + 60 * math.exp(-t / 0.15)) / RATE
        boom = math.sin(phase) * math.exp(-t / 0.45)
        out.append(env * (1.1 * lp + 0.35 * crack) + 0.75 * boom * (1 - math.exp(-t / 0.002)))
    peak = max(abs(x) for x in out) or 1.0
    return [0.9 * x / peak for x in out]


def _chime_samples(freq):
    """Nota di campana tubolare: parziali inarmoniche che si spengono a velocità diverse."""
    partials = ((1.0, 1.0, 1.6), (2.76, 0.45, 0.6), (5.40, 0.25, 0.3), (8.93, 0.12, 0.15))
    n = int(RATE * 1.8)
    out = []
    for i in range(n):
        t = i / RATE
        attack = 1 - math.exp(-t / 0.003)
        v = sum(a * math.exp(-t / d) * math.sin(2 * math.pi * freq * k * t)
                for k, a, d in partials)
        out.append(0.45 * attack * v)
    return out


def _write_wav(path, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767))
                               for s in samples))


_MAKERS = {"buzzer": _buzzer_samples, "explosion": _explosion_samples,
           "din": lambda: _chime_samples(659.25),     # mi
           "don": lambda: _chime_samples(523.25)}     # do
_VOLUME = {"buzzer": 0.45, "explosion": 0.9, "din": 0.35, "don": 0.35}


def sound_file(name):
    """Percorso del file WAV (generato se manca)."""
    d = os.path.join(tempfile.gettempdir(), "SchemaCAD_sounds_v2")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name + ".wav")
    if not os.path.exists(path):
        tmp = path + ".tmp%d" % os.getpid()
        _write_wav(tmp, _MAKERS[name]())
        os.replace(tmp, path)
    return path


# ---------------------------------------------------------------------------
# Riproduzione
# ---------------------------------------------------------------------------

def _effect(name):
    global _failed
    if _failed:
        return None
    e = _effects.get(name)
    if e is None:
        try:
            from PySide6.QtCore import QUrl
            from PySide6.QtMultimedia import QSoundEffect
            e = QSoundEffect()
            e.setSource(QUrl.fromLocalFile(sound_file(name)))
            e.setVolume(_VOLUME[name])
        except Exception:
            _failed = True
            return None
        _effects[name] = e
    return e


def _play(name, loop=False):
    if not _enabled:
        return
    e = _effect(name)
    if e is None:
        return
    e.setLoopCount(_infinite() if loop else 1)
    e.play()


def _infinite():
    from PySide6.QtMultimedia import QSoundEffect
    return QSoundEffect.Loop.Infinite.value


def preload():
    """Prepara i suoni prima della prova (evita il ritardo al primo suono)."""
    if _enabled:
        for name in _MAKERS:
            _effect(name)


def set_buzzer(on):
    global buzzer_on
    on = bool(on)
    if on == buzzer_on:
        return
    buzzer_on = on
    if on:
        _play("buzzer", loop=True)
    else:
        e = _effects.get("buzzer")
        if e is not None:
            e.stop()


def explosion():
    global explosions
    explosions += 1
    _play("explosion")


def chime(which):
    """Campanello: which = "din" oppure "don"."""
    chimes.append(which)
    _play(which)


def stop_all():
    set_buzzer(False)
    for e in _effects.values():
        e.stop()
