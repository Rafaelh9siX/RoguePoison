# /// script
# requires-python = ">=3.10"
# ///
"""Plants one bug at a time in a temp copy of RoguePoison.lua and says whether test_layout.py
notices. Run by hand after changing the bar's logic: uv run tests/mutate.py

An edit whose code is gone prints STALE: write it again for the new code, or drop it. Exits 1 when
a bug goes unnoticed (MISSED) or an edit is stale."""
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
POISONS = "  for _, p in ipairs(poisons) do tinsert(list, p) end\n"
SUBCLASS = "  local subclass = select(7, GetItemInfoInstant(weapon))\n"
STONES = """  for _, s in ipairs(stones) do
    if s.fits[subclass] then tinsert(list, s) end
  end
"""
# Name -> (code, the same code with a bug in it).
MUTATIONS = {
    "stones before poisons": (POISONS + SUBCLASS + STONES, SUBCLASS + STONES + POISONS),
    "no axes": ("local SHARP = { [0] = true, [1] = true,", "local SHARP = {"),
    "wrong required level": ("id = 12404, level = 35", "id = 12404, level = 60"),
    "wrong item id": ("id = 2863,", "id = 2864,"),
    "Elemental on a fishing pole": ("local MELEE = {}", "local MELEE = { [20] = true }"),
    "/rpoison stones in combat": ('msg == "stones" then\n    if InCombatLockdown() then',
                                  'msg == "stones" then\n    if false then'),
    "width from the last row": ("n = math.max(n, #e.coats)", "n = #e.coats"),
    "two buttons at most": ("local b, p = row.buttons[j], e.coats[j]",
                            "local b, p = row.buttons[j], j <= 2 and e.coats[j] or nil"),
    "checkbox not refreshed": ("  stonesCheck:SetChecked(stonesOn())\n", ""),
    "bar closes without a word": ('  if not panel:IsShown() then\n    say("stones off',
                                  '  if false then\n    say("stones off'),
}


def main():
    source = (ROOT / "RoguePoison.lua").read_text(encoding="utf-8")
    failed = False
    with tempfile.TemporaryDirectory() as tmp:
        copy = pathlib.Path(tmp)
        (copy / "tests").mkdir()
        shutil.copy(ROOT / "tests" / "test_layout.py", copy / "tests")

        def passes(text):
            (copy / "RoguePoison.lua").write_text(text, encoding="utf-8")
            return subprocess.run(["uv", "run", "-q", str(copy / "tests" / "test_layout.py")],
                                  capture_output=True).returncode == 0

        if not passes(source):
            sys.exit("test_layout.py fails on the code as it is: fix that first")
        for name, (code, bug) in MUTATIONS.items():
            if source.count(code) != 1:
                verdict = "STALE"
            else:
                verdict = "MISSED" if passes(source.replace(code, bug)) else "caught"
            failed = failed or verdict != "caught"
            print(f"{verdict:7} {name}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
