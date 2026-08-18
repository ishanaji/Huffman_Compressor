"""
Huffman Coding File Compressor
--------------------------------
Compresses text files using Huffman coding: builds a binary tree from
character frequencies (via a min-heap/priority queue), assigns shorter
bit-codes to frequent characters, and packs the encoded bits into real
bytes on disk (not just a simulated bit string).

Data structures used:
- HashMap (dict)      -> character frequency table, code table
- Priority Queue/Heap -> heapq, to repeatedly merge the two lowest-freq nodes
- Binary Tree         -> Huffman tree (Node objects with .left / .right)

Usage:
    python huffman_compressor.py compress input.txt output.huff
    python huffman_compressor.py decompress output.huff restored.txt
"""

import heapq
import pickle
import sys
from collections import Counter
from dataclasses import dataclass, field
from typing import Optional


@dataclass(order=True)
class Node:
    freq: int
    char: Optional[str] = field(default=None, compare=False)
    left: Optional["Node"] = field(default=None, compare=False)
    right: Optional["Node"] = field(default=None, compare=False)


class HuffmanCoding:
    def __init__(self):
        self.codes: dict[str, str] = {}          # char -> bitstring
        self.reverse_codes: dict[str, str] = {}   # bitstring -> char

    # ---------- Tree construction ----------

    def _build_tree(self, text: str) -> Node:
        freq_table = Counter(text)  # HashMap of char -> frequency

        # Edge case: file with only one distinct character
        if len(freq_table) == 1:
            (only_char, freq), = freq_table.items()
            return Node(freq=freq, char=only_char)

        heap = [Node(freq=f, char=c) for c, f in freq_table.items()]
        heapq.heapify(heap)  # O(n) heap construction

        while len(heap) > 1:
            left = heapq.heappop(heap)
            right = heapq.heappop(heap)
            merged = Node(freq=left.freq + right.freq, left=left, right=right)
            heapq.heappush(heap, merged)

        return heap[0]

    def _generate_codes(self, node: Node, current_code: str = ""):
        if node is None:
            return
        if node.char is not None:  # leaf node
            code = current_code or "0"  # handle single-char edge case
            self.codes[node.char] = code
            self.reverse_codes[code] = node.char
            return
        self._generate_codes(node.left, current_code + "0")
        self._generate_codes(node.right, current_code + "1")

    # ---------- Encoding ----------

    def _text_to_bits(self, text: str) -> str:
        return "".join(self.codes[c] for c in text)

    def _pad_bits(self, bit_string: str) -> str:
        extra_padding = (8 - len(bit_string) % 8) % 8
        bit_string += "0" * extra_padding
        # store padding amount in an 8-bit header
        padded_info = "{0:08b}".format(extra_padding)
        return padded_info + bit_string

    def _bits_to_bytes(self, bit_string: str) -> bytearray:
        b = bytearray()
        for i in range(0, len(bit_string), 8):
            byte = bit_string[i:i + 8]
            b.append(int(byte, 2))
        return b

    def compress(self, input_path: str, output_path: str):
        with open(input_path, "r", encoding="utf-8") as f:
            text = f.read()

        if not text:
            raise ValueError("Input file is empty")

        root = self._build_tree(text)
        self.codes.clear()
        self.reverse_codes.clear()
        self._generate_codes(root)

        bit_string = self._text_to_bits(text)
        padded_bits = self._pad_bits(bit_string)
        packed_bytes = self._bits_to_bytes(padded_bits)

        # Store the code table alongside the payload so decompression
        # doesn't need the original file.
        with open(output_path, "wb") as f:
            pickle.dump(self.reverse_codes, f)
            f.write(packed_bytes)

        original_size = len(text.encode("utf-8"))
        compressed_size = len(packed_bytes)
        ratio = 100 * (1 - compressed_size / original_size)
        print(f"Original size:   {original_size:,} bytes")
        print(f"Compressed size: {compressed_size:,} bytes")
        print(f"Compression:     {ratio:.1f}%")
        return ratio

    # ---------- Decoding ----------

    def decompress(self, input_path: str, output_path: str):
        with open(input_path, "rb") as f:
            reverse_codes = pickle.load(f)
            packed_bytes = f.read()

        bit_string = "".join(f"{byte:08b}" for byte in packed_bytes)

        padding_info = bit_string[:8]
        extra_padding = int(padding_info, 2)
        bit_string = bit_string[8:]
        if extra_padding:
            bit_string = bit_string[:-extra_padding]

        current_code = ""
        decoded_chars = []
        for bit in bit_string:
            current_code += bit
            if current_code in reverse_codes:
                decoded_chars.append(reverse_codes[current_code])
                current_code = ""

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("".join(decoded_chars))

        print(f"Decompressed -> {output_path}")


def main():
    if len(sys.argv) != 4:
        print("Usage:")
        print("  python huffman_compressor.py compress <input.txt> <output.huff>")
        print("  python huffman_compressor.py decompress <input.huff> <output.txt>")
        sys.exit(1)

    mode, in_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    huff = HuffmanCoding()

    if mode == "compress":
        huff.compress(in_path, out_path)
    elif mode == "decompress":
        huff.decompress(in_path, out_path)
    else:
        print(f"Unknown mode: {mode}")
        sys.exit(1)


if __name__ == "__main__":
    main()
