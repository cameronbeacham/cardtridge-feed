#!/usr/bin/env python3
"""Checks feed.json and every cartridge it lists. Standard library only.

Usage: python3 scripts/validate.py [path/to/feed.json]
Exits 1 and prints each problem when something is wrong.
"""
import json
import os
import re
import sys
from urllib.parse import urlparse

FEED_FORMAT = "cardtridge-feed/1"
CARTRIDGE_FORMAT = "cardtridge/1"
FEED_MAX_BYTES = 256 * 1024
CARTRIDGE_MAX_BYTES = 5 * 1024 * 1024
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# The app's own limits (CardtridgeCore FieldLimits / DeckRules).
QUESTION_MAX, ANSWER_MAX, SHORT_ANSWER, MAX_WRONG = 240, 120, 40, 3


def main():
    feed_path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "feed.json")
    root = os.path.dirname(feed_path)
    errors = []

    def err(msg):
        errors.append(msg)

    if os.path.getsize(feed_path) > FEED_MAX_BYTES:
        err(f"feed.json is over {FEED_MAX_BYTES} bytes")
    try:
        with open(feed_path, encoding="utf-8") as f:
            feed = json.load(f)
    except (OSError, ValueError) as e:
        print(f"feed.json: not valid JSON: {e}")
        return 1
    if not isinstance(feed, dict):
        print("feed.json: the top level must be an object")
        return 1

    if feed.get("format") != FEED_FORMAT:
        err(f'feed.json: "format" must be "{FEED_FORMAT}"')
    if not isinstance(feed.get("title"), str) or not feed["title"].strip():
        err('feed.json: "title" must be a non-empty string')
    entries = feed.get("cartridges")
    if not isinstance(entries, list) or not entries:
        err('feed.json: "cartridges" must be a non-empty array')
        entries = []

    ids = set()
    for n, entry in enumerate(entries, 1):
        where = f"cartridges[{n}]"
        if not isinstance(entry, dict):
            err(f"{where}: must be an object")
            continue
        for key in ("id", "title", "url"):
            if not isinstance(entry.get(key), str) or not entry[key].strip():
                err(f'{where}: "{key}" must be a non-empty string')
        eid = entry.get("id")
        if isinstance(eid, str):
            where = f'cartridges[{n}] "{eid}"'
            if eid in ids:
                err(f'{where}: id is used more than once')
            ids.add(eid)
        if "cards" in entry and (not isinstance(entry["cards"], int) or isinstance(entry["cards"], bool)):
            err(f'{where}: "cards" must be a whole number')
        if "updated" in entry and not (isinstance(entry["updated"], str) and DATE.match(entry["updated"])):
            err(f'{where}: "updated" must be a YYYY-MM-DD date')
        if "tags" in entry and not (isinstance(entry["tags"], list) and all(isinstance(t, str) for t in entry["tags"])):
            err(f'{where}: "tags" must be an array of strings')

        url = entry.get("url")
        if not isinstance(url, str):
            continue
        parsed = urlparse(url)
        if parsed.scheme:
            if parsed.scheme != "https":
                err(f"{where}: url must be https or relative, not {parsed.scheme}")
            continue  # Absolute URLs are not fetched here.
        if parsed.netloc or url.startswith("/"):
            err(f"{where}: a relative url can't start with / or //")
            continue
        path = os.path.normpath(os.path.join(root, parsed.path))
        if not path.startswith(root + os.sep):
            err(f"{where}: url points outside the repo")
            continue
        if not os.path.isfile(path):
            err(f"{where}: url {url} doesn't resolve to a file in the repo")
            continue
        check_cartridge(path, entry, where, err)

    featured = feed.get("featured")
    if featured is not None:
        if not isinstance(featured, dict):
            err('feed.json: "featured" must be an object')
        else:
            if not isinstance(featured.get("label"), str) or not featured["label"].strip():
                err('featured: "label" must be a non-empty string')
            if featured.get("id") not in ids:
                err(f'featured: id "{featured.get("id")}" is not in "cartridges"')

    for e in errors:
        print(e)
    if errors:
        print(f"FAIL: {len(errors)} problem(s)")
        return 1
    print(f"OK: {len(entries)} cartridge(s), featured \"{(featured or {}).get('id', '-')}\"")
    return 0


def check_cartridge(path, entry, where, err):
    name = os.path.relpath(path)
    if os.path.getsize(path) > CARTRIDGE_MAX_BYTES:
        err(f"{name}: over {CARTRIDGE_MAX_BYTES} bytes")
    try:
        with open(path, encoding="utf-8") as f:
            cart = json.load(f)
    except (OSError, ValueError) as e:
        err(f"{name}: not valid JSON: {e}")
        return
    if not isinstance(cart, dict):
        err(f"{name}: the top level must be an object")
        return
    if cart.get("format") != CARTRIDGE_FORMAT:
        err(f'{name}: "format" must be "{CARTRIDGE_FORMAT}"')
    if not isinstance(cart.get("title"), str) or not cart["title"].strip():
        err(f'{name}: "title" must be a non-empty string')
    fields, cards = cart.get("fields"), cart.get("cards")
    if not isinstance(fields, list) or not fields:
        err(f'{name}: "fields" must be a non-empty array')
        return
    if not isinstance(cards, list) or not cards:
        err(f'{name}: "cards" must be a non-empty array')
        return
    if "cards" in entry and entry["cards"] != len(cards):
        err(f'{where}: "cards" is {entry["cards"]} but {name} has {len(cards)}')

    # Field roles, as the app's DeckRules checks them.
    keys, sides, types = [], {}, {}
    for i, fdef in enumerate(fields, 1):
        if not isinstance(fdef, dict) or not isinstance(fdef.get("key"), str):
            err(f"{name}: field {i} needs a string \"key\"")
            continue
        key = fdef["key"]
        if key in keys:
            err(f'{name}: field key "{key}" is used more than once')
        if key in ("id", "say", "wrong", "_wrong"):
            err(f'{name}: "{key}" can\'t be a field key')
        keys.append(key)
        ftype = str(fdef.get("type", "text")).lower()
        if ftype not in ("text", "image"):
            err(f'{name}: field "{key}" has unsupported type "{ftype}"')
        side = str(fdef.get("side", "front" if i == 1 else "back")).lower()
        sides[key], types[key] = side, ftype
    fronts = [k for k in keys if sides[k] == "front"]
    backs = [k for k in keys if sides[k] == "back"]
    if not fronts:
        err(f"{name}: needs a question field (side front)")
    if len(backs) != 1:
        err(f"{name}: needs exactly one answer field (side back)")
    if len([k for k in fronts if types[k] == "text"]) > 1:
        err(f"{name}: only one text question field is allowed")
    answer = backs[0] if len(backs) == 1 else None

    ids = set()
    for n, card in enumerate(cards, 1):
        cw = f"{name} card {n}"
        if not isinstance(card, dict):
            err(f"{cw}: must be an object")
            continue
        if "id" in card:
            if card["id"] in ids:
                err(f'{cw}: id "{card["id"]}" is used more than once')
            ids.add(card["id"])
        if not any(isinstance(card.get(k), str) and card[k].strip() for k in fronts):
            err(f"{cw}: no value for any question field")
        for k in keys:
            v = card.get(k)
            if v is None:
                continue
            if types[k] == "text":
                if not isinstance(v, (str, int, float)) or isinstance(v, bool):
                    err(f'{cw}: "{k}" must be text')
                    continue
                limit = ANSWER_MAX if sides[k] == "back" else QUESTION_MAX
                length = len(str(v).replace("[", "").replace("]", "")) if sides[k] == "back" else len(str(v))
                if length > limit:
                    err(f'{cw}: "{k}" is {length} characters, over {limit}')
            elif not (isinstance(v, str) and urlparse(v.strip()).scheme in ("http", "https", "")):
                err(f'{cw}: "{k}" must be an http(s) image URL')
        wrong = card.get("wrong")
        if wrong is not None and "wrong" not in keys:
            if not isinstance(wrong, list) or not all(isinstance(w, str) for w in wrong):
                err(f'{cw}: "wrong" must be an array of strings')
            else:
                ans = str(card.get(answer, "")) if answer else ""
                if len(wrong) > MAX_WRONG:
                    err(f"{cw}: at most {MAX_WRONG} wrong answers")
                if any(len(w) > SHORT_ANSWER or "\n" in w for w in wrong):
                    err(f"{cw}: wrong answers must be one line of {SHORT_ANSWER} characters or fewer")
                if len(" ".join(ans.replace("[", "").replace("]", "").split())) > SHORT_ANSWER:
                    err(f"{cw}: wrong answers are only for answers of {SHORT_ANSWER} characters or fewer")
                if any(w.strip().lower() == ans.strip().lower() for w in wrong):
                    err(f"{cw}: a wrong answer can't be the answer")


if __name__ == "__main__":
    sys.exit(main())
