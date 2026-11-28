"""Rozpakuj wersję publiczną wcześniejszych doświadczeń i sprawdź SHA-256."""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent


def sprawdz(katalog, manifest):
    for wiersz in manifest.read_text().splitlines():
        oczekiwany, nazwa = wiersz.split("  ", 1)
        with (katalog / nazwa).open("rb") as plik:
            skrot = hashlib.file_digest(plik, "sha256").hexdigest()
        if skrot != oczekiwany:
            raise ValueError(f"Niezgodna suma SHA-256: {nazwa}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("katalog", type=Path, help="nowy katalog na pięć doświadczeń")
    katalog = parser.parse_args().katalog.resolve()
    pakiety = HERE / "pakiety"
    sprawdz(pakiety, pakiety / "SHA256SUMS.txt")
    katalog.mkdir(parents=True, exist_ok=False)
    for paczka in sorted(pakiety.glob("*.zip")):
        with ZipFile(paczka) as archiwum:
            miejsce = katalog / "walidacja" if paczka.name == "02-walidacja.zip" else katalog
            archiwum.extractall(miejsce)
    shutil.copyfile(pakiety / "01-predykcje-m3.npz", katalog / "cyklometr/language/predictions_m3.npz")
    paired = katalog / "metabom/paired"
    with (paired / "raw.csv.gz").open("wb") as wynik:
        with subprocess.Popen([sys.executable, "-B", str(paired / "expand.py")], stdout=subprocess.PIPE) as dane:
            try:
                subprocess.run(["gzip", "-n", "-3", "-c"], stdin=dane.stdout, stdout=wynik, check=True)
            finally:
                dane.stdout.close()
            if dane.wait() != 0:
                raise RuntimeError("Nie udało się rozwinąć wyników modelu")
    for manifest in sorted(katalog.glob("*/SHA256SUMS.txt")):
        sprawdz(manifest.parent, manifest)
        print(f"{manifest.parent.name}: sumy SHA-256 zgodne")


if __name__ == "__main__":
    main()
