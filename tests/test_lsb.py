"""
Unit tests for lsb_wav.py
Run with:  python -m pytest tests/test_lsb.py -v
"""

import sys
import os
import wave
import struct
import tempfile
import pytest

# Allow importing lsb_wav from parent directory
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import lsb_wav


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def make_test_wav(path: str, num_frames: int = 44100, framerate: int = 44100,
                  sampwidth: int = 2, nchannels: int = 1):
    """Create a simple sine-like test WAV file."""
    import math
    samples = [int(32767 * math.sin(2 * math.pi * 440 * i / framerate))
               for i in range(num_frames * nchannels)]
    with wave.open(path, "wb") as wf:
        wf.setnchannels(nchannels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(framerate)
        raw = struct.pack(f"<{len(samples)}h", *samples)
        wf.writeframes(raw)


# ──────────────────────────────────────────────────────────────────────────────
# text_to_bits / bits_to_text round-trip
# ──────────────────────────────────────────────────────────────────────────────

class TestBitConversion:
    def test_text_to_bits_length(self):
        assert len(lsb_wav.text_to_bits("A")) == 8

    def test_text_to_bits_value(self):
        # 'A' = 65 = 0b01000001
        assert lsb_wav.text_to_bits("A") == "01000001"

    def test_bits_to_text_roundtrip(self):
        for msg in ["Hello", "Secret 123!", "abc XYZ !@#"]:
            bits = lsb_wav.text_to_bits(msg)
            assert lsb_wav.bits_to_text(bits) == msg


# ──────────────────────────────────────────────────────────────────────────────
# Encode / Decode round-trip
# ──────────────────────────────────────────────────────────────────────────────

class TestEncodeDecode:

    def test_encode_decode_1bit(self, tmp_path):
        src = str(tmp_path / "cover.wav")
        dst = str(tmp_path / "stego.wav")
        make_test_wav(src)
        lsb_wav.encode(src, dst, "Hello, World!")
        result = lsb_wav.decode(dst)
        assert result == "Hello, World!"

    def test_encode_decode_2bit(self, tmp_path):
        src = str(tmp_path / "cover.wav")
        dst = str(tmp_path / "stego.wav")
        make_test_wav(src)
        lsb_wav.encode(src, dst, "Two bit message!", bits_per_sample=2)
        result = lsb_wav.decode(dst, bits_per_sample=2)
        assert result == "Two bit message!"

    def test_encode_decode_special_chars(self, tmp_path):
        src = str(tmp_path / "cover.wav")
        dst = str(tmp_path / "stego.wav")
        make_test_wav(src)
        msg = "Sp3c!@l #chars & symb0ls ~"
        lsb_wav.encode(src, dst, msg)
        assert lsb_wav.decode(dst) == msg

    def test_encode_decode_long_message(self, tmp_path):
        src = str(tmp_path / "cover.wav")
        dst = str(tmp_path / "stego.wav")
        make_test_wav(src, num_frames=88200)   # 2 seconds at 44100 Hz
        msg = "A" * 500
        lsb_wav.encode(src, dst, msg)
        assert lsb_wav.decode(dst) == msg

    def test_decode_clean_file_returns_none(self, tmp_path):
        src = str(tmp_path / "clean.wav")
        make_test_wav(src)
        result = lsb_wav.decode(src)
        assert result is None

    def test_message_too_long_exits(self, tmp_path):
        src = str(tmp_path / "tiny.wav")
        dst = str(tmp_path / "out.wav")
        make_test_wav(src, num_frames=10)   # Very short file
        with pytest.raises(SystemExit):
            lsb_wav.encode(src, dst, "This message is way too long for 10 samples")

    def test_stereo_wav(self, tmp_path):
        src = str(tmp_path / "stereo.wav")
        dst = str(tmp_path / "stego_stereo.wav")
        make_test_wav(src, nchannels=2)
        msg = "Stereo test!"
        lsb_wav.encode(src, dst, msg)
        assert lsb_wav.decode(dst) == msg


# ──────────────────────────────────────────────────────────────────────────────
# Analyze
# ──────────────────────────────────────────────────────────────────────────────

class TestAnalyze:

    def test_analyze_clean_file_runs(self, tmp_path, capsys):
        src = str(tmp_path / "clean.wav")
        make_test_wav(src)
        lsb_wav.analyze(src)   # Should not raise
        out = capsys.readouterr().out
        assert "LSB Analysis Report" in out

    def test_analyze_stego_file_finds_message(self, tmp_path, capsys):
        src = str(tmp_path / "cover.wav")
        dst = str(tmp_path / "stego.wav")
        make_test_wav(src)
        lsb_wav.encode(src, dst, "Hidden!")
        lsb_wav.analyze(dst)
        out = capsys.readouterr().out
        assert "DELIMITER FOUND" in out
        assert "Hidden!" in out


# ──────────────────────────────────────────────────────────────────────────────
# WAV I/O
# ──────────────────────────────────────────────────────────────────────────────

class TestWavIO:

    def test_read_write_roundtrip(self, tmp_path):
        src = str(tmp_path / "original.wav")
        out = str(tmp_path / "copy.wav")
        make_test_wav(src)
        samples, params = lsb_wav.read_wav_samples(src)
        lsb_wav.write_wav_samples(out, samples, params)
        s2, p2 = lsb_wav.read_wav_samples(out)
        assert samples == s2
        assert params.nframes == p2.nframes

    def test_unsupported_sample_width_exits(self, tmp_path):
        # 3-byte samples are unsupported
        bad = str(tmp_path / "bad.wav")
        with wave.open(bad, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(3)
            wf.setframerate(44100)
            wf.writeframes(b"\x00" * 300)
        with pytest.raises(SystemExit):
            lsb_wav.read_wav_samples(bad)
