import os
import urllib.request
import sys

def download_model():
    model_url = "https://huggingface.co/bartowski/Meta-Llama-3.1-8B-Instruct-GGUF/resolve/main/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf"
    repo_root = os.path.dirname(os.path.abspath(__file__))
    model_dir = os.path.join(repo_root, "app", "models")
    model_path = os.path.join(model_dir, "llama3_8b.gguf")

    if not os.path.exists(model_dir):
        os.makedirs(model_dir)

    if os.path.exists(model_path):
        print(f"✅ AI Model already exists at: {model_path}")
        return True

    print(f"🚀 Starting download of Professional Llama 3.1 8B Model (~5GB)...")
    print(f"📥 Target: {model_path}")
    print("This will take some time. Please ensure you have enough disk space.")

    def progress_hook(count, block_size, total_size):
        if total_size <= 0: return
        percent = int(count * block_size * 100 / total_size)
        percent = min(percent, 100)
        sys.stdout.write(f"\rDownloading Llama 3.1 8B: {percent}% [{'#' * (percent // 5)}{'.' * (20 - percent // 5)}]")
        sys.stdout.flush()

    try:
        urllib.request.urlretrieve(model_url, model_path, reporthook=progress_hook)
        print("\n\n✅ Llama 3.1 8B successfully downloaded!")
        return True
    except Exception as e:
        print(f"\n\n❌ Error downloading model: {e}")
        return False

if __name__ == "__main__":
    download_model()
