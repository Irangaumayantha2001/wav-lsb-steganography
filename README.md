# 🎵 WAV LSB Steganography Tool

> Hide secret messages inside `.wav` audio files using **Least Significant Bit (LSB)** encoding — completely inaudible to the human ear.

![Python](https://img.shields.io/badge/Python-3.7%2B-blue?logo=python)
![License](https://img.shields.io/badge/License-MIT-green)
![No Dependencies](https://img.shields.io/badge/Dependencies-None-brightgreen)

---

## 📖 What is LSB Steganography?

**Steganography** is the art of hiding information inside another file without visibly changing it.

In a WAV audio file, each audio sample is stored as a number (e.g. 16-bit = 0 to 65535). The **Least Significant Bit** (the last bit) contributes only a tiny fraction to the audio value — changing it is completely inaudible.

```
Original sample:  1001 0110 1100 1010   (value: 38090)
After LSB embed:  1001 0110 1100 1011   (value: 38091)  ← 1 bit changed, sounds identical
```

By replacing the LSB of thousands of samples, we can silently encode any text message.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔒 **Encode** | Hide a secret text message inside any WAV file |
| 🔓 **Decode** | Extract the hidden message from a stego WAV file |
| 🔍 **Analyze** | Run steganalysis to detect possible LSB encoding |
| ⚙️ **Multi-bit** | Choose 1–4 LSBs per sample (capacity vs. subtlety trade-off) |
| 📦 **Zero deps** | Uses only Python standard library (`wave`, `struct`) |

---

## 🚀 Quick Start

### Requirements
- Python 3.7 or higher
- No external packages needed!

### Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/wav-lsb-steganography.git
cd wav-lsb-steganography
```

---

## 💻 Usage

### 🔒 Encode — hide a message
```bash
python lsb_wav.py encode -i input.wav -o output_stego.wav -m "Your secret message"
```

With 2 LSBs (more capacity, slightly less subtle):
```bash
python lsb_wav.py encode -i input.wav -o output_stego.wav -m "Longer message here" --bits 2
```

**Output:**
```
[OK] Message encoded into 'output_stego.wav'
     Message length : 21 chars  (224 bits)
     Samples used   : 224 / 441000
     Capacity used  : 0.05%
```

---

### 🔓 Decode — extract a message
```bash
python lsb_wav.py decode -i output_stego.wav
```

**Output:**
```
[OK] Hidden message found:

  Your secret message
```

---

### 🔍 Analyze — detect hidden data
```bash
python lsb_wav.py analyze -i suspicious.wav
```

**Output:**
```
=======================================================
  LSB Analysis Report — suspicious.wav
=======================================================
  Channels     : 2
  Sample width : 2 byte(s)  (16-bit)
  Frame rate   : 44100 Hz
  Total samples: 441000
  Max capacity : 55125 bytes  (441000 bits @ 1 LSB)

  LSB Distribution
    0s : 220156  (49.92%)
    1s : 220844  (50.08%)
    ➜  SUSPICIOUS – very balanced LSBs (typical of random/encoded data)

  Pairs-of-Values (PoV) Chi-Square Test
    Pairs checked      : 18432
    Chi-square total   : 0.82
    Normalised chi-sq  : 0.0000
    ➜  HIGHLY SUSPICIOUS – very uniform pair distribution (strong LSB encoding signal)

  Auto-Decode Result
    ➜  DELIMITER FOUND — hidden message extracted:
       "Your secret message"
=======================================================
```

---

## 📐 How It Works

```
Message: "Hi"
   H  =  01001000
   i  =  01101001

WAV Samples (16-bit):
  Before:  ...1010 0  1011 1  0110 0  1101 1  0011 0  1100 1  1001 0  1110 1 ...
  LSB msg:         0         1         0         0         1         0         0         0
  After:   ...1010 0  1011 1  0110 0  1101 0  0011 1  1100 0  1001 0  1110 0 ...
                                              ^^^             ^^^             ^^^
                                         changed bits (inaudible)
```

The tool appends a secret delimiter (`$$END$$`) so the decoder knows exactly where the message ends.

---

## ⚖️ LSB Count Trade-off

| `--bits` | Capacity | Audible? | Detectable? |
|:---:|---|---|---|
| 1 | `samples ÷ 8` bytes | ❌ No | Hard |
| 2 | `samples ÷ 4` bytes | ❌ No | Moderate |
| 3 | `samples × 3/8` bytes | ⚠️ Barely | Easier |
| 4 | `samples ÷ 2` bytes | ⚠️ Possibly | Easy |

---

## 🛡️ Detection Methods Used in Analyze

1. **LSB Distribution** — natural audio has uneven LSB patterns; encoded files approach 50/50
2. **Pairs-of-Values (PoV) Chi-Square** — LSB encoding equalizes value pair frequencies, a classic stego signature
3. **Auto-Decode** — tries to extract a message using the known delimiter

---

## 📁 Project Structure

```
wav-lsb-steganography/
├── lsb_wav.py          # Main tool (encode / decode / analyze)
├── tests/
│   └── test_lsb.py     # Unit tests
├── examples/
│   └── demo.sh         # Quick demo script
├── requirements.txt    # (empty — no dependencies)
├── .gitignore
└── README.md
```

---

## 🧪 Run Tests

```bash
python -m pytest tests/test_lsb.py -v
```

---

## 📜 License

MIT License — free to use, modify, and distribute.

---

## 🙌 Contributing

Pull requests are welcome! Feel free to open an issue for bugs or feature ideas.
