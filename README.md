# Bali trip planner, 4-7 Feb 2027

A single-page trip planner for a short rainy-season trip to Bali. Friends can browse places, mark Want / Maybe / Skip, and send their picks to a shared Google Sheet. A Group tab then shows what everyone agrees on.

## What it does
- 12 categories: must-visit, hidden gems, adventure, activities, beach clubs, snorkel and dive, nightlife, wellness, stays, food, itinerary, trip info
- Photo cards, search across everything, filters, details pop-up with map and links
- Weather for 4-7 Feb on every place: typical values now, live forecast from about 20 Jan (Open-Meteo)
- My shortlist summary and a Group tab (everyone's picks, common places, popular areas)

## Files
| File | Purpose |
|---|---|
| `index.html` | The whole site (data and code in one file) |
| `places.json` | Place list used by the photo downloader |
| `get_images.py` | Downloads free-licence photos from Wikipedia / Wikimedia Commons into `img/` and writes `images.js` |
| `my_images.js` | Optional: use your own photo for any place |
| `apps_script.gs` | Google Apps Script that stores friends' picks in a Sheet and returns the totals |
| `.nojekyll` | Tells GitHub Pages to serve the files as they are |

## Setup
1. **Photos (once, on your computer):** run `python3 get_images.py`. It creates `img/`, `images.js` and `images_report.txt`. Commit them.
2. **Group picks:** create a Google Sheet, open Extensions > Apps Script, paste `apps_script.gs`, then Deploy > New deployment > Web app (Execute as: Me, Access: Anyone). Copy the Web app URL and paste it into `SCRIPT_URL` near the top of the script in `index.html`.
3. **Publish:** Settings > Pages > Deploy from a branch > `main` / root.

## Notes
- Prices, hours and fees come from guides and booking sites and may change. Confirm before you go.
- Photo credits are listed from the footer link on the page. Reviews are linked, not copied.
- Picks are stored in each visitor's browser until they press Send.
