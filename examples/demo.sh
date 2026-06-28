#!/usr/bin/env bash
# ──────────────────────────────────────────────────────
# demo.sh — Quick demonstration of lsb_wav.py
# Usage: bash examples/demo.sh path/to/your/audio.wav
# ──────────────────────────────────────────────────────

set -e

INPUT="${1:-}"

if [ -z "$INPUT" ]; then
  echo "Usage: bash examples/demo.sh your_audio.wav"
  exit 1
fi

STEGO="stego_output.wav"
MESSAGE="Hello from LSB steganography!"

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║   WAV LSB Steganography — Demo               ║"
echo "╚══════════════════════════════════════════════╝"
echo ""

echo "▶  Step 1: Analyze original file for hidden data..."
python ../lsb_wav.py analyze -i "$INPUT"

echo ""
echo "▶  Step 2: Encoding message: \"$MESSAGE\""
python ../lsb_wav.py encode -i "$INPUT" -o "$STEGO" -m "$MESSAGE"

echo ""
echo "▶  Step 3: Analyze stego file — should look suspicious now..."
python ../lsb_wav.py analyze -i "$STEGO"

echo ""
echo "▶  Step 4: Decoding the hidden message..."
python ../lsb_wav.py decode -i "$STEGO"

echo ""
echo "✅  Demo complete! Stego file saved as: $STEGO"
echo ""
