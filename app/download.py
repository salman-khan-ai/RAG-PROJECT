from huggingface_hub import snapshot_download

snapshot_download(
    repo_id="BAAI/bge-m3",
    local_dir="./app/models/bge-m3"
)

print("BGE-M3 downloaded successfully!")