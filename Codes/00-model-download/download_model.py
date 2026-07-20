# coding = utf-8
from pathlib import Path

from modelscope import snapshot_download

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# ModelScope builds its cache layout under the cache directory.
# Using the project root keeps the final snapshot under D:\ai_voice_project\models\...
MODEL_DIR = PROJECT_ROOT
MODEL_DIR.mkdir(parents=True, exist_ok=True)

#下载多模态模型
# snapshot_download('Qwen/Qwen2.5-VL-3B-Instruct', cache_dir=str(MODEL_DIR))

#下载文本语言模型
# snapshot_download('deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B', cache_dir=str(MODEL_DIR))
model_path = snapshot_download('Qwen/Qwen2.5-1.5B-Instruct', cache_dir=str(MODEL_DIR))
print(f"Downloaded to: {model_path}")
# snapshot_download('Qwen/Qwen2.5-1.5B', cache_dir=str(MODEL_DIR))
                  
## 下载嵌入模型
# snapshot_download('AI-ModelScope/m3e-small', cache_dir=str(MODEL_DIR))
# snapshot_download('AI-ModelScope/clip-vit-large-patch14', cache_dir=str(MODEL_DIR))
                
    
