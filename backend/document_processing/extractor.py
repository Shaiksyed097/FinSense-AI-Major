"""Bounded CSV, Excel and PDF statement extraction."""

from io import BytesIO
from pathlib import Path

import pandas as pd
import pdfplumber


MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_ROWS = 10000
MAX_PDF_PAGES = 100

SUPPORTED_EXTENSIONS = {
    ".csv", ".xlsx", ".pdf"
}


def extract_statement(content, filename):

    if not isinstance(content, bytes):
        raise TypeError("File content must be bytes")

    if not content:
        raise ValueError("Empty file")

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("Maximum file size is 10 MB")

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file format")

    warnings = []

    if extension == ".csv":

        try:
            df = pd.read_csv(
                BytesIO(content),
                dtype=str,
                nrows=MAX_ROWS + 1,
            )

        except UnicodeDecodeError:

            df = pd.read_csv(
                BytesIO(content),
                dtype=str,
                encoding="cp1252",
                nrows=MAX_ROWS + 1,
            )

    elif extension == ".xlsx":

        df = pd.read_excel(
            BytesIO(content),
            engine="openpyxl",
            dtype=str,
            nrows=MAX_ROWS + 1,
        )

        warnings.append(
            "Only the first worksheet is processed."
        )

    else:

        frames = []

        with pdfplumber.open(BytesIO(content)) as pdf:

            if len(pdf.pages) > MAX_PDF_PAGES:
                raise ValueError(
                    "PDF exceeds maximum page limit"
                )

            for page in pdf.pages:

                for table in page.extract_tables():

                    if not table or len(table) < 2:
                        continue

                    headers = [
                        str(value or "").strip()
                        for value in table[0]
                    ]

                    if not all(headers):
                        continue

                    if len(set(headers)) != len(headers):
                        continue

                    frame = pd.DataFrame(
                        table[1:],
                        columns=headers,
                    )

                    frames.append(frame)

                    if sum(len(f) for f in frames) > MAX_ROWS:
                        raise ValueError(
                            "PDF exceeds maximum row limit"
                        )

        if not frames:
            raise ValueError(
                "No structured PDF tables detected. "
                "Scanned PDFs require OCR."
            )

        first_columns = list(frames[0].columns)

        if any(
            list(frame.columns) != first_columns
            for frame in frames
        ):
            raise ValueError(
                "Inconsistent PDF table structures"
            )

        df = pd.concat(
            frames,
            ignore_index=True,
        )

        warnings.append(
            "PDF extraction requires a supported table layout."
        )

    df = df.dropna(how="all").reset_index(drop=True)

    if df.empty:
        raise ValueError("No transaction rows found")

    if len(df) > MAX_ROWS:
        raise ValueError("Maximum 10000 rows supported")

    return {
        "dataframe": df,
        "format": extension.lstrip("."),
        "rows": len(df),
        "columns": df.columns.tolist(),
        "warnings": warnings,
    }
