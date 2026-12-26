# srtfix

Repair, shift and convert SRT and WebVTT subtitles from the command line. One Python file, no dependencies.

*Subtitrlarni tuzatish, vaqtini surish va SRT ↔ VTT oʻgirish uchun vosita.*

## Usage

Requires Python 3.10 or newer.

```sh
python srtfix.py broken.srt fixed.srt              # repair
python srtfix.py movie.srt movie-synced.srt --shift -1.5   # 1.5 seconds earlier
python srtfix.py movie.srt movie.vtt               # convert for the web
python srtfix.py old.srt new.srt --encoding cp1251 # read old Cyrillic files
```

Every run renumbers and sorts cues, removes empty or backwards ones, and trims overlaps. The input file is never changed, and an existing output file is kept unless you pass `--force`.

## Known limits

- VTT positioning, styles and notes are dropped.
- If two cues start at the same time, their overlap is left alone.
- Shifting is constant. Drift caused by a different frame rate is not corrected.

## License

MIT
