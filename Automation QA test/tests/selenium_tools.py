import logging
import platform
import shutil
import time
from pathlib import Path
from typing import Any

import allure
import requests
import yaml
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.chrome.webdriver import WebDriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# 建立共用 HTTP Session，並偽裝為 Pixel 7 行動裝置 User-Agent 供網站可達性檢查使用
session = requests.Session()
session.headers.update(
    {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Mobile Safari/537.36"
        )
    }
)


def read_yaml(path: str | Path) -> dict[str, Any]:
    """讀取並解析 YAML 檔案。"""
    file_path = Path(path)
    try:
        with file_path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f)
            return data if data is not None else {}
    except (OSError, yaml.YAMLError) as e:
        logging.error("Failed to read YAML file %s: %s", file_path, e)
        raise


def load_data() -> dict[str, dict[str, Any]]:
    """從專案根目錄載入 config.yaml 與 located.yaml 設定資料。"""
    config = read_yaml(PROJECT_ROOT / "config.yaml")
    located = read_yaml(PROJECT_ROOT / "located.yaml")
    return {
        "config": config,
        "located": located,
    }


def get_time_str() -> str:
    """取得包含日期與時間的字串，避免同日多次截圖名稱衝突。"""
    return time.strftime("_%Y-%m-%d_%H-%M-%S")


def shutil_rmtree_download(path: str | Path) -> None:
    """刪除 download 資料夾，避免測試產生的暫存檔案堆積。"""
    dir_path = Path(path)
    if not dir_path.is_dir():
        logging.debug("Download directory does not exist, skipping cleanup: %s", dir_path)
        return
    try:
        shutil.rmtree(dir_path)
        logging.info("Cleaned up download directory: %s", dir_path)
    except OSError as e:
        logging.error("Failed to clean up download directory %s: %s", dir_path, e)
        raise


class Web:
    """Selenium WebDriver 操作封裝類別，提供統一的明確等待（explicit wait）、錯誤處理與日誌紀錄。"""

    def __init__(self, driver: WebDriver, timeout: int = 30) -> None:
        self.driver = driver
        self.timeout = timeout

    def _wait(self, timeout: int | None = None) -> WebDriverWait:
        return WebDriverWait(self.driver, self.timeout if timeout is None else timeout)

    def screenshot(self, name: str) -> None:
        """擷取螢幕截圖並附加至 Allure 測試報告。"""
        image = f"{name}{get_time_str()}"
        try:
            allure.attach(
                self.driver.get_screenshot_as_png(),
                name=image,
                attachment_type=allure.attachment_type.PNG,
            )
            logging.info("%s - Screenshot Success", image)
        except Exception as e:
            logging.error("Screenshot failed for %s: %s", name, e)
            raise

    def get(self, url: str) -> None:
        """前往指定網址。"""
        self.driver.get(url)
        logging.info("Get %s Success", url)

    def get_current_url(self) -> str:
        """取得當前頁面的網址。"""
        url = self.driver.current_url
        logging.info("%s - get_current_url Success", url)
        return url

    def refresh(self) -> None:
        """重新整理頁面。"""
        self.driver.refresh()
        logging.info("Refresh Success")

    def back(self) -> None:
        """回到上一頁。"""
        self.driver.back()
        logging.info("Back Success")

    def forward(self) -> None:
        """前往下一頁。"""
        self.driver.forward()
        logging.info("Forward Success")

    def switch_to_window(self, index: int) -> None:
        """切換視窗分頁。"""
        handles = self.driver.window_handles
        logging.debug("Window handles: %s", handles)
        self.driver.switch_to.window(handles[index])
        logging.info("%s - switch_to_window Success", index)

    def switch_to_frame(self, id_or_name: str) -> None:
        """切換至指定的 iframe。"""
        self.driver.switch_to.frame(id_or_name)
        logging.info("%s - switch_to_frame Success", id_or_name)

    def switch_to_default_content(self) -> None:
        """切回預設主文件內容。"""
        self.driver.switch_to.default_content()
        logging.info("switch_to_default_content Success")

    def click_element(self, element: WebElement, description: str = "element") -> None:
        """點擊已定位的 WebElement，若被遮罩攔截則改用 JS 點擊。"""
        try:
            element.click()
        except ElementClickInterceptedException:
            logging.warning(
                "%s - ElementClickInterceptedException, falling back to JS click",
                description,
            )
            self.driver.execute_script("arguments[0].click();", element)
        logging.info("%s - click Success", description)

    def click(self, locator: str, timeout: int | None = None) -> None:
        """等待元素可點擊後點擊，若被遮罩攔截則改用 JS 點擊。"""
        try:
            element = self._wait(timeout).until(
                EC.element_to_be_clickable((By.XPATH, locator))
            )
            self.click_element(element, description=locator)
        except Exception as e:
            logging.error("%s - click Failed: %s", locator, e)
            raise

    def click_if_present(self, locator: str, timeout: int = 5) -> bool:
        """安全點擊非必然出現的元素（例如彈窗／Modal），未出現時回傳 False。"""
        try:
            element = self._wait(timeout).until(
                EC.element_to_be_clickable((By.XPATH, locator))
            )
            self.click_element(element, description=locator)
            logging.info("%s - click_if_present Success", locator)
            return True
        except (TimeoutException, StaleElementReferenceException):
            logging.info("%s - Optional element not present, skipped", locator)
            return False

    def send_keys(self, locator: str, keys: str, timeout: int | None = None) -> None:
        """等待元素可見後輸入文字。"""
        try:
            element = self._wait(timeout).until(
                EC.visibility_of_element_located((By.XPATH, locator))
            )
            element.send_keys(keys)
            logging.info("%s - send_keys Success (keys=%s)", locator, keys)
        except Exception as e:
            logging.error("%s - send_keys Failed: %s", locator, e)
            raise

    def click_presence(self, locator: str, timeout: int | None = None) -> None:
        """點擊存在於 DOM 中的元素（不一定可見）。"""
        try:
            element = self._wait(timeout).until(
                EC.presence_of_element_located((By.XPATH, locator))
            )
            self.click_element(element, description=locator)
        except Exception as e:
            logging.error("%s - click_presence Failed: %s", locator, e)
            raise

    def send_keys_presence(
        self, locator: str, keys: str, timeout: int | None = None
    ) -> None:
        """對存在於 DOM 中的元素輸入文字（不一定可見）。"""
        try:
            element = self._wait(timeout).until(
                EC.presence_of_element_located((By.XPATH, locator))
            )
            element.send_keys(keys)
            logging.info("%s - send_keys_presence Success (keys=%s)", locator, keys)
        except Exception as e:
            logging.error("%s - send_keys_presence Failed: %s", locator, e)
            raise

    def text(self, locator: str, timeout: int | None = None) -> str:
        """讀取可見元素的文字內容。"""
        try:
            value = (
                self._wait(timeout)
                .until(EC.visibility_of_element_located((By.XPATH, locator)))
                .text
            )
            logging.info("%s - text Success (text=%s)", locator, value)
            return value
        except Exception as e:
            logging.error("%s - text Failed: %s", locator, e)
            raise

    def delete(self, locator: str, timeout: int | None = None) -> None:
        """清除輸入框中的文字（相容 Windows / Linux / macOS）。"""
        modifier = Keys.COMMAND if platform.system() == "Darwin" else Keys.CONTROL
        try:
            element = self._wait(timeout).until(
                EC.visibility_of_element_located((By.XPATH, locator))
            )
            element.send_keys(modifier, "a")
            element.send_keys(Keys.DELETE)
            logging.info("%s - delete Success", locator)
        except Exception as e:
            logging.error("%s - delete Failed: %s", locator, e)
            raise

    def execute_script(self, script: str, *args: Any) -> Any:
        """透過 driver 在瀏覽器執行 JavaScript 指令。"""
        compact_script = " ".join(script.split())
        preview = (
            f"{compact_script[:80]}..." if len(compact_script) > 80 else compact_script
        )
        try:
            value = self.driver.execute_script(script, *args)
            logging.info("execute_script Success (script=%s)", preview)
            return value
        except Exception as e:
            logging.error("execute_script Failed (script=%s): %s", preview, e)
            raise

    def wait_for_page_load(self, timeout: int | None = None) -> None:
        """等待頁面 document.readyState 變為 complete。"""
        self._wait(timeout).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        logging.info("wait_for_page_load Success")

    def wait_for_url_change(self, old_url: str, timeout: int | None = None) -> str:
        """等待當前 URL 變更（適用於 SPA 路由切換）。"""
        self._wait(timeout).until(lambda d: d.current_url != old_url)
        new_url = self.driver.current_url
        logging.info("wait_for_url_change Success (%s -> %s)", old_url, new_url)
        return new_url

    def wait_for_visible(self, locator: str, timeout: int | None = None) -> WebElement:
        """等待指定元素可見並回傳該元素。"""
        element = self._wait(timeout).until(
            EC.visibility_of_element_located((By.XPATH, locator))
        )
        logging.info("%s - wait_for_visible Success", locator)
        return element

    def wait_for_presence(self, locator: str, timeout: int | None = None) -> WebElement:
        """等待指定元素出現於 DOM 中並回傳該元素。"""
        element = self._wait(timeout).until(
            EC.presence_of_element_located((By.XPATH, locator))
        )
        logging.info("%s - wait_for_presence Success", locator)
        return element

    def find_elements(self, locator: str, timeout: int | None = None) -> list[WebElement]:
        """等待至少一個元素出現於 DOM 後回傳所有符合的元素清單。"""
        elements = self._wait(timeout).until(
            EC.presence_of_all_elements_located((By.XPATH, locator))
        )
        logging.info("%s - find_elements Success (count=%d)", locator, len(elements))
        return elements

    def wait_for_video_ready(self, locator: str, timeout: int = 15) -> bool:
        """等待影片播放器元素出現並具備可播放畫面（readyState >= 2），逾時則記錄警告並回傳 False。"""
        try:
            self._wait(timeout).until(
                EC.presence_of_element_located((By.XPATH, locator))
            )
            self._wait(timeout).until(
                lambda d: d.execute_script(
                    "const v = document.querySelector('video');"
                    "return v !== null && v.readyState >= 2;"
                )
            )
            logging.info("%s - wait_for_video_ready Success", locator)
            return True
        except TimeoutException:
            logging.warning(
                "%s - Video did not reach readyState >= 2 within %ss, continuing",
                locator,
                timeout,
            )
            return False

    def is_displayed(self, locator: str, timeout: int | None = None) -> bool:
        """判斷元素是否顯示，逾時則回傳 False。"""
        try:
            display = (
                self._wait(timeout)
                .until(EC.visibility_of_element_located((By.XPATH, locator)))
                .is_displayed()
            )
            logging.debug("%s - is_displayed = %s", locator, display)
            return display
        except TimeoutException:
            return False

    def is_enabled(self, locator: str, timeout: int | None = None) -> bool:
        """判斷元素是否可用，逾時則回傳 False。"""
        try:
            enabled = (
                self._wait(timeout)
                .until(EC.visibility_of_element_located((By.XPATH, locator)))
                .is_enabled()
            )
            logging.debug("%s - is_enabled = %s", locator, enabled)
            return enabled
        except TimeoutException:
            return False

    def is_selected(self, locator: str, timeout: int | None = None) -> bool:
        """判斷元素是否被選取，逾時則回傳 False。"""
        try:
            selected = (
                self._wait(timeout)
                .until(EC.visibility_of_element_located((By.XPATH, locator)))
                .is_selected()
            )
            logging.debug("%s - is_selected = %s", locator, selected)
            return selected
        except TimeoutException:
            return False

    def is_invisible(self, locator: str, timeout: int | None = None) -> bool:
        """等待元素消失（不再顯示或從 DOM 移除），逾時則回傳 False。"""
        try:
            invisible = self._wait(timeout).until(
                EC.invisibility_of_element_located((By.XPATH, locator))
            )
            logging.debug("%s - is_invisible = %s", locator, bool(invisible))
            return bool(invisible)
        except TimeoutException:
            return False

    def actions_move_to_element(self, locator: str) -> None:
        """將滑鼠游標移到元素上（hover）。"""
        element = self.wait_for_visible(locator)
        ActionChains(self.driver).move_to_element(element).perform()
        logging.info("%s - actions_move_to_element Success", locator)

    def actions_click(self, locator: str) -> None:
        """將滑鼠游標移到元素上並點擊。"""
        element = self.wait_for_visible(locator)
        ActionChains(self.driver).move_to_element(element).click().perform()
        logging.info("%s - actions_click Success", locator)
