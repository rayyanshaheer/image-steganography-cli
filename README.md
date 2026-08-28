# 🔐 LSB Image Steganography & Steganalysis Toolkit

An in-depth, academic-grade Python command-line tool for **Least Significant Bit (LSB) Image Steganography** featuring optional **AES-256-GCM authenticated encryption** and **objective image distortion analysis (MSE / PSNR)**.

---

## 📑 Table of Contents
1. [Overview & Features](#-overview--features)
2. [Project Architecture](#-project-architecture)
3. [How It Works Under the Hood ("How It Is Done")](#-how-it-works-under-the-hood-how-it-is-done)
   - [1. Data Representation & Bit Serialization](#1-data-representation--bit-serialization)
   - [2. AES-256-GCM Encryption Layer](#2-aes-256-gcm-encryption-layer)
   - [3. Binary Protocol Header](#3-binary-protocol-header)
   - [4. LSB Embedding Mechanism](#4-lsb-embedding-mechanism)
   - [5. Extraction & Decoding Flow](#5-extraction--decoding-flow)
   - [6. Distortion Metrics (MSE & PSNR)](#6-distortion-metrics-mse--psnr)
4. [Installation & Setup](#-installation--setup)
5. [Detailed CLI Command Reference](#-detailed-cli-command-reference)
   - [Command 1: `capacity` (Analyze Carrier Image)](#1-command-capacity)
   - [Command 2: `encode` (Embed Secret Data)](#2-command-encode)
   - [Command 3: `decode` (Extract Hidden Data)](#3-command-decode)
   - [Command 4: `compare` (Image Quality Analysis)](#4-command-compare)
6. [Step-by-Step Tutorial / Demo Workflow](#-step-by-step-tutorial--demo-workflow)
7. [Automated Testing](#-automated-testing)
8. [Viva & Assignment Q&A Guide](#-viva--assignment-qa-guide)

---

## 🌟 Overview & Features

- **1-Bit Spatial LSB Steganography**: Embeds binary payload data into the Least Significant Bit of the Red, Green, and Blue color channels of lossless images (`.png`, `.bmp`).
- **Structured Binary Protocol Header**: Uses a 72-bit structured binary header instead of arbitrary delimiter strings, preventing false positives and truncation errors.
- **Defense-in-Depth Encryption**: Encrypts secret data using **AES-256-GCM** with **PBKDF2-HMAC-SHA256** key derivation prior to embedding.
- **Steganalysis & Quality Metrics**: Measures **Mean Squared Error (MSE)** and **Peak Signal-to-Noise Ratio (PSNR in dB)** to quantitatively prove that alterations are imperceptible to human observers.
- **Full Transparency Handling**: Supports both 24-bit `RGB` and 32-bit `RGBA` image formats, leaving the Alpha channel untouched to preserve transparency.
- **Flexible Payload Types**: Handles UTF-8 text messages and arbitrary binary files (`.pdf`, `.docx`, `.zip`, etc.).

---

## 📂 Project Architecture

```
is-theory/
├── stego/
│   ├── __init__.py       # Package metadata and version info
│   ├── core.py           # Core LSB bit operations, header packing, encoding & decoding
│   ├── crypto.py         # AES-256-GCM encryption & PBKDF2-SHA256 key derivation
│   └── metrics.py        # MSE, PSNR, channel diffs, and capacity calculations
├── sample_images/        # Sample cover and generated stego images
│   ├── sample_gradient.png
│   ├── sample_art.png
│   └── sample_icon.png
├── tests/
│   └── test_stego.py     # Comprehensive automated unit test suite (9 test cases)
├── generate_sample.py    # Utility script to generate test cover images
├── main.py               # Main CLI interface with subcommands
└── README.md             # Detailed documentation and theory guide
```

---

## 🔬 How It Works Under the Hood ("How It Is Done")

### 1. Data Representation & Bit Serialization
Digital images store color values as integers from `0` to `255` ($2^8 = 256$ possible values per channel), which correspond to 8-bit binary bytes.
Similarly, any secret text or file is represented in memory as a sequence of bytes.

To embed bytes into pixels, the system converts each byte into an 8-element bit array (from Most Significant Bit to Least Significant Bit):

$$\text{Character 'A'} = 65_{10} = 01000001_2 \to [0, 1, 0, 0, 0, 0, 0, 1]$$

---

### 2. AES-256-GCM Encryption Layer
When `--password` is provided, the payload is protected using authenticated encryption:

```
+-----------------------------------------------------------------------------+
| User Password ("MySecretPass") + Random Salt (16 Bytes)                     |
|                   │                                                         |
|                   ▼ PBKDF2-HMAC-SHA256 (100,000 iterations)                 |
|            256-bit AES Key                                                  |
|                   │                                                         |
|                   ▼ AES-256-GCM (with 12-byte random Nonce / IV)            |
| Encrypted Payload = Salt (16B) + Nonce (12B) + Ciphertext + Auth Tag (16B)  |
+-----------------------------------------------------------------------------+
```

- **PBKDF2-HMAC-SHA256**: Derives a strong 256-bit key from the password, resisting dictionary attacks.
- **AES-GCM (Galois/Counter Mode)**: Provides confidentiality and authentication. Any tampering or incorrect password causes decryption to immediately fail.

---

### 3. Binary Protocol Header
To allow the decoder to know whether the message is encrypted and where it ends, the tool packs a **72-bit (9-byte) binary header** at the start:

```
+---------------------+--------------------+---------------------------+--------------------------+
| Magic Identifier    | Encryption Flag    | Payload Length ($L$)      | Payload Stream           |
| 4 Bytes (`b'STEG'`) | 1 Byte (`0x00/01`) | 4 Bytes (uint32 big-end)  | $L$ Bytes (Raw / Cipher) |
+---------------------+--------------------+---------------------------+--------------------------+
|<----------------- 72 Bits (9 Bytes) Header ------------------------->|<--- $L \times 8$ Bits -->|
```

- **Magic (`b"STEG"`)**: Prevents reading non-stego images as garbage data.
- **Flag (`0x00` plain, `0x01` encrypted)**: Informs the decoder if a password is required.
- **Payload Length**: Encodes the exact number of bytes $L$ that follow.

---

### 4. LSB Embedding Mechanism
The tool loops through every pixel $(x, y)$ in row-major order:
1. Extract Red, Green, and Blue channel values (ignoring Alpha).
2. For each channel byte $V$ and payload bit $b \in \{0, 1\}$:
   $$V_{\text{new}} = (V \ \& \ \sim 1) \ | \ b = (V \ \& \ \text{0xFE}) \ | \ b$$

#### Example:
Suppose a pixel's Red channel is $180$ (`10110100`), and we want to embed bit `1`:
1. Clear LSB: $180 \ \& \ 254 = 180$ (`10110100`)
2. Bitwise OR with `1`: $180 \ | \ 1 = 181$ (`10110101`)

The color value changes from $180$ to $181$. This change of $\frac{1}{255} \approx 0.39\%$ is imperceptible to the Human Visual System (HVS).

---

### 5. Extraction & Decoding Flow
1. **Read Header**: Extract the first 72 LSBs from the cover image.
2. **Validate**:
   - Verify magic bytes match `b"STEG"`.
   - Check flag for encryption.
   - Read 32-bit payload length $L$.
3. **Extract Payload**: Sequentially read the next $L \times 8$ LSBs and convert bits back into bytes.
4. **Decrypt / Save**: If encrypted, derive key using user password and verify GCM tag. Output to screen or disk.

---

### 6. Distortion Metrics (MSE & PSNR)

#### Mean Squared Error (MSE)
Calculates the average squared difference across all color channels of all pixels:

$$\text{MSE} = \frac{1}{M \times N \times 3} \sum_{x=0}^{M-1} \sum_{y=0}^{N-1} \sum_{c \in \{R,G,B\}} \left( I_{\text{cover}}(x,y,c) - I_{\text{stego}}(x,y,c) \right)^2$$

#### Peak Signal-to-Noise Ratio (PSNR)
Measures the signal fidelity in logarithmic decibels ($\text{dB}$):

$$\text{PSNR} = 10 \cdot \log_{10}\left( \frac{255^2}{\text{MSE}} \right)$$

| PSNR Value | Image Fidelity Status |
| :--- | :--- |
| **$\infty$ (Infinity)** | Identical images (zero bits modified). |
| **$> 50\text{ dB}$** | **Excellent**: Alterations are completely invisible to human eyes. |
| **$30\text{--}40\text{ dB}$** | **Fair**: Noticeable compression or noise. |
| **$< 30\text{ dB}$** | **Poor**: Visible artifacts and degradation. |

> In this 1-bit LSB implementation, PSNR values are typically between **$75\text{ dB}$ and $85\text{ dB}$**.

---

## 💻 Installation & Setup

### 1. Prerequisites
- Python 3.9+ installed.

### 2. Dependencies
Install the required packages:
```bash
pip install pillow cryptography numpy
```

### 3. Generate Sample Carrier Images
Run the built-in image generator to create sample test carriers:
```bash
python3 generate_sample.py
```
This generates three PNG images in `sample_images/`:
- `sample_gradient.png` (512x512, Capacity: ~96 KB)
- `sample_art.png` (400x300, Capacity: ~45 KB)
- `sample_icon.png` (128x128 RGBA, Capacity: ~6 KB)

---

## 📖 Detailed CLI Command Reference

### 1. Command: `capacity`
Inspects an image file and calculates how much data can be stored inside it.

#### Syntax:
```bash
python3 main.py capacity -i <path_to_image>
```

#### Arguments:
- `-i`, `--image` *(Required)*: Path to the image file (`.png`, `.bmp`).

#### How It Works:
- Reads the image dimensions ($W \times H$).
- Computes total embeddable bits ($W \times H \times 3$).
- Subtracts 72 bits for the protocol header.
- Computes maximum payload in bytes and kilobytes.

#### Example:
```bash
python3 main.py capacity -i sample_images/sample_gradient.png
```

#### Sample Output:
```text
==================================================
         📦 CARRIER IMAGE CAPACITY REPORT
==================================================
  • File:                 sample_images/sample_gradient.png
  • Format / Mode:        PNG / RGB
  • Resolution:           512 x 512 (262,144 pixels)
  • Usable Color Channels:3 (RGB)
  • Total Carrier Bits:   786,432 bits
  • Protocol Header:      72 bits (9 bytes)
  • Max Payload Capacity: 98,295 bytes (95.99 KB)
==================================================
```

---

### 2. Command: `encode`
Embeds secret text or a binary file into a cover image using 1-bit LSB.

#### Syntax:
```bash
python3 main.py encode -c <cover_image> (-s "<text>" | -f <file>) [options]
```

#### Arguments:
| Argument | Type | Description |
| :--- | :--- | :--- |
| `-c`, `--cover` | **Required** | Path to original cover image (`.png`, `.bmp`). |
| `-s`, `--secret` | *Choice A* | Secret text message string to embed. |
| `-f`, `--file` | *Choice B* | Path to an arbitrary file to embed (`.txt`, `.pdf`, `.zip`, etc.). |
| `-o`, `--output` | *Optional* | Path for output stego-image (default: `<cover>_stego.png`). |
| `-p`, `--password`| *Optional* | Password string to enable AES-256-GCM encryption. |
| `--metrics` | *Optional* | Flag to automatically display MSE & PSNR analysis upon completion. |

#### Examples:

##### A. Plain Text Embedding (No Encryption):
```bash
python3 main.py encode \
  --cover sample_images/sample_art.png \
  --secret "Standard secret message." \
  --output sample_images/stego_art.png
```

##### B. Encrypted Text Embedding with Metrics:
```bash
python3 main.py encode \
  --cover sample_images/sample_gradient.png \
  --secret "Classified meeting at 22:00." \
  --password "TopSecretPassword2026" \
  --output sample_images/stego_gradient.png \
  --metrics
```

##### C. Embedding a Binary File:
```bash
python3 main.py encode \
  --cover sample_images/sample_gradient.png \
  --file /path/to/document.pdf \
  --password "VaultPass123" \
  --output sample_images/stego_pdf.png
```

---

### 3. Command: `decode`
Extracts and decrypts hidden data from a stego-image.

#### Syntax:
```bash
python3 main.py decode -i <stego_image> [options]
```

#### Arguments:
| Argument | Type | Description |
| :--- | :--- | :--- |
| `-i`, `--stego` | **Required** | Path to the stego-image containing hidden data. |
| `-p`, `--password`| *Optional* | Decryption password (required if payload was encrypted). |
| `-o`, `--output` | *Optional* | Output file path to save the extracted payload (recommended for binary files). |

#### Examples:

##### A. Decoding Text Message:
```bash
python3 main.py decode \
  --stego sample_images/stego_gradient.png \
  --password "TopSecretPassword2026"
```

##### B. Extracting Hidden File:
```bash
python3 main.py decode \
  --stego sample_images/stego_pdf.png \
  --password "VaultPass123" \
  --output recovered_document.pdf
```

##### Error Handling:
- If a password-protected image is decoded **without** `-p`, it reports:
  `[-] Decoding Failed: This message is encrypted with AES-256. Please provide the decryption password.`
- If an incorrect password is provided, it reports:
  `[-] Decoding Failed: Decryption failed: Incorrect password or corrupted payload.`
- If the image contains no stego message, it reports:
  `[-] Decoding Failed: No valid steganographic message detected in this image (Magic identifier mismatch).`

---

### 4. Command: `compare`
Compares the original cover image with the modified stego-image to compute distortion and fidelity metrics.

#### Syntax:
```bash
python3 main.py compare -c <cover_image> -s <stego_image>
```

#### Arguments:
- `-c`, `--cover` *(Required)*: Path to the original cover image.
- `-s`, `--stego` *(Required)*: Path to the stego-image.

#### Example:
```bash
python3 main.py compare \
  --cover sample_images/sample_gradient.png \
  --stego sample_images/stego_gradient.png
```

#### Sample Output:
```text
=======================================================
       🔍 IMAGE DISTORTION & FIDELITY COMPARISON
=======================================================
  • Original Cover:       sample_images/sample_gradient.png
  • Stego Image:          sample_images/stego_gradient.png
  • Resolution:           512x512 (262,144 pixels)
  • Modified Pixels:      286 (0.1091%)
  • Overall MSE:          0.000622
    - Red Channel MSE:    0.000633
    - Green Channel MSE:  0.000629
    - Blue Channel MSE:   0.000603
  • PSNR:                 80.19 dB
  • Visual Assessment:    Excellent (PSNR > 50 dB)
=======================================================

[i] Note: PSNR values above 50 dB indicate that changes are
    completely imperceptible to the human visual system (HVS).
```

---

## 🚀 Step-by-Step Tutorial / Demo Workflow

Follow these steps to demonstrate the complete workflow:

```bash
# Step 1: Create sample carrier images
python3 generate_sample.py

# Step 2: Check capacity of gradient image
python3 main.py capacity -i sample_images/sample_gradient.png

# Step 3: Embed secret message with AES encryption
python3 main.py encode \
  -c sample_images/sample_gradient.png \
  -s "Mission Alpha scheduled for 09:00 UTC." \
  -p "SecretPass123" \
  -o sample_images/stego_gradient.png \
  --metrics

# Step 4: Verify image quality (PSNR & MSE)
python3 main.py compare \
  -c sample_images/sample_gradient.png \
  -s sample_images/stego_gradient.png

# Step 5: Extract secret message
python3 main.py decode \
  -i sample_images/stego_gradient.png \
  -p "SecretPass123"
```

---

## 🧪 Automated Testing

Execute the automated unit test suite:
```bash
python3 -m unittest discover -s tests -v
```

### What is tested:
1. `test_bit_conversions`: Byte-to-bit and bit-to-byte roundtrips.
2. `test_crypto_roundtrip`: AES-256-GCM encryption and decryption.
3. `test_crypto_wrong_password`: Rejection of invalid passwords.
4. `test_encode_decode_plain`: Embedding & extracting unencrypted text.
5. `test_encode_decode_encrypted`: Embedding & extracting encrypted text.
6. `test_rgba_image_support`: Preserving transparency in RGBA PNGs.
7. `test_capacity_exceeded`: Preventing embedding payloads larger than carrier.
8. `test_invalid_image_detection`: Rejecting normal images with no stego headers.
9. `test_metrics_computation`: Verification of MSE and PSNR calculations.

---

## 💡 Viva & Assignment Q&A Guide

### Q1: Why use PNG or BMP instead of JPEG for LSB Steganography?
> **Answer**: JPEG uses lossy discrete cosine transform (DCT) compression and quantization, which discards high-frequency details. This lossy process overwrites and destroys LSBs. PNG and BMP use lossless compression (Deflate or uncompressed), preserving every individual bit exactly as saved.

### Q2: Why is the modification undetectable to the human eye?
> **Answer**: The human visual system cannot distinguish a change of 1 level out of 256 (a difference of $\approx 0.39\%$). In RGB color space, modifying the least significant bit causes an imperceptible variation, resulting in PSNR values well above the $50\text{ dB}$ visibility threshold.

### Q3: Why combine Cryptography with Steganography?
> **Answer**: Steganography provides *security through obscurity* (hiding the presence of communication), while Cryptography provides *mathematical confidentiality* (scrambling the message). Combining them ensures that even if an adversary performs steganalysis and extracts the LSB stream, they only obtain AES-256 ciphertext that cannot be decrypted without the password.

### Q4: How does the decoder know when the secret message ends?
> **Answer**: The tool writes a structured 72-bit binary header at the beginning of the pixel sequence. The header encodes the magic identifier `STEG`, an encryption flag, and a 32-bit integer indicating the exact payload length in bytes. The decoder reads this header first, then extracts exactly that number of bytes.
