import pandas as pd
from io import BytesIO


def to_excel_bytes(sheets_dict):

    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:

        for name, df in sheets_dict.items():
            df.to_excel(writer, sheet_name=name, index=False)

    output.seek(0)

    return output