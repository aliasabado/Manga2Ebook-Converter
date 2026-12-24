import zipfile
import re
from pathlib import Path
import argparse
import subprocess

"""
MANGA_PATH specifies the directory containing all manga folders. Update this variable to your own directory path.

Each subfolder within this directory represents a different manga title. Within each manga folder, create a separate subfolder for each volume. Volume folder names must include the string ' Vol. ' (e.g., 'Manga 1 Vol. 1'). Folders that do not contain this string will be ignored during processing.

Each volume folder should contain the CBZ files for its chapters. An optional 'Covers' folder can also be included in each manga folder. Cover images should be named according to their corresponding volume numbers (e.g., 1.jpg, 2.jpg, 3.jpg). If a cover image or the Covers folder is missing, that volume will be processed without a cover.

Example input directory structure:

Mangas/
├── Manga 1/
│   ├── Manga 1 Vol. 1/
│   │   ├── Chapter 1.cbz
│   │   └── Chapter 2.cbz
│   ├── Manga 1 Vol. 2/
│   │   ├── Chapter 3.cbz
│   │   └── Chapter 4.cbz
│   ├── Covers/
│   │   ├── 1.jpg
│   │   └── 2.jpg
│   └── ABCDEF/ <- This will be ignored.
│
├── Manga 2/
│   ├── Manga 2 Vol. 1/
│   └── Manga 2 Vol. 2/
"""

# CHANGE THESE TO YOUR PATH LOCATIONS
KCC_PATH = r"path/to/KCC/executable"
MANGA_PATH = Path(r"path/to/Mangas")


def natural_sort_key(path):
    """Sort filenames by their first number, including decimals."""
    match = re.search(r'\d+(?:\.\d+)?', str(path))

    if match:
        return float(match.group())

    return float('inf')

def merge_cbz(input_folder, output_file, cover_file=None):

    cbz_files = sorted(
        input_folder.glob("*.cbz"),
        key=lambda x: natural_sort_key(x.name)
    )

    if not cbz_files:
        raise FileNotFoundError(f"No CBZ files found in {input_folder.name}")

    page_count = 0

    with zipfile.ZipFile(
        output_file, 'w', compression=zipfile.ZIP_DEFLATED
    ) as output_zip:

        # Add cover if available
        if cover_file is not None:
            extension = cover_file.suffix.lower()

            output_zip.write(
                cover_file,
                arcname=f"{page_count:05d}{extension}"
            )

        for cbz_file in cbz_files:

            print(f"Processing: {cbz_file.name}")
            with zipfile.ZipFile(cbz_file, 'r') as chapter_zip:

                image_files = sorted(
                    [
                        name for name in chapter_zip.namelist()
                        if Path(name).suffix.lower() in
                        {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
                        and not name.startswith('__MACOSX/')
                    ],
                    key=natural_sort_key
                )

                for image_file in image_files:

                    page_count += 1

                    extension = Path(image_file).suffix.lower()
                    new_filename = f"{page_count:05d}{extension}"

                    output_zip.writestr(
                        new_filename,
                        chapter_zip.read(image_file)
                    )

    print(f"Combined {len(cbz_files)} chapters.")
    print(f"Total pages: {page_count}")
    #print(f"Output: {output_file}")

def process_manga(manga_title):

    manga_folder = MANGA_PATH / manga_title
    if not manga_folder.is_dir():
        raise FileNotFoundError(
            f"Manga title '{manga_title}' not found."
        )

    output_folder = manga_folder / 'MERGED_CBZ'
    output_folder.mkdir(parents=True, exist_ok=True)

    volume_str = " Vol. " # Each volume folder must include this string

    volume_folders = sorted([
        folder for folder in manga_folder.iterdir() 
        if folder.is_dir() and volume_str in folder.name
    ],
    key=lambda x: natural_sort_key(x.name)
    )

    if not volume_folders:
        raise FileNotFoundError(
            f"No volume folders found for '{manga_title}'"
        )

    cover_folder = manga_folder / 'Covers'

    # Process each volume
    for volume_folder in volume_folders:
        volume = volume_folder.name
        vol_number = re.search(r"Vol.\s*(\d+)", volume).group(1)
        cover_file = None

        if cover_folder.is_dir():
            cover_file = next(
                (
                    img for img in cover_folder.iterdir()
                    if img.is_file()
                    and img.stem == vol_number
                    and img.suffix.lower() in
                    {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
                ),
                None
            )

        print(f"\nProcessing volume: {volume_folder.name}")
        output_file = output_folder / f"{volume_folder.name}.cbz"
        merge_cbz(volume_folder, output_file, cover_file)

    process_kcc(output_folder)


def process_kcc(cbz_merged_folder):

    print(f"\nStarting KCC Conversion for {MANGA_TITLE} Volumes!")
    manga_folder = MANGA_PATH / MANGA_TITLE

    cbz_files = sorted(
        cbz_merged_folder.glob("*.cbz"),
        key=lambda x: natural_sort_key(x.name)
    )

    if not cbz_files:
        raise FileNotFoundError(f"No Merged CBZ files found.")

    ebook_output = manga_folder / 'KCC_CONVERTED'
    ebook_output.mkdir(parents=True, exist_ok=True)

    for input_file in cbz_files:
        print(f"\nConverting: {input_file.name}")
        command = [
            KCC_PATH,
            "-p", "KPW",
            "-m",
            "-r", "2",
            "-u",
            "-b", "2",
            "-g", "1.00",
            "--rotatefirst",
            "-c", "2",
            "--cp", "1.00",
            "-f", EBOOK_FORMAT,
            "-a", AUTHOR,
            "-t", input_file.stem,
            # "--forcecolor", # preserves colour of manga
            "-o", str(ebook_output),
            str(input_file)
        ]

        subprocess.run(command, check=True)
        
    print("All conversions completed!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Merge manga chapter CBZ files into volumes."
    )
    parser.add_argument(
        "title",
        type=str,
        help="Manga title to process"
    )

    parser.add_argument(
        "--author",
        type=str,
        default="Unknown",
        help="Author name (default: Unknown)" # sets author name during KCC Conversion
    )

    parser.add_argument(
        "--format",
        type=str,
        default="MOBI",
        help="Ebook output format (default: MOBI)"
    )
    args = parser.parse_args()

    MANGA_TITLE = args.title
    AUTHOR = args.author
    EBOOK_FORMAT = args.format.upper()

    if EBOOK_FORMAT not in ('EPUB', 'MOBI', 'AZW3', 'PDF'):
        print(f"Unsupported format '{args.format}'. Defaulting to MOBI.")
        EBOOK_FORMAT = 'MOBI'

    process_manga(args.title)
