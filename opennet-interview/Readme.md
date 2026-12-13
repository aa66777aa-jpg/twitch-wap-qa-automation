# OpenNet AQA Home Test — WAP 自動化測試框架（uv 版）

![demo](demo.gif)

- **Allure 測試報告**：[https://opennet-interview.netlify.app/](https://opennet-interview.netlify.app/)
- **Allure 官方網站**：[https://allurereport.org/](https://allurereport.org/)

## 專案簡介

本專案為針對 Twitch **WAP（行動版網頁）測試**所設計的 Python 自動化測試框架，使用 **uv** 進行套件與虛擬環境管理，並搭配 **Selenium**、**pytest** 與 **Allure** 建置，著重於可擴充性、可重現性與可維護性。

測試套件會透過 Google Chrome 的 **行動裝置模擬器（`Pixel 7`）** 執行完整的端對端（E2E）WAP 測試流程：
1. 前往 Twitch 行動版網頁。
2. 點擊搜尋圖示並輸入 `StarCraft II`。
3. 進入 StarCraft II 分類後向下捲動 2 次。
4. 選擇任一位實況主。
5. 等待實況主頁面載入完成（若有影片播放前的彈窗／Modal 會安全關閉），並擷取螢幕截圖附加至 Allure 報告。

---

## 專案目錄結構

```text
opennet-interview/
├── pyproject.toml                   # uv 專案設定、相依套件與 pytest / Allure / 日誌設定
├── uv.lock                          # uv 鎖定相依版本檔
├── requirements.txt                 # 由 uv export 匯出的相依套件清單
├── Justfile                         # 常用指令捷徑（sync、test、allure、clean 等）
├── .gitignore                       # Git 忽略清單（.venv、logs、Allure 產物等）
├── config.yaml                      # 執行環境設定（headless 模式、模擬裝置、逾時與目標網址）
├── located.yaml                     # 集中管理的 XPath 元素定位器
├── demo.gif                         # 本地執行測試的錄影展示
├── HQA_Home_test-auto.pdf           # 原始 AQA Home Test 題目說明書
├── Readme.md                        # 專案說明文件
├── spec.md                          # 技術與測試規格書
├── agents.md                        # AI Agent 與協作者開發規範
└── tests/
    ├── __init__.py
    ├── common.py                    # 共用 Page Objects（HomePage、Toolbar、CategoryPage、StreamerPage）與 YAML 設定
    ├── conftest.py                  # Pytest fixtures 與 Chrome 行動模擬器 Driver 初始化
    ├── selenium_tools.py            # Selenium Web 封裝類別、YAML 讀取、日誌與工具函式
    └── cases/
        ├── __init__.py
        └── test_Automation_QA_test.py  # WAP 測試案例實作
```

---

## 環境需求

- **[uv](https://docs.astral.sh/uv/)**（會自動管理 Python 版本與 `.venv` 虛擬環境）
- **Google Chrome**（Selenium Manager 會自動下載對應版本的 ChromeDriver）
- **Allure 3 CLI**（選用，僅在本地產生與檢視 HTML 報告時需要，可透過 `npm install -g allure` 安裝）

---

## 安裝與初始化

1. 複製專案並進入專案根目錄：
   ```bash
   git clone <repository-url>
   cd opennet-interview
   ```

2. 使用 `uv` 同步建立虛擬環境與安裝相依套件：
   ```bash
   uv sync
   ```

> 若需更新 `requirements.txt`（供未使用 `uv` 的環境參考）：
> ```bash
> uv export --format requirements-txt --no-hashes -o requirements.txt
> ```

---

## 設定說明

### `config.yaml`
控制測試執行時的環境參數：
```yaml
# Execution mode (True for headless, False for headed; can be overridden via `pytest --headed`)
headless: True

# Mobile emulation device name in Chrome DevTools
device_name: Pixel 7

# Default explicit wait timeout (seconds)
timeout: 30

# Target URL
twitch: https://www.twitch.tv/
```
- 若要在本地觀看 Chrome 行動模擬器的實際執行畫面，可直接執行 `uv run pytest --headed`（或將 `headless` 設為 `False`）。若需在 teardown 時暫停除錯，可額外加上 `--debug-pause`。

### `located.yaml`
將 XPath 定位器與測試邏輯分離，方便後續維護：
- `search_icon`
- `search_bar`
- `category_link`（支援 `{slug}` 參數化代入遊戲分類）
- `article`
- `streamer_card_link`
- `video_player`
- `modal_accept_button`

---

## 執行測試

使用 `uv run` 直接執行 pytest：
```bash
uv run pytest
```
或透過 `Justfile` 執行：
```bash
just test
```

執行日誌會自動寫入 `./logs/test.log`，Allure 原始測試結果則會儲存於 `./allure-results`。

---

## 產生 Allure 3 測試報告

本專案一律採用 **Allure 3**。因 Allure 3.6.0 預設 `awesome` 介面在無步驟錯誤物件時會有前端渲染問題，本專案使用 Allure 3 內建的 `classic --single-file` 產生單檔報告。測試執行完成後，可使用 `just allure` 一鍵產生並開啟報告，或手動執行以下指令：
```bash
# 產生單檔 HTML 報告至 ./allure-report/index.html
allure classic ./allure-results --single-file -o ./allure-report
```
> 注意：Allure 3 不支援 Allure 2 的 `--clean` 參數。

若要清理測試產生的快取、日誌與報告暫存目錄，可執行：
```bash
just clean
```
