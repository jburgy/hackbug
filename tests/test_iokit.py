import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "darwin", reason="requires macOS I/O Kit"
)


def test_matching_dictionary_and_notification_port():
    from source import IOKit

    matching = IOKit.IOServiceMatching()
    matching[IOKit.kUSBVendorID] = 0x0451
    matching[IOKit.kUSBProductID] = 0xF432

    class Receiver:
        def on_path_match(self, paths):
            pass

    port = IOKit.IONotificationPort()
    iterators = port.addMatchingNotifications(matching, Receiver())

    assert list(iterators) == ["on_path_match"]
    assert port.getRunLoopSource()
