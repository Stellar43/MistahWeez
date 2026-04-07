from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from services.data_service import analyze_file
from services.ai_service import analyze_data_with_ai
from database import save_data_upload, get_recent_uploads

router = APIRouter()

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


@router.post("/upload")
async def upload_data(file: UploadFile = File(...)):
    """Upload a CSV or Excel file for analysis."""
    filename = file.filename or "unknown"
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Bestandstype niet ondersteund. Gebruik: {', '.join(ALLOWED_EXTENSIONS)}")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "Bestand is te groot (max 20 MB)")

    try:
        result = analyze_file(content, filename)
    except ValueError as e:
        raise HTTPException(400, str(e))

    # Get AI insights
    insights = await analyze_data_with_ai(result["summary"], filename)

    await save_data_upload(filename, result["summary"], insights)

    return JSONResponse({
        "filename": filename,
        "rows": result["rows"],
        "columns": result["columns"],
        "column_names": result["column_names"],
        "summary": result["summary"],
        "insights": insights,
    })


@router.get("/history")
async def data_history():
    uploads = await get_recent_uploads(20)
    return {"uploads": uploads}
