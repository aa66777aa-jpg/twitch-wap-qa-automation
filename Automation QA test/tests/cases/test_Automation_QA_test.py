import allure
import pytest

from ..common import CategoryPage, HomePage, StreamerPage, Toolbar
from ..selenium_tools import Web


@allure.title("Automation QA test (WAP) - {game_name}")
@allure.description(
    """
1. go to Twitch
2. click in the search icon
3. input StarCraft II
4. scroll down 2 times
5. Select one streamer
6. on the streamer page wait until all is load and take a screenshot
"""
)
@pytest.mark.parametrize("game_name", ["StarCraft II"])
def test_WAP(web: Web, game_name: str) -> None:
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
