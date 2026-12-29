# 实测与限制 · Measurements and limitations

[中文](../README.md) · [English](../README_EN.md)

## 界面耗时 · Trigger to paint

Windows 10 22H2 x64 · AMD Ryzen 5 4600H · 16 GB RAM · CPU mode · 1920 × 1080 synthetic frames

三轮独立启动的中位数，单位毫秒。每轮按下表顺序连续执行。直接运行组启动后立即触发，预热组等待轻量模型就绪后再触发第一幅图。三次预热分别花费 3.85、3.80、4.23 秒，其中包含分阶段加载的调度等待。大模型在应用运行中按需启动或提前准备。

Medians in milliseconds over three process launches per profile. Each run follows the rows in order. The immediate profile starts with a fresh process. The preloaded profile waits for lightweight models before the first trigger. Preloading took 3.85, 3.80 and 4.23 seconds, including scheduled delays. The large model can load later in the session.

| 场景 · Scene | 首处 · First | 完整 · Full | 预热首处 · Warm first | 预热完整 · Warm full |
| --- | ---: | ---: | ---: | ---: |
| 首次英文菜单 · First English menu | 1155.96 | 1580.65 | 264.57 | 327.54 |
| 同图再次打开 · Same frame | 30.78 | 30.78 | 28.12 | 28.12 |
| 数量从 25 改为 27 · Quantity 25 → 27 | 85.24 | 85.24 | 79.74 | 79.74 |
| 背景局部变化 · Small background change | 38.21 | 38.21 | 34.09 | 34.09 |
| 返回旧菜单 · Revisit the menu | 29.65 | 29.65 | 29.04 | 29.04 |
| 日文菜单 · Japanese menu | 254.73 | 1315.02 | 251.91 | 517.91 |
| 韩文菜单 · Korean menu | 1097.04 | 1883.60 | 386.51 | 1453.33 |
| 俄文菜单 · Russian menu | 668.46 | 870.41 | 751.70 | 953.51 |
| 新英文句子 · Unseen English sentence | 493.61 | 493.61 | 491.77 | 491.77 |
| 短句重复 · Repeated sentence | 25.87 | 25.87 | 26.18 | 26.18 |

计时从触发翻译到 Qt 虚拟屏幕第一次画出含译文的副本或绘制完成。测试使用事先生成的画面，不含真实操作系统抓屏、显示器刷新、输入延迟或其他应用的负载。不同语言按固定顺序出现，不能据此推断语种难度。对首次调用大模型的复杂句，特别是显卡初始化时，实际等待可能长达数秒。

Timing starts at the translation trigger and ends at the first translated paint or the final paint on a Qt virtual display. The test supplies prepared images, so it excludes physical capture, display refresh, input latency and competing workloads. The cases run in sequence and are unsuitable for ranking languages. The first complex sentence can take several seconds while the large model or graphics driver initializes.

## 复现 · Reproduce

完成[开发环境安装](development.md)后在项目根目录运行各命令。每个命令都会启动独立进程，把结果写入本地 `artifacts/` 目录。要比较中位数，请执行三次并分别保留结果。

After [developer setup](development.md), run each command from the repository root. Each run starts a new process and writes results to the local `artifacts/` directory. Save the result of each run before repeating it to calculate medians.

~~~powershell
.\.venv\Scripts\python.exe -m tests.iteration
.\.venv\Scripts\python.exe -m tests.iteration --warm
.\.venv\Scripts\python.exe -m tests.benchmark cpu
.\.venv\Scripts\python.exe -m tests.layout_probe
~~~

`tests.benchmark` 直接计时识别、翻译、绘制三步，口径与上表不同。密集排版探针使用 100 条合成标签，比较单独绘制和整屏绘制的像素，检查相邻译文是否互相遮挡。该用例的 100 条译文均绘制成功，无相互擦除。模型仍可能误读专有名词、数字或否定句。

`tests.benchmark` times the processing pipeline separately from the UI. The layout probe compares isolated labels against a composite of 100 synthetic labels. All 100 were painted without one label erasing another in this fixture. These checks do not measure semantic accuracy. Double-check names, quantities and negation.
