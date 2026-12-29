"""Original, sample-free wind, equipment and cloth effects for SH030.

Run with Python + NumPy. Frame numbers are 1-based at 24 fps. There is no
score or dialogue. Keep the uncompressed effect track independent of Blender.
"""

import wave
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'audio/sh030_listen_fx.wav'
RATE = 48000
N = RATE * 5
RNG = np.random.default_rng(7053)
bus = np.zeros((N, 2))


def at(frame):
    return (frame - 1) / 24


def band(t, low, high):
    """Smooth high-/low-pass slopes in the frequency domain."""
    n = len(t) + RATE // 5
    spec = np.fft.rfft(RNG.normal(size=n))
    freq = np.fft.rfftfreq(n, 1/RATE)
    shape = 1 / np.sqrt((1 + (low/np.maximum(.1, freq))**6) * (1 + (freq/high)**8))
    x = np.fft.irfft(shape * spec, n=n)[:len(t)]
    return x / max(np.std(x), 1e-8)


def emit(start, samples, pan, gain, room=0.):
    def add(offset, scale, side):
        pos = round((start + offset)*RATE)
        if pos >= N:
            return
        v = samples[:N-pos]*gain*scale
        bus[pos:pos+len(v)] += v[:, None]*np.sqrt([.5-.5*side, .5+.5*side])
    add(0, 1, pan)
    if room:
        # A few short deck reflections, then a soft, wide valley return.
        for delay, weight, side in [(.029,.24,-pan),(.057,.12,pan),(.109,.13,-.78),
                                   (.218,.105,.6),(.262,.073,-.33),(.405,.045,-.6)]:
            add(delay, room * weight, side)


def clock(seconds):
    return np.arange(round(seconds*RATE)) / RATE


def fade(t, attack, release):
    return np.minimum(t/attack, 1.) * np.minimum((t[-1]-t)/release, 1.)


def air():
    t = clock(5)
    # Correlated low end; lighter streams diverge around the listener.
    gust = .65 + .13*np.sin(4*t) + .62*np.exp(-((t-at(88))/.76)**2)
    deflection = 1-.39*np.exp(-((t-at(66))/.49)**2)
    emit(0, (.84*band(t, 38, 112) + .34*band(t, 120, 420))*gust*deflection, 0, .057)
    for side in (-1, 1):
        bright = band(t, 475, 1850) * (.28+.13*np.sin(3*t+side))
        whistle = band(t, 400, 530)*np.exp(-((t-at(95)+side*.32)/.5)**2)
        stream = .65*band(t, 135, 340) + bright + .13*whistle
        emit(0, stream * gust * deflection, side*.91, .023)
    # Off-screen motor, slight non-periodic drift in the turbine speed.
    phase = 2*np.pi*np.cumsum(49.7 + .28*np.sin(t*2.7) + .03*band(t, 1, 19))/RATE
    motor = np.sin(phase) + .71*np.sin(2*phase+.3) + .28*np.sin(4*phase-.6)
    emit(0, motor * (1.3-.1*np.cos(t*3)), -.35, .016)


def relay(start, side, level):
    t = clock(.22)
    a = 1-np.exp(-t/.00065)
    snap = band(t, 820, 6300)*np.exp(-t/.0054)
    body = np.sin(2*np.pi*271*t+1.6*(1-np.exp(-t*250)))*np.exp(-t/.014)
    spring = (np.sin(2*np.pi*1647*t)+.19*np.sin(2*np.pi*2384*t))*np.exp(-t/.022)
    emit(start, a*(snap*.61 + body + spring*.28), side, level, .58)


def carrier(start, side, gain, length, f1, f2):
    t = clock(length)
    # Short searching chirp with a noisy edge; no sampled transceiver audio.
    hz = f2+(f1-f2)*np.exp(-t*37) + 3*band(t,15,80)
    p = 2*np.pi*np.cumsum(hz)/RATE
    burst = np.sin(p)+.12*np.sin(p*2.03)+.18*band(t, 1300, 4350)
    emit(start, burst * fade(t,.006,length*.38)*np.exp(-2.2*t), side, gain, 1.)


def cloth():
    for frame, length, level in [(31,.41,.013), (37,.49,.032), (46,.33,.025),
                                  (51,.25,.016), (76,.49,.012), (83,.56,.017)]:
        t = clock(length)
        texture = np.clip(.7 + band(t,17,68)*.22, 0, 1.3)
        cloth_noise = band(t, 255, 1040)*.81 + band(t, 1050, 5600)*.46
        envelope = np.sin(np.pi*t/length)**1.85
        emit(at(frame),cloth_noise*texture*envelope,.55,level)


def mix():
    air()
    cloth()
    relay(at(9), -.55, .094)
    carrier(at(11), -.53, .096, .135, 890, 1580)
    carrier(at(20), -.45, .053, .088, 944, 1575)
    relay(at(56), .42, .16)
    relay(at(56)+.034, .37, .064)
    t = clock(.63)
    squelch = band(t, 420, 3560)*(.36+.22*np.sin(113*t)+.16*band(t, 12, 72))
    emit(at(56)+.052, squelch*fade(t,.009,.32), .34, .065)
    carrier(at(60), .38, .069, .174, 1690, 1095)
    # Wind catches the steel array as she finds it, with a long metallic decay.
    t = clock(1.86)
    rattle = band(t, 62, 208)*.41
    for hz, strength in ((92.1,.68), (137.7,.34), (268.4,.15), (472.8,.07)):
        rattle += strength*np.cos(t*hz*2*np.pi + .4*np.sin(t*5))
    emit(at(77), rattle*fade(t,.24,.68)*np.exp(-t*.92), -.41, .063, 1.2)
    bus[:] *= fade(clock(5), .078, .22)[:,None]
    bus[:] -= bus.mean(axis=0)
    bus[:] = .8*np.tanh(bus*1.94)
    assert np.isfinite(bus).all() and .15 < abs(bus).max() < .83
    OUT.parent.mkdir(exist_ok=True, parents=True)
    with wave.open(str(OUT),'wb') as wav:
        wav.setparams((2,2,RATE,N,'NONE','not compressed'))
        wav.writeframes(np.rint(bus*32767).astype('<i2').tobytes())
    print('[kiva] 5.000 s stereo, peak %.1f dBFS, RMS %.1f dBFS' %
          (20*np.log10(abs(bus).max()), 10*np.log10((bus*bus).mean())))


if __name__ == '__main__':
    mix()
