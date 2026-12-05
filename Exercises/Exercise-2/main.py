from pathlib import Path
import re
import sys
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import pandas as pd
import requests

URL = "https://www.ncei.noaa.gov/data/local-climatological-data/access/2021/"
TIME_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}")


def main() -> None:
  try:
    response = requests.get(URL, timeout=20)
    response.raise_for_status()
  except requests.RequestException as exc:
    print(f"Error fetching URL: {exc}", file=sys.stderr)
    sys.exit(1)

  print(response.status_code)
  print("Content-Type:", response.headers.get("Content-Type"))

  soup = BeautifulSoup(response.text, "html.parser")

  # Pehle table dhoondho; agar <tbody> ho toh wo lo, warna table hi use karo
  table = soup.find("table")
  container = table.find("tbody") if table and table.find("tbody") else table

  csv_records = []

  if container:
    for row in container.find_all("tr"):
      link_tag = row.find("a", href=True)
      if not link_tag:
        continue

      href = link_tag["href"].strip()
      if not href.lower().endswith(".csv"):
        continue

      file_name = href.split("/")[-1]
      full_link = urljoin(URL, href)

      # Row ke andar (ya columns 'td' mein) last modified timestamp dhoondhna
      cells = [td.get_text(" ", strip=True) for td in row.find_all("td")]
      row_text = " ".join(cells) if cells else row.get_text(" ", strip=True)
      match = TIME_PATTERN.search(row_text)
      last_modified = match.group(0) if match else None

      csv_records.append({
          "name": file_name,
          "link": full_link,
          "last_modified": last_modified,
      })

  print(f"Total CSV files mili: {len(csv_records)}")
  for item in csv_records[:5]:
    print(item)

  if not csv_records:
    print("Error: No CSV files found in listing.", file=sys.stderr)
    sys.exit(1)

  df = pd.DataFrame(csv_records)
  df["parsed_time"] = pd.to_datetime(df["last_modified"], errors="coerce")
  df = df.dropna(subset=["parsed_time"])

  if df.empty:
    print("Error: No valid timestamps found for CSV files.", file=sys.stderr)
    sys.exit(1)

  # Sabse recent timestamp pehle, aur tie hone par name ascending (A -> Z)
  df = df.sort_values(
      by=["parsed_time", "name"], ascending=[False, True]
  ).reset_index(drop=True)

  temp = df.loc[0, "parsed_time"]
  top = (
      df[df["parsed_time"] == temp]
      .sort_values("name", ascending=True)
      .reset_index(drop=True)
  )

  selected_name = top.loc[0, "name"]
  selected_link = top.loc[0, "link"]
  selected_mod = top.loc[0, "last_modified"]

  print(f"\nSelected File: {selected_name} | Last Modified: {selected_mod}")

  out_path = Path(selected_name)
  try:
    dl_response = requests.get(selected_link, stream=True, timeout=30)
    dl_response.raise_for_status()
    with out_path.open("wb") as f:
      for chunk in dl_response.iter_content(chunk_size=8192):
        if chunk:
          f.write(chunk)
  except requests.RequestException as exc:
    if out_path.exists():
      out_path.unlink(missing_ok=True)
    print(f"Error downloading file: {exc}", file=sys.stderr)
    sys.exit(1)

  # Pandas se highest numeric HourlyDryBulbTemperature aur saare tied records print karna
  weather_df = pd.read_csv(out_path, low_memory=False)
  if "HourlyDryBulbTemperature" not in weather_df.columns:
    print(
        "Error: 'HourlyDryBulbTemperature' column not found.", file=sys.stderr
    )
    sys.exit(1)

  numeric_temps = pd.to_numeric(
      weather_df["HourlyDryBulbTemperature"], errors="coerce"
  )
  valid_df = weather_df[numeric_temps.notna()].copy()
  valid_df["_temp_num"] = numeric_temps[numeric_temps.notna()]

  if valid_df.empty:
    print(
        "Error: No usable numeric HourlyDryBulbTemperature values found.",
        file=sys.stderr,
    )
    sys.exit(1)

  max_temp = valid_df["_temp_num"].max()
  hottest = valid_df[valid_df["_temp_num"] == max_temp].drop(
      columns=["_temp_num"]
  )

  print(f"Highest HourlyDryBulbTemperature: {max_temp} ({len(hottest)} row(s))")
  print(hottest.to_string(index=False))


if __name__ == "__main__":
  main()