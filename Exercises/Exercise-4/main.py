import json
import os
from pathlib import Path
import pandas as pd


def list_all_files_pathlib(folder_path: str) -> list[str]:
  """Recursively collect all file paths under folder_path using pathlib."""
  path = Path(folder_path)
  return [str(file) for file in path.rglob("*") if file.is_file()]


def find_json_files_os(folder_path: str) -> list[str]:
  """Recursively find all .json files under folder_path using os.walk."""
  json_files = []
  for root, _, files in os.walk(folder_path):
    for filename in files:
      full_path = os.path.join(root, filename)
      if os.path.isfile(full_path) and filename.endswith(".json"):
        json_files.append(full_path)
  return json_files


def convert_json_to_csv(json_file: str, sep: str = "_") -> str:
  """Load a JSON file, flatten nested structure, and save as a CSV file."""
  with open(json_file, "r", encoding="utf-8") as f:
    data = json.load(f)

  records = data if isinstance(data, list) else [data]
  df = pd.json_normalize(records, sep=sep)

  csv_file = str(Path(json_file).with_suffix(".csv"))
  df.to_csv(csv_file, index=False)
  return csv_file


def main() -> None:
  folder = "data"

  print("Current working directory:", os.getcwd())

  all_files = list_all_files_pathlib(folder)
  print("All files (pathlib):", all_files)

  json_files = find_json_files_os(folder)
  print("JSON files (os.walk):", json_files)

  for json_file in json_files:
    csv_path = convert_json_to_csv(json_file, sep="_")
    print(f"Converted: {json_file} -> {csv_path}")


if __name__ == "__main__":
  main()