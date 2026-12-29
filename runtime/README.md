# 本地推理引擎 · Local inference runtime

[llama.cpp b13791 · Windows Vulkan x64](https://github.com/ggml-org/llama.cpp/releases/download/b13791/llama-b13791-bin-win-vulkan-x64.zip) · [Release](https://github.com/ggml-org/llama.cpp/releases/tag/b13791)

把上面的 ZIP 保存在项目根目录下的 `.cache/llama-b13791-bin-win-vulkan-x64.zip`。先按[文件清单](../models/README.md)放好全部模型。执行下方命令后，`llama-server.exe`、`llama.dll`、`llama-server-impl.dll` 和匹配的 CPU/Vulkan 运行库将直接放在 `runtime/` 下。请勿多套一层目录，也不用手动启动服务。

Save the ZIP to `.cache/llama-b13791-bin-win-vulkan-x64.zip` under the project root. Place all [model files](../models/README.md) first. Run the command below to install `llama-server.exe`, `llama.dll`, `llama-server-impl.dll` and matching CPU/Vulkan libraries directly in `runtime/`. Paopao starts the server itself.

~~~powershell
.\.venv\Scripts\python.exe -m tools.assets --prepare-local
~~~

SHA-256 · `8b8e6a763365fbc0a1cbe3d782defa2e6dcc46b00cc744d49846df38b7ef238f`

使用 `setup.cmd` 自动安装时以上步骤由脚本完成。选择 CPU 也使用同一个下载包。

Automatic setup performs these steps for you. The same archive supports CPU mode.
