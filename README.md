# THE WORLD IN ONE DAY — Thursday 26 November 2026

[![make.fun · news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/kangelon-max/news-image-20261126/rank.svg)](https://make.fun/bounty/news-image-20261126/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/kangelon-max/news-image-20261126/reward.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

One image that sums up Thursday 26 November 2026's world news, drawn as a
deep-night newspaper front page so the day's biggest story — a refinery
ablaze — burns off the page.

## The front page

- **Hero — HOUTHIS SET SAUDI ARABIA'S BIGGEST REFINERY ABLAZE.** A vast
  refinery at dusk: distillation towers, spherical storage tanks, pipe
  racks and flare stacks, with huge orange fire plumes and thick black
  smoke columns rising from its heart. The Houthis claimed the attack on
  Ras Tanura (550,000 barrels a day, beside the world's biggest crude
  export hub); satellite images showed thick black smoke over the
  complex, and Brent jumped to $94.7.
- **Majors.** A fuel tanker inferno that killed 31 on Cairo's Ring Road;
  tankers hitting mines and burning in the Strait of Hormuz (Tehran's
  claim, not independently verified); Trump proposing new tariffs on 14
  trading partners; and rescuers racing to reach 13 workers trapped in a
  flooded gold mine in Bogor, West Java.
- **The Day in Brief.** Fourteen one-line briefs: the EU loan clash over
  €45bn for Ukraine, five Russian jets damaged at Savasleyka, North
  Korea's tactical nuclear widening, Spain's snap election, Gazipur
  garment workers, US chip curbs delaying China's AI flagships, the
  MiniMax data breach, India's Congress suing Meta, Nvidia's frozen SE
  Asia shipments, an Indonesian nickel laundering case, BMKG rain alerts,
  the ISIL attack in Hasakah, the first Pakistani astronaut aboard
  Tiangong, and Liverpool's 3-0 win at Club Brugge.
- **Ticker.** S&P 500 7,183 ▼0.25% · NASDAQ 23,586 ▼0.62% · NIKKEI 225
  57,499 ▲0.86% · FTSE 100 10,427 ▼0.38% · BRENT $94.7 · GOLD $3,586 ·
  EUR/USD 1.097.

## How it is built

- `gen.py` (Python + PIL, build-time only) renders the poster at
  2048×2048 with a fixed seed and fixed geometry — no clock, no
  randomness, no environment input — then downscales it to `entry.png`
  at exactly 1024×1024, at most 1 MiB. Running it twice produces a
  byte-identical `entry.png`.
- `main.ts` is the shipped entrypoint. It validates `entry.png` (PNG
  signature, dimensions, size), copies it to the output directory, and
  writes a `manifest.json` whose file list is sorted by codepoint and
  whose sha256 values are computed from the file bytes.

## Files

- `gen.py` — the deterministic poster generator.
- `entry.png` — the judged image (1024×1024).
- `main.ts` — validator/copier entrypoint run by the harness.
- `LICENSE` — MIT.
