# Wall of Theatres

[![Wall of Theatres: a world map of the theatres, concert halls and cinemas in the guide](assets/og.png)](https://servantsofknowledge.github.io/wall-of-theatres/)

**The world's theatres, opera houses, concert halls, cinemas and traditional stages on one map and one wall, with their festivals, cheap seats, tours and streams.**

It is a sister of **[Wall of Archives](https://servantsofknowledge.github.io/wall-of-archives/)**, **[Wall of Galleries](https://servantsofknowledge.github.io/wall-of-galleries/)**, **[Wall of Museums](https://servantsofknowledge.github.io/wall-of-museums/)** and **[Wall of Libraries](https://servantsofknowledge.github.io/wall-of-libraries/)**, and is built the same way: one static site, no account, no ads, works offline after the first visit. A free project of [Servants of Knowledge](https://servantsofknowledge.in/).

## What you can do with it

| You want to… | Where to go |
|---|---|
| See every theatre, concert hall and cinema on a world map, zoom into a city | **Map** |
| Browse hand-picked venues by region, as a wall of boxes | **Wall** |
| Filter by kind: theatre, opera, concert halls, cinemas, traditional stages, open-air, arts centres | The chips under the tabs |
| Find festivals this month and next: Bharat Rang Mahotsav, the December music season, the Proms | **Events** |
| Find tours, cheap seats, free shows and streams any time | **Events → Any time** |
| Get a surprise, stamp a theatre passport, find stages near you | **Surprise me**, **Passport**, **Map → Stages near me** |

Links are shareable: `#map`, `#events`, and `#a-ranga-shankara` opens one venue.

## Two layers

- **The world map** (`data/world-theatres.json`, built by `tools/world_theatres.py`): every item on Wikidata that is a performing arts building, theatre, opera house, concert hall, performing arts centre or cinema (or a subclass) and has coordinates, refreshed weekly by `.github/workflows/world-theatres.yml`. It ships empty: the first push to the tool fills it.
- **The wall** (`data/theatres.json`, built by `tools/theatres.py`): a hand-picked list of venues, from Ranga Shankara, Prithvi Theatre and Kerala Kalamandalam to Kabuki-za, Shakespeare's Globe, the Vienna State Opera, Teatro Colón and the Market Theatre. Each has a short description, one thing to look out for, and its events.

## Run it

Any static server: `python3 -m http.server` in this folder, then open http://localhost:8000. To publish, turn on GitHub Pages from the root of the main branch.

## Add a venue or an event

Add a row to `A` (or an event to `DAYS`) in `tools/theatres.py`, run `python3 tools/theatres.py`, and open a pull request. Venues added on Wikidata reach the map at the next weekly refresh.

## Licence

Code: MIT. Data: see [LICENSE-DATA.md](LICENSE-DATA.md).
