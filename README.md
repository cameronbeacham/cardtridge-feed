# Cardtridge feed

The default cartridge feed for **Cardtridge**, the retro flashcard game for iPhone. Each week the Cardtridge
TikTok series features a new cartridge, and this repo is where the app downloads it from.

The feed is served by GitHub Pages at:

```
https://cameronbeacham.github.io/cardtridge-feed/feed.json
```

That URL is compiled into the app, so the repo name and the location of `feed.json` must not change.

## What's here

```
feed.json                  the feed: which cartridges to offer, and which one is featured
cartridges/*.cartridge     the cartridges themselves (the app's cardtridge/1 JSON format)
scripts/validate.py        checks the feed and every cartridge (Python 3, standard library only)
.github/workflows/         runs the check on every push and pull request
.nojekyll                  tells Pages to serve the files exactly as they are
```

## The feed format (`cardtridge-feed/1`)

```json
{
  "format": "cardtridge-feed/1",
  "title": "Cardtridge",
  "description": "Cartridges from the Cardtridge TikTok series.",
  "featured": { "label": "FEATURED", "id": "retro-inventions" },
  "cartridges": [
    {
      "id": "retro-inventions",
      "title": "Retro Inventions",
      "description": "101 everyday inventions. Name the year each one arrived.",
      "category": "History",
      "tags": ["starter", "retro", "history"],
      "cards": 101,
      "updated": "2026-12-14",
      "url": "cartridges/retro-inventions.cartridge"
    }
  ]
}
```

- `id` stays the same for the life of an entry. The app tracks updates by feed URL and `id`, so renaming
  an `id` makes it a different cartridge for everyone who downloaded it.
- `url` is relative to `feed.json` (preferred) or an absolute `https` URL. Nothing else is accepted.
- `featured` is optional. Its `label` is shown as written, uppercased, so it can say FEATURED, THIS WEEK or anything else.
  Its `id` must match an entry.
- `cards` and `updated` are only for display. The downloaded file is what counts, but keep them accurate.
- Unknown keys are ignored. An entry without `id`, `title` or `url` is skipped by the app.
- Size limits: the feed is at most 256 KB, and each cartridge at most 5 MB.

## Adding a cartridge

1. Put the file in `cartridges/`, named after its id, e.g. `cartridges/spanish-travel.cartridge`. It's a
   `cardtridge/1` file, the same JSON the app exports and the "Make a cartridge" prompt produces. Import it
   into the app once to see that it has no problems.
2. Add an entry to `cartridges` in `feed.json` with a new `id`, a `title`, a short `description`, the
   real `cards` count, and a relative `url`.
3. Set `updated` to today's date (YYYY-MM-DD) on the entry. Bump it again whenever you change that cartridge,
   so players see the update.
4. To feature it, point `featured.id` at it.
5. Run the check, then commit and push:

   ```
   python3 scripts/validate.py
   ```

   The same check runs in GitHub Actions on every push. Pages publishes the change a minute or two later.

When you edit a cartridge that people already have:

- Keep each card's `id`. The app matches cards by `id`, so progress on matched cards is kept.
- Keep the cartridge's `title`. When a file is imported again, the app recognizes it as an update of the
  copy on the shelf by its title (or by the same field keys plus at least half the card ids in common).
- Keep the field `key`s. Progress is stored per question/answer field pairing, so renaming or removing a
  field key resets it. To rename what a player sees, change the field's `label` instead.

`retro-inventions.cartridge` is also the app's built-in starter cartridge (`App/Resources/Starter/` in the
app repo), so keep the two in step. Its answer field keeps the key `decade` (shown as "Year") for that reason.

## Content rules

- **Nothing trademarked.** No decks built on a brand, franchise or product line (games, characters,
  consoles, companies). Describe things generically instead
  of naming a brand.
- **Images only if they're licensed for this use**, such as public-domain or suitably licensed files on
  Wikimedia Commons. Never hotlink an image you don't have the right to use, and never guess a URL.
- Original text only: write card text yourself rather than copying it from a book or website.
