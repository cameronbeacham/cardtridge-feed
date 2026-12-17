# The Cardtridge feed format (`cardtridge-feed/1`)

A feed is a list of cartridges that Cardtridge players can browse and download inside the app. Anyone can
run one: host a `feed.json` and the cartridge files it points to at an `https` address, and players add that
address under **+ → DOWNLOAD → MANAGE FEEDS**. This repo's own `feed.json` is the Cardtridge feed, built into
the app.

This document is the definition of the format. The app reads feeds forgivingly: a feed with mistakes still
shows whatever it can, and each skipped entry is skipped on its own.

## A minimal feed

```json
{
  "format": "cardtridge-feed/1",
  "cartridges": [
    { "id": "capitals", "title": "World Capitals", "url": "cartridges/capitals.cartridge" }
  ]
}
```

## A full feed

```json
{
  "format": "cardtridge-feed/1",
  "title": "Ms Rivera's Class",
  "description": "Cartridges for Year 9 Spanish.",
  "featured": { "label": "THIS WEEK", "id": "spanish-travel" },
  "cartridges": [
    {
      "id": "spanish-travel",
      "title": "Spanish: Travel",
      "description": "Airports, hotels and asking for directions.",
      "category": "Languages",
      "tags": ["spanish", "travel"],
      "cards": 60,
      "updated": "2026-12-14",
      "url": "cartridges/spanish-travel.cartridge"
    },
    {
      "id": "spanish-food",
      "title": "Spanish: Food",
      "url": "https://example.org/decks/spanish-food.cartridge"
    }
  ]
}
```

## The feed object

| Key | Required | Type | Meaning |
|---|---|---|---|
| `format` | yes | string | `"cardtridge-feed/1"`. See [Versions](#versions). |
| `cartridges` | yes | array | The entries, in the order the app lists them. |
| `title` | no | string | The feed's name, shown above its cartridges. Without one, the app shows the feed's host name. |
| `description` | no | string | A line or two under the title. |
| `featured` | no | object | One cartridge to highlight. See [Featured](#featured). |

## A cartridge entry

| Key | Required | Type | Meaning |
|---|---|---|---|
| `id` | yes | string | Stable for the life of the entry. See [Ids and updates](#ids-and-updates). |
| `title` | yes | string | Shown on the row. |
| `url` | yes | string | Where the cartridge file is: relative to `feed.json` (preferred) or an absolute `https` URL. |
| `description` | no | string | A short line under the title. |
| `category` | no | string | Groups the entry under a section heading, e.g. `History`. Sections follow the order each category first appears; case and surrounding spaces don't matter. Entries with none go under OTHER, last; a feed with no categories at all shows no headings. The featured entry is in no section and shows its category on its panel. |
| `tags` | no | array of strings | For your own organizing; not shown yet. |
| `cards` | no | whole number | The card count shown on the row. For display only. |
| `updated` | no | string | When the cartridge last changed, e.g. `2026-12-14`. Drives UPDATE. See below. |

An entry with no `id`, no `title`, or no usable `url` is skipped; the rest of the feed still shows. If two
entries share an `id`, the first one is kept.

Text values are trimmed, and an empty string counts as missing. Keys the app doesn't know are ignored, so
you can add your own.

## Featured

```json
"featured": { "label": "THIS WEEK", "id": "spanish-travel" }
```

- A feed can feature **one** cartridge. `id` must match an entry in the same feed; otherwise `featured` is
  ignored.
- The app shows it first in that feed's section, in a highlighted panel, and doesn't list it again below.
- `label` is optional and shown uppercased, e.g. `THIS WEEK` or `NEW`. Without one, the panel says FEATURED.

## Ids and updates

The app remembers which feed and which `id` each downloaded cartridge came from. That pair is how it knows
a cartridge is already on the shelf, and which copy to update.

- **Never reuse or rename an `id`.** A new `id` is a different cartridge to everyone who downloaded the old
  one.
- **Bump `updated` whenever you change a cartridge.** When an entry's `updated` differs from the value the
  player's copy was downloaded with, the row shows **UPDATE**. Use a date (`YYYY-MM-DD`) or any string that
  changes; the app only checks whether it differs. An entry without `updated` never shows UPDATE.
- An update keeps the player's progress on every card whose `id` is unchanged. Inside the cartridge, keep each
  card's `id` and each field's `key`; change a field's `label` to rename what players see.

What a row's button says:

| Button | When |
|---|---|
| GET | The cartridge isn't on this device. |
| ON SHELF | It's on the shelf and up to date. |
| UPDATE | It's on the shelf, and the entry's `updated` has changed since it was downloaded. |
| UNPACK | It was downloaded, then packed away. Unpack it first; UPDATE shows after that if one is waiting. |

## The cartridge files

Each `url` points to a `cardtridge/1` cartridge: the same JSON file Cardtridge saves with **EXPORT
CARTRIDGE**, and the format the app's **COPY PROMPT** asks an AI chatbot to write. The easiest way to make
one is in the app, then export it. Import a file into the app once before you publish it, to see that it
has no problems.

## Hosting

- Serve everything over `https`. Plain `http` addresses are refused, including a redirect to one.
- No sign-in, cookies or API keys: the app sends no identifiers and can't log in.
- Any static host works. GitHub Pages is free: put `feed.json` and a `cartridges/` folder in a public repo,
  add an empty `.nojekyll` file, and turn on Pages (Settings → Pages → Deploy from a branch).
- Normal caching headers (`ETag` or `Last-Modified`) make reopening FEEDS almost free; GitHub Pages sends
  them already.

## Limits

| What | Limit |
|---|---|
| `feed.json` | 256 KB |
| Each cartridge file | 5 MB |
| Each request | 15 seconds |

The app checks a feed when FEEDS opens, when the player pulls down to refresh, and at most once a day when
the app comes to the foreground (only for feeds the player has downloaded from). When it can't reach a feed,
it shows the last copy it saw, with the date.

## Versions

The `format` is `cardtridge-feed/<major>[.<minor>]`. Minor versions (`cardtridge-feed/1.2`) only add optional
keys, so every `1.x` feed works in every app that reads `/1`. A new major version means an older app can't
read the feed, and it says so and asks the player to update Cardtridge.

## Checking a feed

This repo's `scripts/validate.py` checks a feed and every cartridge it lists (Python 3, standard library
only). Copy it into your own repo to check yours:

```
python3 scripts/validate.py [path/to/feed.json]
```
