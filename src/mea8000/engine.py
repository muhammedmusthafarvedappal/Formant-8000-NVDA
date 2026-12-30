"""Philips / Signetics MEA 8000 voice synthesizer - chip emulation.

Ported from MAME's src/devices/sound/mea8000.cpp (BSD-3-Clause,
copyright-holders: Antoine Mine', 2006), which is itself a model of the
silicon: a sawtooth or noise source driving four cascaded second-order
resonators, all parameters interpolated linearly across each speech frame.

The chip has no memory of its own.  A host processor writes an initial
pitch byte and then four-byte frames; the chip interpolates between them.

Frame layout (Mullard development sample data, December 1981, fig. 4):

    byte 0   BW1[7:6]  BW2[5:4]  BW3[3:2]  BW4[1:0]
    byte 1   FM3[7:5]  FM2[4:0]
    byte 2   FM1[7:3]  AMPL[3:1]
    byte 3   AMPL[0]   FD[6:5]   PI[4:0]

FM4 is fixed at 3500 Hz.  PI index 16 selects the noise source instead of
the pitched sawtooth.
"""

import math
import random

#: internal sample rate: the chip's clock is 3.84 MHz, divided by 480.
F0 = 8000
#: internal fixed-point scale used by the reference implementation
QUANT = 512
#: the chip outputs 64 kHz, eight linearly interpolated samples per F0 sample
SUPERSAMPLING = 8
#: length of the noise generator table in the reference implementation
NOISE_LEN = 8192
#: coefficients are tabulated for every integer frequency up to this
TABLE_LEN = 3600

#: formant 1 frequency codes, Hz (32 values)
FM1_TABLE = (
    150, 162, 174, 188, 202, 217, 233, 250,
    267, 286, 305, 325, 346, 368, 391, 415,
    440, 466, 494, 523, 554, 587, 622, 659,
    698, 740, 784, 830, 880, 932, 988, 1047,
)
#: formant 2 frequency codes, Hz (32 values)
FM2_TABLE = (
    440, 466, 494, 523, 554, 587, 622, 659,
    698, 740, 784, 830, 880, 932, 988, 1047,
    1100, 1179, 1254, 1337, 1428, 1528, 1639, 1761,
    1897, 2047, 2214, 2400, 2609, 2842, 3105, 3400,
)
#: formant 3 frequency codes, Hz (8 values)
FM3_TABLE = (1179, 1337, 1528, 1761, 2047, 2400, 2842, 3400)
#: formant 4 is not programmable
FM4 = 3500
#: bandwidth codes, Hz (4 values, 2 bits each)
BW_TABLE = (726, 309, 125, 50)
#: amplitude codes, thousandths (16 values, 3 dB apart)
AMP_TABLE = (
    0, 8, 11, 16, 22, 31, 44, 62,
    88, 125, 177, 250, 354, 500, 707, 1000,
)
#: pitch increment codes, Hz per 8 ms; index 16 is the noise switch
PI_TABLE = (
    0, 1, 2, 3, 4, 5, 6, 7,
    8, 9, 10, 11, 12, 13, 14, 15,
    0,
    -15, -14, -13, -12, -11, -10, -9,
    -8, -7, -6, -5, -4, -3, -2, -1,
)
NOISE_CODE = 16

#: frame duration codes: 8, 16, 32, 64 ms
FD_MS = (8, 16, 32, 64)

# coefficient tables, exactly as the reference implementation builds them
_COS_TAB = tuple(2.0 * math.cos(2.0 * math.pi * i / F0) for i in range(TABLE_LEN))
_EXP_TAB = tuple(math.exp(-math.pi * i / F0) for i in range(TABLE_LEN))
_EXP2_TAB = tuple(math.exp(-2.0 * math.pi * i / F0) for i in range(TABLE_LEN))


def nearest(table, hz):
    """Index of the table entry closest to hz."""
    best = 0
    bestd = abs(table[0] - hz)
    for i in range(1, len(table)):
        d = abs(table[i] - hz)
        if d < bestd:
            best, bestd = i, d
    return best


def nearest_amp(level):
    """Amplitude code closest to a linear level in 0..1 (log spacing)."""
    best = 0
    bestd = 1e9
    for i, v in enumerate(AMP_TABLE):
        d = abs(v / 1000.0 - level)
        if d < bestd:
            best, bestd = i, d
    return best


def encode_frame(fd, f1, f2, f3, bw, amp, pitch_code=0, noise=False):
    """Pack one speech frame.

    fd: 0..3 (8, 16, 32 or 64 ms)
    f1, f2, f3: table indices for the three programmable formants
    bw: sequence of four bandwidth indices, formants 1..4
    amp: amplitude index 0..15
    pitch_code: 0..15 for a rising slope, 17..31 for a falling slope
    noise: use the noise source for this frame
    """
    if noise:
        pitch_code = NOISE_CODE
    b0 = ((bw[0] & 3) << 6) | ((bw[1] & 3) << 4) | ((bw[2] & 3) << 2) | (bw[3] & 3)
    b1 = ((f3 & 7) << 5) | (f2 & 0x1F)
    b2 = ((f1 & 0x1F) << 3) | ((amp >> 1) & 7)
    b3 = ((amp & 1) << 7) | ((fd & 3) << 5) | (pitch_code & 0x1F)
    return bytes((b0, b1, b2, b3))


def decode_frame(frame):
    """Unpack one speech frame into a dict of parameters."""
    b0, b1, b2, b3 = frame
    fd = (b3 >> 5) & 3
    pi_index = b3 & 0x1F
    amp_index = ((b2 & 7) << 1) | (b3 >> 7)
    return {
        "fd": fd,
        "duration_ms": FD_MS[fd],
        "noise": pi_index == NOISE_CODE,
        "pitch_rate": PI_TABLE[pi_index] << fd,  # Hz per frame
        "bw": (
            BW_TABLE[(b0 >> 6) & 3],
            BW_TABLE[(b0 >> 4) & 3],
            BW_TABLE[(b0 >> 2) & 3],
            BW_TABLE[b0 & 3],
        ),
        "f": (FM1_TABLE[(b2 >> 3) & 0x1F], FM2_TABLE[b1 & 0x1F], FM3_TABLE[(b1 >> 5) & 7], FM4),
        "amp": AMP_TABLE[amp_index],
        "amp_index": amp_index,
    }


class MEA8000(object):
    """Sample-level model of the chip, driven at frame level.

    ``render()`` takes an initial pitch and a sequence of four-byte frames
    and returns float samples at F0.  The frame handling follows the
    reference implementation, including the fade-in on the first frame and
    the single decaying repeat before the chip falls silent.
    """

    def __init__(self, seed=1):
        rng = random.Random(seed)
        self.noise_table = tuple(rng.uniform(-QUANT, QUANT) for _ in range(NOISE_LEN))

    def iter_samples(self, pitch_hz, frames, fade_out=True):
        """Yield the rendered signal frame by frame, as lists of floats."""
        frames = list(frames)
        if not frames:
            return

        noise_table = self.noise_table

        # --- initial pitch byte: the chip halves the written value ---
        pitch = 2 * int(round(pitch_hz / 2.0))
        last_pitch = pitch

        fo = [0.0, 0.0, 0.0, 0.0]
        flo = [0.0, 0.0, 0.0, 0.0]
        phi = 0.0

        d = decode_frame(frames[0])
        cur_f = list(d["f"])
        cur_bw = list(d["bw"])
        cur_amp = d["amp"] / 1000.0
        cur_pitch = last_pitch + d["pitch_rate"]
        noise = d["noise"]
        last_f = list(cur_f)
        last_bw = list(cur_bw)
        last_amp = 0.0  # the first frame fades in
        frames_left = frames[1:]

        while True:
            length = 64 << d["fd"]
            inv = 1.0 / length
            block = []
            append = block.append
            lf0, lf1, lf2, lf3 = last_f
            cf0, cf1, cf2, cf3 = cur_f
            lb0, lb1, lb2, lb3 = last_bw
            cb0, cb1, cb2, cb3 = cur_bw
            la = last_amp
            ca = cur_amp
            lpi = last_pitch
            cpi = cur_pitch
            nz = noise
            for pos in range(length):
                frac = pos * inv
                amp = la + (ca - la) * frac
                if amp != 0.0:
                    if nz:
                        phi += 1.0
                        src = noise_table[int(phi) % NOISE_LEN] / QUANT
                    else:
                        phi += lpi + (cpi - lpi) * frac
                        src = ((phi % F0) / (F0 * 0.5)) - 1.0
                    x = src * amp * 16.0
                else:
                    # amplitude 0: the source is silent but the resonators
                    # keep ringing out, as the chip's filters do
                    x = 0.0
                fmi = int(lf0 + (cf0 - lf0) * frac)
                bwi = int(lb0 + (cb0 - lb0) * frac)
                if fmi >= TABLE_LEN:
                    fmi = TABLE_LEN - 1
                if bwi >= TABLE_LEN:
                    bwi = TABLE_LEN - 1
                y = x + _COS_TAB[fmi] * _EXP_TAB[bwi] * fo[0] - _EXP2_TAB[bwi] * flo[0]
                flo[0] = fo[0]
                fo[0] = y
                x = y
                fmi = int(lf1 + (cf1 - lf1) * frac)
                bwi = int(lb1 + (cb1 - lb1) * frac)
                if fmi >= TABLE_LEN:
                    fmi = TABLE_LEN - 1
                if bwi >= TABLE_LEN:
                    bwi = TABLE_LEN - 1
                y = x + _COS_TAB[fmi] * _EXP_TAB[bwi] * fo[1] - _EXP2_TAB[bwi] * flo[1]
                flo[1] = fo[1]
                fo[1] = y
                x = y
                fmi = int(lf2 + (cf2 - lf2) * frac)
                bwi = int(lb2 + (cb2 - lb2) * frac)
                if fmi >= TABLE_LEN:
                    fmi = TABLE_LEN - 1
                if bwi >= TABLE_LEN:
                    bwi = TABLE_LEN - 1
                y = x + _COS_TAB[fmi] * _EXP_TAB[bwi] * fo[2] - _EXP2_TAB[bwi] * flo[2]
                flo[2] = fo[2]
                fo[2] = y
                x = y
                fmi = int(lf3 + (cf3 - lf3) * frac)
                bwi = int(lb3 + (cb3 - lb3) * frac)
                if fmi >= TABLE_LEN:
                    fmi = TABLE_LEN - 1
                if bwi >= TABLE_LEN:
                    bwi = TABLE_LEN - 1
                y = x + _COS_TAB[fmi] * _EXP_TAB[bwi] * fo[3] - _EXP2_TAB[bwi] * flo[3]
                flo[3] = fo[3]
                fo[3] = y
                x = y
                append(x)
            yield block

            # end of frame: shift current to last
            last_f = list(cur_f)
            last_bw = list(cur_bw)
            last_amp = cur_amp
            last_pitch = cur_pitch
            if frames_left:
                d = decode_frame(frames_left.pop(0))
                cur_f = list(d["f"])
                cur_bw = list(d["bw"])
                cur_amp = d["amp"] / 1000.0
                cur_pitch = last_pitch + d["pitch_rate"]
                noise = d["noise"]
            elif fade_out:
                # one repeat of the last frame, amplitude decaying to zero
                cur_amp = 0.0
                cur_pitch = last_pitch
                frames_left = None
                fade_out = False
            else:
                break

    def render(self, pitch_hz, frames, fade_out=True):
        """Render frames to a flat list of floats at F0 samples/second."""
        out = []
        for block in self.iter_samples(pitch_hz, frames, fade_out):
            out.extend(block)
        return out


class Resampler(object):
    """Streaming linear-interpolation resampler with a 4th-order low-pass.

    The chip itself interpolates its 8 kHz stream up to 64 kHz and leaves the
    rest to an external analogue filter; this stands in for that filter so the
    output can be played at a normal sound-card rate.
    """

    def __init__(self, src_rate=F0, dst_rate=22050, cutoff=3400.0):
        self.ratio = float(dst_rate) / src_rate
        self.prev = 0.0
        self.pos = 0.0  # position within the incoming block, in source samples
        self.stages = []
        for q in (0.54119610, 1.30656296):
            w0 = 2.0 * math.pi * cutoff / dst_rate
            alpha = math.sin(w0) / (2.0 * q)
            cw = math.cos(w0)
            b0 = (1.0 - cw) / 2.0
            b1 = 1.0 - cw
            b2 = b0
            a0 = 1.0 + alpha
            self.stages.append([b0 / a0, b1 / a0, b2 / a0, -2.0 * cw / a0,
                                (1.0 - alpha) / a0, 0.0, 0.0, 0.0, 0.0])

    def process(self, block):
        if not block:
            return []
        data = [self.prev] + list(block)
        self.prev = data[-1]
        n = len(data)
        out = []
        pos = self.pos
        while True:
            j = int(pos)
            if j >= n - 1:
                break
            frac = pos - j
            a = data[j]
            out.append(a + (data[j + 1] - a) * frac)
            pos += 1.0 / self.ratio
        self.pos = pos - (n - 1)
        if self.pos < 0:
            self.pos = 0.0
        for st in self.stages:
            b0, b1, b2, a1, a2, x1, x2, y1 = st[0], st[1], st[2], st[3], st[4], st[5], st[6], st[7]
            y2 = st[8]
            res = []
            for x in out:
                y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
                x2 = x1
                x1 = x
                y2 = y1
                y1 = y
                res.append(y)
            st[5], st[6], st[7], st[8] = x1, x2, y1, y2
            out = res
        return out


def to_pcm(samples, gain=1.0):
    """Convert floats to 16-bit little-endian mono PCM bytes.

    Peaks above 0.7 of full scale are bent rather than clipped, so the rare
    loud frame distorts gently instead of crackling.
    """
    import struct
    out = bytearray()
    pack = struct.pack
    for v in samples:
        x = v * gain
        if x > 0.7:
            x = 0.7 + 0.3 * math.tanh((x - 0.7) / 0.3)
        elif x < -0.7:
            x = -0.7 - 0.3 * math.tanh((-x - 0.7) / 0.3)
        out += pack("<h", int(x * 32767.0))
    return bytes(out)
