# 第三方组件 · Third-party software and models

本项目原创代码和自制示例使用 [MIT 许可](LICENSE)。下列外部模型、引擎和库由其各自的许可约束。仓库包含获取这些文件的[版本和哈希清单](assets.lock.json)、[下载说明](models/README.md)及[许可文本](notices/)，没有附带模型权重或运行库二进制文件。

Paopao's original code and example fixtures use the [MIT License](LICENSE). The following components retain their own licenses. The repository supplies [pinned URLs and hashes](assets.lock.json), [placement instructions](models/README.md) and [notices](notices/). Model weights and runtime binaries are downloaded separately.

## 识别与翻译 · OCR and translation

| Component | Purpose · 用途 | Source and attribution · 来源和署名 |
| --- | --- | --- |
| PaddleOCR PP-OCRv5 Mobile | Detection and recognition · 文字检测与识别 | [PaddlePaddle / PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), official ONNX artifacts and dictionaries listed in the manifest. [Notice](notices/PaddleOCR.txt) |
| OPUS-MT | English to Chinese · 英译中 | [OPUS-MT, University of Helsinki](https://huggingface.co/Helsinki-NLP/opus-mt-en-zh). [sankity's CTranslate2 INT8 conversion](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8) changes the storage format and quantizes the weights. See the licensing note below. |
| M2M-100 418M | Multilingual to Chinese · 多语翻译 | [Facebook AI Research](https://huggingface.co/facebook/m2m100_418M), converted and quantized to INT8 by [mydubber-org](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8). Downloaded with its [MIT notice](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/blob/71ff251591f41fa743595db5577a144460d77296/LICENSE) at `models/m2m/LICENSE`. |
| Hy-MT2-1.8B Q4_K_M | Complex lines and retries · 复杂句与复核 | [Tencent](https://huggingface.co/tencent/Hy-MT2-1.8B-GGUF), [model license](https://huggingface.co/tencent/Hy-MT2-1.8B-GGUF/blob/6c541cd9ceb0f6ae60efb2c29fb597a498203db1/LICENSE.txt) at `models/LICENSE.txt` after setup. |

OPUS-MT 上游模型卡标注 Apache-2.0，转换方的说明同时提到 OPUS-MT 项目使用 CC BY 4.0。请核对原始说明并保留归属信息。本仓库保留两份许可文本。

The Helsinki-NLP model card lists Apache-2.0. The conversion notes also mention CC BY 4.0 for OPUS-MT. Review the upstream notes and retain the attribution. Both [Apache-2.0](notices/Apache-2.0.txt) and [CC BY 4.0](notices/CC-BY-4.0.txt) texts are included.

## 本地引擎和界面 · Runtime and interface

- [llama.cpp b13791](https://github.com/ggml-org/llama.cpp/releases/tag/b13791) · [Notice](notices/llama.cpp.txt). The unpacked runtime also contains `LICENSE-LLVM-OpenMP`.
- [CTranslate2](https://github.com/OpenNMT/CTranslate2) · [Notice](notices/CTranslate2.txt). [SentencePiece](https://github.com/google/sentencepiece) · [Notice](notices/SentencePiece.txt).
- [ONNX Runtime DirectML](https://onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html) · [License](notices/onnxruntime/LICENSE) · [Notices](notices/onnxruntime/ThirdPartyNotices.txt).
- Qt / PySide6 / Shiboken 6.10.3 · [Qt sources](https://download.qt.io/archive/qt/6.10/6.10.3/single/) · [Python bindings](https://code.qt.io/cgit/pyside/pyside-setup.git/tree/?h=v6.10.3) · [LGPL 3.0](notices/LGPL-3.0-only.txt) · [GPL 3.0](notices/GPL-3.0-only.txt). The Windows build uses separate dynamically loaded libraries.
- [CPython](https://www.python.org/) · [Python license](notices/Python.txt). See [requirements.txt](requirements.txt) for the runtime dependencies and [notices](notices/) for OpenCV, NumPy, Pillow, PyYAML, psutil and other notices.

示例使用 Windows 上已安装的字体。仓库不包含系统字体文件。Windows system fonts are used locally for the example scenes. Font files are not redistributed here.
