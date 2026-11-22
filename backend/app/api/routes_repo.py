import os
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException, BackgroundTasks

from app.store import create_repo, get_repo, update_repo_status, set_chunk_count
from app.api.schemas import CreateRepoRequest, CreateRepoResponse, RepoStatusResponse
from app.ingestion.cloner import clone_repo, WORKSPACE_DIR
from app.ingestion.parser import parse_repo, IGNORED_DIRS
from app.ingestion.indexer import index_chunks

router = APIRouter(prefix="/repos", tags=["repos"])

MAX_TREE_NODES = 600


def process_repository_task(repo_id: str, repo_url: str):
    stage = "starting"
    try:
        stage = "cloning"
        update_repo_status(repo_id, stage)
        t = time.time()
        clone_repo(repo_id, repo_url)
        print(f"[{repo_id[:8]}] clone: {time.time() - t:.0f}s")

        stage = "parsing"
        update_repo_status(repo_id, stage)
        t = time.time()
        chunks = parse_repo(WORKSPACE_DIR / repo_id)
        set_chunk_count(repo_id, len(chunks))
        print(f"[{repo_id[:8]}] parse: {time.time() - t:.0f}s, {len(chunks)} chunks")

        stage = "indexing"
        update_repo_status(repo_id, stage)
        t = time.time()
        index_chunks(repo_id, chunks)
        print(f"[{repo_id[:8]}] index: {time.time() - t:.0f}s")

        update_repo_status(repo_id, "ready")
    except Exception as e:
        update_repo_status(repo_id, "failed", error=f"during {stage}: {e}")


@router.post("", response_model=CreateRepoResponse)
def submit_repo(payload: CreateRepoRequest, background_tasks: BackgroundTasks):
    record = create_repo(payload.repo_url)
    background_tasks.add_task(process_repository_task, record.id, record.repo_url)
    return CreateRepoResponse(repo_id=record.id, status=record.status)


@router.get("/{repo_id}/status", response_model=RepoStatusResponse)
def get_repo_status(repo_id: str):
    record = get_repo(repo_id)
    if not record:
        raise HTTPException(status_code=404, detail="repo not found")

    return RepoStatusResponse(
        repo_id=record.id,
        repo_url=record.repo_url,
        status=record.status,
        error=record.error,
        chunk_count=record.chunk_count,
    )