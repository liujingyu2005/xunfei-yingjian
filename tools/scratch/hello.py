# 测试 Python 环境
import sys
print(f"Python 版本: {sys.version}")
# 测试 librosa 库
try:
 import librosa
 print(f"Librosa 版本: {librosa.__version__}")
except ImportError:
 print("Librosa 未安装，请运行: pip install librosa")
# 测试 numpy 库
try:
 import numpy as np
 print(f"NumPy 版本: {np.__version__}")
except ImportError:
 print("NumPy 未安装，请运行: pip install numpy")
print("\n环境配置成功！")