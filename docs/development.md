# 测试和构建 · Tests and builds

[中文](../README.md) · [English](../README_EN.md)

## 运行测试 · Run the tests

先按 README 执行 `setup.cmd` 或完成[手动安装](../models/README.md)，再从项目根目录安装开发依赖。部分测试会校验本机的模型资源。图形示例依赖 Windows 字体，含 Segoe UI、Microsoft YaHei、Yu Gothic 和 Malgun Gothic。

Complete setup using `setup.cmd` or the [manual instructions](../models/README.md). Some tests verify installed assets. Rendering the fixtures requires Segoe UI, Microsoft YaHei, Yu Gothic and Malgun Gothic. Run the following commands from the project root.

~~~powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-dev.txt
.\.venv\Scripts\python.exe -m tools.assets
.\.venv\Scripts\python.exe main.py --check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m tests.gui_smoke
.\.venv\Scripts\python.exe -m tests.edge_smoke
.\.venv\Scripts\python.exe -m tests.presentation
.\.venv\Scripts\python.exe -m tests.gallery
~~~

- `--check` 使用虚拟画面验证本地 OCR、三条翻译路径和绘制。成功时返回 0。 / Uses a virtual display to check OCR, all three model routes and rendering. Success returns 0.
- `tests.gallery` 生成合成游戏、技术文档、网页、漫画和贴边示例。只写入 `artifacts/gallery/`，不修改用户词库。 / Generates the example scenes and their translations under `artifacts/gallery/`, including a separate example dictionary.
- `tests.gui_smoke` 生成工具条和全屏副本示例，同时检查空格对照与取消操作。 / Exercises preview, cancellation and toolbar behavior and writes screenshots under `artifacts/`.
- [测速方法与实测结果 · Benchmark method and results](benchmarks.md)

## 本机构建 · Build a portable folder

退出正在运行的泡泡，使用未修改的默认词库进行构建。保留 `.cache/` 下经过校验的 llama.cpp ZIP。运行后，便携文件位于 `dist/Paopao/`。请从该文件夹启动程序，移动时保留整个文件夹。

Exit Paopao first. Use the default dictionaries when building for others and keep the verified llama.cpp archive in `.cache/`. Launch from `dist/Paopao/` and keep that whole directory together.

~~~powershell
.\.venv\Scripts\python.exe -m tools.build
.\dist\Paopao\Paopao.exe --check
~~~

`build/` 存放中间文件，无法单独运行。模型及各依赖的来源见[第三方说明](../THIRD_PARTY.md)。构建产物、缓存和模型都已加入 Git 忽略规则。

The `build/` directory contains intermediates. The runnable package is under `dist/Paopao/`. Review [third-party notices](../THIRD_PARTY.md) before redistribution. Build outputs, caches and models are ignored by Git.
