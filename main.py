#!/usr/bin/env python3
"""Image Steganography CLI Tool.

A modular command-line tool for LSB Steganography with optional AES-256 encryption
and image distortion analysis (MSE / PSNR).
"""

import sys
import os
import argparse
from typing import Optional
from stego.core import encode_image, decode_image
from stego.metrics import compute_metrics, analyze_capacity


def print_banner():
    banner = r"""
============================================================
       🔐 LSB IMAGE STEGANOGRAPHY & ENCRYPTION CLI
============================================================
"""
    print(banner)


def handle_encode(args):
    cover_path = args.cover
    if not os.path.exists(cover_path):
        print(f"[-] Error: Cover image '{cover_path}' does not exist.", file=sys.stderr)
        sys.exit(1)

    # Determine payload
    if args.secret:
        payload_bytes = args.secret.encode("utf-8")
        payload_desc = f"Text string ({len(payload_bytes)} bytes)"
    elif args.file:
        if not os.path.exists(args.file):
            print(f"[-] Error: Secret file '{args.file}' does not exist.", file=sys.stderr)
            sys.exit(1)
        with open(args.file, "rb") as f:
            payload_bytes = f.read()
        payload_desc = f"File '{args.file}' ({len(payload_bytes)} bytes)"
    else:
        print("[-] Error: You must provide either --secret (text) or --file (path to file).", file=sys.stderr)
        sys.exit(1)

    # Determine output path
    output_path = args.output
    if not output_path:
        base, ext = os.path.splitext(cover_path)
        output_path = f"{base}_stego.png"

    print(f"[*] Embedding payload: {payload_desc}")
    print(f"[*] Cover image:       {cover_path}")
    print(f"[*] Output image:      {output_path}")
    if args.password:
        print("[*] Security:          AES-256-GCM Password Encryption ENABLED")
    else:
        print("[*] Security:          Plain (No Encryption)")

    try:
        encode_image(
            cover_path=cover_path,
            payload_bytes=payload_bytes,
            output_path=output_path,
            password=args.password,
        )
        print("\n[+] SUCCESS: Data successfully embedded into stego-image!")
        print(f"[+] Saved to: {output_path}")

        # If user requested metrics or compare
        if args.metrics:
            print("\n" + "=" * 50)
            print("         📊 STEGANALYSIS & QUALITY METRICS")
            print("=" * 50)
            metrics = compute_metrics(cover_path, output_path)
            print(f"  • Dimensions:          {metrics['dimensions']}")
            print(f"  • Total Pixels:        {metrics['total_pixels']:,}")
            print(f"  • Pixels Modified:     {metrics['changed_pixels']:,} ({metrics['changed_percentage']}%)")
            print(f"  • Mean Squared Error:  {metrics['mse']}")
            print(f"  • PSNR:                {metrics['psnr_db']} dB")
            print(f"  • Imperceptibility:    {metrics['imperceptibility']}")
            print("=" * 50)

    except Exception as e:
        print(f"\n[-] Encoding Failed: {e}", file=sys.stderr)
        sys.exit(1)


def handle_decode(args):
    stego_path = args.stego
    if not os.path.exists(stego_path):
        print(f"[-] Error: Stego-image '{stego_path}' does not exist.", file=sys.stderr)
        sys.exit(1)

    print(f"[*] Extracting hidden payload from: {stego_path}")

    try:
        payload_bytes, was_encrypted = decode_image(
            stego_path=stego_path,
            password=args.password,
        )

        print("\n[+] SUCCESS: Steganographic payload successfully extracted!")
        if was_encrypted:
            print("[+] Encryption: Decrypted via AES-256-GCM key derivation.")
        else:
            print("[+] Encryption: Unencrypted payload.")

        if args.output:
            with open(args.output, "wb") as f:
                f.write(payload_bytes)
            print(f"[+] Saved extracted content to: {args.output}")
        else:
            # Attempt to decode as UTF-8 text
            try:
                text_content = payload_bytes.decode("utf-8")
                print("\n" + "-" * 40)
                print("SECRET MESSAGE CONTENT:")
                print("-" * 40)
                print(text_content)
                print("-" * 40)
            except UnicodeDecodeError:
                print(f"[!] Warning: Payload contains raw binary data ({len(payload_bytes)} bytes).")
                print(f"[!] Tip: Use '--output <filename>' to save binary payloads.")

    except Exception as e:
        print(f"\n[-] Decoding Failed: {e}", file=sys.stderr)
        sys.exit(1)


def handle_capacity(args):
    img_path = args.image
    if not os.path.exists(img_path):
        print(f"[-] Error: Image '{img_path}' does not exist.", file=sys.stderr)
        sys.exit(1)

    try:
        cap = analyze_capacity(img_path)
        print("\n" + "=" * 50)
        print("         📦 CARRIER IMAGE CAPACITY REPORT")
        print("=" * 50)
        print(f"  • File:                 {cap['filename']}")
        print(f"  • Format / Mode:        {cap['format']} / {cap['mode']}")
        print(f"  • Resolution:           {cap['width']} x {cap['height']} ({cap['total_pixels']:,} pixels)")
        print(f"  • Usable Color Channels:3 (RGB)")
        print(f"  • Total Carrier Bits:   {cap['total_carrier_bits']:,} bits")
        print(f"  • Protocol Header:      {cap['header_bits']} bits (9 bytes)")
        print(f"  • Max Payload Capacity: {cap['max_payload_bytes']:,} bytes ({cap['max_payload_kb']} KB)")
        print("=" * 50 + "\n")
    except Exception as e:
        print(f"[-] Error analyzing capacity: {e}", file=sys.stderr)
        sys.exit(1)


def handle_compare(args):
    cover_path = args.cover
    stego_path = args.stego

    if not os.path.exists(cover_path):
        print(f"[-] Error: Cover image '{cover_path}' does not exist.", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(stego_path):
        print(f"[-] Error: Stego-image '{stego_path}' does not exist.", file=sys.stderr)
        sys.exit(1)

    try:
        metrics = compute_metrics(cover_path, stego_path)
        print("\n" + "=" * 55)
        print("       🔍 IMAGE DISTORTION & FIDELITY COMPARISON")
        print("=" * 55)
        print(f"  • Original Cover:       {cover_path}")
        print(f"  • Stego Image:          {stego_path}")
        print(f"  • Resolution:           {metrics['dimensions']} ({metrics['total_pixels']:,} pixels)")
        print(f"  • Modified Pixels:      {metrics['changed_pixels']:,} ({metrics['changed_percentage']}%)")
        print(f"  • Overall MSE:          {metrics['mse']}")
        print(f"    - Red Channel MSE:    {metrics['mse_channels']['red']}")
        print(f"    - Green Channel MSE:  {metrics['mse_channels']['green']}")
        print(f"    - Blue Channel MSE:   {metrics['mse_channels']['blue']}")
        print(f"  • PSNR:                 {metrics['psnr_db']} dB")
        print(f"  • Visual Assessment:    {metrics['imperceptibility']}")
        print("=" * 55)
        print("\n[i] Note: PSNR values above 50 dB indicate that changes are")
        print("    completely imperceptible to the human visual system (HVS).\n")
    except Exception as e:
        print(f"[-] Error computing metrics: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="LSB Image Steganography Tool with AES-256 Encryption & PSNR Metrics",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Encode Subcommand
    encode_parser = subparsers.add_parser("encode", help="Embed secret data into an image")
    encode_parser.add_argument("-c", "--cover", required=True, help="Path to cover image (PNG/BMP)")
    encode_group = encode_parser.add_mutually_exclusive_group(required=True)
    encode_group.add_argument("-s", "--secret", help="Secret text message to embed")
    encode_group.add_argument("-f", "--file", help="Path to secret file to embed")
    encode_parser.add_argument("-o", "--output", help="Output stego image path (default: <cover>_stego.png)")
    encode_parser.add_argument("-p", "--password", help="Optional password for AES-256 encryption")
    encode_parser.add_argument("--metrics", action="store_true", help="Display MSE/PSNR metrics after encoding")

    # Decode Subcommand
    decode_parser = subparsers.add_parser("decode", help="Extract hidden data from a stego-image")
    decode_parser.add_argument("-i", "--stego", required=True, help="Path to stego-image")
    decode_parser.add_argument("-o", "--output", help="Output file path to save extracted binary payload")
    decode_parser.add_argument("-p", "--password", help="Password for AES-256 decryption (if encrypted)")

    # Capacity Subcommand
    cap_parser = subparsers.add_parser("capacity", help="Check maximum payload capacity of an image")
    cap_parser.add_argument("-i", "--image", required=True, help="Path to image file")

    # Compare Subcommand
    comp_parser = subparsers.add_parser("compare", help="Compare cover and stego images for MSE / PSNR")
    comp_parser.add_argument("-c", "--cover", required=True, help="Path to original cover image")
    comp_parser.add_argument("-s", "--stego", required=True, help="Path to stego-image")

    if len(sys.argv) == 1:
        print_banner()
        parser.print_help()
        sys.exit(0)

    args = parser.parse_args()

    if args.command == "encode":
        handle_encode(args)
    elif args.command == "decode":
        handle_decode(args)
    elif args.command == "capacity":
        handle_capacity(args)
    elif args.command == "compare":
        handle_compare(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
