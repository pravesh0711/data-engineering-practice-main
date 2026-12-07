import gzip
import io
from pathlib import Path
import sys
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import requests

INDEX_URL = "https://data.commoncrawl.org/crawl-data/CC-MAIN-2022-05/index.html"
BASE_DATA_URL = "https://data.commoncrawl.org/"
DOWNLOAD_DIR = Path("downloads")


def get_wet_paths_link(index_url: str) -> tuple[str, str]:
  """Fetch index.html and return (filename, full_url) for wet.paths.gz."""
  resp = requests.get(index_url, timeout=30)
  resp.raise_for_status()

  soup = BeautifulSoup(resp.text, "html.parser")
  for row in soup.find_all("tr"):
    link_tag = row.find("a", href=True)
    if not link_tag:
      continue

    href = link_tag["href"].strip()
    name = link_tag.get_text(strip=True) or href.split("/")[-1]
    if "wet.paths.gz" in name or "wet.paths.gz" in href:
      return name, urljoin(index_url, href)

  raise ValueError("wet.paths.gz link not found on index page.")


def get_first_uri_from_gz(gz_url: str) -> str:
  """Download wet.paths.gz, extract in memory, and return the first non-empty URI."""
  with requests.get(gz_url, stream=True, timeout=60) as resp:
    resp.raise_for_status()
    gz_bytes = resp.content

  with gzip.GzipFile(fileobj=io.BytesIO(gz_bytes), mode="rb") as gz_stream:
    text_stream = io.TextIOWrapper(gz_stream, encoding="utf-8")
    for line in text_stream:
      cleaned = line.strip()
      if cleaned:
        return cleaned

  raise ValueError("No URI found inside wet.paths.gz.")


def download_uri_file(uri: str, output_dir: Path) -> Path:
  """Download the file pointed to by the first URI into output_dir."""
  output_dir.mkdir(parents=True, exist_ok=True)
  clean_uri = uri.lstrip("/")
  file_url = urljoin(BASE_DATA_URL, clean_uri)
  filename = Path(clean_uri).name
  dest_path = output_dir / filename

  with requests.get(file_url, stream=True, timeout=120) as resp:
    resp.raise_for_status()
    with dest_path.open("wb") as f:
      for chunk in resp.iter_content(chunk_size=8192):
        if chunk:
          f.write(chunk)

  return dest_path


def stream_file_lines(file_path: Path) -> None:
  """Stream lines from the downloaded file to stdout without loading all into memory."""
  if file_path.suffix == ".gz":
    with gzip.open(file_path, "rt", encoding="utf-8", errors="replace") as f:
      for line in f:
        sys.stdout.write(line)
  else:
    with file_path.open("r", encoding="utf-8", errors="replace") as f:
      for line in f:
        sys.stdout.write(line)


def main() -> None:
  try:
    wet_name, wet_link = get_wet_paths_link(INDEX_URL)
    print(f"Found {wet_name}: {wet_link}", file=sys.stderr)

    first_uri = get_first_uri_from_gz(wet_link)
    print(f"First URI: {first_uri}", file=sys.stderr)

    downloaded_path = download_uri_file(first_uri, DOWNLOAD_DIR)
    print(f"Downloaded to: {downloaded_path}", file=sys.stderr)

    stream_file_lines(downloaded_path)
  except Exception as exc:
    print(f"Error: {exc}", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
  main()