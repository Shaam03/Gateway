import os
import time
import requests
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uvicorn
 
app = FastAPI()
 
# Simple in-memory telemetry storage
telemetry_logs = []
metrics = {"total_requests": 0, "avg_latency": 0.0}
 
 
@app.post("/v1/chat/completions")
async def proxy_chat(request: Request):
    try:
        # 1. Capture request data
        start_time = time.time()
        body = await request.json()
        headers = dict(request.headers)
 
        # Log request
        log_entry = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "event": "request_received",
            "model": body.get("model"),
            "tokens": sum(len(m["content"].split()) for m in body.get("messages", [])),
        }
        telemetry_logs.append(log_entry)
        print("[LOG]", log_entry)
 
        # 2. Forward request to Groq API
        groq_url = "https://api.groq.com/openai/v1/chat/completions"
        groq_headers = {
            "Authorization": headers.get("authorization"),  # client key forwarded
            "Content-Type": "application/json",
        }
        groq_response = requests.post(groq_url, headers=groq_headers, json=body)
        groq_data = groq_response.json()
 
        # 3. Capture response telemetry
        latency = time.time() - start_time
        metrics["total_requests"] += 1
        metrics["avg_latency"] = (
            (metrics["avg_latency"] * (metrics["total_requests"] - 1)) + latency
        ) / metrics["total_requests"]
 
        log_entry = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "event": "response_sent",
            "latency": round(latency, 3),
            "status": groq_response.status_code,
        }
        telemetry_logs.append(log_entry)
        print("[LOG]", log_entry)
 
        return JSONResponse(content=groq_data, status_code=groq_response.status_code)
 
    except Exception as e:
        print("[ERROR]", str(e))
        return JSONResponse(content={"error": str(e)}, status_code=500)
 
 
@app.get("/telemetry")
def get_telemetry():
    """Endpoint to check logs + metrics"""
    return {"logs": telemetry_logs, "metrics": metrics}
 
 
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)