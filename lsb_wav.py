"""
WAV File LSB (Least Significant Bit) Steganography Tool
========================================================
Supports:
  - Encode: Hide a secret message inside a WAV file
  - Decode: Extract a hidden message from a WAV file
  - Analyze: Detect potential LSB encoding in a WAV file

Usage:
  python lsb_wav.py encode  -i input.wav  -o output.wav -m "Your secret message"
  python lsb_wav.py decode  -i stego.wav
  python lsb_wav.py analyze -i suspicious.wav
"""

import wave
import struct
import argparse
import os
import sys
from statistics import mean, stdev


# ──────────────────────────────────────────────────────────────────────────────
# Helper utilities
# ──────────────────────────────────────────────────────────────────────────────

DELIMITER = "$$END$$"   # Marks the end of a hidden message


def read_wav_samples(path: str):
    """Return (samples_as_list_of_ints, wave_params) for a WAV file."""
    with wave.open(path, "rb") as wf:
        params = wf.getparams()          # namedtuple: nchannels, sampwidth, framerate, nframes ...
        raw = wf.readframes(params.nframes)

    sample_width = params.sampwidth      # bytes per sample (1 = 8-bit, 2 = 16-bit, etc.)
    fmt = {1: "B", 2: "h", 4: "i"}.get(sample_width)
    if fmt is None:
        sys.exit(f"[ERROR] Unsupported sample width: {sample_width} bytes")

    n = params.nframes * params.nchannels
    samples = list(struct.unpack(f"<{n}{fmt}", raw))
    return samples, params


def write_wav_samples(path: str, samples: list, params):
    """Write modified samples back to a WAV file."""
    sample_width = params.sampwidth
    fmt = {1: "B", 2: "h", 4: "i"}[sample_width]
    raw = struct.pack(f"<{len(samples)}{fmt}", *samples)

    with wave.open(path, "wb") as wf:
        wf.setparams(params)
        wf.writeframes(raw)


def text_to_bits(text: str) -> str:
    """Convert a string to its binary representation (8 bits per char)."""
    return "".join(f"{ord(c):08b}" for c in text)


def bits_to_text(bits: str) -> str:
    """Convert a binary string back to text (every 8 bits → 1 char)."""
    chars = [chr(int(bits[i:i+8], 2)) for i in range(0, len(bits) - 7, 8)]
    return "".join(chars)


# ──────────────────────────────────────────────────────────────────────────────
# Encode
# ──────────────────────────────────────────────────────────────────────────────

def encode(input_wav: str, output_wav: str, message: str, bits_per_sample: int = 1):
    """
    Hide *message* inside *input_wav* and save the result to *output_wav*.

    bits_per_sample : how many LSBs to use (1 = most subtle, 2–4 = more capacity).
    """
    samples, params = read_wav_samples(input_wav)

    payload = message + DELIMITER
    bit_string = text_to_bits(payload)
    required_samples = len(bit_string)  # with bits_per_sample=1 (default)

    capacity = len(samples) * bits_per_sample
    if len(bit_string) > capacity:
        sys.exit(
            f"[ERROR] Message too long! Need {len(bit_string)} bits, "
            f"but WAV can only hold {capacity} bits with {bits_per_sample} LSB(s)."
        )

    modified = samples[:]
    bit_idx = 0
    mask = ~((1 << bits_per_sample) - 1)   # e.g. bits_per_sample=1 → 0b...11111110

    for i in range(len(modified)):
        if bit_idx >= len(bit_string):
            break
        chunk = bit_string[bit_idx: bit_idx + bits_per_sample].ljust(bits_per_sample, "0")
        chunk_val = int(chunk, 2)
        modified[i] = (modified[i] & mask) | chunk_val
        bit_idx += bits_per_sample

    write_wav_samples(output_wav, modified, params)
    print(f"[OK] Message encoded into '{output_wav}'")
    print(f"     Message length : {len(message)} chars  ({len(bit_string)} bits)")
    print(f"     Samples used   : {bit_idx} / {len(samples)}")
    print(f"     Capacity used  : {bit_idx / capacity * 100:.2f}%")


# ──────────────────────────────────────────────────────────────────────────────
# Decode
# ──────────────────────────────────────────────────────────────────────────────

def decode(stego_wav: str, bits_per_sample: int = 1):
    """Extract and print a hidden message from *stego_wav*."""
    samples, _ = read_wav_samples(stego_wav)

    lsb_mask = (1 << bits_per_sample) - 1   # e.g. bits_per_sample=1 → 0b1
    bits = ""

    for sample in samples:
        chunk = sample & lsb_mask
        bits += f"{chunk:0{bits_per_sample}b}"

    text = bits_to_text(bits)
    if DELIMITER in text:
        hidden = text[:text.index(DELIMITER)]
        print(f"[OK] Hidden message found:\n\n  {hidden}\n")
        return hidden
    else:
        print("[INFO] No recognisable hidden message found (delimiter not present).")
        print("       Try a different --bits value (e.g. --bits 2) or this file may not be encoded.")
        return None


# ──────────────────────────────────────────────────────────────────────────────
# Analyze (steganalysis / detection)
# ──────────────────────────────────────────────────────────────────────────────

def analyze(wav_path: str):
    """
    Perform basic LSB steganalysis on a WAV file.

    Checks:
      1. LSB distribution (should be ~50 % ones in natural audio).
      2. Chi-square test on pairs-of-values (PoV) – a classic WAV stego detector.
      3. Reports capacity and usage hints.
    """
    samples, params = read_wav_samples(wav_path)

    print(f"\n{'='*55}")
    print(f"  LSB Analysis Report — {os.path.basename(wav_path)}")
    print(f"{'='*55}")
    print(f"  Channels     : {params.nchannels}")
    print(f"  Sample width : {params.sampwidth} byte(s)  ({params.sampwidth*8}-bit)")
    print(f"  Frame rate   : {params.framerate} Hz")
    print(f"  Total samples: {len(samples)}")
    print(f"  Max capacity : {len(samples) // 8} bytes  ({len(samples)} bits @ 1 LSB)")

    # ── 1. LSB bit distribution ───────────────────────────────────────────────
    lsbs = [s & 1 for s in samples]
    ones  = sum(lsbs)
    zeros = len(lsbs) - ones
    ratio = ones / len(lsbs) * 100

    print(f"\n  LSB Distribution")
    print(f"    0s : {zeros}  ({100-ratio:.2f}%)")
    print(f"    1s : {ones}  ({ratio:.2f}%)")

    if 48 <= ratio <= 52:
        lsb_verdict = "SUSPICIOUS – very balanced LSBs (typical of random/encoded data)"
    elif 45 <= ratio <= 55:
        lsb_verdict = "NORMAL – LSB ratio consistent with natural audio"
    else:
        lsb_verdict = "UNUSUAL – strongly skewed LSBs (may indicate specific audio content)"

    print(f"    ➜  {lsb_verdict}")

    # ── 2. Pairs-of-Values (PoV / Chi-square) ────────────────────────────────
    # For each even value v, count occurrences of v and v+1.
    # In untouched audio these counts differ; LSB embedding makes them nearly equal.
    from collections import Counter
    counts = Counter(samples)

    chi_sq = 0.0
    pairs_checked = 0
    sample_min = min(samples)
    # Align to even numbers
    start = sample_min if sample_min % 2 == 0 else sample_min + 1

    for v in range(start, max(samples), 2):
        n0 = counts.get(v, 0)
        n1 = counts.get(v + 1, 0)
        total = n0 + n1
        if total > 0:
            expected = total / 2
            chi_sq += ((n0 - expected) ** 2 + (n1 - expected) ** 2) / expected
            pairs_checked += 1

    if pairs_checked > 0:
        normalized_chi = chi_sq / pairs_checked
    else:
        normalized_chi = 0

    print(f"\n  Pairs-of-Values (PoV) Chi-Square Test")
    print(f"    Pairs checked      : {pairs_checked}")
    print(f"    Chi-square total   : {chi_sq:.2f}")
    print(f"    Normalised chi-sq  : {normalized_chi:.4f}")

    if normalized_chi < 0.5:
        pov_verdict = "HIGHLY SUSPICIOUS – very uniform pair distribution (strong LSB encoding signal)"
    elif normalized_chi < 2.0:
        pov_verdict = "POSSIBLY ENCODED – moderately uniform pairs"
    else:
        pov_verdict = "LIKELY CLEAN – pair distribution consistent with natural audio"

    print(f"    ➜  {pov_verdict}")

    # ── 3. Try to auto-decode and see if delimiter is present ─────────────────
    bits = "".join(str(s & 1) for s in samples)
    text = bits_to_text(bits)
    if DELIMITER in text:
        hidden = text[:text.index(DELIMITER)]
        print(f"\n  Auto-Decode Result")
        print(f"    ➜  DELIMITER FOUND — hidden message extracted:")
        print(f"       \"{hidden[:120]}{'...' if len(hidden) > 120 else ''}\"")
    else:
        print(f"\n  Auto-Decode Result")
        print(f"    ➜  No delimiter found with 1 LSB. "
              f"Try --bits 2 if you suspect 2-LSB encoding.")

    print(f"{'='*55}\n")


# ──────────────────────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="WAV LSB Steganography — encode, decode, or analyze.",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # encode
    enc = sub.add_parser("encode", help="Hide a message inside a WAV file")
    enc.add_argument("-i", "--input",   required=True, help="Cover WAV file")
    enc.add_argument("-o", "--output",  required=True, help="Output stego WAV file")
    enc.add_argument("-m", "--message", required=True, help="Secret message to hide")
    enc.add_argument("--bits", type=int, default=1, choices=[1, 2, 3, 4],
                     help="Number of LSBs to use per sample (default: 1)")

    # decode
    dec = sub.add_parser("decode", help="Extract a hidden message from a WAV file")
    dec.add_argument("-i", "--input", required=True, help="Stego WAV file")
    dec.add_argument("--bits", type=int, default=1, choices=[1, 2, 3, 4],
                     help="Number of LSBs used during encoding (default: 1)")

    # analyze
    ana = sub.add_parser("analyze", help="Detect potential LSB encoding in a WAV file")
    ana.add_argument("-i", "--input", required=True, help="WAV file to analyze")

    args = parser.parse_args()

    if args.command == "encode":
        encode(args.input, args.output, args.message, args.bits)
    elif args.command == "decode":
        decode(args.input, args.bits)
    elif args.command == "analyze":
        analyze(args.input)


if __name__ == "__main__":
    main()
