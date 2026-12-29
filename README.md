# Pin Matcher

A command-line program in Python that puts the pins of a Pinterest board in order by your keywords, the closest to your idea first. 2026. It was made to look for character references: type "cyberpunk, a man vs a woman, a fade haircut, a red jacket" and get a page with your pins, from the best match to the furthest one. The pictures are compared by an AI model (Google SigLIP 2) that works on your own computer, nothing is uploaded anywhere. Made with AI-assisted coding (Claude Code).

## Commands

| Command | Action |
|---|---|
| `board <link>` | Choose the Pinterest board. A section, a profile, a search, a single pin or a folder with pictures works too |
| `query <file>` | Take the keywords from a file |
| `keywords <a, b *2, -c>` | Add keywords, or change the ones from the file |
| `like <picture>` | Pins that look like this picture go higher |
| `clear` | Forget all the keywords and pictures |
| `limit <number>` | Scan no more pins than this, 0 scans them all |
| `shuffle` / `no-shuffle` | Scan the pins in random order, or in the order of the board |
| `seed <number>` | Repeat a random order from before |
| `match` | Scan the board and put the pins in order |
| `results <number>` | How many of the best pins you want to get: 100 at the start, 0 gives them all |
| `export <folder>` | Copy the best pins into a folder. After `full-size` they are copied in their original size |
| `no-download` | Work without the internet, with the pins you already have |
| `model <name>` | `best`, `fast`, a SigLIP model from Hugging Face or a folder with one |
| `no-detail` | Look only at the whole pins: faster, but blind to small things |
| `help` | Show all the commands |
| `stop` | Exit |

The same commands work as options, so a whole search fits into one line:

```powershell
.\pinmatch.cmd https://www.pinterest.com/name/board/ --query khmer_cyberpunk --limit 200 --shuffle --results 30
```

The program stays open after a match and remembers the pins, so the next `keywords` and `match` take less than a second, or about 3 seconds on a board of 2,000 pins.

A link with `&` in it gets cut in half in such a line. Start the program first and type it there: `board <link>`.

## Keywords

Keywords are typed with commas between them (with `;` when one of them has `=` or `vs`), or kept in a file, one on a line. [`queries/khmer_cyberpunk.txt`](queries/khmer_cyberpunk.txt) is an example.

| Line | What it does |
|---|---|
| `Cyberpunk` | Looks for the word itself |
| `Fade Cut = a fade haircut` | Looks for the words after `=` |
| `Melee = holding a sword \| holding a knife` | Any of them is fine, the best one counts |
| `Male = a man vs a woman` | Closer to the first than to the second |
| `Tech hair *2` | Counts twice, `*0` switches it off |
| `-group of people` | Pins with it go lower, the same as under `[avoid]` |
| `> a tense man in a red jacket` | The whole picture in one sentence |

Write what can be seen: "holding a sword" works much better than "Melee". If a word has a clear opposite, use `vs`. On two test boards (350 pins, checked against the descriptions Pinterest writes for them) `a man` alone put a man above a woman in 91% and 96% of the pairs, `a man vs a woman` in 98% and 99%.

## The page

Every match makes a page and a table in `data/<board>`, and the page opens in the browser.

- **Sliders** change how much a keyword counts, and the pins change places at once. **Copy keywords** gives you the text for the keyword file with the new numbers.
- **A click on a pin** shows it large, with its place in every keyword, the link to Pinterest and the path of the picture for `like`.
- Copies of the same picture are shown once, with links to the others. A test board of 2,333 pictures had 358 of them.

100 means the best pin of this board and 0 the furthest one, so the points of two boards can't be compared.

## How it works

1. [gallery-dl](https://github.com/mikf/gallery-dl) reads the board, and the pins are downloaded in 736 px.
2. The model turns every pin into numbers: the whole pin and two closer parts of it, for the small things. This is saved, so it happens once for every pin.
3. Every keyword is compared with every pin and then with the usual pin of the board. The keywords are added up by their weight, and pins with something to avoid lose points.

The code is split by job: `main.py` (commands), `pinterest.py` (boards and pictures), `keywords.py`, `vision.py` (the model), `rating.py` (points), `report.py` and `report.html` (the page). The choices and pins live in static fields of `Data` in `data.py`.

## Run

You need Windows, Python 3.10 or newer and about 10 GB of free space. Install it once:

```powershell
py install.py
```

Then start it:

```powershell
.\pinmatch.cmd
```

The first match downloads the model (4.5 GB). After that the model never needs the internet.

An NVIDIA graphics card with 4 GB of memory or more is a good idea. A laptop RTX 4060 looks at 5-6 pins a second, or at 13 with `no-detail`. A test board of 2,333 pictures took 11 minutes the first time, with reading and downloading. Without a graphics card it takes about 5 seconds for a pin, so start with a small `limit`.

## Secret and big boards

Pinterest hides secret boards from guests, and often a part of the big ones. The program tells you when it happens. To read them with your own login:

- **Firefox:** log in to Pinterest there and type `browser firefox`.
- **Chrome and Edge** don't let other programs read their cookies. Save them with an extension that makes a `cookies.txt`, and type `cookies cookies.txt`. This file works like your password: don't give it to anyone, and delete it when you are done.

## Known limitations

- Small things, like the colour of the eyes or a print on a jacket, are the hardest for the model.
- The model doesn't know rare names and invented words. The program tells you which keywords make no difference on your board, describe them in other words.
- Pinterest changes from time to time. If boards stop opening, update gallery-dl: `.venv\Scripts\python -m pip install -U gallery-dl`
