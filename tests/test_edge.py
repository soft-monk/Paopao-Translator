"""Screen-local geometry, including secondary screens and taskbar insets."""

import pytest
from PySide6.QtCore import QRect

from paopao.edge import EDGE_DISTANCE, TAB_WIDTH, tab_rect


@pytest.mark.parametrize(
    "area",
    [
        QRect(0, 0, 1920, 1040),
        QRect(-1920, -120, 1920, 1080),
        QRect(1930, 40, 1240, 720),
    ],
)
@pytest.mark.parametrize("left", [True, False])
@pytest.mark.parametrize("gap", [0, EDGE_DISTANCE, EDGE_DISTANCE + 1, 28])
def test_tab_stays_in_display(area, left, gap):
    x = area.left() + gap if left else area.right() + 1 - 76 - gap
    home = QRect(x, area.top() + 92, 76, 76)
    tab = tab_rect(home, area)
    if gap > EDGE_DISTANCE:
        assert tab is None
    else:
        assert tab is not None and area.contains(tab)
        assert tab.width() == TAB_WIDTH and tab.height() == home.height() and tab.y() == home.y()
        if left:
            assert tab.left() == area.left()
        else:
            assert tab.right() == area.right()


def test_no_top_or_bottom_docking():
    area = QRect(0, 0, 800, 800)
    for home in (QRect(380, 0, 76, 76), QRect(380, 724, 76, 76), QRect(-30, 50, 76, 76)):
        assert tab_rect(home, area) is None
