"""Measure how wrong `chars / 4` is on one of your own files.

    pip install tiktoken
    python scripts/tokenize_file.py prompt.txt
    python scripts/tokenize_file.py --encoding o200k_base prompt.txt

Prints chars, tokens, chars-per-token, the chars/4 estimate and its error.
"""
import argparse
import math
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", help="text file to measure")
    ap.add_argument("--encoding", default="cl100k_base", help="tiktoken encoding (cl100k_base, o200k_base, ...)")
    args = ap.parse_args()

    try:
        import tiktoken
    except ImportError:
        print("tiktoken is required for this script: pip install tiktoken")
        return 1

    text = Path(args.path).read_text(encoding="utf-8", errors="replace")
    enc = tiktoken.get_encoding(args.encoding)

    chars = len(text)
    tokens = len(enc.encode(text))
    if tokens == 0:
        print("empty input")
        return 1

    est = math.ceil(chars / 4)
    err = (est - tokens) / tokens * 100

    print(f"file      {args.path}")
    print(f"encoding  {args.encoding}")
    print(f"chars     {chars:,}")
    print(f"tokens    {tokens:,}")
    print(f"chars/tok {chars / tokens:.3f}")
    print(f"chars/4   {est:,}  ({err:+.2f}% vs actual)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
