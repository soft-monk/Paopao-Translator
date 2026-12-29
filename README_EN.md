<p align="center">
  <img src="docs/images/paopao.png" alt="Paopao desktop companion" width="92">
</p>

<h1 align="center">Paopao · 泡泡</h1>

<p align="center">
  Offline screen translation for Windows · English, Japanese, Korean and Russian → Simplified Chinese
</p>
<p align="center">
  <a href="README.md">简体中文</a> · <strong>English</strong> · <a href="#quick-start">Quick start</a> · <a href="models/README.md">Model downloads</a> · <a href="LICENSE">MIT</a>
</p>

Reading an item tooltip that disappears when you move the mouse? Leave the pointer on the item and press **F8**. Paopao takes one snapshot and draws Chinese translations near the original text. Hold **Space** to check the original. Press **F8** again or click the desktop companion to return to the game.

[![Paopao 2.0 showing a translated inventory screen, the top toolbar and the desktop companion](docs/images/desktop.png)](docs/images/desktop.png)

<p align="center"><a href="docs/images/game-before.png">English original</a> · <a href="docs/images/game-after.png">Chinese translation</a> · <a href="#examples">More examples</a></p>

> **Source distribution.** The repository excludes model weights, the inference runtime and prebuilt executables. Initial setup downloads about **1.79 GB** of assets plus Python dependencies. After setup, translation works offline without an account or API key. The application UI and translation output are in Simplified Chinese.

## Quick start

Use Windows 10 or 11 x64. Install [Python 3.12 x64](https://www.python.org/downloads/windows/) with the Python Launcher and check that `py -3.12 --version` works. Choose a writable folder with space for the models and Python environment. The default device is CPU.

1. [Download and extract the source ZIP](https://github.com/soft-monk/Paopao-Translator/archive/refs/heads/main.zip) or use the commands below.
2. Run `setup.cmd`. It creates a project-local `.venv`, installs dependencies, downloads the assets, verifies SHA-256 hashes and extracts the inference runtime into `runtime/`.
3. Once you see `Ready. Run start.cmd.`, run `start.cmd` and look for the bubble near the bottom right of the screen. Use `start.cmd` for subsequent launches.

~~~powershell
git clone https://github.com/soft-monk/Paopao-Translator.git
cd Paopao-Translator
.\setup.cmd
.\start.cmd
~~~

**Try a sample first.** Exit any running instance, open PowerShell in the project folder and run the following command. Demo mode reads the included game fixture without capturing the desktop.

~~~powershell
.\.venv\Scripts\python.exe main.py --demo docs\images\game-before.png
~~~

You can also open the [sample image](docs/images/game-before.png) on the display containing the bubble and press F8 in normal mode.

## Controls

| Action | Result |
| --- | --- |
| Click the bubble or press **F8** | Translate the display containing the center of the bubble. Repeat to dismiss the snapshot or cancel work in progress |
| Hold **Space** | Show the original until you release the key or switch windows |
| Hover over a text region | See a larger bilingual preview, including translations that did not fit in the original box |
| Press **Esc** | Dismiss the focused translation window |
| Drag to the left or right edge | The bubble retracts about a second after the pointer leaves. Hover over the arc to reveal it. Drag it away from the edge to keep it visible |
| Move to the top center | Reveal the toolbar. The up arrow folds it early |
| Right-click the bubble, snapshot or system tray icon | Check the active hotkey, switch devices, release models and caches, or quit |

| Docked | Hover to reveal | Toolbar |
| :---: | :---: | :---: |
| ![Retracted bubble](docs/images/edge-hidden.png) | ![Expanded bubble](docs/images/edge-open.png) | ![Toolbar showing the count and time](docs/images/toolbar.png)<br>![Collapsed toolbar](docs/images/collapsed.png) |

The translation is a **static snapshot**. The underlying application keeps running. Clicks on the snapshot do not reach the game. Dismiss it and capture again to translate a new screen. Alt + Tab still works. Screenshots, recordings and screen shares can include the translated view.

## Examples

These are original synthetic test scenes and actual local translations. Select any image to view it at full size. Results can vary with fonts, hardware and dictionary entries.

### A mixed-language page

Paopao detects languages by region. The page combines English, Japanese and Chinese. Notice how HTTP, TCP/IP, DNA, a URL and a keyboard shortcut remain intact.

| Original | Simplified Chinese |
| :---: | :---: |
| [![Mixed-language page](docs/images/mixed-before.png)](docs/images/mixed-before.png) | [![Translated page](docs/images/mixed-after.png)](docs/images/mixed-after.png) |

### Vertical Japanese and a dictionary correction

In the left panel, the model renders また明日 as 明天再讲 (“we'll talk tomorrow”). Adding `また明日=明天见` to the fixed dictionary gives the farewell “see you tomorrow” on the next capture. Vertical text, unusual fonts and panel order can still cause OCR errors.

| Japanese | Automatic result | With dictionary entry |
| :---: | :---: | :---: |
| [![Japanese comic](docs/images/vertical-before.png)](docs/images/vertical-before.png) | [![Raw translation](docs/images/vertical-after.png)](docs/images/vertical-after.png) | [![Custom translation](docs/images/vertical-custom.png)](docs/images/vertical-custom.png) |

<details>
<summary><strong>More comparisons · Game menu and technical document</strong></summary>

| Original | Simplified Chinese |
| :---: | :---: |
| [![Inventory](docs/images/game-before.png)](docs/images/game-before.png) | [![Translated inventory](docs/images/game-after.png)](docs/images/game-after.png) |
| [![Technical article](docs/images/article-before.png)](docs/images/article-before.png) | [![Translated article](docs/images/article-after.png)](docs/images/article-after.png) |

For PDFs, web pages and scans, Paopao processes the visible area and leaves the source document untouched. Zoom in first if the type is small.

</details>

## Custom dictionaries

Edit the UTF-8 files next to `main.py`. Empty lines and lines starting with `#` are ignored. Changes apply on the next capture, even when the screen has not changed.

| File | Format | Behavior |
| --- | --- | --- |
| [免译词.txt](免译词.txt) | One protected word or phrase per line, such as `HTTP` | Leaves the term intact while translating the surrounding text |
| [固定翻译词典.txt](固定翻译词典.txt) | One `source=translation` per line, such as `Inventory=物品栏` | Matches a full OCR label and can preserve a numeric suffix such as `Defense +12` |

English matches are case-insensitive. A standalone protected term takes precedence. Back up your edits before upgrading.

## Model downloads and file locations

Skip this section if you used automatic setup. For manual installation, save each file relative to the project root. Several files share a name upstream. Rename each `inference.onnx` and `inference.yml` to its exact destination below.

[Download guide with sizes](models/README.md) · [Runtime setup](runtime/README.md) · [Pinned sources and SHA-256 hashes](assets.lock.json)

<details>
<summary><strong>All 23 direct downloads and exact paths</strong></summary>

| Purpose | Download | Save as, relative to the project root |
| --- | --- | --- |
| Text detection | [inference.onnx](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx/resolve/e6f4fa85f00e168c862bc462aebca69eef9b3d3d/inference.onnx) | `models/det.onnx` |
| Detector config | [inference.yml](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx/resolve/e6f4fa85f00e168c862bc462aebca69eef9b3d3d/inference.yml) | `models/det.yml` |
| Japanese, Chinese and English OCR | [inference.onnx](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_rec_onnx/resolve/ed152b8b495f84de93cda5709d768548a9127622/inference.onnx) | `models/ja.onnx` |
| General alphabet | [inference.yml](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_rec_onnx/resolve/ed152b8b495f84de93cda5709d768548a9127622/inference.yml) | `models/ja.yml` |
| English OCR | [inference.onnx](https://huggingface.co/PaddlePaddle/en_PP-OCRv5_mobile_rec_onnx/resolve/3fafbc3b5dcf93dd72add9f48368be8a3a2cd33b/inference.onnx) | `models/en.onnx` |
| English alphabet | [inference.yml](https://huggingface.co/PaddlePaddle/en_PP-OCRv5_mobile_rec_onnx/resolve/3fafbc3b5dcf93dd72add9f48368be8a3a2cd33b/inference.yml) | `models/en.yml` |
| Korean OCR | [inference.onnx](https://huggingface.co/PaddlePaddle/korean_PP-OCRv5_mobile_rec_onnx/resolve/5c6f574b8e2230adf4287b33e736d71b9fabd28e/inference.onnx) | `models/ko.onnx` |
| Korean alphabet | [inference.yml](https://huggingface.co/PaddlePaddle/korean_PP-OCRv5_mobile_rec_onnx/resolve/5c6f574b8e2230adf4287b33e736d71b9fabd28e/inference.yml) | `models/ko.yml` |
| Russian OCR | [inference.onnx](https://huggingface.co/PaddlePaddle/eslav_PP-OCRv5_mobile_rec_onnx/resolve/9a32171fc5718746875e1a261818884517975013/inference.onnx) | `models/ru.onnx` |
| Russian alphabet | [inference.yml](https://huggingface.co/PaddlePaddle/eslav_PP-OCRv5_mobile_rec_onnx/resolve/9a32171fc5718746875e1a261818884517975013/inference.yml) | `models/ru.yml` |
| EN → ZH weights | [model.bin](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/model.bin) | `models/opus/model.bin` |
| EN → ZH config | [config.json](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/config.json) | `models/opus/config.json` |
| Source tokenizer | [source.spm](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/source.spm) | `models/opus/source.spm` |
| Target tokenizer | [target.spm](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/target.spm) | `models/opus/target.spm` |
| EN → ZH vocabulary | [shared_vocabulary.json](https://huggingface.co/sankity/opus-mt-en-zh-ct2-int8/resolve/c0e4249e268c25d78771f0e9784665c7f03c94f3/shared_vocabulary.json) | `models/opus/shared_vocabulary.json` |
| Multilingual weights | [model.bin](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/model.bin) | `models/m2m/model.bin` |
| Multilingual config | [config.json](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/config.json) | `models/m2m/config.json` |
| Multilingual tokenizer | [sentencepiece.bpe.model](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/sentencepiece.bpe.model) | `models/m2m/sentencepiece.bpe.model` |
| Multilingual vocabulary | [shared_vocabulary.json](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/shared_vocabulary.json) | `models/m2m/shared_vocabulary.json` |
| Multilingual license | [LICENSE](https://huggingface.co/mydubber-org/m2m100-418M-ct2-int8/resolve/71ff251591f41fa743595db5577a144460d77296/LICENSE) | `models/m2m/LICENSE` |
| Complex text | [Hy-MT2-1.8B-Q4_K_M.gguf](https://huggingface.co/tencent/Hy-MT2-1.8B-GGUF/resolve/6c541cd9ceb0f6ae60efb2c29fb597a498203db1/Hy-MT2-1.8B-Q4_K_M.gguf) | `models/Hy-MT2-1.8B-Q4_K_M.gguf` |
| Model license | [LICENSE.txt](https://huggingface.co/tencent/Hy-MT2-1.8B-GGUF/resolve/6c541cd9ceb0f6ae60efb2c29fb597a498203db1/LICENSE.txt) | `models/LICENSE.txt` |
| Local inference runtime | [llama-b13791-bin-win-vulkan-x64.zip](https://github.com/ggml-org/llama.cpp/releases/download/b13791/llama-b13791-bin-win-vulkan-x64.zip) | `.cache/llama-b13791-bin-win-vulkan-x64.zip` |

</details>

Install the Python dependencies, put all 23 files in place and run `--prepare-local`. This step verifies the local files and extracts the runtime without network access. Create the `.cache` directory if necessary and keep the runtime ZIP there for verification and builds.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m tools.assets --prepare-local
.\.venv\Scripts\python.exe main.py --check
.\start.cmd
~~~

## How it works

- **Capture and OCR.** PP-OCRv5 reads text regions from one on-demand capture. Dense text gets a higher resolution pass. Tile fingerprints help reuse unchanged results. Large changes or a suspect split trigger a full scan.
- **Translation.** Dictionary matches and cached results appear first. CTranslate2 runs OPUS-MT and M2M-100 for short text. Local Hy-MT2 handles more complex lines, selected confirmation prompts and retries. Paopao checks numbers, signs and protected terms.
- **Display.** Paopao allocates space to neighboring text boxes and paints translations in batches. The toolbar counts visible translations separately from hover-only results.

### Timing

CPU medians from three runs on a Ryzen 5 4600H with 16 GB RAM and Windows 10. The test measures time from trigger to final paint on a virtual display with synthetic 1920 × 1080 frames. Preloading took another 3.8–4.2 seconds before the warmed run. Real screen capture, window switching, text density and game load can affect latency.

| Scenario | Start immediately | After preloading |
| --- | ---: | ---: |
| First English menu | 1.58 s | 328 ms |
| Same screen again | 31 ms | 28 ms |
| Change one quantity | 85 ms | 80 ms |

[Method and limitations](docs/benchmarks.md) · [Tests and local builds](docs/development.md)

## Privacy and limitations

- Setup downloads assets. Inference runs locally. The large model runs in a local process on a random `127.0.0.1` port with a per-session key. By default, normal use saves no screenshots or translation history. Preferences live in `%LOCALAPPDATA%\Paopao\preferences.ini`.
- Preloading never captures the screen. Right-click to release models and caches, or let the idle timer release them after about three minutes. The discrete GPU option can accelerate text detection and the large model on supported NVIDIA hardware. Text recognition and lightweight translation still use the CPU.
- Exclusive fullscreen, anti-cheat restrictions and protected content can limit capture. Try a borderless window where supported. Check the original before acting on a purchase, deletion or another consequential prompt.

## Roadmap

Version 2.0 translates visible text. Planned features include offline transcription of system audio, translucent subtitles, switching between bilingual and Chinese-only captions, and optional voice activation and start/stop commands. These features have no scheduled release.

## License

Original project code and examples are available under the [MIT License](LICENSE). External models and dependencies retain their own licenses and attribution requirements. See [third-party notices](THIRD_PARTY.md).
