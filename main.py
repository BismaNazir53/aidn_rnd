import os
from fastapi.responses import FileResponse, HTMLResponse, Response, JSONResponse
from datetime import datetime
import time
from db import get_db_conn
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from router.user_routers import user_api_router
from router.admin_routers import admin_api_router
from router.routers import api_router
from fastapi import FastAPI, Request
import uvicorn
from logging_config import logger

os.environ["GTK_DEBUG"] = "none"

app = FastAPI()


# CORS (dev only)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def request_logging_and_exception_middleware(request: Request, call_next):
    # Log request
    try:
        if request.url.path.startswith("/files/") or request.url.path.startswith("/images/"):
            return await call_next(request)
        request_body = await request.body()
        request_data = {
            "method": request.method,
            "url": str(request.url),
            "headers": dict(request.headers),
            "payload": request_body.decode("utf-8") if request_body else None,
            "datetime": datetime.now(),
            "timestamp": int(time.time() * 1000),
        }
    except Exception as e:
        request_data = {
            "error": f"Failed to log request details: {str(e)}",
            "datetime": datetime.now(),
            "timestamp": int(time.time() * 1000),
        }
    db = await get_db_conn()
    try:
        response = await call_next(request)
        # Read response body safely
        response_body = b""
        async for chunk in response.body_iterator:
            response_body += chunk
        modified_response = Response(
            content=response_body,
            status_code=response.status_code,
            headers=dict(response.headers),
            media_type=response.media_type,
        )
        # Log response
        response_data = {
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "body": response_body.decode("utf-8") if response_body else None,
            "datetime": datetime.now(),
            "timestamp": int(time.time() * 1000),
        }
        log_entry = {**request_data, "response": response_data}
        await db.log_requests.insert_one(log_entry)

        return modified_response

    except Exception as e:
        # Log exception
        logger.exception(f"Unhandled exception during request: {request.url}")
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal Server Error"}
        )

# 1) Your API routes under /api
app.include_router(api_router, prefix="/api")
app.include_router(user_api_router, prefix="/api")
app.include_router(admin_api_router, prefix="/api")

# 2) Serve PDFs or other assets from static/files at /files/<filename>
app.mount(
    "/files",
    StaticFiles(directory=os.path.join("static", "files")),
    name="files"
)

# 3) Serve the Vite build (everything in static/) at the root,
# and automatically fall back to index.html for any path
app.mount( "/assets", StaticFiles(directory="static/assets"),  name="assets")
app.mount( "/images", StaticFiles(directory="static/images"),  name="images")
# app.mount("/", StaticFiles(directory="/tmp", html=True), name="tmp")

@app.get("/{full_path:path}", response_class=HTMLResponse)
async def spa_fallback(full_path: str):
    return FileResponse(os.path.join("static", "index.html"))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)