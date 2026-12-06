# sortr

sortr is a command-line tool that cleans up messy folders like Downloads by moving files into per-course folders based on keywords you choose, like `DSC190` or `CSE151A`. I kept losing class files because they all landed in one place with inconsistent names (`DSC190_hw3.pdf`, `dsc 190 notes.txt`, `DSC-190-lab.csv`), and sortr treats all of those as the same course. When the quarter changes, you just add and remove keywords, and every run can be previewed first and undone afterward.

Source code: https://github.com/adxmhamadene-netizen/sortr

## Usage

Install it into a project:

```bash
uv add "git+https://github.com/adxmhamadene-netizen/sortr.git"
```

Or install it as a command you can run from anywhere:

```bash
uv tool install "git+https://github.com/adxmhamadene-netizen/sortr.git"
```

**Add this quarter's courses.** Each one gets a folder under `~/School/`. Capitalization and separators don't matter:

```bash
sortr add dsc190 "cse 151a"
# added DSC190 -> ~/School/DSC190
# added CSE151A -> ~/School/CSE151A
```

Send a course somewhere else with `--to`:

```bash
sortr add COGS108 --to ~/Documents/COGS108
```

**See what you're tracking:**

```bash
sortr list
# CSE151A  ->  ~/School/CSE151A
# DSC190   ->  ~/School/DSC190
```

**Preview before moving anything:**

```bash
sortr run ~/Downloads --dry-run
# CONFLICT  DSC190_CSE151A_notes.pdf: two conflicting keys in one file name (CSE151A, DSC190), skipped
# would move  DSC190_hw3.pdf  ->  ~/School/DSC190/
# would move  cse 151a slides.png  ->  ~/School/CSE151A/
```

**Sort for real.** The folder defaults to `~/Downloads`; add `-r` to include subfolders:

```bash
sortr run ~/Downloads
```

**Undo the last run:**

```bash
sortr undo
```

**New quarter:** drop old courses, add new ones:

```bash
sortr remove CSE151A
sortr add CSE152A
```

**Change the default parent folder** for new keywords:

```bash
sortr root ~/Documents/UCSD
```

### Matching rules

- A keyword is letters, then numbers, then an optional one-letter suffix: `DSC190`, `CSE151A`, `MATH20C`.
- Only the file name is searched (not the contents), and only files directly in the folder unless you pass `-r`. Hidden files are skipped.
- Case never matters, for keywords or file names.
- One optional space, `-` or `_` is allowed, only between the letters and the numbers: `DSC190`, `DSC 190`, `DSC-190` and `DSC_190` all match.
- The keyword must stand alone, with no letter or digit touching it, so `DSC1900`, `ADSC190`, `DSC190A` and `DSC190hw3` do **not** match `DSC190`.
- A file whose name matches two different keywords is skipped and reported as a conflict.
- Existing files are never overwritten: a name clash becomes `file (1).pdf`.

Keywords are saved in `~/.config/sortr/config.toml`, and the move history in `~/.config/sortr/history.json`.
