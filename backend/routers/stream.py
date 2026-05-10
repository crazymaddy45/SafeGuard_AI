"""
SafeGuard AI - Video Stream Router
Provides MJPEG streaming and real-time metrics via SSE.
"""
import json
import asyncio
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse, JSONResponse
from pipeline.stream_manager import StreamManager

router = APIRouter(prefix="/api/stream", tags=["Stream"])


@router.get("/video")
async def video_feed():
    """
    MJPEG video stream endpoint.

    Uses the async generator so that the FastAPI event loop is never
    blocked — SSE metrics and all other endpoints remain responsive
    while the video is streaming.
    """
    manager = StreamManager()
    if not manager.is_running:
        return JSONResponse({"error": "Stream not running"}, status_code=503)

    return StreamingResponse(
        manager.generate_frames_async(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@router.get("/metrics")
async def metrics_sse(request: Request):
    """Server-Sent Events endpoint for real-time metrics."""
    manager = StreamManager()

    async def event_generator():
        while True:
            if await request.is_disconnected():
                break
            metrics = manager.get_metrics()
            data = json.dumps(metrics)
            yield f"data: {data}\n\n"
            await asyncio.sleep(0.5)  # Update every 500ms

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/start")
async def start_stream(camera_source: str = "0", privacy_mode: bool = True):
    """Start the video processing pipeline."""
    manager = StreamManager()
    if manager.is_running:
        return {"status": "already_running"}

    manager.start(camera_source=camera_source, privacy_mode=privacy_mode)
    return {"status": "started", "camera_source": camera_source}


@router.post("/stop")
async def stop_stream():
    """Stop the video processing pipeline."""
    manager = StreamManager()
    manager.stop()
    return {"status": "stopped"}


@router.get("/status")
async def stream_status():
    """Get current pipeline status."""
    manager = StreamManager()
    return {
        "is_running": manager.is_running,
        "metrics": manager.get_metrics(),
        "compliance": manager.get_compliance_snapshot(),
    }
