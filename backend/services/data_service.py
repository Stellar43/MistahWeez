import pandas as pd
import io
import json
from typing import Union


def analyze_file(file_bytes: bytes, filename: str) -> dict:
    """Parse and summarize a CSV or Excel file."""
    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(file_bytes))
        elif filename.endswith((".xlsx", ".xls")):
            df = pd.read_excel(io.BytesIO(file_bytes))
        else:
            raise ValueError(f"Unsupported file type: {filename}")
    except Exception as e:
        raise ValueError(f"Could not parse file: {e}")

    summary_parts = []
    summary_parts.append(f"**Bestand**: {filename}")
    summary_parts.append(f"**Rijen**: {len(df):,} | **Kolommen**: {len(df.columns)}")
    summary_parts.append(f"**Kolomnamen**: {', '.join(df.columns.tolist())}")

    # Data types overview
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    text_cols = df.select_dtypes(include="object").columns.tolist()
    date_cols = df.select_dtypes(include=["datetime", "datetimetz"]).columns.tolist()

    if numeric_cols:
        summary_parts.append(f"\n**Numerieke kolommen**: {', '.join(numeric_cols)}")
        stats = df[numeric_cols].describe().round(2)
        summary_parts.append("Statistieken (numeriek):\n```")
        summary_parts.append(stats.to_string())
        summary_parts.append("```")

    if text_cols:
        summary_parts.append(f"\n**Tekst kolommen**: {', '.join(text_cols)}")
        for col in text_cols[:5]:  # limit to 5 text cols
            unique_vals = df[col].dropna().unique()
            if len(unique_vals) <= 15:
                summary_parts.append(f"  - {col}: {', '.join(str(v) for v in unique_vals[:15])}")
            else:
                summary_parts.append(f"  - {col}: {len(unique_vals)} unieke waarden (bijv. {', '.join(str(v) for v in unique_vals[:5])}...)")

    # Missing values
    missing = df.isnull().sum()
    missing = missing[missing > 0]
    if not missing.empty:
        summary_parts.append(f"\n**Ontbrekende waarden**:")
        for col, count in missing.items():
            pct = (count / len(df) * 100)
            summary_parts.append(f"  - {col}: {count} ({pct:.1f}%)")

    # Sample rows
    summary_parts.append(f"\n**Eerste 5 rijen**:\n```")
    summary_parts.append(df.head(5).to_string(index=False))
    summary_parts.append("```")

    # Try to detect totals/sums for numeric columns
    if numeric_cols:
        summary_parts.append(f"\n**Totalen (numeriek)**:")
        for col in numeric_cols[:8]:
            total = df[col].sum()
            summary_parts.append(f"  - {col}: {total:,.2f}")

    return {
        "summary": "\n".join(summary_parts),
        "rows": len(df),
        "columns": len(df.columns),
        "column_names": df.columns.tolist(),
    }
