<p align="center">
  <img src="docs/images/paopao.png" alt="泡泡桌宠" width="92">
</p>

<h1 align="center">泡泡 · Paopao</h1>

<p align="center">
  Windows 离线屏幕翻译器 · 英语、日语、韩语、俄语 → 简体中文
</p>
<p align="center">
  <strong>简体中文</strong> · <a href="README_EN.md">English</a> · <a href="#快速开始">快速开始</a> · <a href="models/README.md">模型下载与放置</a> · <a href="LICENSE">MIT</a>
</p>

游戏里的道具说明一挪鼠标就消失？把鼠标留在道具上，按 **F8**。泡泡会截取当前画面，把中文画在原文附近。按住 **空格** 查看原画，松开回到译图。再按 **F8** 或点击泡泡即可继续操作。

[![泡泡 2.0 的全屏中文译图，右下角是桌宠，顶部是可折叠工具条](docs/images/desktop.png)](docs/images/desktop.png)

<p align="center"><a href="docs/images/game-before.png">查看英文原画</a> · <a href="docs/images/game-after.png">查看中文译图</a> · <a href="#翻译示例">更多示例</a></p>

> **这是源码版。** 仓库不包含模型权重、推理引擎或打包好的 EXE。第一次安装需要下载约 **1.79 GB** 的模型及推理引擎，另需 Python 依赖。准备完成后，识别和翻译都在本机运行，无需账号或云端 API 密钥。

## 快速开始

适用 Windows 10 / 11 x64。安装 [Python 3.12 x64](https://www.python.org/downloads/windows/) 和 Python Launcher，确认 `py -3.12 --version` 能运行。准备可写的本地目录和足够的磁盘空间，默认使用 CPU。

1. [下载源码 ZIP](https://github.com/soft-monk/Paopao-Translator/archive/refs/heads/main.zip) 并完整解压，也可以使用下方的 Git 命令。
2. 双击 `setup.cmd`。脚本会创建项目内的 `.venv`、安装依赖、下载资源、核对 SHA-256，并把推理引擎解压到 `runtime/`。
3. 看到 `Ready. Run start.cmd.` 后，双击 `start.cmd`。在屏幕右下角找泡泡。以后直接运行 `start.cmd`。

~~~powershell
git clone https://github.com/soft-monk/Paopao-Translator.git
cd Paopao-Translator
.\setup.cmd
.\start.cmd
~~~

**先试一张图**　在项目目录打开 PowerShell，执行以下命令。泡泡只会读取仓库附带的合成游戏画面，便于检查译文与布局。

~~~powershell
.\.venv\Scripts\python.exe main.py --demo docs\images\game-before.png
~~~

如果泡泡已经在运行，先右键退出。也可直接打开[示例原图](docs/images/game-before.png)，把它显示在泡泡所在的屏幕上，再按 F8。

## 日常使用

| 操作 | 效果 |
| --- | --- |
| 单击泡泡或按 **F8** | 翻译泡泡中心所在的显示器。再次触发会收起译图，也可取消正在进行的翻译 |
| 按住 **Space** | 临时显示原画。松开空格或切换窗口后恢复译图 |
| 鼠标悬停在译文区域 | 查看较大的原文和译文。小框里放不下的译文也可在这里查看 |
| **Esc** | 译图获得焦点时将其收起 |
| 拖到屏幕左边或右边 | 鼠标离开约一秒后自动贴边隐藏。移近弧边展开，拖离边缘恢复完整显示。待机和翻译时均可用 |
| 移到顶部中央 | 展开自动折叠的工具条。点击向上箭头可提前折叠 |
| 右键桌宠、译图或托盘图标 | 查看实际快捷键、切换推理设备、释放模型与缓存或退出 |

| 贴边时 | 鼠标移近后 | 顶部工具条 |
| :---: | :---: | :---: |
| ![泡泡收回屏幕边缘](docs/images/edge-hidden.png) | ![展开桌宠](docs/images/edge-open.png) | ![工具条显示实际替换数量和耗时](docs/images/toolbar.png)<br>![折叠后的顶部标签](docs/images/collapsed.png) |

译图是**静态副本**，不会修改原应用、暂停游戏或向下方窗口传递点击。页面变化后请收起再重新翻译。可以用 Alt + Tab 切换窗口。截图、录屏和共享屏幕时可能会包含译图。

## 翻译示例

以下示例均来自项目自制画面和本地模型的实际输出。点击图片可查看原尺寸。字体、硬件及自定义词库可能影响结果。

### 同页多种语言

英语和日语可以同时出现，程序逐区判断语言。示例中的中文、HTTP、TCP/IP、DNA、网址和组合键都保留了原意或写法。

| 原画 | 简体中文 |
| :---: | :---: |
| [![英日中混排原画](docs/images/mixed-before.png)](docs/images/mixed-before.png) | [![英日中混排译图](docs/images/mixed-after.png)](docs/images/mixed-after.png) |

### 竖排漫画与译文修正

左侧气泡中的「また明日」被自动译为“明天再讲”。在固定翻译词典中加入 `また明日=明天见`，再翻译同一画面即可采用指定译法。竖排分行、艺术字体和阅读顺序仍可能识别错误。

| 日文原画 | 自动翻译 | 加入词典后 |
| :---: | :---: | :---: |
| [![原始日文漫画](docs/images/vertical-before.png)](docs/images/vertical-before.png) | [![初次翻译](docs/images/vertical-after.png)](docs/images/vertical-after.png) | [![固定译文生效](docs/images/vertical-custom.png)](docs/images/vertical-custom.png) |

<details>
<summary><strong>更多对照 · 游戏菜单与英文技术文档</strong></summary>

| 原画 | 简体中文 |
| :---: | :---: |
| [![装备菜单](docs/images/game-before.png)](docs/images/game-before.png) | [![装备菜单的中文译图](docs/images/game-after.png)](docs/images/game-after.png) |
| [![英文技术文章](docs/images/article-before.png)](docs/images/article-before.png) | [![技术文章的中文译图](docs/images/article-after.png)](docs/images/article-after.png) |

PDF、网页和扫描件都按屏幕上可见的部分处理。遇到小字时可以先放大。程序不改写源文档。

</details>

## 自定义词库

在 `main.py` 同级目录用记事本编辑，保存为 UTF-8。空行和以 `#` 开头的行会跳过。下次触发翻译时重新读取，已打开的译图保持不变。

| 文件 | 写法 | 结果 |
| --- | --- | --- |
| [免译词.txt](免译词.txt) | 每行一个词或短语，如 `HTTP` | 单独出现时保留，句子里只保护命中的部分 |
| [固定翻译词典.txt](固定翻译词典.txt) | 每行 `原文=译文`，如 `Inventory=物品栏` | 按整条原文匹配，支持常见数值后缀，如 `Defense +12` |

英文匹配忽略大小写。单独命中免译词时优先保留。升级前请备份自定义词库。

## 模型下载与放置

自动安装用户可以跳过本节。手动安装时请从项目根目录开始，按表中路径保存文件。多个模型的下载文件同名，特别注意把 `inference.onnx` 和 `inference.yml` 分别改成左侧用途对应的目标文件名。

[全部下载链接、大小和目录说明](models/README.md) · [引擎准备说明](runtime/README.md) · [锁定的来源与 SHA-256](assets.lock.json)

<details>
<summary><strong>展开 23 个文件的直链和精确路径</strong></summary>

| 用途 | 下载文件 | 保存路径（相对于项目根目录） |
| --- | --- | --- |
| 文字检测 | [inference.onnx](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx/resolve/e6f4fa85f00e168c862bc462aebca69eef9b3d3d/inference.onnx) | `models/det.onnx` |
| 检测配置 | [inference.yml](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx/resolve/e6f4fa85f00e168c862bc462aebca69eef9b3d3d/inference.yml) | `models/det.yml` |
| 通用识别（日文、中文、英文） | [inference.onnx](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_rec_onnx/resolve/ed152b8b495f84de93cda5709d768548a9127622/inference.onnx) | `models/ja.onnx` |
| 通用字表 | [inference.yml](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_rec_onnx/resolve/ed152b8b495f84de93cda5709d768548a9127622/inference.yml) | `models/ja.yml` |
| 英文识别 | [inference.onnx](https://huggingface.co/PaddlePaddle/en_PP-OCRv5_mobile_rec_onnx/resolve/3fafbc3b5dcf93dd72add9f48368be8a3a2cd33b/inference.onnx) | `models/en.onnx` |
| 英文字表 | [inference.yml](https://huggingface.co/PaddlePaddle/en_PP-OCRv5_mobile_rec_onnx/resolve/3fafbc3b5dcf93dd72add9f48368be8a3a2cd33b/inference.yml) | `models/en.yml` |
| 韩文识别 | [inference.onnx](https://huggingface.co/PaddlePaddle/korean_PP-OCRv5_mobile_rec_onnx/resolve/5c6f574b8e2230adf4287b33e736d71b9fabd28e/inference.onnx) | `models/ko.onnx` |
| 韩文字表 | [inference.yml](https://huggingface.co/PaddlePaddle/korean_PP-OCRv5_mobile_rec_onnx/resolve/5c6f574b8e2230adf4287b33e736d71b9fabd28e/inference.yml) | `models/ko.yml` |
| 俄文识别 | [inference.onnx](https://huggingface.co/PaddlePaddle/eslav_PP-OCRv5_mobile_rec_onnx/resolve/9a32171fc5718746875e1a261818884517975013/inference.onnx) | `models/ru.onnx` |
| 俄文字表 | [inference.yml](https://huggingface.co/PaddlePaddle/eslav_PP-OCRv5_mobile_rec_onnx/resolve/9a32171fc5718746875e1a261818884517975013/inference.yml) | `models/ru.yml` |
| 英译中权重 | [model.bin](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/model.bin) | `models/opus/model.bin` |
| 英译中配置 | [config.json](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/config.json) | `models/opus/config.json` |
| 英文分词 | [source.spm](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/source.spm) | `models/opus/source.spm` |
| 中文分词 | [target.spm](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/target.spm) | `models/opus/target.spm` |
| 英译中词表 | [shared_vocabulary.json](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/shared_vocabulary.json) | `models/opus/shared_vocabulary.json` |
| 多语权重 | [model.bin](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/model.bin) | `models/m2m/model.bin` |
| 多语翻译配置 | [config.json](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/config.json) | `models/m2m/config.json` |
| 多语分词 | [sentencepiece.bpe.model](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/sentencepiece.bpe.model) | `models/m2m/sentencepiece.bpe.model` |
| 多语词表 | [shared_vocabulary.json](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/shared_vocabulary.json) | `models/m2m/shared_vocabulary.json` |
| 多语模型许可 | [LICENSE](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/LICENSE) | `models/m2m/LICENSE` |
| 复杂句翻译 | [Hy-MT2-1.8B-Q4_K_M.gguf](https://huggingface.co/tencent/Hy-MT2-1.8B-GGUF/resolve/6c541cd9ceb0f6ae60efb2c29fb597a498203db1/Hy-MT2-1.8B-Q4_K_M.gguf) | `models/Hy-MT2-1.8B-Q4_K_M.gguf` |
| 模型许可 | [LICENSE.txt](https://huggingface.co/tencent/Hy-MT2-1.8B-GGUF/resolve/6c541cd9ceb0f6ae60efb2c29fb597a498203db1/LICENSE.txt) | `models/LICENSE.txt` |
| 本机推理引擎 | [llama-b13791-bin-win-vulkan-x64.zip](https://github.com/ggml-org/llama.cpp/releases/download/b13791/llama-b13791-bin-win-vulkan-x64.zip) | `.cache/llama-b13791-bin-win-vulkan-x64.zip` |

</details>

先安装 Python 依赖，把表中所有文件放好后，使用 `--prepare-local` 验证本地资源并提取运行库。该步骤不会联网。`.cache` 目录如果不存在，请先创建，保留下载的引擎 ZIP 供校验和构建使用。

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m tools.assets --prepare-local
.\.venv\Scripts\python.exe main.py --check
.\start.cmd
~~~

## 工作原理和性能

- **取图与识别**　只在触发时取一帧。PP-OCRv5 按区域识别，密集小字使用更高分辨率。再次翻译时比较画面分块指纹，只处理需要重识别的区域。变化较大或识别出现异常拆分时回到全屏检测。
- **翻译**　优先查词典和内存缓存。短句使用 CTranslate2 运行 OPUS-MT 或 M2M-100。复杂语句、部分确认提示和需要复核的结果使用本地 Hy-MT2。程序会尽量保留数字、符号和术语。
- **显示**　先给相邻文字分配绘制范围，再分批绘制译文。工具条单独统计实际显示的条目和需要悬停查看的条目。

在一台 Ryzen 5 4600H、16 GB、Windows 10 电脑上，三轮 CPU 测试的中位数如下。使用 1920 × 1080 合成画面和虚拟显示器，从触发计到整张译图绘制完成。预热耗时另计，约 3.8～4.2 秒。实际抓屏、窗口切换、游戏负载和文字密度都会影响等待时间。

| 场景 | 直接开始 | 预热后 |
| --- | ---: | ---: |
| 英文菜单首次翻译 | 1.58 秒 | 328 毫秒 |
| 重复相同画面 | 31 毫秒 | 28 毫秒 |
| 仅更改一个数量 | 85 毫秒 | 80 毫秒 |

[测量方法与限制](docs/benchmarks.md) · [测试和本地构建](docs/development.md)

## 隐私与限制

- 安装时需要下载资源。日常推理在电脑上完成。大模型通过 `127.0.0.1` 的随机端口和会话密钥连接同机子进程。默认不保存截图和翻译记录，偏好保存在 `%LOCALAPPDATA%\Paopao\preferences.ini`。
- 预热不读取桌面。空闲约 3 分钟可自动释放模型，也可右键手动释放。选择独显时，支持的 NVIDIA 设备可以加速文字检测和大模型翻译。轻量模型与识字仍使用 CPU。
- 部分独占全屏游戏、受保护画面或反作弊环境可能限制取图。可尝试无边框窗口。翻译可能漏字、错位或误解否定词，购买和删除等操作前请核对原文。

## 后续计划

2.0 只处理屏幕上可见的文字。后续保留系统播放声音的离线听译、半透明字幕、双语与仅中文切换、语音唤醒及启停。这些功能尚未实现，暂无发布日期。

## 许可

泡泡的原创代码与示例采用 [MIT 许可证](LICENSE)。外部模型和依赖各自保留其许可与署名要求，详见[第三方组件](THIRD_PARTY.md)。
