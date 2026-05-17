"""
Run once to create the sample redemptions.xlsx file.
  python krisflyer_data/create_sample_data.py
Replace the rows with your own data once you have real figures.
"""
import pandas as pd
from pathlib import Path

ROWS = [
    # Route, Dest City, Country, Code, Cabin, Miles Std, Miles Promo, Promo Name, Off-Peak, Peak, Duration
    ("SIN → KUL", "Kuala Lumpur", "Malaysia",     "KUL", "Business", 15000,  12000, "Spontaneous Escapes", 280,  420,  0.75),
    ("SIN → CGK", "Jakarta",      "Indonesia",    "CGK", "Business", 22500,  15400, "Spontaneous Escapes", 350,  520,  1.67),
    ("SIN → BKK", "Bangkok",      "Thailand",     "BKK", "Business", 22500,  18000, "Spontaneous Escapes", 480,  700,  2.33),
    ("SIN → BKK", "Bangkok",      "Thailand",     "BKK", "Economy",  7500,   6000,  "Spontaneous Escapes", 180,  280,  2.33),
    ("SIN → HKG", "Hong Kong",    "Hong Kong",    "HKG", "Business", 35000,  28000, "Spontaneous Escapes", 750,  1100, 3.75),
    ("SIN → HKG", "Hong Kong",    "Hong Kong",    "HKG", "Economy",  12500,  None,  None,                  380,  560,  3.75),
    ("SIN → TPE", "Taipei",       "Taiwan",       "TPE", "Business", 35000,  None,  None,                  680,  980,  4.5),
    ("SIN → ICN", "Seoul",        "South Korea",  "ICN", "Business", 47500,  None,  None,                  1100, 1600, 6.5),
    ("SIN → ICN", "Seoul",        "South Korea",  "ICN", "Economy",  17500,  None,  None,                  420,  650,  6.5),
    ("SIN → NRT", "Tokyo",        "Japan",        "NRT", "Business", 54500,  47500, "Spontaneous Escapes", 1800, 2600, 6.0),
    ("SIN → NRT", "Tokyo",        "Japan",        "NRT", "Economy",  20500,  None,  None,                  650,  950,  6.0),
    ("SIN → SYD", "Sydney",       "Australia",    "SYD", "Business", 57500,  46000, "Spontaneous Escapes", 1950, 2800, 8.0),
    ("SIN → SYD", "Sydney",       "Australia",    "SYD", "Economy",  20500,  17000, "Spontaneous Escapes", 680,  980,  8.0),
    ("SIN → MEL", "Melbourne",    "Australia",    "MEL", "Business", 57500,  None,  None,                  1900, 2750, 7.75),
    ("SIN → DXB", "Dubai",        "UAE",          "DXB", "Business", 57500,  46000, "Spontaneous Escapes", 1400, 2100, 7.0),
    ("SIN → LHR", "London",       "UK",           "LHR", "Business", 105700, 94000, "Spontaneous Escapes", 3500, 5200, 13.5),
    ("SIN → LHR", "London",       "UK",           "LHR", "Economy",  38500,  None,  None,                  1100, 1650, 13.5),
    ("SIN → FRA", "Frankfurt",    "Germany",      "FRA", "Business", 105700, None,  None,                  3200, 4800, 13.0),
    ("SIN → JFK", "New York",     "USA",          "JFK", "Business", 105700, 89000, "Spontaneous Escapes", 4200, 6000, 18.5),
]

COLUMNS = [
    "Route", "Destination City", "Destination Country", "Airport Code",
    "Cabin Class", "Miles Standard", "Miles Promo", "Promo Name",
    "Cash Price Off-Peak SGD", "Cash Price Peak SGD", "Flight Duration Hours",
]

df = pd.DataFrame(ROWS, columns=COLUMNS)
out_path = Path(__file__).parent / "redemptions.xlsx"

with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
    df.to_excel(writer, sheet_name="Redemptions", index=False)

    ws = writer.sheets["Redemptions"]
    # Widen columns for readability
    col_widths = [18, 18, 16, 8, 10, 16, 14, 22, 22, 20, 22]
    for i, width in enumerate(col_widths, start=1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = width

print(f"Created: {out_path}")
