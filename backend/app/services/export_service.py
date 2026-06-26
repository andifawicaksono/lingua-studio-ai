"""Export and backup utilities — Anki .apkg, CSV, JSON, ZIP backup, restore."""

from __future__ import annotations

import asyncio
import csv
import hashlib
import io
import json
import random
import shutil
import sqlite3
import string
import struct
import tempfile
import time
import zipfile
from datetime import date
from pathlib import Path
from typing import Optional

from loguru import logger
from sqlalchemy import select

from app.config import get_settings
from app.database.connection import close_db, init_db, get_session_factory
from app.models.flashcard import Flashcard, FlashcardDeck
from app.models.vocabulary import UserVocabulary


# ── Anki package constants ────────────────────────────────────────────────────

_ANKI_MODEL_ID = 1_000_000_001
_ANKI_DECK_CFG_ID = 1


def _anki_csum(text: str) -> int:
    """Anki note checksum: first 4 bytes of SHA-1 of the sort field."""
    digest = hashlib.sha1(text.encode("utf-8")).digest()
    return struct.unpack(">I", digest[:4])[0]


def _anki_guid() -> str:
    """Random 10-char alphanumeric globally unique identifier for a note."""
    return "".join(random.choices(string.ascii_letters + string.digits, k=10))


def _anki_col_json(deck_id: int, deck_name: str) -> tuple[str, str, str, str]:
    """Return (conf, models, decks, dconf) JSON strings for the col table."""
    now_s = int(time.time())
    now_ms = now_s * 1000

    conf = json.dumps({
        "nextPos": 1, "estTimes": True, "activeDecks": [deck_id],
        "sortType": "noteFld", "timeLim": 0, "sortBackwards": False,
        "addToCur": True, "curDeck": deck_id, "newBury": True,
        "newSpread": 0, "dueCounts": True, "curModel": str(_ANKI_MODEL_ID),
        "collapseTime": 1200,
    })

    models = json.dumps({
        str(_ANKI_MODEL_ID): {
            "id": _ANKI_MODEL_ID, "name": "Basic", "type": 0,
            "mod": now_s, "usn": -1, "sortf": 0, "did": deck_id,
            "tmpls": [{
                "name": "Card 1", "ord": 0,
                "qfmt": "{{Front}}",
                "afmt": "{{FrontSide}}<hr id=answer>{{Back}}",
                "bqfmt": "", "bafmt": "", "did": None, "bfont": "", "bsize": 0,
            }],
            "flds": [
                {"name": "Front", "ord": 0, "sticky": False, "rtl": False,
                 "font": "Arial", "size": 20, "media": []},
                {"name": "Back",  "ord": 1, "sticky": False, "rtl": False,
                 "font": "Arial", "size": 20, "media": []},
            ],
            "css": (
                ".card{font-family:arial;font-size:20px;"
                "text-align:center;color:black;background-color:white;}"
            ),
            "latexPre": (
                "\\documentclass[12pt]{article}\n"
                "\\special{papersize=3in,5in}\n"
                "\\usepackage[utf8]{inputenc}\n"
                "\\usepackage{amssymb,amsmath}\n"
                "\\pagestyle{empty}\n"
                "\\setlength{\\parindent}{0in}\n"
                "\\begin{document}\n"
            ),
            "latexPost": "\\end{document}",
            "tags": [], "vers": [],
        }
    })

    decks = json.dumps({
        str(deck_id): {
            "id": deck_id, "name": deck_name, "conf": _ANKI_DECK_CFG_ID,
            "extendNew": 10, "extendRev": 50, "collapsed": False,
            "browserCollapsed": False, "desc": "", "dyn": 0,
            "mod": now_s, "usn": -1,
            "newToday": [0, 0], "revToday": [0, 0],
            "lrnToday": [0, 0], "timeToday": [0, 0],
        }
    })

    dconf = json.dumps({
        str(_ANKI_DECK_CFG_ID): {
            "id": _ANKI_DECK_CFG_ID, "mod": now_s, "name": "Default", "usn": -1,
            "maxTaken": 60, "timer": 0, "autoplay": True, "replayq": True,
            "new":   {"bury": True, "delays": [1, 10], "initialFactor": 2500,
                      "ints": [1, 4, 7], "order": 1, "perDay": 20},
            "lapse": {"delays": [10], "leechAction": 0, "leechFails": 8,
                      "minInt": 1, "mult": 0},
            "rev":   {"bury": True, "ease4": 1.3, "fuzz": 0.05, "ivlFct": 1,
                      "maxIvl": 36500, "minSpace": 1, "perDay": 200},
        }
    })

    return conf, models, decks, dconf


def _build_anki_db(
    deck_id: int,
    deck_name: str,
    cards: list[tuple[str, str, str]],  # (front, back, tags_space_sep)
    db_path: str,
) -> None:
    """Build a minimal collection.anki2 SQLite database synchronously."""
    con = sqlite3.connect(db_path)
    cur = con.cursor()

    cur.executescript("""
        CREATE TABLE col (
            id    INTEGER PRIMARY KEY,
            crt   INTEGER NOT NULL,
            mod   INTEGER NOT NULL,
            scm   INTEGER NOT NULL,
            ver   INTEGER NOT NULL,
            dty   INTEGER NOT NULL,
            usn   INTEGER NOT NULL,
            ls    INTEGER NOT NULL,
            conf  TEXT    NOT NULL,
            models TEXT   NOT NULL,
            decks TEXT    NOT NULL,
            dconf TEXT    NOT NULL,
            tags  TEXT    NOT NULL
        );
        CREATE TABLE notes (
            id    INTEGER PRIMARY KEY,
            guid  TEXT    NOT NULL,
            mid   INTEGER NOT NULL,
            mod   INTEGER NOT NULL,
            usn   INTEGER NOT NULL,
            tags  TEXT    NOT NULL,
            flds  TEXT    NOT NULL,
            sfld  TEXT    NOT NULL,
            csum  INTEGER NOT NULL,
            flags INTEGER NOT NULL,
            data  TEXT    NOT NULL
        );
        CREATE TABLE cards (
            id     INTEGER PRIMARY KEY,
            nid    INTEGER NOT NULL,
            did    INTEGER NOT NULL,
            ord    INTEGER NOT NULL,
            mod    INTEGER NOT NULL,
            usn    INTEGER NOT NULL,
            type   INTEGER NOT NULL,
            queue  INTEGER NOT NULL,
            due    INTEGER NOT NULL,
            ivl    INTEGER NOT NULL,
            factor INTEGER NOT NULL,
            reps   INTEGER NOT NULL,
            lapses INTEGER NOT NULL,
            left   INTEGER NOT NULL,
            odue   INTEGER NOT NULL,
            odid   INTEGER NOT NULL,
            flags  INTEGER NOT NULL,
            data   TEXT    NOT NULL
        );
        CREATE TABLE revlog (
            id      INTEGER PRIMARY KEY,
            cid     INTEGER NOT NULL,
            usn     INTEGER NOT NULL,
            ease    INTEGER NOT NULL,
            ivl     INTEGER NOT NULL,
            lastIvl INTEGER NOT NULL,
            factor  INTEGER NOT NULL,
            time    INTEGER NOT NULL,
            type    INTEGER NOT NULL
        );
        CREATE TABLE graves (
            usn  INTEGER NOT NULL,
            oid  INTEGER NOT NULL,
            type INTEGER NOT NULL
        );
        CREATE INDEX ix_notes_usn ON notes (usn);
        CREATE INDEX ix_cards_usn ON cards (usn);
        CREATE INDEX ix_cards_nid ON cards (nid);
        CREATE INDEX ix_cards_sched ON cards (did, queue, due);
        CREATE INDEX ix_revlog_usn ON revlog (usn);
        CREATE INDEX ix_revlog_cid ON revlog (cid);
    """)

    now_s = int(time.time())
    now_ms = now_s * 1000
    conf, models, decks, dconf = _anki_col_json(deck_id, deck_name)

    cur.execute(
        "INSERT INTO col VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (1, now_s, now_s, now_ms, 11, 0, -1, 0, conf, models, decks, dconf, "{}"),
    )

    for i, (front, back, tags) in enumerate(cards):
        note_id = now_ms + i
        card_id = now_ms + 10_000 + i
        tag_field = f" {tags} " if tags.strip() else ""
        flds = f"{front}\x1f{back}"
        csum = _anki_csum(front)

        cur.execute(
            "INSERT INTO notes VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (note_id, _anki_guid(), _ANKI_MODEL_ID, now_s, -1,
             tag_field, flds, front, csum, 0, ""),
        )
        cur.execute(
            "INSERT INTO cards VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (card_id, note_id, deck_id, 0, now_s, -1, 0, 0,
             card_id, 0, 0, 0, 0, 0, 0, 0, 0, ""),
        )

    con.commit()
    con.close()


# ── Flashcard → Anki ──────────────────────────────────────────────────────────

async def _load_deck_with_cards(deck_id: str) -> tuple[FlashcardDeck, list[Flashcard]]:
    factory = get_session_factory()
    async with factory() as session:
        deck = (
            await session.execute(
                select(FlashcardDeck).where(FlashcardDeck.id == deck_id)
            )
        ).scalar_one_or_none()
        if deck is None:
            raise ValueError(f"Deck '{deck_id}' not found")

        cards = list(
            (
                await session.execute(
                    select(Flashcard).where(Flashcard.deck_id == deck_id)
                )
            ).scalars().all()
        )
    return deck, cards


def _build_anki_package_sync(
    deck_id: int, deck_name: str, cards: list[tuple[str, str, str]], out_path: Path
) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "collection.anki2")
        _build_anki_db(deck_id, deck_name, cards, db_path)
        with zipfile.ZipFile(str(out_path), "w", zipfile.ZIP_DEFLATED) as zf:
            zf.write(db_path, "collection.anki2")
            zf.writestr("media", "{}")


async def export_flashcards_anki(deck_id: str) -> Path:
    """Export a flashcard deck as an Anki .apkg file. Returns the output path."""
    deck, cards_rows = await _load_deck_with_cards(deck_id)
    cfg = get_settings()
    out_path = cfg.EXPORTS_DIR / f"{deck.name}_anki.apkg"  # type: ignore[operator]

    # Build card tuples (front, back, tags)
    card_tuples = [(c.front, c.back, "") for c in cards_rows]

    # Stable integer deck id from first 8 hex chars of deck UUID
    int_did = int(deck_id.replace("-", "")[:8], 16) % (2**31)

    await asyncio.to_thread(
        _build_anki_package_sync, int_did, deck.name, card_tuples, out_path
    )
    logger.info("Anki export written: {}", out_path)
    return out_path


# ── Flashcard → CSV ───────────────────────────────────────────────────────────

def _write_csv_sync(rows: list[dict], out_path: Path) -> None:
    fields = ["word", "reading", "definition", "example", "cefr_level", "status"]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


async def export_flashcards_csv(deck_id: str) -> Path:
    """Export a flashcard deck as a CSV file. Returns the output path."""
    deck, cards_rows = await _load_deck_with_cards(deck_id)
    cfg = get_settings()
    out_path = cfg.EXPORTS_DIR / f"{deck.name}_flashcards.csv"  # type: ignore[operator]

    factory = get_session_factory()
    rows: list[dict] = []

    for card in cards_rows:
        row: dict = {
            "word": card.front,
            "reading": "",
            "definition": card.back,
            "example": card.example or "",
            "cefr_level": "",
            "status": "new",
        }
        # Enrich from linked vocabulary if available
        if card.vocabulary_id:
            async with factory() as session:
                uv = (
                    await session.execute(
                        select(UserVocabulary).where(UserVocabulary.id == card.vocabulary_id)
                    )
                ).scalar_one_or_none()
                if uv:
                    row["status"] = uv.status
                    if uv.word:
                        row["reading"] = uv.word.reading or ""
                        row["cefr_level"] = uv.word.cefr_level or ""
        rows.append(row)

    await asyncio.to_thread(_write_csv_sync, rows, out_path)
    logger.info("CSV export written: {}", out_path)
    return out_path


# ── Vocabulary → JSON ─────────────────────────────────────────────────────────

async def export_vocabulary_json(language: Optional[str] = None) -> Path:
    """Export user vocabulary to JSON. Returns the output path."""
    cfg = get_settings()
    lang_suffix = f"_{language}" if language else ""
    out_path = cfg.EXPORTS_DIR / f"vocabulary{lang_suffix}.json"  # type: ignore[operator]

    factory = get_session_factory()
    async with factory() as session:
        stmt = select(UserVocabulary)
        rows = list((await session.execute(stmt)).scalars().all())

    records: list[dict] = []
    for uv in rows:
        word = uv.word
        if language and (word is None or word.language_code != language):
            continue
        records.append({
            "id": uv.id,
            "word": word.word if word else None,
            "language_code": word.language_code if word else None,
            "reading": word.reading if word else None,
            "definition": word.definition if word else None,
            "cefr_level": word.cefr_level if word else None,
            "status": uv.status,
            "notes": uv.notes,
            "saved_at": uv.saved_at,
            "last_reviewed_at": uv.last_reviewed_at,
            "review_count": uv.review_count,
            "interval_days": uv.interval_days,
            "next_review_at": uv.next_review_at,
        })

    def _write_json() -> None:
        out_path.write_text(
            json.dumps({"exported_at": date.today().isoformat(), "records": records},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    await asyncio.to_thread(_write_json)
    logger.info("JSON vocabulary export written: {}", out_path)
    return out_path


# ── Full backup → ZIP ─────────────────────────────────────────────────────────

def _build_backup_sync(db_path: Path, exports_dir: Path, out_path: Path) -> None:
    today = date.today().isoformat()
    with zipfile.ZipFile(str(out_path), "w", zipfile.ZIP_DEFLATED) as zf:
        if db_path.exists():
            zf.write(str(db_path), f"backup_{today}/lingua.db")

        if exports_dir.exists():
            for item in exports_dir.iterdir():
                if item.is_file():
                    zf.write(str(item), f"backup_{today}/exports/{item.name}")


async def backup_all() -> Path:
    """Create a ZIP backup of the database and exports. Returns the output path."""
    cfg = get_settings()
    today = date.today().isoformat()
    out_path = cfg.EXPORTS_DIR / f"lingua_backup_{today}.zip"  # type: ignore[operator]

    await asyncio.to_thread(
        _build_backup_sync,
        cfg.DB_PATH,           # type: ignore[arg-type]
        cfg.EXPORTS_DIR,       # type: ignore[arg-type]
        out_path,
    )
    logger.info("Backup written: {}", out_path)
    return out_path


# ── Restore from ZIP ──────────────────────────────────────────────────────────

def _validate_and_extract_db_sync(zip_path: Path) -> bytes:
    """Validate backup ZIP and return the raw SQLite DB bytes."""
    with zipfile.ZipFile(str(zip_path), "r") as zf:
        names = zf.namelist()
        db_entry = next(
            (n for n in names if n.endswith("lingua.db")), None
        )
        if db_entry is None:
            raise ValueError(
                "Invalid backup: ZIP does not contain a 'lingua.db' file."
            )
        return zf.read(db_entry)


async def restore_backup(zip_path: Path) -> dict:
    """Restore a backup ZIP. Closes DB, replaces file, reinitialises connection."""
    cfg = get_settings()
    db_path: Path = cfg.DB_PATH  # type: ignore[assignment]

    # Validate and extract DB bytes (blocking I/O in thread)
    db_bytes = await asyncio.to_thread(_validate_and_extract_db_sync, zip_path)

    # Take DB snapshot before replacing
    backup_copy = db_path.with_suffix(".db.bak")

    def _replace_db() -> None:
        if db_path.exists():
            shutil.copy2(str(db_path), str(backup_copy))
        db_path.write_bytes(db_bytes)

    # Close active connections, replace file, reinitialise
    await close_db()
    await asyncio.to_thread(_replace_db)
    await init_db()

    # Clean up temp backup copy
    await asyncio.to_thread(lambda: backup_copy.unlink(missing_ok=True))

    logger.info("Backup restored successfully from {}", zip_path)
    return {"restored": True, "db_path": str(db_path)}
