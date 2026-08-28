"""Core LSB (Least Significant Bit) Steganography engine.

Handles structured binary header packing, bit manipulation across RGB channels,
and lossless image encoding/decoding.
"""

import struct
from typing import Tuple, List, Dict, Any, Optional
from PIL import Image
from .crypto import encrypt_payload, decrypt_payload

# Header Specification:
# [Magic: 4 Bytes "STEG"] + [Flags: 1 Byte (0x01 = Encrypted, 0x00 = Plain)] + [Payload Length: 4 Bytes uint32 big-endian]
# Total Header = 9 Bytes (72 bits)
MAGIC = b"STEG"
FLAG_PLAIN = 0x00
FLAG_ENCRYPTED = 0x01
HEADER_STRUCT = ">4sBI"  # 4 bytes magic, 1 byte flag, 4 bytes uint32 length
HEADER_SIZE_BYTES = struct.calcsize(HEADER_STRUCT)  # 9 bytes
HEADER_SIZE_BITS = HEADER_SIZE_BYTES * 8  # 72 bits


def bytes_to_bits(data: bytes) -> List[int]:
    """Converts a bytes object into a list of integers (0 or 1)."""
    bits = []
    for byte in data:
        for shift in range(7, -1, -1):
            bits.append((byte >> shift) & 1)
    return bits


def bits_to_bytes(bits: List[int]) -> bytes:
    """Converts a list of bit integers (0 or 1) into a bytes object."""
    if len(bits) % 8 != 0:
        raise ValueError("Bit length must be a multiple of 8 to form bytes.")
    byte_arr = bytearray()
    for i in range(0, len(bits), 8):
        byte_val = 0
        for bit in bits[i:i + 8]:
            byte_val = (byte_val << 1) | bit
        byte_arr.append(byte_val)
    return bytes(byte_arr)


def calculate_image_capacity(img: Image.Image) -> Dict[str, Any]:
    """Calculates max embeddable payload capacity in bits and bytes for 1-bit LSB in RGB channels."""
    width, height = img.size
    total_pixels = width * height
    # We use 3 channels (R, G, B) per pixel regardless of RGB or RGBA mode to preserve Alpha
    total_channel_bits = total_pixels * 3
    max_payload_bits = max(0, total_channel_bits - HEADER_SIZE_BITS)
    max_payload_bytes = max_payload_bits // 8

    return {
        "width": width,
        "height": height,
        "total_pixels": total_pixels,
        "usable_channels_per_pixel": 3,
        "total_carrier_bits": total_channel_bits,
        "header_bits": HEADER_SIZE_BITS,
        "max_payload_bits": max_payload_bits,
        "max_payload_bytes": max_payload_bytes,
    }


def encode_data(
    image: Image.Image,
    payload: bytes,
    password: Optional[str] = None
) -> Image.Image:
    """Embeds raw payload into the image using 1-bit LSB encoding.

    Args:
        image: Pillow Image object.
        payload: Secret data bytes.
        password: Optional password for AES-256 encryption.

    Returns:
        Image.Image: New Pillow Image object containing embedded data.

    Raises:
        ValueError: If payload exceeds carrier capacity.
    """
    flag = FLAG_PLAIN
    actual_payload = payload

    if password:
        flag = FLAG_ENCRYPTED
        actual_payload = encrypt_payload(payload, password)

    header = struct.pack(HEADER_STRUCT, MAGIC, flag, len(actual_payload))
    full_data = header + actual_payload
    payload_bits = bytes_to_bits(full_data)

    capacity_info = calculate_image_capacity(image)
    if len(payload_bits) > capacity_info["total_carrier_bits"]:
        raise ValueError(
            f"Payload size ({len(actual_payload)} bytes + {HEADER_SIZE_BYTES} bytes header = "
            f"{len(payload_bits)} bits) exceeds image capacity ({capacity_info['total_carrier_bits']} bits)."
        )

    # Work with RGB or RGBA mode
    has_alpha = image.mode == "RGBA"
    working_img = image.convert("RGBA") if has_alpha else image.convert("RGB")
    pixel_data = list(working_img.getdata())

    new_pixels = []
    bit_idx = 0
    total_payload_bits = len(payload_bits)

    for pixel in pixel_data:
        if has_alpha:
            r, g, b, a = pixel
            channels = [r, g, b]
        else:
            r, g, b = pixel
            channels = [r, g, b]

        for c in range(3):
            if bit_idx < total_payload_bits:
                # Replace LSB with message bit: (val & ~1) | bit
                channels[c] = (channels[c] & ~1) | payload_bits[bit_idx]
                bit_idx += 1

        if has_alpha:
            new_pixels.append((channels[0], channels[1], channels[2], a))
        else:
            new_pixels.append((channels[0], channels[1], channels[2]))

    encoded_img = Image.new(working_img.mode, working_img.size)
    encoded_img.putdata(new_pixels)
    return encoded_img


def decode_data(
    image: Image.Image,
    password: Optional[str] = None
) -> Tuple[bytes, bool]:
    """Extracts hidden payload from stego-image using 1-bit LSB decoding.

    Args:
        image: Pillow Image object.
        password: Optional password for AES-256 decryption if payload was encrypted.

    Returns:
        Tuple[bytes, bool]: (decrypted_or_plain_payload_bytes, was_encrypted)

    Raises:
        ValueError: If no valid stego signature found, corrupted header, or wrong password.
    """
    has_alpha = image.mode == "RGBA"
    working_img = image.convert("RGBA") if has_alpha else image.convert("RGB")
    pixel_data = list(working_img.getdata())

    # We need at least HEADER_SIZE_BITS to read header
    total_available_bits = len(pixel_data) * 3
    if total_available_bits < HEADER_SIZE_BITS:
        raise ValueError("Image is too small to contain a valid steganographic header.")

    # Generator to yield LSBs one by one from RGB channels
    def lsb_generator():
        for pixel in pixel_data:
            yield pixel[0] & 1
            yield pixel[1] & 1
            yield pixel[2] & 1

    gen = lsb_generator()

    # 1. Read Header (72 bits)
    header_bits = [next(gen) for _ in range(HEADER_SIZE_BITS)]
    header_bytes = bits_to_bytes(header_bits)

    try:
        magic, flag, payload_len = struct.unpack(HEADER_STRUCT, header_bytes)
    except struct.error as e:
        raise ValueError("Failed to parse stego header.") from e

    if magic != MAGIC:
        raise ValueError(
            "No valid steganographic message detected in this image (Magic identifier mismatch)."
        )

    is_encrypted = (flag == FLAG_ENCRYPTED)

    # Check bounds
    total_needed_bits = HEADER_SIZE_BITS + (payload_len * 8)
    if total_needed_bits > total_available_bits:
        raise ValueError(
            f"Corrupted stego header: declared payload length ({payload_len} bytes) "
            f"exceeds image capacity."
        )

    # 2. Read Payload Bits
    payload_bit_count = payload_len * 8
    payload_bits = [next(gen) for _ in range(payload_bit_count)]
    raw_payload = bits_to_bytes(payload_bits)

    # 3. Decrypt if encrypted
    if is_encrypted:
        if not password:
            raise ValueError(
                "This message is encrypted with AES-256. Please provide the decryption password."
            )
        decrypted_payload = decrypt_payload(raw_payload, password)
        return decrypted_payload, True

    return raw_payload, False


def encode_image(
    cover_path: str,
    payload_bytes: bytes,
    output_path: str,
    password: Optional[str] = None
) -> Dict[str, Any]:
    """High-level wrapper to encode payload into cover image file and save to output."""
    with Image.open(cover_path) as img:
        encoded_img = encode_data(img, payload_bytes, password=password)
        # Determine output format - always use lossless PNG or BMP
        ext = output_path.lower().rsplit(".", 1)[-1] if "." in output_path else "png"
        save_format = "BMP" if ext == "bmp" else "PNG"
        encoded_img.save(output_path, format=save_format)

    return {
        "cover_path": cover_path,
        "output_path": output_path,
        "payload_bytes": len(payload_bytes),
        "is_encrypted": bool(password),
    }


def decode_image(
    stego_path: str,
    password: Optional[str] = None
) -> Tuple[bytes, bool]:
    """High-level wrapper to decode hidden payload from stego-image file."""
    with Image.open(stego_path) as img:
        return decode_data(img, password=password)
