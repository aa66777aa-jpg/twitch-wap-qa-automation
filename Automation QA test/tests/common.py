import logging
import re
import time

import allure

from .selenium_tools import PROJECT_ROOT, Web, load_data, session

_data = load_data()
config: dict = _data["config"]
located: dict = _data["located"]
headless: bool = config.get("headless", True)
device_name: str = config.get("device_name", "Pixel 7")
default_timeout: int = config.get("timeout", 30)
download_path: str = str(PROJECT_ROOT / "download")


def to_category_slug(name: str) -> str:
    """將遊戲分類名稱轉換為 Twitch URL slug（例如 'StarCraft II' -> 'starcraft-ii'）。"""
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug


class HomePage:
    """Twitch 首頁操作元件。"""

    @allure.step("Verify Twitch site is reachable")
    def verify_site_reachable(self, timeout: int = 10) -> int:
        """確認目標網站回應 HTTP 200。"""
        response = session.get(config["twitch"], timeout=timeout)
        assert response.status_code == 200, (
            f"Expected HTTP 200 from {config['twitch']}, got {response.status_code}"
        )
        logging.info(
            "Site reachable: %s (status=%d)", config["twitch"], response.status_code
        )
        return response.status_code

    @allure.step("Open Twitch mobile homepage")
    def open(self, web: Web) -> None:
        """開啟 Twitch 行動版首頁並等待頁面就緒。"""
        web.get(config["twitch"])
        web.wait_for_page_load()


class Toolbar:
    """共用的工具列搜尋元件。"""

    @allure.step("Search for '{item}' in toolbar")
    def search(self, web: Web, item: str) -> None:
        """點擊搜尋圖示並輸入搜尋關鍵字。"""
        web.click(located["search_icon"])
        web.send_keys(located["search_bar"], item)

    @allure.step("Select category '{category_name}' from search results")
    def select_category(self, web: Web, category_name: str) -> None:
        """從搜尋建議中點擊對應的遊戲分類。"""
        slug = to_category_slug(category_name)
        locator = located["category_link"].format(slug=slug)
        web.click(locator)


class CategoryPage:
    """遊戲分類頁操作元件，負責等待列表載入、捲動與挑選可視實況主。"""

    @allure.step("Wait for category streamer list to load")
    def wait_until_loaded(self, web: Web) -> None:
        """等待分類頁中的實況主卡片出現。"""
        web.wait_for_visible(located["article"])

    @allure.step("Scroll down {times} times")
    def scroll_down(self, web: Web, times: int = 2, pause: float = 1.0) -> None:
        """向下捲動指定次數並等待動態列表渲染。"""
        for _ in range(times):
            web.execute_script("window.scrollBy(0, window.innerHeight);")
            time.sleep(pause)

    @allure.step("Select a streamer visible in the current viewport")
    def select_visible_streamer(self, web: Web) -> None:
        """關閉捲動時可能出現的提示彈窗，點擊目前可視範圍內的實況主並等待路由切換。"""
        web.click_if_present(located["modal_accept_button"], timeout=2)

        before_url = web.get_current_url()
        links = web.find_elements(located["streamer_card_link"])

        # 兩階段篩選目前視窗內的實況主連結：
        # 1. 優先挑選頂端完整進入視窗範圍的元素
        # 2. 若無則退而求其次，挑選部分可見的元素
        in_viewport = web.execute_script(
            """
            const elements = arguments[0];
            const vh = window.innerHeight || document.documentElement.clientHeight;
            for (const el of elements) {
                const rect = el.getBoundingClientRect();
                if (rect.height > 0 && rect.top >= 0 && rect.top < vh) {
                    return el;
                }
            }
            for (const el of elements) {
                const rect = el.getBoundingClientRect();
                if (rect.height > 0 && rect.bottom > 0 && rect.top < vh) {
                    return el;
                }
            }
            return null;
            """,
            links,
        )

        # 若視窗內皆找不到符合條件的連結，則退回清單中的第一個元素
        target = in_viewport if in_viewport is not None else links[0]
        web.execute_script("arguments[0].scrollIntoView({block: 'center'});", target)
        web.click_element(target, description="visible streamer link")
        web.wait_for_url_change(before_url)


class StreamerPage:
    """實況主頁面操作元件，負責處理可選彈窗、等待影片就緒與截圖。"""

    @allure.step("Dismiss optional modal/pop-up if present")
    def dismiss_optional_modal(self, web: Web, timeout: int = 5) -> bool:
        """若實況主頁面出現年齡／提示彈窗則點擊關閉或確認。"""
        return web.click_if_present(located["modal_accept_button"], timeout=timeout)

    @allure.step("Wait for streamer page and video player to load")
    def wait_until_loaded(self, web: Web) -> None:
        """等待頁面就緒、關閉可選彈窗，並等待影片播放器載入完成。"""
        web.wait_for_page_load()
        self.dismiss_optional_modal(web, timeout=3)
        web.wait_for_video_ready(located["video_player"], timeout=15)
        self.dismiss_optional_modal(web, timeout=2)

    @allure.step("Capture streamer page screenshot '{screenshot_name}'")
    def wait_and_capture(
        self, web: Web, screenshot_name: str = "streamer_page"
    ) -> None:
        """等待實況主頁面載入完成並擷取螢幕截圖。"""
        self.wait_until_loaded(web)
        web.screenshot(screenshot_name)
