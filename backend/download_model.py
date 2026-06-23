"""离线下载 embedding 模型到本地目录（绕开 huggingface_hub 与 hf-mirror 的 HEAD 兼容问题）。

用法：
    python download_model.py
下载完成后模型位于 backend/models/bge-small-zh-v1.5，
config.py 会自动优先使用该本地目录。
"""
import os
import truststore
truststore.inject_into_ssl()
import requests

ENDPOINT = os.environ.get("HF_ENDPOINT", "https://hf-mirror.com")
REPO = "BAAI/bge-small-zh-v1.5"
TARGET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "bge-small-zh-v1.5")

# bge-small-zh-v1.5 加载所需文件
FILES = [
    "config.json",
    "tokenizer_config.json",
    "vocab.txt",
    "tokenizer.json",
    "special_tokens_map.json",
    "config_sentence_transformers.json",
    "sentence_bert_config.json",
    "modules.json",
    "model.safetensors",
    "1_Pooling/config.json",
]


def download():
    os.makedirs(TARGET, exist_ok=True)
    for rel in FILES:
        url = f"{ENDPOINT}/{REPO}/resolve/main/{rel}"
        dst = os.path.join(TARGET, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            r = requests.get(url, timeout=60)
            if r.status_code == 200:
                with open(dst, "wb") as f:
                    f.write(r.content)
                print(f"  ✓ {rel}  ({len(r.content)} bytes)")
            else:
                print(f"  - {rel}  HTTP {r.status_code} (跳过，可能非必需)")
        except Exception as e:
            print(f"  ! {rel}  失败: {e}")
    print(f"\n模型已下载到: {TARGET}")


if __name__ == "__main__":
    print(f"从 {ENDPOINT} 下载 {REPO} ...")
    download()
