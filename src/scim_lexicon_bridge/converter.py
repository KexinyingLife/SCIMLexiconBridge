from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
IMEWLCONVERTER_DLL = (
    PROJECT_ROOT
    / "third_party/imewlconverter/src/ImeWlConverterCmd/bin/Release/net10.0/ImeWlConverterCmd.dll"
)
IMEWLCONVERTER_CSPROJ = PROJECT_ROOT / "third_party/imewlconverter/src/ImeWlConverterCmd/ImeWlConverterCmd.csproj"
DOTNET = "/opt/homebrew/bin/dotnet"


def ensure_imewlconverter_built() -> None:
    if IMEWLCONVERTER_DLL.exists():
        return
    subprocess.run(
        [DOTNET, "build", str(IMEWLCONVERTER_CSPROJ), "-c", "Release"],
        check=True,
        text=True,
        capture_output=True,
    )


def list_supported_formats() -> str:
    ensure_imewlconverter_built()
    result = subprocess.run(
        [DOTNET, str(IMEWLCONVERTER_DLL), "--list-formats"],
        check=True,
        text=True,
        capture_output=True,
    )
    return result.stdout


def convert_to_ggpy(input_format: str, input_files: list[Path]) -> Path:
    ensure_imewlconverter_built()
    temp_dir = Path(tempfile.mkdtemp(prefix="scim-lexicon-bridge-"))
    output = temp_dir / "converted.txt"
    cmd = [
        DOTNET,
        str(IMEWLCONVERTER_DLL),
        "-i",
        input_format,
        "-o",
        "ggpy",
        "-O",
        str(output),
        *[str(p) for p in input_files],
    ]
    subprocess.run(cmd, check=True, text=True, capture_output=True)
    if not output.exists():
        raise FileNotFoundError("转换器没有生成预期输出文件")
    return output


def parse_ggpy_text(path: Path) -> list[tuple[str, str]]:
    content = path.read_text("gb18030")
    rows: list[tuple[str, str]] = []
    for line in content.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        surface = parts[0].strip()
        reading = parts[2].strip()
        if not surface or not reading:
            continue
        rows.append((surface, reading))
    return rows
