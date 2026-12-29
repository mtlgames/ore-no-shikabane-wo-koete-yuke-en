"""Assign source IDs to screen fields. Offsets are file offsets in the retail script."""
import re

ENEMY_TABLE = (0x880F8, 0x88624, 0x8852C, 0x880FC, 0x88004, 0x88900,
               0x88A30, 0x88FA0, 0x88A3C)


def item_fields(row):
    # Pointers to the very same string can occupy several record columns.
    # Only take aligned in-EXE pointers in identified tables, never write them.
    groups = set()
    for ref in row["ptr"]:
        if not ref.startswith("p"):
            continue
        p = int(ref[1:], 16)
        for start, end, stride in ((0x42038, 0x42770, 28), (0x42770, 0x42C44, 12),
                                   (0x42C44, 0x45EA0, 28)):
            if start <= p < end:
                column = (p-start) % stride
                if column == 0:
                    groups.update(("inventory", "detail-name", "loot"))
                    if start == 0x42C44:
                        groups.add("equipment")
                elif column == 4:
                    groups.add("reading")
                elif column == 8:
                    groups.add("effect")
        if 0x45EA0 <= p < 0x45EA0 + 87*40:
            groups.add("reading" if (p-0x45EA0) % 40 == 0 else "effect")
    return sorted(groups)


def exclusion(row):
    kind, jp = row["kind"], row["jp"]
    if kind in ("ascii", "controls"):
        return kind
    # The BIOS code points ①..⑦ stand for custom icons. In the stats
    # panels the game uses BR and colour controls to construct whole charts.
    body = re.sub(r"\{[^}]+\}", "", jp)
    if (re.search("[①-⑦─-╿]", body)
            and re.fullmatch(r"[\s①-⑳─-╿★○▲●◆◇△▼▽■□＋－／％×＝∥→←]+", body)):
        return "diagram"
    # Developer console output. LF in this compiler's literal strings is
    # different from the game interpreter's BR and the movie player's LF.
    key, suffix = row["id"].rsplit("_", 1)
    p = int(suffix, 16)
    if (key == "SCPS_100" and p < 0x287C or
            "{lf}" in jp and ("%" in jp or "発見" in jp or "エラー" in jp) or
            "party num =" in jp or "データ番号未定義[" in jp):
        return "diagnostic"
    return None


def groups(row):
    if exclusion(row):
        return ()
    key, suffix = row["id"].rsplit("_", 1)
    p = int(suffix, 16)
    jp, kind = row["jp"], row["kind"]
    if key == "DINTER" or (key == "OPEN" and 0x24 <= p < 0x748):
        return ("caption",)
    if kind == "deity":
        return ("god",)
    if kind == "spell":
        return ("spell", "battle-text")
    if kind == "keyboard":
        return ("key-label",)
    if "所持金" in jp and "{c13:08}" in jp:
        return ("money",)
    if key == "SCPS_100":
        fields = item_fields(row)
        if fields:
            return fields
        if 0x6CB8 <= p < 0x70A0:
            return ("god",)
        if 0x287C <= p < 0x75C4 or 0x513A8 <= p < 0x52200:
            return ("skill",) if "{name:" in jp else ("effect",)
        if 0xA9400 <= p < 0xA94F0:
            return ("member", "roster", "tree", "battle-name")
        if 0xA9500 <= p < 0xBD400:
            return ("portrait", "message")
        if 0x52200 <= p < 0x52300 or 0xA90A0 <= p < 0xA9400:
            return ("status",)
        return ("list",)
    if key == "END":
        if p >= 0x7E4:
            return ("credit-role" if "{x:02}" in jp else
                    "credit-studio" if "{x:10}" in jp else "credit-name",)
        if p < 0x1C0:
            return ("enemy",)
        return ("message",) if "{wait}" in jp else ("memorial",)
    if key in ("MAIN", "TITLE"):
        if key == "TITLE" and 0xF58 <= p < 0x2EFC or key == "MAIN" and 0xD404 <= p < 0xF3A8:
            return ("member", "roster", "tree", "battle-name")
        if (key == "TITLE" and 0x2EFC <= p < 0x3CF0 or
                key == "MAIN" and 0xF3A8 <= p < 0x10114):
            if "委任" in jp and "決定" in jp:
                return ("key-command",)
            if "名前：" in jp or "あなたの{end}" in jp:
                return ("name-prompt",)
            return ("key-grid",)
    if key == "TITLE":
        if p in (0x51C, 0x52C):
            return ("name-prompt",)
        if 0x350 <= p < 0x51C:
            return ("surname", "tree")
        if "%s" in jp and 0xB50 <= p < 0xF58:
            return ("chapter",)
        return ("question",) if p >= 0x3CF0 or "{clear}" in jp else ("list",)
    if key == "MAIN":
        if p < 0x100:
            return ("message",)
        if p < 0x75F8:
            return ("help-body",)
        if p < 0x7CA8:
            return ("help-index",)
        if 0x9188 <= p <= 0x91E0:
            return ("month",)
        if p == 0x952C:
            return ("home-grid",)
        if p in (0x98F0, 0x9A04, 0xB324):
            return ("shop-header",)
        if 0x9908 <= p < 0x9A04:
            return ("shop-type",) if p == 0x9908 else ("shop-tab",)
        if 0xB2F4 <= p <= 0xB318 or p == 0xB33C:
            return ("fund",)
        if 0xCDF0 <= p <= 0xD33C:
            return ("settings",)
        if p in (0x178DC, 0x178F4):
            return ("bag-tab",)
        if p in (0x17A28, 0xCD3C):
            return ("bag",)
        if p == 0x179AC:
            return ("sort",)
        if p == 0x17CB4:
            return ("transfer",)
        if 0x17600 <= p <= 0x178D0 and "{br}" not in jp:
            return ("effect",)
        if 0x16800 <= p < 0x17600 and "{pause:" not in jp:
            return ("status",)
        if "{c06}" in jp and "{pause:" not in jp:
            return ("shop-choice",) if p == 0x9A1C else ("choice",)
        return ("portrait",)
    if key == "KOSIN":
        if "{pause:" in jp or "{wait}" in jp:
            return ("portrait",)
        return ("roster-info",) if p < 0xB80 else ("status",)
    if key == "INFO":
        if "{wait}" in jp or "{pause:" in jp:
            return ("message",)
        if 0x200 <= p < 0x318:
            return ("album-slot",)
        return ("album-title",) if "{name:" in jp else ("album-list",)
    if key == "MAIN2":
        if 0xA4D4 <= p < 0xA900 and "%s" in jp:
            return ("god",)
        if p in (0xB604,) or "ご所望" in jp:
            return ("shop-header",)
        return ("message",) if "{wait}" in jp or "{br}" in jp else ("list",)
    if key in ("TOWN", "YOSHI"):
        return ("portrait",)
    if key in ("DEVMOD", "FIELD") and ("{pause:" in jp or "{wait}" in jp):
        return ("message",)
    if key.startswith("CMDMOD") or key == "DUEL" and p >= 0x61FB8:
        if "{c13:" in jp and "{br}" in jp:
            return ("field-status",)
        if "{c06}" in jp:
            return ("choice",)
        return ("message",) if "{wait}" in jp or "{br}" in jp else ("effect",)
    if key.startswith("DMAP") and p >= 0x87D60:
        if p >= ENEMY_TABLE[int(key[-1])-1]:
            return ("enemy", "battle-text")
        if "{br}" in jp or "{wait}" in jp:
            return ("message",)
        return ("location",) if "{c06}" not in jp else ("list",)
    if key == "GOZEN" and p >= 0x65090 or key == "OPEN" and p < 0xD00:
        return ("message",) if any(c in jp for c in ("{pause:", "{br}", "{wait}")) else ("enemy",)
    if key == "BTL" and p < 0x1E4 and "{c06}" in jp:
        return ("encounter",)
    if "{c06}" in jp:
        return ("battle-command",)
    if any(c in jp for c in ("{wait}", "{br}", "{clear}", "{c14}", "{pause:", "%")):
        return ("battle-text",)
    return ("enemy", "battle-text", "target")


def visible(text):
    # Source projection, in half cells. Keep page boundaries as hard breaks.
    text = re.sub(r"\{(?:br|clear|wait|lf|y:\w+)\}", r"\\n", text)
    text = re.sub(r"\{name:\w+\}", "MMMMMM", text)
    text = re.sub(r"\{c13:(\w+)\}", lambda m: "8" * (int(m[1], 16) or 5), text)
    text = text.replace("{c14}", "MMMMMMMMMMMM")
    text = re.sub(r"%(?:\d+)?s", "MMMMMMMMMMMM", text)
    text = re.sub(r"%(\d*)[dDiu]", lambda m: "8" * int(m[1] or 5), text)
    return re.sub(r"\{[^}]*\}", "", text)
