# 模型与引擎下载 · Model and runtime downloads

[中文安装](../README.md#快速开始) · [English setup](../README_EN.md#quick-start) · [SHA-256](../assets.lock.json)

**自动安装**　双击项目根目录的 `setup.cmd`。首次需下载下表 23 个文件，合计约 1.79 GB，另需 Python 依赖。仓库只提供下载清单和放置说明。

**Automatic setup**　Run `setup.cmd` in the project root. The 23 assets below total about 1.79 GB, in addition to Python dependencies. This repository contains the manifest and instructions only.

## 手动下载 · Manual download

以包含 `main.py` 的目录为根目录。每个链接均固定到具体版本。请按“保存位置”列选择目录并重命名，尤其是多个 `inference.onnx` 和 `inference.yml`。若浏览器直接显示文本，请另存为原文件，避免附加 `.txt`。

Paths start at the folder containing `main.py`. Each link pins a specific revision. Save the original bytes under the exact local name in the third column. The OCR downloads reuse the same names upstream. Watch for extra `.txt` extensions when saving configuration files.

| Purpose · 用途 | Download · 下载 | Save as · 保存位置 | Size · 大小 |
| --- | --- | --- | ---: |
| Text detection · 文字检测 | [inference.onnx](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx/resolve/e6f4fa85f00e168c862bc462aebca69eef9b3d3d/inference.onnx) | `models/det.onnx` | 4.83 MB |
| Detector config · 检测配置 | [inference.yml](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx/resolve/e6f4fa85f00e168c862bc462aebca69eef9b3d3d/inference.yml) | `models/det.yml` | 903 B |
| Japanese, Chinese and English OCR · 通用识别（日文、中文、英文） | [inference.onnx](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_rec_onnx/resolve/ed152b8b495f84de93cda5709d768548a9127622/inference.onnx) | `models/ja.onnx` | 16.53 MB |
| General alphabet · 通用字表 | [inference.yml](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_rec_onnx/resolve/ed152b8b495f84de93cda5709d768548a9127622/inference.yml) | `models/ja.yml` | 149 KB |
| English OCR · 英文识别 | [inference.onnx](https://huggingface.co/PaddlePaddle/en_PP-OCRv5_mobile_rec_onnx/resolve/3fafbc3b5dcf93dd72add9f48368be8a3a2cd33b/inference.onnx) | `models/en.onnx` | 7.85 MB |
| English alphabet · 英文字表 | [inference.yml](https://huggingface.co/PaddlePaddle/en_PP-OCRv5_mobile_rec_onnx/resolve/3fafbc3b5dcf93dd72add9f48368be8a3a2cd33b/inference.yml) | `models/en.yml` | 4 KB |
| Korean OCR · 韩文识别 | [inference.onnx](https://huggingface.co/PaddlePaddle/korean_PP-OCRv5_mobile_rec_onnx/resolve/5c6f574b8e2230adf4287b33e736d71b9fabd28e/inference.onnx) | `models/ko.onnx` | 13.42 MB |
| Korean alphabet · 韩文字表 | [inference.yml](https://huggingface.co/PaddlePaddle/korean_PP-OCRv5_mobile_rec_onnx/resolve/5c6f574b8e2230adf4287b33e736d71b9fabd28e/inference.yml) | `models/ko.yml` | 97 KB |
| Russian OCR · 俄文识别 | [inference.onnx](https://huggingface.co/PaddlePaddle/eslav_PP-OCRv5_mobile_rec_onnx/resolve/9a32171fc5718746875e1a261818884517975013/inference.onnx) | `models/ru.onnx` | 7.89 MB |
| Russian alphabet · 俄文字表 | [inference.yml](https://huggingface.co/PaddlePaddle/eslav_PP-OCRv5_mobile_rec_onnx/resolve/9a32171fc5718746875e1a261818884517975013/inference.yml) | `models/ru.yml` | 5 KB |
| EN → ZH weights · 英译中权重 | [model.bin](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/model.bin) | `models/opus/model.bin` | 79.57 MB |
| EN → ZH config · 英译中配置 | [config.json](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/config.json) | `models/opus/config.json` | 287 B |
| Source tokenizer · 英文分词 | [source.spm](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/source.spm) | `models/opus/source.spm` | 807 KB |
| Target tokenizer · 中文分词 | [target.spm](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/target.spm) | `models/opus/target.spm` | 805 KB |
| EN → ZH vocabulary · 英译中词表 | [shared_vocabulary.json](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/shared_vocabulary.json) | `models/opus/shared_vocabulary.json` | 1.30 MB |
| Multilingual weights · 多语权重 | [model.bin](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/model.bin) | `models/m2m/model.bin` | 490.67 MB |
| Multilingual config · 多语翻译配置 | [config.json](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/config.json) | `models/m2m/config.json` | 233 B |
| Multilingual tokenizer · 多语分词 | [sentencepiece.bpe.model](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/sentencepiece.bpe.model) | `models/m2m/sentencepiece.bpe.model` | 2.42 MB |
| Multilingual vocabulary · 多语词表 | [shared_vocabulary.json](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/shared_vocabulary.json) | `models/m2m/shared_vocabulary.json` | 2.92 MB |
| Multilingual license · 多语模型许可 | [LICENSE](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/LICENSE) | `models/m2m/LICENSE` | 2 KB |
| Complex text · 复杂句翻译 | [Hy-MT2-1.8B-Q4_K_M.gguf](https://huggingface.co/tencent/Hy-MT2-1.8B-GGUF/resolve/6c541cd9ceb0f6ae60efb2c29fb597a498203db1/Hy-MT2-1.8B-Q4_K_M.gguf) | `models/Hy-MT2-1.8B-Q4_K_M.gguf` | 1.13 GB |
| Model license · 模型许可 | [LICENSE.txt](https://huggingface.co/tencent/Hy-MT2-1.8B-GGUF/resolve/6c541cd9ceb0f6ae60efb2c29fb597a498203db1/LICENSE.txt) | `models/LICENSE.txt` | 12 KB |
| Local inference runtime · 本机推理引擎 | [llama-b13791-bin-win-vulkan-x64.zip](https://github.com/ggml-org/llama.cpp/releases/download/b13791/llama-b13791-bin-win-vulkan-x64.zip) | `.cache/llama-b13791-bin-win-vulkan-x64.zip` | 31.22 MB |

## 核验 · Verification

在项目根目录创建虚拟环境并安装 [Python 依赖](../requirements.txt) 后，运行下列命令。第一条从本地 ZIP 提取引擎并校验，第二条只检查文件。第三条使用合成画面验证识别、翻译和绘制，成功时退出码为 0。

After installing [Python dependencies](../requirements.txt) in the project-local environment, run these commands from the project root. The first prepares the engine from the local archive, the second only verifies the files, and the last runs a virtual-screen self-check. Exit code 0 means success.

~~~powershell
.\.venv\Scripts\python.exe -m tools.assets --prepare-local
.\.venv\Scripts\python.exe -m tools.assets
.\.venv\Scripts\python.exe main.py --check
~~~

若提示缺失或校验失败，可用 `.\.venv\Scripts\python.exe -m tools.assets --download` 下载修复。断线后可重新执行。完整哈希记录在 [assets.lock.json](../assets.lock.json)。

To fetch missing or corrupt files, run `.\.venv\Scripts\python.exe -m tools.assets --download`. Rerun after an interrupted transfer. See [assets.lock.json](../assets.lock.json) for the full hashes.

[OPUS-MT](opus/README.md) · [M2M-100](m2m/README.md) · [llama.cpp](../runtime/README.md) · [许可与来源 / Credits](../THIRD_PARTY.md)
