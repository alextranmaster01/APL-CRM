"""Excel previews for Inventory and Master data using the Streamlit parsers."""
from typing import Annotated, Literal
from zipfile import BadZipFile

from fastapi import APIRouter, Form, HTTPException, UploadFile
from openpyxl.utils.exceptions import InvalidFileException

from legacy_loader import LOCK, legacy

router = APIRouter(tags=["Kho hàng", "Master data"])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def workbook_bytes(file: UploadFile) -> bytes:
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Tệp Excel vượt quá 10 MB.")
    if not data:
        raise HTTPException(422, "Tệp Excel trống.")
    return data


def parse_workbook(parser_name: str, data: bytes, *args):
    with LOCK:
        parser, = legacy().load_app(parser_name)
        try:
            return parser(data, *args)
        except (BadZipFile, InvalidFileException, ValueError, KeyError) as exc:
            raise HTTPException(422, f"Không đọc được tệp Excel: {exc}") from exc


@router.post("/api/inventory/excel/preview")
def inventory_excel_preview(
    file: UploadFile,
    default_rate: Annotated[float, Form(ge=0, le=100000)] = 0,
):
    """Read spreadsheet rows and their original sheet coordinates."""
    rows, info = parse_workbook("read_kho_file", workbook_bytes(file), default_rate)
    return {"rows": rows, "info": info}


@router.post("/api/master/partners/{kind}/excel/preview")
def partner_excel_preview(kind: Literal["KH", "NCC"], file: UploadFile):
    """Read customer or supplier rows with original mapping diagnostics."""
    rows, info = parse_workbook("read_partner_file", workbook_bytes(file), kind)
    return {"rows": rows, "info": info}


@router.post("/api/master/misa/partners/excel/preview")
def misa_partner_excel_preview(file: UploadFile):
    rows = parse_workbook("read_misa_partner_list", workbook_bytes(file))
    return {"rows": rows.to_dict("records")}


@router.post("/api/master/misa/stock/excel/preview")
def misa_stock_excel_preview(file: UploadFile):
    as_of, rows = parse_workbook("read_misa_stock", workbook_bytes(file))
    if rows.empty:
        raise HTTPException(422, "Không đọc được file Tổng hợp tồn kho (cần cột 'Mã hàng').")
    with LOCK:
        find_anomalies, = legacy().load_app("stock_anomalies")
        anomalies = find_anomalies(rows)
    return {
        "as_of": as_of,
        "rows": rows.to_dict("records"),
        "anomalies": {name: report.to_dict("records") for name, report in anomalies.items()},
    }

