# AGENTS.md — 協作者與 AI Agent 開發指南

本文件說明在本專案中進行開發、維護與擴充時應遵循的架構慣例、操作規則與注意事項。

## 1. 專案背景

- **專案目標**：維護並擴充基於 **uv + Python + Selenium + pytest + Allure** 的 **Twitch WAP（行動版網頁）自動化測試框架**，原始需求來自 OpenNet AQA Home Test（`HQA_Home_test-auto.pdf`）。
- **核心要求**：所有 WAP 測試**必須**在 **Google Chrome 行動裝置模擬器**（目前設定為 `Pixel 7`）下執行，不可改為一般桌面版模式。

---

## 2. 專案檔案職責對照

| 路徑 | 職責說明 |
| --- | --- |
| `pyproject.toml` | uv 專案設定、相依套件宣告，以及 pytest／Allure／日誌設定（`[tool.pytest.ini_options]`）。 |
| `uv.lock` | uv 鎖定的完整相依套件樹。 |
| `requirements.txt` | 由 `uv export --format requirements-txt --no-hashes -o requirements.txt` 匯出的套件清單。 |
| `Justfile` | 常用指令捷徑（`just test`、`just sync`、`just allure`、`just clean`）。 |
| `config.yaml` | 存放執行環境參數（`headless`、`device_name`、`timeout`、`twitch` 網址）。 |
| `located.yaml` | 集中存放共用 XPath 元素定位器。 |
| `tests/conftest.py` | `create_chrome_driver()` 建構函式（含 `mobileEmulation`）、失敗自動截圖 hook 與 `web_chrome`／`web` pytest fixtures。 |
| `tests/selenium_tools.py` | `Web` 操作封裝類別、YAML 讀取函式（`load_data`）與檔案清理工具。 |
| `tests/common.py` | 共用 Page Objects（`HomePage`、`Toolbar`、`CategoryPage`、`StreamerPage`），以及載入後的 `config`／`located` 字典。 |
| `tests/cases/test_Automation_QA_test.py` | WAP 測試案例（`test_WAP`）。 |

---

## 3. 開發與架構規範

1. **使用 `uv` 管理套件與執行指令**
   - 新增或移除套件請使用 `uv add <pkg>` / `uv remove <pkg>`，並同步更新 `requirements.txt`（`uv export --format requirements-txt --no-hashes -o requirements.txt`）。
   - 執行 Python 或 pytest 指令時統一透過 `uv run ...`。

2. **將定位器統一放在 `located.yaml`**
   - 禁止在 `tests/cases/` 中寫死 XPath。新增元素定位器時請加入 `located.yaml`，並透過 `located['<key>']` 存取。
   - 撰寫 XPath 時應優先考慮多語系相容性（例如同時比對英文與繁體中文介面文字）。

3. **將環境參數統一放在 `config.yaml`**
   - 禁止在測試檔案中寫死網址或環境開關，應統一從 `tests/common.py` 載入的 `config` 讀取。

4. **透過 `Web` 封裝類別操作瀏覽器（`tests/selenium_tools.py`）**
   - 所有瀏覽器互動應透過 `Web` 提供的方法（`get`、`click`、`click_element`、`click_if_present`、`send_keys`、`execute_script`、`wait_for_page_load`、`wait_for_video_ready`、`screenshot` 等）執行，以確保一致的 `WebDriverWait` 顯式等待與日誌記錄。
   - 避免在測試案例中直接使用 `from ... import *` 或直接呼叫 `self.driver`。

5. **將 UI 流程封裝在 `tests/common.py`（或 Page Objects）**
   - 將多步驟 UI 操作整理為可重複使用的類別或方法（如 `HomePage.open`、`Toolbar.search`、`CategoryPage.select_visible_streamer`、`StreamerPage.wait_and_capture`），並搭配 `@allure.step` 保持測試函式簡潔可讀。

6. **安全處理非必然出現的彈窗／Modal**
   - 實況主頁面在載入影片前可能會出現彈窗或 Modal。請使用 `Web.click_if_present(..., timeout=5)`（內部捕捉 `TimeoutException`），確保沒有彈窗時不會導致測試失敗。

7. **保留行動裝置模擬與清理機制**
   - 請保留 `tests/conftest.py` 中的 `options.add_experimental_option("mobileEmulation", {"deviceName": device_name})`（預設為 `Pixel 7`）。
   - 請勿移除 `web_chrome` teardown 階段的 `shutil_rmtree_download(download_path)` 下載目錄清理邏輯。

---

## 4. 執行與驗證方式

於專案根目錄執行測試：
```bash
uv run pytest
```
或透過 `Justfile` 執行：
```bash
just test
```

執行後請確認：
- pytest 結束代碼為 `0`，且顯示 `1 passed`。
- `./logs/test.log` 紀錄所有步驟皆成功執行，無非預期錯誤。
- `./allure-results/` 中包含測試截圖附件。
- 若要檢視報告，本專案一律使用 **Allure 3**（執行 `just allure` 或 `allure classic ./allure-results --single-file -o ./allure-report`，勿使用 Allure 2 的 `--clean` 或 `allure open ./allure-report`）。

---

## 5. 注意事項與防護守則

- 禁止將機敏資料、帳號密碼或本機絕對路徑寫入程式碼或提交至版本庫。
- 在自動化或 CI 環境執行時請保持 `headless: True`；若需在本地以可視模式執行，可使用 `uv run pytest --headed`（搭配 `--debug-pause` 可在 teardown 時暫停除錯）。
