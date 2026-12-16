import argparse
import json
from pathlib import Path

from reconciliar import base, run


def panel(rows, demo=False):
    payload = (
        json.dumps({"rows": rows, "demo": demo}, ensure_ascii=False)
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )
    return (
        (base / "painel.html")
        .read_text(encoding="utf-8")
        .replace("__EXAMPLE__", payload)
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--movimentos", type=Path)
    args.add_argument("--faturas", type=Path)
    args.add_argument("--html", type=Path, required=True)
    opt = args.parse_args()
    if bool(opt.movimentos) != bool(opt.faturas):
        args.error("Indique os dois ficheiros CSV.")
    if opt.html.exists():
        args.error("Escolha um novo ficheiro de saída.")
    opt.html.write_text(
        panel(run(opt.movimentos, opt.faturas), demo=not opt.movimentos),
        encoding="utf-8",
    )
