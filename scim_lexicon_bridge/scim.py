from __future__ import annotations

import shutil
import sqlite3
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


USER_DB = Path.home() / "Library/Dictionaries/DynamicPhraseLexicon_zh_Hans.db"
SCIM_LM_DIR = Path.home() / "Library/Containers/com.apple.inputmethod.SCIM/Data/Library/LanguageModeling/zh_Hans-dynamic.lm"
LEX_DB = SCIM_LM_DIR / "lexdb.dat"
CACHE_FILE = SCIM_LM_DIR / "cache.dat"
RESTORE_FILES = [
    "DynamicPhraseLexicon_zh_Hans.db",
    "lexdb.dat",
    "dynamic.dat",
    "meta.dat",
    "tags.dat",
]


@dataclass
class ImportStats:
    added_user_rows: int
    added_lex_rows: int


def normalize_reading(raw: str) -> tuple[str, str]:
    normalized = raw.strip().lower().replace("u:", "ü").replace("'", " ")
    syllables = [part.replace("ü", "v") for part in normalized.split() if part]
    return "".join(syllables), "".join(str(len(part)) for part in syllables)


def encode_utf16le(text: str) -> bytes:
    return text.encode("utf-16le")


def backup_current_state(backup_root: Path) -> Path:
    backup_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out = backup_root / f"backup-{stamp}"
    out.mkdir(parents=True, exist_ok=True)
    mapping = {
        USER_DB: "DynamicPhraseLexicon_zh_Hans.db",
        LEX_DB: "lexdb.dat",
        SCIM_LM_DIR / "dynamic.dat": "dynamic.dat",
        SCIM_LM_DIR / "meta.dat": "meta.dat",
        SCIM_LM_DIR / "tags.dat": "tags.dat",
    }
    for src, name in mapping.items():
        shutil.copy2(src, out / name)
    return out


def list_backups(backup_root: Path) -> list[Path]:
    if not backup_root.exists():
        return []
    return sorted([p for p in backup_root.iterdir() if p.is_dir()], reverse=True)


def restore_backup(backup_dir: Path) -> None:
    file_map = {
        "DynamicPhraseLexicon_zh_Hans.db": USER_DB,
        "lexdb.dat": LEX_DB,
        "dynamic.dat": SCIM_LM_DIR / "dynamic.dat",
        "meta.dat": SCIM_LM_DIR / "meta.dat",
        "tags.dat": SCIM_LM_DIR / "tags.dat",
    }
    for name, dest in file_map.items():
        src = backup_dir / name
        if not src.exists():
            raise FileNotFoundError(f"备份缺少文件: {src}")
        shutil.copy2(src, dest)
    refresh_input_method()


def refresh_input_method() -> None:
    if CACHE_FILE.exists():
        CACHE_FILE.unlink()
    subprocess.run(
        ["zsh", "-lc", "killall -9 SCIM_Extension TextInputSwitcher TextInputMenuAgent 2>/dev/null || true; sleep 3"],
        check=True,
        text=True,
        capture_output=True,
    )


def import_entries(entries: list[tuple[str, str]]) -> ImportStats:
    user_conn = sqlite3.connect(USER_DB)
    lex_conn = sqlite3.connect(LEX_DB)
    user_conn.execute("PRAGMA busy_timeout=5000")
    lex_conn.execute("PRAGMA busy_timeout=5000")
    try:
        existing_user = set(user_conn.execute("SELECT Surface, Reading FROM Words"))
        existing_lex = set(lex_conn.execute("SELECT Surface, PinyinReading FROM Words"))
        next_identifier = user_conn.execute("SELECT IFNULL(MAX(Identifier), 0) + 1 FROM Words").fetchone()[0]
        next_seed = user_conn.execute("SELECT LastSeedValue + 1 FROM Assist WHERE Identifier = 1").fetchone()[0]
        next_token_id = lex_conn.execute("SELECT IFNULL(MAX(TokenID), 12582912) + 1 FROM Words").fetchone()[0]

        user_rows: list[tuple] = []
        lex_rows: list[tuple] = []
        for surface, raw_reading in entries:
            if len(surface) <= 1:
                continue
            reading, syllable_lengths = normalize_reading(raw_reading)
            if not reading:
                continue

            surface_utf16 = encode_utf16le(surface)
            reading_utf16 = encode_utf16le(reading)
            user_key = (surface_utf16, reading_utf16)
            if user_key not in existing_user:
                user_rows.append(
                    (
                        next_identifier,
                        next_seed,
                        reading_utf16,
                        surface_utf16,
                        encode_utf16le(syllable_lengths),
                        encode_utf16le(str(len(surface))),
                    )
                )
                existing_user.add(user_key)
                next_identifier += 1
                next_seed += 1

            surface_utf8 = surface.encode("utf-8")
            reading_utf8 = reading.encode("utf-8")
            lex_key = (surface_utf8, reading_utf8)
            if lex_key not in existing_lex:
                lex_rows.append(
                    (
                        next_token_id,
                        surface_utf8,
                        reading_utf8,
                        syllable_lengths.encode("utf-8"),
                    )
                )
                existing_lex.add(lex_key)
                next_token_id += 1

        user_conn.execute("BEGIN IMMEDIATE")
        if user_rows:
            user_conn.executemany(
                """
                INSERT INTO Words
                (Identifier, Seed, Reading, Surface, Syllables, WordLengths, ReservedString, ReservedInteger)
                VALUES (?, ?, ?, ?, ?, ?, NULL, 0)
                """,
                user_rows,
            )
            user_conn.execute(
                """
                UPDATE Assist
                SET LastSeedValue = ?,
                    LastUpdateTime = strftime('%s','now') - 978307200,
                    Version = Version + 1
                WHERE Identifier = 1
                """,
                (next_seed - 1,),
            )
        user_conn.commit()

        lex_conn.execute("BEGIN IMMEDIATE")
        if lex_rows:
            lex_conn.executemany(
                "INSERT INTO Words (TokenID, Surface, PinyinReading, PinyinSyllableLengths) VALUES (?, ?, ?, ?)",
                lex_rows,
            )
        lex_conn.commit()
        return ImportStats(added_user_rows=len(user_rows), added_lex_rows=len(lex_rows))
    except Exception:
        user_conn.rollback()
        lex_conn.rollback()
        raise
    finally:
        user_conn.close()
        lex_conn.close()
