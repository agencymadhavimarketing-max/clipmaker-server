import os, uuid, threading, subprocess, glob
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"],
    allow_methods=["*"], allow_headers=["*"])

jobs = {}
os.makedirs("work", exist_ok=True)

class Clip(BaseModel):
    start: float
    end: float
    title: Optional[str] = "Viral Clip"

class Req(BaseModel):
    url: str
    clips: Optional[List[Clip]] = None

@app.get("/")
def home():
    return {"status": "ClipMaker Server Chal Raha Hai"}

def run_job(job_id, url, clips):
    try:
        jobs[job_id]["status"] = "Video laaya ja raha hai"
        folder = f"work/{job_id}"
        os.makedirs(folder, exist_ok=True)
        subprocess.run(["yt-dlp", "-f", "mp4/best",
            "-o", f"{folder}/video.%(ext)s", url],
            check=True, timeout=600)
        src = glob.glob(f"{folder}/video.*")[0]
        if not clips:
            clips = [Clip(start=0, end=45)]
        out = []
        for i, c in enumerate(clips):
            jobs[job_id]["status"] = f"Clip {i+1} kaata ja raha hai"
            name = f"clip{i+1}.mp4"
            title = c.title.replace("'", "").replace(":", " ")[:40]
            vf = ("split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,"
                  "crop=1080:1920,boxblur=20[bg];"
                  "[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,"
                  f"drawtext=text='{title}':fontcolor=white:fontsize=54:"
                  "borderw=3:x=(w-text_w)/2:y=120")
            subprocess.run(["ffmpeg", "-y", "-ss", str(c.start),
                "-to", str(c.end), "-i", src, "-vf", vf,
                "-c:a", "aac", f"{folder}/{name}"],
                check=True, timeout=600)
            out.append(name)
        jobs[job_id].update(status="Ho gaya", clips=out)
    except Exception as e:
        jobs[job_id].update(status="Error", error=str(e)[:300])

@app.post("/api/process")
def process(req: Req):
    job_id = uuid.uuid4().hex[:8]
    jobs[job_id] = {"status": "Shuru ho raha hai", "clips": []}
    threading.Thread(target=run_job,
        args=(job_id, req.url, req.clips), daemon=True).start()
    return {"job_id": job_id}

@app.get("/api/status/{job_id}")
def status(job_id: str):
    return jobs.get(job_id, {"status": "Job nahi mila"})

@app.get("/api/clips/{job_id}")
def clips(job_id: str):
    return jobs.get(job_id, {"clips": []})

@app.get("/api/download/{job_id}/{name}")
def download(job_id: str, name: str):
    return FileResponse(f"work/{job_id}/{name}",
        media_type="video/mp4", filename=name)
