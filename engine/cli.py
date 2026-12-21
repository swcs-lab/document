"""Argumen CLI standar untuk generate.py tiap jenis dokumen."""
import argparse


def parse_args(description, config, data, out, argv=None):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--config", default=str(config))
    parser.add_argument("--data", default=str(data))
    parser.add_argument("--out", default=str(out))
    return parser.parse_args(argv)
