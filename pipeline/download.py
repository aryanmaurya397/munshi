"""Resumable YouNiverse download (CC BY 4.0, doi:10.5281/zenodo.4650046).

Only the first 2 GB of the 13.6 GB metadata file is used, fetched as 4 byte
ranges into raw/meta.part{0..3}. Re-running continues where it stopped. Parts
are read back in order as one (cut-off) gzip stream by pipeline/sample.py.
The published checksum covers the whole file, so it cannot verify this prefix;
the two smaller files are fetched whole and are verified.
"""
import hashlib, json, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "raw"
API = "https://zenodo.org/api/records/4650046"
PARTS = 4
PREFIX = 2_000_000_000


def fetch(url, out, start, end):
    """Fetch bytes start..end inclusive into out, resuming from its current size."""
    want = end - start + 1
    for attempt in range(2000):
        have = out.stat().st_size if out.exists() else 0
        if have == want:
            return
        if have > want:
            sys.exit(f"{out} is larger than expected; inspect it before retrying")
        tmp = out.with_suffix(out.suffix + ".chunk")
        r = subprocess.run(["curl", "-sfL", "--speed-limit", "150000", "--speed-time", "20",
                            "-r", f"{start + have}-{min(end, start + have + 100_000_000 - 1)}",
                            "-w", "%{http_code}", "-o", str(tmp), url],
                           capture_output=True, text=True)
        # Only a 206 is a range; appending anything else would corrupt the part.
        if r.stdout.strip() == "206" and tmp.exists():
            with open(out, "ab") as f, open(tmp, "rb") as g:
                while b := g.read(1 << 20):
                    f.write(b)
        else:
            time.sleep(10)
        tmp.unlink(missing_ok=True)
    sys.exit(f"gave up on {out}")


def main():
    RAW.mkdir(exist_ok=True)
    files = {f["key"]: f for f in json.load(urllib.request.urlopen(API))["files"]}
    url = lambda k: files[k]["links"]["self"]
    big = files["yt_metadata_en.jsonl.gz"]
    n = min(PREFIX, big["size"])
    step = -(-n // PARTS)
    with ThreadPoolExecutor(PARTS) as ex:
        jobs = [ex.submit(fetch, url(k), RAW / k, 0, files[k]["size"] - 1)
                for k in ("df_channels_en.tsv.gz", "df_timeseries_en.tsv.gz")]
        jobs += [ex.submit(fetch, url(big["key"]), RAW / f"meta.part{i}", i * step,
                           min(n, (i + 1) * step) - 1) for i in range(PARTS)]
        for j in jobs:
            j.result()
    checks = {k: [RAW / k] for k in ("df_channels_en.tsv.gz", "df_timeseries_en.tsv.gz")}
    for k, paths in checks.items():
        h = hashlib.md5()
        for p in paths:
            with open(p, "rb") as f:
                while b := f.read(1 << 20):
                    h.update(b)
        ok = "md5:" + h.hexdigest() == files[k]["checksum"]
        print(k, "checksum ok" if ok else "CHECKSUM MISMATCH", flush=True)
        if not ok:
            sys.exit(1)


if __name__ == "__main__":
    main()
