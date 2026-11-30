import io
import json
import pandas as pd


def parse_dataset_file(filename: str, content_bytes: bytes) -> tuple[pd.DataFrame, list[str], str]:
    lower_name = filename.lower()
    file_format = "CSV"

    if lower_name.endswith(".csv"):
        file_format = "CSV"
        df = pd.read_csv(io.BytesIO(content_bytes))
    elif lower_name.endswith(".xlsx") or lower_name.endswith(".xls"):
        file_format = "XLSX" if lower_name.endswith(".xlsx") else "XLS"
        df = pd.read_excel(io.BytesIO(content_bytes))
    elif lower_name.endswith(".json"):
        file_format = "JSON"
        raw_str = content_bytes.decode("utf-8", errors="ignore")
        parsed_json = json.loads(raw_str)
        if isinstance(parsed_json, list):
            df = pd.DataFrame(parsed_json)
        elif isinstance(parsed_json, dict):
            array_key = next((k for k, v in parsed_json.items() if isinstance(v, list)), None)
            if array_key:
                df = pd.DataFrame(parsed_json[array_key])
            else:
                df = pd.DataFrame([parsed_json])
        else:
            raise ValueError("Invalid JSON format: expected list of objects or dict")
    else:
        raise ValueError("Unsupported file format. Supported formats: .csv, .xls, .xlsx, .json")

    columns = [str(col) for col in df.columns]
    return df, columns, file_format
