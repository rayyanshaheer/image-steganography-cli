"""Unit tests for LSB Steganography, AES encryption, and Metrics."""

import unittest
import os
import tempfile
from PIL import Image
from stego.core import (
    bytes_to_bits,
    bits_to_bytes,
    encode_data,
    decode_data,
    encode_image,
    decode_image,
    calculate_image_capacity,
)
from stego.crypto import encrypt_payload, decrypt_payload
from stego.metrics import compute_metrics, analyze_capacity


class TestSteganography(unittest.TestCase):

    def setUp(self):
        # Create a small RGB test image in memory (50x50 = 2500 pixels, 7500 bits = 937 bytes capacity)
        self.img_rgb = Image.new("RGB", (50, 50), color=(120, 150, 180))
        # Create a small RGBA test image
        self.img_rgba = Image.new("RGBA", (50, 50), color=(120, 150, 180, 255))
        self.temp_dir = tempfile.mkdtemp()

    def test_bit_conversions(self):
        sample_bytes = b"Hello, Stego!"
        bits = bytes_to_bits(sample_bytes)
        self.assertEqual(len(bits), len(sample_bytes) * 8)
        recovered = bits_to_bytes(bits)
        self.assertEqual(recovered, sample_bytes)

    def test_crypto_roundtrip(self):
        data = b"Confidential Payload 12345"
        pwd = "SuperSecretPassword"
        encrypted = encrypt_payload(data, pwd)
        self.assertNotEqual(data, encrypted)
        decrypted = decrypt_payload(encrypted, pwd)
        self.assertEqual(decrypted, data)

    def test_crypto_wrong_password(self):
        data = b"Secret data"
        encrypted = encrypt_payload(data, "PasswordA")
        with self.assertRaises(ValueError):
            decrypt_payload(encrypted, "WrongPassword")

    def test_encode_decode_plain(self):
        secret = b"This is a hidden secret message."
        stego_img = encode_data(self.img_rgb, secret)
        recovered, was_encrypted = decode_data(stego_img)
        self.assertFalse(was_encrypted)
        self.assertEqual(recovered, secret)

    def test_encode_decode_encrypted(self):
        secret = b"Encrypted Top Secret Intelligence"
        password = "ClassifiedPassphrase"
        stego_img = encode_data(self.img_rgb, secret, password=password)

        # Attempt decode without password -> should fail
        with self.assertRaises(ValueError):
            decode_data(stego_img)

        # Attempt decode with wrong password -> should fail
        with self.assertRaises(ValueError):
            decode_data(stego_img, password="WrongPassword")

        # Decode with correct password -> succeeds
        recovered, was_encrypted = decode_data(stego_img, password=password)
        self.assertTrue(was_encrypted)
        self.assertEqual(recovered, secret)

    def test_rgba_image_support(self):
        secret = b"Testing Alpha Transparency"
        stego_rgba = encode_data(self.img_rgba, secret)
        self.assertEqual(stego_rgba.mode, "RGBA")
        recovered, _ = decode_data(stego_rgba)
        self.assertEqual(recovered, secret)

    def test_capacity_exceeded(self):
        # Image capacity is ~928 payload bytes
        huge_payload = b"X" * 1000
        with self.assertRaises(ValueError):
            encode_data(self.img_rgb, huge_payload)

    def test_invalid_image_detection(self):
        # A plain image with no stego header should raise ValueError
        with self.assertRaises(ValueError) as ctx:
            decode_data(self.img_rgb)
        self.assertIn("No valid steganographic message", str(ctx.exception))

    def test_metrics_computation(self):
        cover_file = os.path.join(self.temp_dir, "cover.png")
        stego_file = os.path.join(self.temp_dir, "stego.png")
        self.img_rgb.save(cover_file)

        encode_image(cover_file, b"Short message", stego_file)
        metrics = compute_metrics(cover_file, stego_file)

        self.assertGreater(metrics["total_pixels"], 0)
        self.assertGreater(metrics["changed_pixels"], 0)
        # PSNR for LSB steganography on small payload should be very high (> 60 dB)
        self.assertGreater(metrics["psnr_db"], 50.0)


if __name__ == "__main__":
    unittest.main()
