import logging

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions

from .common import default_timeout, device_name, download_path, headless
from .selenium_tools import Web, shutil_rmtree_download


def pytest_addoption(parser: pytest.Parser) -> None:
    """註冊 pytest 自訂命令列參數。"""
    parser.addoption(
        "--headed",
        action="store_true",
        default=False,
        help="Run Chrome in headed mode (overrides config.yaml headless setting).",
    )
    parser.addoption(
        "--debug-pause",
        action="store_true",
        default=False,
        help="Pause at teardown with breakpoint() when running in headed mode.",
    )


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    """記錄各測試階段的執行結果，供 fixture 在測試失敗時自動截圖。"""
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)


def create_chrome_driver(is_headless: bool) -> webdriver.Chrome:
    """建立設定好行動裝置模擬器的 Chrome WebDriver。"""
    options = ChromeOptions()

    prefs = {
        "credentials_enable_service": False,  # 停用憑證服務，避免顯示儲存密碼提示
        "profile.password_manager_enabled": False,  # 停用密碼管理員
        "profile.password_manager_leak_detection": False,  # 停用密碼外洩偵測
        "download.default_directory": download_path,  # 指定下載路徑
        "download.prompt_for_download": False,  # 下載時不顯示「另存新檔」對話框
    }
    options.add_experimental_option("prefs", prefs)
    options.add_experimental_option("mobileEmulation", {"deviceName": device_name})

    if is_headless:
        options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
    else:
        options.add_argument("--start-maximized")

    return webdriver.Chrome(options=options)


@pytest.fixture()
def web_chrome(request: pytest.FixtureRequest):
    """提供 Chrome 行動模擬器 WebDriver，失敗時自動截圖並於結束後清理下載目錄。"""
    is_headless = False if request.config.getoption("--headed") else headless
    debug_pause = request.config.getoption("--debug-pause")
    driver = create_chrome_driver(is_headless=is_headless)

    try:
        yield driver
    finally:
        rep_call = getattr(request.node, "rep_call", None)
        if rep_call is not None and rep_call.failed:
            try:
                Web(driver, timeout=default_timeout).screenshot(
                    f"failure_{request.node.name}"
                )
            except Exception as e:
                logging.error("Failed to capture failure screenshot: %s", e)

        try:
            shutil_rmtree_download(download_path)
        finally:
            if not is_headless and debug_pause:
                breakpoint()
            driver.quit()


@pytest.fixture()
def web(web_chrome: webdriver.Chrome) -> Web:
    """提供封裝後的 Web 操作物件。"""
    return Web(web_chrome, timeout=default_timeout)
