"""Build a separate copy. Run from any directory with Python 3.11 and Pandoc."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
TITLE = "民主计划经济的制度设计"
SOURCE = ROOT / TITLE / "复算资料"
BUILD = ROOT / "build"


def run(work, script):
    subprocess.run([sys.executable, "-X", "utf8", str(work / "_book" / script)],
                   cwd=work, check=True)


def main():
    parser = argparse.ArgumentParser(description="从 _book 生成独立的书稿副本")
    parser.add_argument("--pdf", action="store_true", help="另用本机 Chrome 生成 PDF 并核验资料包")
    args = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp)
        code = work / "_book"
        ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "part_[0-9]*.csv")
        shutil.copytree(ROOT / "_book", code, ignore=ignore)
        for item in SOURCE.iterdir():
            if item.is_dir() and item.name != "__pycache__":
                shutil.copytree(item, work / item.name, ignore=ignore)
            elif item.name.endswith(".html"):
                shutil.copy2(item, work / item.name)
        run(work, "make.py")
        # The separate equilibrium study predates the integrated retest.
        study = "民主计划经济_十年一般均衡"
        shutil.copytree(work / study, work / TITLE / "复算资料" / study, dirs_exist_ok=True)
        files = list((work / TITLE).glob(TITLE + ".*"))
        for path in files:
            old = ROOT / TITLE / path.name
            print(path.name, "与入库版本一致" if old.is_file() and path.read_bytes() == old.read_bytes()
                  else "与入库版有差异，请比较输出")
        if args.pdf:
            # Keep the archival render.cjs intact and resolve the local Node package only in the copy.
            js = code / "render.cjs"
            head, rest = js.read_text(encoding="utf8").split("\n", 1)
            if not head.startswith("const {chromium}=require("):
                raise RuntimeError("render.cjs 的加载方式已变化，请更新副本构建步骤")
            js.write_text("const {chromium}=require('playwright')\n" + rest, encoding="utf8")
            subprocess.run(["node", str(js)], cwd=work, check=True)
            run(work, "bundle.py")
            shutil.copy2(work / (TITLE + "_完整资料包.zip"), BUILD)
        shutil.copytree(work / TITLE, BUILD / TITLE, dirs_exist_ok=True)
    print(BUILD / TITLE)


if __name__ == "__main__":
    main()
