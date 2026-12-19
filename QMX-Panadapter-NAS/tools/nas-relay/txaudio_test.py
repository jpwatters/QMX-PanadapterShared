#!/usr/bin/env python3
"""
txaudio_test.py - send SSB transmit audio to a QMX/QMX+ through the NAS/Pi
relay, to prove the "Input = USB" path on a dummy load before any client
software uses it.

    txaudio_test.py --host 10.0.0.137 --tone 1000 --seconds 5
    txaudio_test.py --host 10.0.0.137 --wav my_voice_48k_mono.wav
    txaudio_test.py --host 10.0.0.137 --tone 700 --seconds 3 --no-key   # audio only, no PTT

What it does, in order:
  1. opens QMX serial port 3 (TCP 7356) and, unless --no-key, sends
     --cat-before (default "TX;") to key the radio;
  2. connects to the I/Q listener port (TCP 7357) with HELLO "QMXR/1 tx=1 txaudio=1",
     sends TXA_OPEN, waits for TXA_STATUS ok;
  3. streams int16 48 kHz mono audio as TXA_DATA frames, 10 ms each, paced in
     real time (a WAV is resampled/downmixed if needed; a tone is generated);
  4. sends TXA_CLOSE, then --cat-after (default "RX;") on port 3.

The radio must be in SSB mode with its Input set to USB (or Auto): SSB menu >
Input, or the SS CAT command - see the QMX operating manual. Start with low
power and a dummy load. Ctrl-C unkeys.

Requires Python 3.8+ only (the WAV reader uses the standard library).
"""
import argparse
import math
import socket
import struct
import sys
import time
import wave

HDR = struct.Struct("<BBH")
PROTO_HELLO, PROTO_IQ, PROTO_PING = 1, 2, 4
PROTO_TXA_OPEN, PROTO_TXA_STATUS, PROTO_TXA_DATA, PROTO_TXA_CLOSE = 13, 14, 15, 16
RATE = 48000
FRAME = RATE // 100          # 10 ms = 480 samples = 960 bytes


def frame(t, payload=b""):
    return HDR.pack(t, 0, len(payload)) + payload


def recv_exact(sock, n):
    buf = bytearray()
    while len(buf) < n:
        c = sock.recv(n - len(buf))
        if not c:
            raise ConnectionError("peer closed")
        buf += c
    return bytes(buf)


def read_frame(sock):
    t, _, n = HDR.unpack(recv_exact(sock, 4))
    return t, (recv_exact(sock, n) if n else b"")


def tone_samples(hz, seconds, level):
    n = int(seconds * RATE)
    amp = int(32767 * level)
    return [int(amp * math.sin(2 * math.pi * hz * i / RATE)) for i in range(n)]


def wav_samples(path, level):
    with wave.open(path, "rb") as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        vals = struct.unpack("<%dh" % (len(raw) // 2), raw)
    elif sw == 1:
        vals = [(b - 128) << 8 for b in raw]
    elif sw == 3:
        vals = [int.from_bytes(raw[i:i + 3], "little", signed=True) >> 8 for i in range(0, len(raw) - 2, 3)]
    else:
        sys.exit("WAV sample width %d not supported" % sw)
    if ch > 1:                                   # downmix
        vals = [sum(vals[i:i + ch]) // ch for i in range(0, len(vals) - ch + 1, ch)]
    if sr != RATE:                               # nearest-sample resample; fine for a test tone/voice
        out, step = [], sr / RATE
        for i in range(int(len(vals) * RATE / sr)):
            out.append(vals[min(len(vals) - 1, int(i * step))])
        vals = out
    peak = max(1, max(abs(v) for v in vals))
    g = (32767 * level) / peak
    return [int(v * g) for v in vals]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", required=True, help="relay (NAS / Pi) address")
    ap.add_argument("--port", type=int, default=7357, help="I/Q listener port with tx=1 (default 7357)")
    ap.add_argument("--port3", type=int, default=7356, help="QMX serial port 3 as TCP (default 7356)")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--tone", type=float, metavar="HZ", help="send a sine tone")
    src.add_argument("--wav", metavar="FILE", help="send a WAV file (mono/stereo, 8/16/24-bit, any rate)")
    ap.add_argument("--seconds", type=float, default=5.0, help="tone length (default 5)")
    ap.add_argument("--level", type=float, default=0.8, help="peak as a fraction of full scale (default 0.8)")
    ap.add_argument("--cat-before", default="TX;", help="CAT sent on port 3 before the audio (default TX;)")
    ap.add_argument("--cat-after", default="RX;", help="CAT sent on port 3 after the audio (default RX;)")
    ap.add_argument("--no-key", action="store_true", help="send audio only; never touch port 3")
    args = ap.parse_args()

    samples = tone_samples(args.tone, args.seconds, args.level) if args.tone else wav_samples(args.wav, args.level)
    print("audio: %d samples = %.1f s at %d Hz, peak %d" % (len(samples), len(samples) / RATE, RATE,
                                                            max(abs(v) for v in samples)))

    cat = None
    if not args.no_key:
        cat = socket.create_connection((args.host, args.port3), timeout=5)
        cat.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        print("port 3 connected")

    s = socket.create_connection((args.host, args.port), timeout=5)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    s.sendall(frame(PROTO_HELLO, b"QMXR/1 tx=1 txaudio=1 client=txaudio_test"))
    try:
        t, hello = read_frame(s)
    except (ConnectionError, socket.timeout) as e:
        sys.exit("the relay closed the connection before answering HELLO (%s).\n"
                 "That is what it does when the QMX is not on the NAS USB bus (powered off or "
                 "unplugged) - look for 'not found on the NAS USB bus' in qmx-relay.log." % e)
    if t != PROTO_HELLO:
        sys.exit("unexpected first frame %d" % t)
    print("relay:", hello.decode(errors="replace"))
    if b"txaudio=1" not in hello:
        sys.exit("this relay does not offer TX audio (old relay, no tx=1, or the radio has no USB playback)")
    s.sendall(frame(PROTO_TXA_OPEN, bytes([1, 1, 0, 0])))
    while True:                                   # I/Q and PINGs arrive meanwhile; wait for the status
        t, p = read_frame(s)
        if t == PROTO_TXA_STATUS:
            ok, why = p[0] if p else 0, p[1:].decode(errors="replace")
            if not ok:
                sys.exit("TX audio refused: " + why)
            print("TX audio open")
            break
    s.settimeout(None)

    def drain():                                  # keep the listener's I/Q from filling our socket
        s.setblocking(False)
        try:
            while True:
                if not s.recv(65536):
                    break
        except (BlockingIOError, InterruptedError):
            pass
        s.setblocking(True)

    try:
        if cat:
            cat.sendall(args.cat_before.encode())
            print("sent", args.cat_before)
            time.sleep(0.15)                      # PTT-to-TX delay on the radio
        t0 = time.monotonic()
        for i in range(0, len(samples), FRAME):
            chunk = samples[i:i + FRAME]
            s.sendall(frame(PROTO_TXA_DATA, struct.pack("<%dh" % len(chunk), *chunk)))
            drain()
            due = t0 + (i + FRAME) / RATE
            now = time.monotonic()
            if due > now:
                time.sleep(due - now)
        time.sleep(0.4)                           # let the relay's ring play out
        print("audio sent in %.2f s" % (time.monotonic() - t0))
    except KeyboardInterrupt:
        print("\ninterrupted - unkeying")
    finally:
        try:
            s.sendall(frame(PROTO_TXA_CLOSE))
        except OSError:
            pass
        if cat:
            try:
                cat.sendall(args.cat_after.encode())
                print("sent", args.cat_after)
                time.sleep(0.2)
            finally:
                cat.close()
        s.close()


if __name__ == "__main__":
    main()
