"""V3.116.7: world place chips are one compact sideways-scrolling row, never squeezed letter by letter."""
import pathlib, re

HTML = (pathlib.Path(__file__).resolve().parent.parent / 'webapp' / 'index.html').read_text(encoding='utf-8')


def test_world_chips_compact_row():
    box = re.search(r'#worldQuick \{([^}]*)\}', HTML).group(1)
    chip = re.search(r'#worldQuick \.mchip \{([^}]*)\}', HTML).group(1)
    assert 'nowrap' in box and 'overflow-x: auto' in box
    assert 'flex: 0 0 auto' in chip and 'white-space: nowrap' in chip and 'font-size: 12.5px' in chip
