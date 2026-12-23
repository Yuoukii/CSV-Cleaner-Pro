import argparse
from pathlib import Path

import pandas as pd


def load_file(path: Path) -> pd.DataFrame:
    """Load CSV or Excel file."""
    suffix = path.suffix.lower()

    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path)

    if suffix == ".csv":
        last_error = None
        for encoding in ("utf-8-sig", "cp1251", "utf-8"):
            try:
                return pd.read_csv(
                    path,
                    encoding=encoding,
                    sep=None,
                    engine="python",
                    on_bad_lines="error",
                )
            except UnicodeDecodeError as error:
                last_error = error
        raise ValueError(f"Не удалось определить кодировку CSV: {last_error}")

    raise ValueError("Поддерживаются только файлы CSV, XLSX и XLS.")


def clean_data(data: pd.DataFrame):
    """Trim text, remove empty rows and duplicate full rows (case-insensitive)."""
    original_count = len(data)
    df = data.copy()

    # Normalize column names and text values.
    df.columns = [str(column).strip() for column in df.columns]

    for column in df.columns:
        if df[column].dtype == "object":
            df[column] = df[column].map(
                lambda value: value.strip() if isinstance(value, str) else value
            )

    # Count and remove fully empty rows first.
    empty_mask = df.isna().all(axis=1)
    empty_rows_removed = int(empty_mask.sum())
    df = df.loc[~empty_mask].copy()

    # Compare text case-insensitively while preserving original values in output.
    normalized = df.copy()
    for column in normalized.columns:
        normalized[column] = normalized[column].map(
            lambda value: value.casefold() if isinstance(value, str) else value
        )

    duplicate_mask = normalized.duplicated(keep="first")
    duplicates_removed = int(duplicate_mask.sum())
    df = df.loc[~duplicate_mask].reset_index(drop=True)

    report = {
        "Исходных записей": original_count,
        "Пустых строк удалено": empty_rows_removed,
        "Дубликатов удалено": duplicates_removed,
        "Осталось записей": len(df),
    }
    return df, report


def main():
    parser = argparse.ArgumentParser(
        description="CSV Cleaner Pro — очистка CSV и Excel"
    )
    parser.add_argument("file", help="Путь к файлу CSV, XLSX или XLS")
    args = parser.parse_args()

    input_path = Path(args.file)
    if not input_path.is_file():
        parser.error(f"Файл не найден: {input_path}")

    try:
        data = load_file(input_path)
        cleaned, report = clean_data(data)

        output_path = input_path.with_name(
            f"{input_path.stem}_cleaned{input_path.suffix}"
        )

        if output_path.suffix.lower() == ".csv":
            cleaned.to_csv(output_path, index=False, encoding="utf-8-sig")
        else:
            cleaned.to_excel(output_path, index=False)

        print("\n=== CSV CLEANER PRO ===")
        for label, value in report.items():
            print(f"{label}: {value}")
        print(f"\nРезультат сохранён: {output_path.resolve()}")

    except Exception as error:
        print(f"Ошибка обработки: {error}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
