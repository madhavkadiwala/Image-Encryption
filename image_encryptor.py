#!/usr/bin/env python3
"""
image_encryptor.py
Usage examples:
  python image_encryptor.py --mode encrypt --method xor --input in.png --output out_enc.png --key "mysecret"
  python image_encryptor.py --mode decrypt --method xor --input out_enc.png --output out_dec.png --key "mysecret"

  python image_encryptor.py --mode encrypt --method shuffle --input in.png --output out_enc.png --key "mysecret"
  python image_encryptor.py --mode decrypt --method shuffle --input out_enc.png --output out_dec.png --key "mysecret"
"""

import argparse
from PIL import Image
import hashlib
import random
import sys

def key_to_seed(key: str) -> int:
    """Convert key string to a deterministic integer seed using SHA-256."""
    h = hashlib.sha256(key.encode('utf-8')).hexdigest()
    return int(h, 16)

def xor_process(img: Image.Image, key: str) -> Image.Image:
    """XOR each pixel channel with key bytes. Works for encrypt/decrypt (same function)."""
    key_bytes = key.encode('utf-8')
    if len(key_bytes) == 0:
        raise ValueError("Key must not be empty for XOR method.")
    # Ensure image in RGBA to handle alpha consistently
    img = img.convert('RGBA')
    pixels = list(img.getdata())
    out_pixels = []
    klen = len(key_bytes)
    for i, px in enumerate(pixels):
        r, g, b, a = px
        kb = key_bytes[i % klen]
        # XOR each color channel with the key byte (mod 256)
        r2 = (r ^ kb) % 256
        g2 = (g ^ kb) % 256
        b2 = (b ^ kb) % 256
        out_pixels.append((r2, g2, b2, a))
    out = Image.new('RGBA', img.size)
    out.putdata(out_pixels)
    return out

def shuffle_encrypt(img: Image.Image, key: str) -> Image.Image:
    """Encrypt by shuffling pixels deterministically (based on key)."""
    img = img.convert('RGBA')
    w, h = img.size
    pixels = list(img.getdata())
    n = len(pixels)
    indices = list(range(n))
    rnd = random.Random(key_to_seed(key))
    rnd.shuffle(indices)  # permutation
    shuffled = [None] * n
    for src_idx, perm_idx in enumerate(indices):
        shuffled[perm_idx] = pixels[src_idx]
    out = Image.new('RGBA', (w, h))
    out.putdata(shuffled)
    return out

def shuffle_decrypt(img: Image.Image, key: str) -> Image.Image:
    """Reverse the shuffle_encrypt operation (apply inverse permutation)."""
    img = img.convert('RGBA')
    w, h = img.size
    pixels = list(img.getdata())
    n = len(pixels)
    indices = list(range(n))
    rnd = random.Random(key_to_seed(key))
    rnd.shuffle(indices)  # same permutation as during encryption
    # indices maps original_index -> permuted_position
    # We need inverse: permuted_position -> original_index
    inverse = [0] * n
    for orig_idx, perm_pos in enumerate(indices):
        inverse[perm_pos] = orig_idx
    unshuffled = [None] * n
    for i in range(n):
        unshuffled[inverse[i]] = pixels[i]
    out = Image.new('RGBA', (w, h))
    out.putdata(unshuffled)
    return out

def process_image(input_path, output_path, mode, method, key):
    img = Image.open(input_path)
    if method == 'xor':
        # XOR uses same function for encrypt & decrypt
        result = xor_process(img, key)
    elif method == 'shuffle':
        if mode == 'encrypt':
            result = shuffle_encrypt(img, key)
        else:
            result = shuffle_decrypt(img, key)
    else:
        raise ValueError("Unknown method")
    # Save result. If original had no alpha and we prefer no alpha, convert to RGB
    if result.mode == 'RGBA':
        # Try to save as PNG to preserve alpha; if user specified .jpg, convert to RGB
        if output_path.lower().endswith('.jpg') or output_path.lower().endswith('.jpeg'):
            result = result.convert('RGB')
    result.save(output_path)
    print(f"Saved {mode}ed image to: {output_path}")

def main():
    parser = argparse.ArgumentParser(description="Simple image encryption tool (xor, shuffle)")
    parser.add_argument('--mode', choices=['encrypt', 'decrypt'], required=True)
    parser.add_argument('--method', choices=['xor', 'shuffle'], required=True)
    parser.add_argument('--input', required=True, help="Input image path")
    parser.add_argument('--output', required=True, help="Output image path")
    parser.add_argument('--key', required=True, help="Secret key (string)")
    args = parser.parse_args()

    try:
        process_image(args.input, args.output, args.mode, args.method, args.key)
    except Exception as e:
        print("Error:", e, file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
