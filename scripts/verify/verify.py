#!/usr/bin/env python3
"""Verificação dos requisitos de cada fase.

Uso:
    python3 scripts/verify/verify.py fase1            # verificação completa
    python3 scripts/verify/verify.py fase1 --quick    # só checagens estáticas (segundos)
    python3 scripts/verify/verify.py all              # todas as fases já entregues

O resultado vai para docs/evidencias/<fase>/. Sai com código 1 se algo falhar.
"""

import argparse
import importlib
import sys

PHASES = ["fase1", "fase2", "fase3", "fase4"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("phase", choices=[*PHASES, "all"])
    parser.add_argument("--quick", action="store_true", help="apenas checagens estáticas")
    args = parser.parse_args()

    status = 0
    for phase in PHASES if args.phase == "all" else [args.phase]:
        status |= importlib.import_module(phase).main(quick=args.quick)
    return status


if __name__ == "__main__":
    sys.exit(main())
