import allure
import pytest

from ..common import CategoryPage, HomePage, StreamerPage, Toolbar
from ..selenium_tools import Web


@allure.title("Automation QA test (WAP) - {game_name}")
@allure.description(
    """
1. 前往 Twitch 行動版首頁
2. 點擊搜尋圖示
3. 輸入指定遊戲分類名稱並進入分類頁
4. 向下捲動 2 次
5. 選擇可視範圍內任一位實況主
6. 等待實況主頁面與影片載入完成並擷取螢幕截圖
"""
)
@pytest.mark.parametrize("game_name", ["StarCraft II"])
def test_WAP(web: Web, game_name: str) -> None:
    """驗證 Twitch 行動版網頁搜尋遊戲分類、捲動列表並進入實況主頁面截圖的端對端流程。"""
    home_page = HomePage()
    toolbar = Toolbar()
    category_page = CategoryPage()
    streamer_page = StreamerPage()

    home_page.verify_site_reachable()
    home_page.open(web)

    toolbar.search(web, game_name)
    toolbar.select_category(web, game_name)

    category_page.wait_until_loaded(web)
    category_page.scroll_down(web, times=2)
    category_page.select_visible_streamer(web)

    streamer_page.wait_and_capture(web, "streamer_page")
