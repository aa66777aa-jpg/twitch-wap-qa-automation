# 技術與測試規格書 — Home Test AQA（WAP 測試）

## 1. 目的與範圍

本規格書依據 `HQA_Home_test-auto.pdf` 及本專案現有實作，定義 **Home Test - AQA（WAP Testing）** 的測試需求、框架架構與驗收標準。

### 評量重點
本專案旨在展現以下能力：
- 問題解決能力（Problem-solving abilities）
- 測試框架知識（Knowledge of testing frameworks：`pytest`、`Allure`）
- Python 程式設計能力與現代化專案管理（`uv` + `pyproject.toml`）
- 模組化與重複利用思維（Recursivity）
- 面對挑戰與時間限制的適應能力
- 兼具可擴充性（Scalability）與可維護性（Maintainability）的測試架構設計

---

## 2. 技術限制與前置條件

| 項目 | 規格要求 | 目前專案實作 |
| --- | --- | --- |
| 開發語言與環境管理 | Python + `uv` | Python >= 3.11，由 `pyproject.toml` 與 `uv.lock` 管理 |
| 測試執行器 | `pytest` | `pytest==9.0.1`（設定集中於 `pyproject.toml` `[tool.pytest.ini_options]`） |
| 瀏覽器自動化 | Selenium（Python） | `selenium>=4.38.0`（`tests/selenium_tools.py`） |
| 執行環境 | Google Chrome 行動裝置模擬器 | `tests/conftest.py` 設定 `mobileEmulation: {"deviceName": device_name}`（預設 `Pixel 7`） |
| 測試報告與證據 | 清晰的執行紀錄與截圖 | `allure-pytest==2.15.2` + **Allure 3 CLI** + `Web.screenshot()`（含失敗自動截圖） |
| 交付項目 | GitHub 專案、清晰目錄結構、`requirements.txt`、含本地執行 GIF 的 `README` | `Readme.md` + `demo.gif` + `requirements.txt`（由 `uv export` 同步） |

---

## 3. 框架架構設計

本框架透過 `pyproject.toml` 統一管理相依套件與 pytest 設定，並將「設定檔」、「元素定位器」、「Driver 生命週期」、「Selenium 操作封裝」、「共用頁面元件」與「測試案例」分層解耦：

1. **專案與設定層**
   - `pyproject.toml` / `uv.lock`：宣告直接相依套件，並定義 pytest 預設參數（`testpaths = ["tests/cases"]`、`--alluredir=allure-results`、CLI 即時日誌與 `./logs/test.log`）。
   - `Justfile` / `.gitignore`：提供 `just` 常用任務指令（`sync`、`export`、`test`、`allure`、`clean`）與版本控制忽略規則。
   - `config.yaml`：集中管理執行模式（`headless`）、模擬裝置（`device_name`）、預設逾時（`timeout`）與目標網址（`twitch`）。
   - `located.yaml`：集中管理 XPath 定位器（`search_icon`、`search_bar`、`category_link`、`article`、`streamer_card_link`、`video_player`、`modal_accept_button`），並支援中英文介面語系與分類參數化。

2. **Driver 與 Fixture 層（`tests/conftest.py`）**
   - `create_chrome_driver()`：設定 `ChromeOptions`，包含停用密碼管理員與密碼外洩偵測、指定下載目錄、`--headless=new` / `--disable-gpu`，以及啟用行動模擬器（預設 `Pixel 7`）。
   - `web_chrome` / `web` fixture：提供 Chrome driver 與封裝後的 `Web` 實例，支援 `--headed` 與 `--debug-pause` 命令列選項；測試失敗時透過 `pytest_runtest_makereport` 自動附加失敗截圖至 Allure，結束後透過 `shutil_rmtree_download()` 清理 `download/` 資料夾並關閉瀏覽器。

3. **Selenium 封裝層（`tests/selenium_tools.py`）**
   - `Web` 類別：統一封裝 `WebDriverWait`（預設 `timeout = 30` 秒）、`click`／`click_element`（使用 `EC.element_to_be_clickable`，若遇 `ElementClickInterceptedException` 則自動改用 JS 點擊）、`click_if_present`（安全處理可選元素並捕捉 `TimeoutException`）、`send_keys`、`execute_script`、`wait_for_page_load`、`wait_for_url_change`、`wait_for_video_ready`、`screenshot`（自動將 PNG 截圖附加至 Allure 報告）、頁面導覽與滑鼠動作鏈。
   - `load_data()` / `read_yaml()`：以專案根目錄相對路徑讀取並解析 `config.yaml` 與 `located.yaml`。

4. **共用元件／Page Object 層（`tests/common.py`）**
   - `HomePage`：網站健康檢查與開啟 Twitch 行動版首頁（`verify_site_reachable`、`open`）。
   - `Toolbar`：封裝搜尋列操作與分類選擇（`search`、`select_category`）。
   - `CategoryPage`：等待分類列表載入、捲動頁面與挑選可視範圍內的實況主（`wait_until_loaded`、`scroll_down`、`select_visible_streamer`）。
   - `StreamerPage`：封裝實況主頁面操作（`dismiss_optional_modal`、`wait_until_loaded`、`wait_and_capture`）。

5. **測試案例層（`tests/cases/test_Automation_QA_test.py`）**
   - `test_WAP(web, game_name)`：以 `@pytest.mark.parametrize` 與 Page Objects 實作 Twitch WAP 端對端測試流程，並搭配 `@allure.title`、`@allure.description` 與 `@allure.step` 標記報告資訊。

---

## 4. 測試案例規格 — Twitch WAP

### 前置檢查
- 目標網址 `https://www.twitch.tv/` 需回應 HTTP `200`（透過 `HomePage().verify_site_reachable()` 使用 `requests.Session` 驗證）。
- 瀏覽器必須以 **Google Chrome 行動裝置模擬器** 啟動，確保載入 Twitch WAP（行動版）而非桌面版網頁。

### 測試步驟

| 步驟 | 操作說明 | 預期行為／實作方式 |
| --- | --- | --- |
| 1 | 前往 Twitch | 呼叫 `HomePage().open(web)` 開啟 Twitch 行動版首頁（`Pixel 7` 檢視）。 |
| 2 | 點擊搜尋圖示 | 透過 `Toolbar().search(web, game_name)` 點擊 `located['search_icon']`。 |
| 3 | 輸入 `StarCraft II` | 於 `located['search_bar']` 輸入遊戲名稱並透過 `Toolbar().select_category(web, game_name)` 進入對應分類頁。 |
| 4 | 向下捲動 2 次 | 透過 `CategoryPage().wait_until_loaded(web)` 等待列表載入後，呼叫 `scroll_down(web, times=2)` 捲動 2 次。 |
| 5 | 選擇任一位實況主 | 透過 `CategoryPage().select_visible_streamer(web)` 點擊目前可視範圍內的實況主卡片並確認路由切換。 |
| 6 | 等待頁面載入完成並截圖 | 透過 `StreamerPage().wait_and_capture(web, 'streamer_page')` 等待頁面與影片就緒、安全處理可選彈窗並附加截圖至 Allure 報告。 |

### 邊界條件與彈窗處理
- **實況主頁面彈窗／Modal**：透過 `StreamerPage.dismiss_optional_modal()` 呼叫 `web.click_if_present(located['modal_accept_button'], timeout=5)`，於出現年齡或提示彈窗時自動點擊確認；若未出現則捕捉 `TimeoutException` 並安全略過，不影響測試通過。
- **WAP 版面驗證**：確保 Chrome `mobileEmulation` 維持啟用，避免因切換至桌面版面導致定位器失效或不符合測試目標。

---

## 5. 輸出與產物

- **執行日誌**：`./logs/test.log`
- **Allure 原始結果**：`./allure-results/`
- **Allure 3 HTML 報告**：`./allure-report/`（執行 `just allure` 或 `allure classic ./allure-results --single-file -o ./allure-report` 產生）
- **測試截圖**：以 `<name>_YYYY-MM-DD_HH-MM-SS.png` 格式直接附加於 Allure 測試報告中（測試失敗時亦會自動附加 `failure_<test_name>_...png`）
