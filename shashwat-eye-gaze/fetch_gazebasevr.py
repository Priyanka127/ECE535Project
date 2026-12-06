"""Fetch matched Round 1 and Round 3 RAN recordings from GazeBaseVR v2."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
from itertools import product
from pathlib import Path
import re
from threading import local
from time import sleep

from remotezip import RemoteZip

URL = "https://ndownloader.figshare.com/files/38844024"
NAME = re.compile(r"data/S_([13])(\d{3})_S([12])_5_RAN\.csv")
COLUMNS = ("n", "x", "y")
RECORDINGS = tuple(product((1, 3), (1, 2)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    with RemoteZip(URL, timeout=45) as archive:
        groups = {}
        for name in archive.namelist():
            match = NAME.fullmatch(name)
            if match:
                round_number, subject, session = map(int, match.groups())
                groups.setdefault(subject, {})[round_number, session] = archive.getinfo(name)

    cohort = [
        records for _, records in sorted(groups.items())
        if set(records) == set(RECORDINGS)
    ]
    selected = [records[key] for records in cohort for key in RECORDINGS]
    if not selected:
        raise RuntimeError("No matched subjects found in the publisher's archive.")
    print(f"Archive catalog: {len(cohort)} participants, {len(selected)} recordings.", flush=True)
    worker = local()

    def fetch(info):
        target = args.destination / Path(info.filename).name
        for attempt in range(3):
            try:
                if not hasattr(worker, "archive"):
                    worker.archive = RemoteZip(URL, timeout=45)
                with worker.archive.open(info) as source:
                    reader = csv.DictReader(io.TextIOWrapper(source, encoding="utf-8-sig"))
                    if not set(COLUMNS).issubset(reader.fieldnames or ()):
                        raise ValueError(f"Missing gaze fields in {info.filename}")
                    with target.with_suffix(".part").open("w", newline="", encoding="utf-8") as dest:
                        writer = csv.writer(dest)
                        writer.writerow(COLUMNS)
                        writer.writerows(tuple(row[col] for col in COLUMNS) for row in reader)
                target.with_suffix(".part").replace(target)
                return (info.filename, target.name, f"{info.CRC:08x}", hashlib.sha256(target.read_bytes()).hexdigest())
            except (OSError, ValueError, RuntimeError) as error:
                if hasattr(worker, "archive"):
                    worker.archive.close()
                    del worker.archive
                if attempt == 2:
                    raise RuntimeError(f"Failed to read {info.filename}") from error
                sleep(2 ** attempt)

    with ThreadPoolExecutor(max_workers=8) as pool:
        with (args.destination / "source_manifest.part").open("w", newline="", encoding="utf-8") as manifest:
            writer = csv.writer(manifest)
            writer.writerow(("archive_member", "local_file", "archive_crc32", "local_sha256"))
            for count, record in enumerate(pool.map(fetch, selected), 1):
                writer.writerow(record)
                if count % 40 == 0:
                    print(f"Verified and saved {count}/{len(selected)} recordings.", flush=True)
    (args.destination / "source_manifest.part").replace(args.destination / "source_manifest.csv")


if __name__ == "__main__":
    main()
