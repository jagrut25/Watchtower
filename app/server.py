import os 
import hmac 
import hashlib 
from fastapi import FastAPI, Request, HTTPException,Header, BackgroundTasks,status
from pydantic import BaseModel , Field 
from typing  import List , Optional
from dotenv import load_dotenv
from app.core.graph import app_graph

load_dotenv()

app = FastAPI(title  =  "Demo webhook")

WEBHOOK_SECRET_KEY = os.getenv("GITHUB_WEBHOOK_SECRET")

class Author(BaseModel):
    name: str
    email: str

class Commit(BaseModel):
    id: str
    message: str
    url: str
    author: Author
    added: List[str] = []
    removed: List[str] = []
    modified: List[str] = []

class Repository(BaseModel):
    name: str
    full_name: str
    html_url: str

class PushPayload(BaseModel):
    ref : str
    repository: Repository
    commits: List[Commit] 
    pusher : Author

def verify_signature(payload_body: bytes, signature_header: str):
    if not WEBHOOK_SECRET_KEY:
        raise HTTPException(status_code=500, detail="Webhook secret key not configured")
    if not signature_header:
        raise HTTPException(status_code=403, detail="Missing signature header")
    
    sha_name, signature = signature_header.split('=',1)
    if sha_name != 'sha256':
        raise HTTPException(status_code=501, detail="Unsupported signature type")
    
    local_signature = hmac.new(
        key=WEBHOOK_SECRET_KEY.encode('utf-8'),
        msg=payload_body,
        digestmod=hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(local_signature, signature):
        raise HTTPException(status_code=403, detail="Invalid signature")
    

def process_event_task(payload: PushPayload):
    print(f"[Background] Starting processing for {payload.repository.full_name}")
    
    if not payload.commits:
        return

    latest_commit = payload.commits[-1]
    
    initial_state = {
        "repo_name": payload.repository.full_name,
        "commit_sha": latest_commit.id,
        "commit_message": "", 
        "author": "",
        "file_changes": [],
        "generated_docs": "",
        "pr_url": "",
        "status": "start"
    }
    
    print(f"[Background] Dispatching to Agent Graph...")
    app_graph.invoke(initial_state)


@app.post("/webhook")
async def github_Webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: Optional[str] = Header(None)
):
    payload_body = await request.body()
    verify_signature(payload_body, x_hub_signature_256)

    try:
        payload_json = await request.json()
        payload = PushPayload(**payload_json)
    except Exception as e:
        print(f"Error parsing payload: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid payload: {e}")
    
    if "refs/heads/main" not in payload.ref and "refs/heads/master" not in payload.ref:
        return {"message": "Push event is not for the main branch. Ignoring."}
    background_tasks.add_task(process_event_task, payload)

    return {"message": "Webhook received and is being processed."}