import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "darwin", reason="requires macOS I/O Kit"
)


def test_matching_dictionary_and_notification_port():
    from rubicon.objc import py_from_ns

    from source import IOKit

    matching = IOKit.IOServiceMatching()
    matching[IOKit.kUSBVendorID] = 0x0451
    matching[IOKit.kUSBProductID] = 0xF432

    assert matching[IOKit.kIOProviderClassKey] == "IOUSBDevice"
    assert py_from_ns(matching[IOKit.kUSBVendorID]) == 0x0451

    class Receiver:
        def on_path_match(self, paths):
            pass

    port = IOKit.IONotificationPort()
    iterators = port.addMatchingNotifications(matching, Receiver())

    assert list(iterators) == ["on_path_match"]
    assert port.getRunLoopSource()


def test_events_stops_cleanly_without_devices():
    import asyncio

    from rubicon.objc.eventloop import RubiconEventLoop

    from source import IOKit

    matching = IOKit.IOServiceMatching()
    matching[IOKit.kUSBVendorID] = 0xFFFF
    matching[IOKit.kUSBProductID] = 0xFFFF

    async def main():
        events = IOKit.IONotificationPort().events(matching)
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(anext(events), timeout=0.5)
        await events.aclose()

    asyncio.run(main(), loop_factory=RubiconEventLoop)
