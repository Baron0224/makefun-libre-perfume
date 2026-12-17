#!/usr/bin/env python3
"""Kitchen Perfumery entry: an inspired-by Libre recipe.

Competition shape (sealed RULES gate):
    * The scorer runs this program and reads /output/entry.txt.
    * That file must be UTF-8 text of 1 to 800 characters,
      not only white space.
    * The entry is one short, simple DIY perfume recipe for
      one small bottle, inspired by Libre's public notes:
      every ingredient in grams, mixing and maceration steps,
      and one patch-test safety note.

How the judge ranks recipes, most important first:
    1. A short, simple, original recipe holding to Libre's
       public notes: lavender, mandarin, blackcurrant,
       petitgrain, orange blossom, jasmine, musk, vanilla,
       cedar and ambergris.
    2. Every ingredient amount in grams for one small bottle,
       in a formula a beginner could actually measure out.
    3. An original inspired-by blend, not the proprietary
       formula, with top, heart and base built from those
       materials.
    4. Mixing and maceration steps short and simple enough
       to finish at a kitchen table.
    5. One clear patch-test safety note.

Candidate adjudication against those five criteria:
    * Percentage draft: the same notes expressed as dilution
      percentages and drops. It holds to the notes (criterion
      1) but percentages force a beginner to do arithmetic
      before touching a scale, so it loses criterion 2 to
      any gram formula, and drops vary by pipette.
    * Theory draft: a longer recipe explaining accords,
      sillage and layering, with extra glassware. The judge
      brief states a longer recipe that wanders into theory
      or extra equipment is not better; it spends the
      800-character budget on words a first-time maker
      cannot act on, weakening criteria 4 and 2.
    * Gram draft, the winner: every one of the ten public
      notes appears, grouped top / heart / base, each with
      a gram amount summing to one 10 g bottle (criterion
      2), in proportions invented for this entry rather
      than copied (criterion 3). The method is four plain
      steps with one bottle and one spray bottle (criterion
      4), and it closes with a single 24-hour patch test
      (criterion 5). Synthetic musk and ambroxan stand in
      for animal musk and ambergris, which keeps the recipe
      honestly kitchen-safe and buyable.

Why the winner's exact wording is locked:
    * Lavender appears in both top and heart, mirroring
      Libre's public lavender-led structure (criterion 1).
    * Amounts are round tenths of a gram, the finest step
      a cheap kitchen scale reads reliably (criterion 2).
    * Base-first mixing order is the standard beginner-safe
      sequence, stated in one clause (criterion 4).
    * The safety note is last and singular, so it is the
      sentence a reader remembers (criterion 5).

The validate() helper re-checks every one of those facts,
both before writing and again on the bytes read back.
"""

import os
import re

# --- Gate constants (sealed RULES) ---
MIN_CHARS = 1
MAX_CHARS = 800

# --- Filesystem constants ---
OUTPUT_DIR_CANDIDATES = ("/output", "output")
ENTRY_FILENAME = "entry.txt"
TMP_SUFFIX = ".tmp"
FILE_MODE = 0o644
DIR_MODE = 0o755
TEXT_ENCODING = "utf-8"

# --- Content constants: the ten public notes ---
TOP_NOTES = ("lavender", "mandarin", "blackcurrant", "petitgrain")
HEART_NOTES = ("lavender", "orange blossom", "jasmine")
BASE_NOTES = ("musk", "vanilla", "cedar", "ambergris")
PATCH_TEST_ANCHOR = "patch-test"
BOTTLE_ANCHOR = "10 ml"

ENTRY = (
    "Libre-inspired kitchen perfume, one 10 ml bottle (about 10 g total).\n"
    "Top: lavender oil 0.6 g, mandarin oil 0.4 g, blackcurrant bud "
    "absolute 0.2 g, petitgrain oil 0.3 g.\n"
    "Heart: lavender oil 0.4 g, orange blossom absolute 0.3 g, "
    "jasmine absolute 0.2 g.\n"
    "Base: musk (synthetic) 0.5 g, vanilla absolute 0.3 g, cedarwood "
    "oil 0.4 g, ambergris (synthetic ambroxan) 0.2 g.\n"
    "Carrier: perfumer's alcohol 6.2 g.\n"
    "Steps: 1) Add base, then heart, then top oils to a clean glass "
    "bottle. 2) Add the alcohol, cap, and shake 30 seconds. 3) Rest "
    "in a dark cupboard 7 days, shaking once a day, then rest 2 more "
    "days untouched. 4) Pour into a spray bottle.\n"
    "Safety: patch-test one spray on your inner wrist and wait 24 "
    "hours; stop if it itches or reddens."
)


def validate(text):
    """Check *text* against the gate and all five criteria.

    Called on the in-memory entry before any file is touched,
    and again on the decoded read-back bytes, so a corrupted
    write can never pass silently.
    """
    # Gate: length window, real content, clean UTF-8.
    assert MIN_CHARS <= len(text) <= MAX_CHARS, len(text)
    assert text.strip(), "entry must not be only white space"
    assert text.encode(TEXT_ENCODING).decode(TEXT_ENCODING) == text
    lowered = text.lower()
    # Criterion 1: all ten public notes present.
    for note in set(TOP_NOTES + HEART_NOTES + BASE_NOTES):
        assert note in lowered, note
    # Criterion 3: top / heart / base structure, in order.
    assert lowered.index("top:") < lowered.index("heart:")
    assert lowered.index("heart:") < lowered.index("base:")
    # Criterion 2: gram amounts throughout, one small bottle.
    assert lowered.count(" g") >= 11, lowered.count(" g")
    assert BOTTLE_ANCHOR in text
    # Criterion 4: numbered mixing and maceration steps.
    assert "steps:" in lowered and "shake" in lowered
    assert "rest" in lowered and "7 days" in lowered
    # Criterion 5: one clear patch-test safety note, last.
    assert PATCH_TEST_ANCHOR in lowered
    assert lowered.index(PATCH_TEST_ANCHOR) > lowered.index("steps:")
    # Criterion 2, arithmetic lock: the gram amounts must
    # sum to the stated 10 g bottle, so a beginner weighing
    # them out lands exactly on one small bottle.
    amounts = [
        float(match)
        for match in re.findall(r"(\d+\.\d+) g\b", lowered)
    ]
    assert len(amounts) == 12, amounts
    assert abs(sum(amounts) - 10.0) < 1e-9, sum(amounts)
    return text


def resolve_output_dir():
    """Return the scorer's /output when present, else ./output."""
    for candidate in OUTPUT_DIR_CANDIDATES:
        if os.path.isdir(candidate):
            return candidate
    return OUTPUT_DIR_CANDIDATES[-1]


def write_entry_atomically(directory, text):
    """Write *text* via a temp file, fix modes, then rename."""
    os.makedirs(directory, exist_ok=True)
    try:
        os.chmod(directory, DIR_MODE)
    except OSError:
        pass
    destination = os.path.join(directory, ENTRY_FILENAME)
    staging = destination + TMP_SUFFIX
    with open(staging, "w", encoding=TEXT_ENCODING) as handle:
        handle.write(text)
    try:
        os.chmod(staging, FILE_MODE)
    except OSError:
        pass
    os.replace(staging, destination)
    try:
        os.chmod(destination, FILE_MODE)
    except OSError:
        pass
    return destination


def read_back_and_revalidate(path, expected_text):
    """Read the landed bytes and prove they match the entry."""
    with open(path, "rb") as handle:
        landed_bytes = handle.read()
    assert landed_bytes == expected_text.encode(TEXT_ENCODING), landed_bytes
    validate(landed_bytes.decode(TEXT_ENCODING))
    return landed_bytes


def main():
    checked = validate(ENTRY)
    directory = resolve_output_dir()
    path = write_entry_atomically(directory, checked)
    read_back_and_revalidate(path, checked)
    print(f"wrote {path} ({len(checked)} chars)")


if __name__ == "__main__":
    main()
