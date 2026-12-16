#!/usr/bin/env python3
"""Compatibilidad: Lumbre fue renombrado a Glifo."""
from glifo import main
import sys

if __name__ == '__main__':
    print("[aviso] 'lumbre.py' fue renombrado a 'glifo.py' y el lenguaje usa .glf. Usa glifo.", file=sys.stderr)
    sys.exit(main(sys.argv))
