import os
import zipfile
import requests

download_uris = [
    "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2018_Q4.zip",
    "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2019_Q1.zip",
    "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2019_Q2.zip",
    "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2019_Q3.zip",
    "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2019_Q4.zip",
    "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2020_Q1.zip",
    "https://divvy-tripdata.s3.amazonaws.com/Divvy_Trips_2220_Q1.zip",  # Invalid URI
]

DOWNLOAD_DIR = "downloads"


def extract_and_cleanup(zip_path, extract_to):
    """Validate ZIP, extract CSV files, and delete the ZIP archive."""
    try:
        with zipfile.ZipFile(zip_path, "r") as z:
            if z.testzip() is not None:
                print(f"Corrupted ZIP: {zip_path}")
            else:
                for member in z.namelist():
                    if member.endswith(".csv") and not member.startswith("__MACOSX"):
                        z.extract(member, extract_to)
                        print(f"Extracted: {member}")
    except zipfile.BadZipFile:
        print(f"Invalid ZIP file: {zip_path}")
    finally:
        if os.path.exists(zip_path):
            os.remove(zip_path)


def download_file(url, download_dir=DOWNLOAD_DIR):
    filename = url.split("/")[-1]
    zip_path = os.path.join(download_dir, filename)

    try:
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()

        with open(zip_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        print(f"Downloaded: {filename}")
        extract_and_cleanup(zip_path, download_dir)

    except requests.RequestException as e:
        print(f"Failed to download {url}: {e}")


def main():
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    for url in download_uris:
        download_file(url)


if __name__ == "__main__":
    main()