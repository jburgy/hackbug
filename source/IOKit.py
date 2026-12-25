#!/usr/bin/env python

"""Python bindings for the `I/O Kit`_ framework

The `I/O Kit`_ is a collection of system frameworks, libraries, tools, and other resources for creating device drivers in OS X.
It is based on an object-oriented programming model implemented in a restricted form of C++ that omits features unsuitable for
use within a multithreaded kernel.  Many of its entry points are wrappers for corresponding mach_ functions.

Everything is done with :mod:`ctypes` against the IOKit and CoreFoundation frameworks, so no third-party package is required.

.. _`I/O Kit`: https://developer.apple.com/library/mac/#documentation/devicedrivers/conceptual/IOKitFundamentals/Introduction/Introduction.html
.. _mach: http://en.wikipedia.org/wiki/Mach_(kernel)
"""

import asyncio
from ctypes import (
    CDLL,
    CFUNCTYPE,
    byref,
    c_char_p,
    c_int32,
    c_long,
    c_uint32,
    c_void_p,
    create_string_buffer,
)
from ctypes.util import find_library

_iokit = CDLL(
    find_library("IOKit") or "/System/Library/Frameworks/IOKit.framework/IOKit"
)
_cf = CDLL(
    find_library("CoreFoundation")
    or "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation"
)

kUSBVendorID = "idVendor"
kUSBProductID = "idProduct"

kIOUSBDeviceClassName = "IOUSBDevice"
kIOUSBInterfaceClassName = "IOUSBInterface"

kIOPublishNotification = "IOServicePublish"
kIOFirstPublishNotification = "IOServiceFirstPublish"
kIOMatchedNotification = "IOServiceMatched"
kIOFirstMatchNotification = "IOServiceFirstMatch"
kIOTerminatedNotification = "IOServiceTerminate"

kIOMasterPortDefault = 0  # MACH_PORT_NULL selects the default master port
kIOProviderClassKey = "IOProviderClass"

kIOServicePlane = "IOService"
kIOBSDNameKey = "BSD Name"
kIOCalloutDeviceKey = "IOCalloutDevice"
kIORegistryIterateRecursively = 0x00000001
kIORegistryIterateParents = 0x00000002

kCFStringEncodingUTF8 = 0x08000100
kCFNumberSInt32Type = 3

kCFAllocatorDefault = None
kCFRunLoopDefaultMode = c_void_p.in_dll(_cf, "kCFRunLoopDefaultMode")
_kCFTypeDictionaryKeyCallBacks = c_void_p.in_dll(_cf, "kCFTypeDictionaryKeyCallBacks")
_kCFTypeDictionaryValueCallBacks = c_void_p.in_dll(
    _cf, "kCFTypeDictionaryValueCallBacks"
)


class IOException(Exception):
    """Raised when an I/O Kit call returns a non-zero kern_return_t"""


# CoreFoundation
_cf.CFStringCreateWithCString.restype = c_void_p
_cf.CFStringCreateWithCString.argtypes = [c_void_p, c_char_p, c_uint32]
_cf.CFStringGetCString.restype = c_uint32
_cf.CFStringGetCString.argtypes = [c_void_p, c_void_p, c_long, c_uint32]
_cf.CFStringGetLength.restype = c_long
_cf.CFStringGetLength.argtypes = [c_void_p]
_cf.CFStringGetTypeID.restype = c_long
_cf.CFGetTypeID.restype = c_long
_cf.CFGetTypeID.argtypes = [c_void_p]
_cf.CFNumberCreate.restype = c_void_p
_cf.CFNumberCreate.argtypes = [c_void_p, c_long, c_void_p]
_cf.CFDictionaryCreateMutable.restype = c_void_p
_cf.CFDictionaryCreateMutable.argtypes = [c_void_p, c_long, c_void_p, c_void_p]
_cf.CFDictionarySetValue.argtypes = [c_void_p, c_void_p, c_void_p]
_cf.CFRetain.restype = c_void_p
_cf.CFRetain.argtypes = [c_void_p]
_cf.CFRelease.argtypes = [c_void_p]
_cf.CFRunLoopGetCurrent.restype = c_void_p
_cf.CFRunLoopAddSource.argtypes = [c_void_p, c_void_p, c_void_p]
_cf.CFRunLoopRun.argtypes = []
_cf.CFRunLoopRemoveSource.argtypes = [c_void_p, c_void_p, c_void_p]

CFRunLoopGetCurrent = _cf.CFRunLoopGetCurrent
CFRunLoopRun = _cf.CFRunLoopRun
CFRunLoopRemoveSource = _cf.CFRunLoopRemoveSource


def CFRunLoopAddSource(run_loop, source, mode):
    """Add an ``IONotificationPort`` run loop source (as returned by :meth:`IONotificationPort.getRunLoopSource`)"""
    _cf.CFRunLoopAddSource(run_loop, source, mode)


def _cfstring(text):
    return _cf.CFStringCreateWithCString(
        None, text.encode("utf-8"), kCFStringEncodingUTF8
    )


def _to_str(cfstr):
    size = _cf.CFStringGetLength(cfstr) * 4 + 1  # worst case UTF-8 expansion
    buf = create_string_buffer(size)
    if not _cf.CFStringGetCString(cfstr, buf, size, kCFStringEncodingUTF8):
        raise ValueError("CFString conversion failed")
    return buf.value.decode("utf-8")


# IOKit
_iokit.IONotificationPortCreate.restype = c_void_p
_iokit.IONotificationPortCreate.argtypes = [c_uint32]

_iokit.IONotificationPortDestroy.argtypes = [c_void_p]

# void (*IOServiceMatchingCallback)(void *refcon, io_iterator_t iterator)
NOTIFICATION = CFUNCTYPE(None, c_void_p, c_uint32)

_iokit.IOServiceAddMatchingNotification.restype = c_int32
_iokit.IOServiceAddMatchingNotification.argtypes = [
    c_void_p,
    c_char_p,
    c_void_p,
    NOTIFICATION,
    c_void_p,
    c_void_p,
]

_iokit.IOIteratorNext.restype = c_uint32
_iokit.IOIteratorNext.argtypes = [c_uint32]

_iokit.IOObjectRelease.restype = c_int32
_iokit.IOObjectRelease.argtypes = [c_uint32]

_iokit.IONotificationPortGetRunLoopSource.restype = c_void_p
_iokit.IONotificationPortGetRunLoopSource.argtypes = [c_void_p]

_iokit.IORegistryEntrySearchCFProperty.restype = c_void_p
_iokit.IORegistryEntrySearchCFProperty.argtypes = [
    c_uint32,
    c_char_p,
    c_void_p,
    c_void_p,
    c_uint32,
]


class CFMutableDictionary(object):
    """Minimal `dict`-like wrapper around a CFMutableDictionaryRef accepting `str` and `int` keys and values"""

    def __init__(self):
        self._ref = _cf.CFDictionaryCreateMutable(
            None,
            0,
            byref(_kCFTypeDictionaryKeyCallBacks),
            byref(_kCFTypeDictionaryValueCallBacks),
        )

    def __del__(self):
        _cf.CFRelease(self._ref)

    @staticmethod
    def _convert(value):
        if isinstance(value, str):
            return _cfstring(value)
        if isinstance(value, int):
            number = c_int32(value)
            return _cf.CFNumberCreate(None, kCFNumberSInt32Type, byref(number))
        raise TypeError("unsupported value type %s" % type(value).__name__)

    def __setitem__(self, key, value):
        cfkey, cfvalue = self._convert(key), self._convert(value)
        _cf.CFDictionarySetValue(
            self._ref, cfkey, cfvalue
        )  # the dictionary retains both
        _cf.CFRelease(cfkey)
        _cf.CFRelease(cfvalue)


def IOServiceMatching(name=kIOUSBDeviceClassName):
    """Create a matching dictionary that specifies an IOService class match.

    Reimplements the `simple C function`_ in pure python.

    Returns a :class:`CFMutableDictionary` with a special `kIOProviderClassKey` entry.

    .. _`simple C function`: https://developer.apple.com/library/mac/#documentation/IOKit/Reference/IOKitLib_header_reference/Reference/reference.html#//apple_ref/doc/c_ref/IOServiceMatching
    """
    dct = CFMutableDictionary()
    dct[kIOProviderClassKey] = name
    return dct


def IORegistryEntrySearchCFProperty(
    entry,
    plane,
    key,
    allocator=kCFAllocatorDefault,
    options=kIORegistryIterateRecursively,
):
    """IORegistryEntrySearchCFProperty_ wrapper

    Returns the property as a `str` (or `None` if it is missing or not a string).

    .. _IORegistryEntrySearchCFProperty: https://developer.apple.com/library/mac/#documentation/IOKit/Reference/IOKitLib_header_reference/Reference/reference.html#//apple_ref/doc/c_ref/IORegistryEntrySearchCFProperty
    """
    cfkey = _cfstring(key)
    try:
        prop = _iokit.IORegistryEntrySearchCFProperty(
            entry, plane.encode(), cfkey, allocator, options
        )
    finally:
        _cf.CFRelease(cfkey)
    if not prop:
        return None
    try:
        if _cf.CFGetTypeID(prop) == _cf.CFStringGetTypeID():
            return _to_str(prop)
        return None
    finally:
        _cf.CFRelease(prop)


class IOIterator(object):
    """Abstraction to iterate over a collection of `I/O Kit`_ objects

    Returned by IOServiceGetMatchingServices_ and IOServiceAddMatchingNotification_.
    Yielded services are mach ports the consumer must pass to ``IOObjectRelease``.

    .. _IOServiceGetMatchingServices: https://developer.apple.com/library/mac/#documentation/IOKit/Reference/IOKitLib_header_reference/Reference/reference.html#//apple_ref/doc/c_ref/IOServiceGetMatchingServices
    """

    def __init__(self, iterator):
        self._obj = iterator

    def release(self):
        _iokit.IOObjectRelease(self._obj)

    def __iter__(self):
        return self

    def __next__(self):
        """IOIteratorNext_ wrapper

        Returns the next object in an iteration.

        .. _IOIteratorNext: https://developer.apple.com/library/mac/#documentation/IOKit/Reference/IOKitLib_header_reference/Reference/reference.html#//apple_ref/doc/c_ref/IOIteratorNext
        """
        service = _iokit.IOIteratorNext(self._obj)
        if not service:
            raise StopIteration
        return service


# refcon -> bound receiver method; ctypes cannot safely round-trip Python objects through void*
_receivers = {}


def _callback(refcon, iterator):
    _receivers[refcon](IOIterator(iterator))


def _path_callback(refcon, iterator):
    paths = []
    for service in IOIterator(
        iterator
    ):  # must drain the iterator to re-arm the notification
        path = IORegistryEntrySearchCFProperty(
            service, kIOServicePlane, kIOCalloutDeviceKey
        )
        _iokit.IOObjectRelease(service)
        if path is not None:
            paths.append(path)
    _receivers[refcon](paths)


_notification = NOTIFICATION(_callback)
_path_notification = NOTIFICATION(_path_callback)


class IONotificationPort(object):
    """IONotificationPortCreate_ wrapper

    Creates a notification object for receiving IOKit notifications of new devices or state changes.

    .. _IONotificationPortCreate: https://developer.apple.com/library/mac/#documentation/IOKit/Reference/IOKitLib_header_reference/Reference/reference.html#//apple_ref/doc/c_ref/IONotificationPortCreate
    """

    def __init__(self, master_port=kIOMasterPortDefault):
        self._obj = _iokit.IONotificationPortCreate(master_port)

    def __del__(self):
        _iokit.IONotificationPortDestroy(self._obj)

    def addMatchingNotifications(self, matching, receiver):
        """Rich IOServiceAddMatchingNotification_ wrapper

        Look up registered IOService objects that match a matching dictionary, and
        hooks notification requests to specially named methods on receiver.

        +------------------+-------------------------------+
        |Method Name       |Notification Type              |
        +==================+===============================+
        |`on_publish`      |``kIOPublishNotification``     |
        +------------------+-------------------------------+
        |`on_first_publish`|``kIOFirstPublishNotification``|
        +------------------+-------------------------------+
        |`on_match`        |``kIOMatchedNotification``     |
        +------------------+-------------------------------+
        |`on_first_match`  |``kIOFirstMatchNotification``  |
        +------------------+-------------------------------+
        |`on_terminate`    |``kIOTerminateNotification``   |
        +------------------+-------------------------------+

        The method should expect a single argument, which will be an :class:`.IOIterator`.  As a
        convenience, receiver can also implement methods whose names start with `on_path_`
        instead of `on_`.  These methods will receive a list of path names for the relevant devices.


        Sample_ receiver implementation::

            from IOKit import *

            port = IONotificationPort()

            matching = IOServiceMatching()
            matching[kUSBVendorID] = 0x0451
            matching[kUSBProductID] = 0xf432

            class Receiver(object):
                def on_path_match(self, paths):
                    for path in paths:
                        print(path, 'matched')
                def on_path_terminate(self, paths):
                    for path in paths:
                        print(path, 'terminated')

            receiver = Receiver()
            iterator = port.addMatchingNotifications(matching, receiver)

            CFRunLoopAddSource(CFRunLoopGetCurrent(), port.getRunLoopSource(), kCFRunLoopDefaultMode)
            CFRunLoopRun()

        .. _IOServiceAddMatchingNotification: https://developer.apple.com/library/mac/#documentation/IOKit/Reference/IOKitLib_header_reference/Reference/reference.html#//apple_ref/doc/c_ref/IOServiceMatchingAddNotification
        .. _Sample: https://developer.apple.com/library/mac/#documentation/DeviceDrivers/Conceptual/USBBook/USBDeviceInterfaces/USBDevInterfaces.html
        """
        map = (
            (kIOPublishNotification, "on_publish", _notification),
            (kIOFirstPublishNotification, "on_first_publish", _notification),
            (kIOMatchedNotification, "on_match", _notification),
            (kIOFirstMatchNotification, "on_first_match", _notification),
            (kIOTerminatedNotification, "on_terminate", _notification),
            (kIOPublishNotification, "on_path_publish", _path_notification),
            (kIOFirstPublishNotification, "on_path_first_publish", _path_notification),
            (kIOMatchedNotification, "on_path_match", _path_notification),
            (kIOFirstMatchNotification, "on_path_first_match", _path_notification),
            (kIOTerminatedNotification, "on_path_terminate", _path_notification),
        )

        iterators = {}
        for k, v, n in map:
            attr = getattr(receiver, v, None)
            if not attr:
                continue
            refcon = len(_receivers) + 1  # never 0 so a NULL refcon is always a bug
            _receivers[refcon] = attr
            it = c_uint32()
            _cf.CFRetain(
                matching._ref
            )  # IOServiceAddMatchingNotification consumes one reference
            ret = _iokit.IOServiceAddMatchingNotification(
                self._obj, k.encode(), matching._ref, n, refcon, byref(it)
            )
            if ret:
                raise IOException(ret)
            n(
                refcon, it.value
            )  # arm the notification and process already present devices
            iterators[v] = IOIterator(it.value)

        return iterators

    def getRunLoopSource(self):
        """IONotificationPortGetRunLoopSource_ wrapper

        Returns a raw CFRunLoopSourceRef usable with :func:`CFRunLoopAddSource`.

        .. _IONotificationPortGetRunLoopSource: https://developer.apple.com/library/mac/#documentation/IOKit/Reference/IOKitLib_header_reference/Reference/reference.html#//apple_ref/doc/c_ref/IONotificationPortGetRunLoopSource
        """
        return _iokit.IONotificationPortGetRunLoopSource(self._obj)

    async def events(self, matching):
        """Asynchronously yield ``(event, path)`` tuples, with event ``"match"`` or ``"terminate"``.

        Must run on a `rubicon-objc`_ event loop, which is driven by the same CFRunLoop
        IOKit delivers notifications on, so no helper thread is needed::

            asyncio.run(main(), loop_factory=RubiconEventLoop)

        Close the generator (``aclose()`` or leaving the ``async for``) to detach from the run loop.

        .. _rubicon-objc: https://rubicon-objc.readthedocs.io/
        """
        loop = asyncio.get_running_loop()
        if not any(c.__module__.startswith("rubicon.objc") for c in type(loop).__mro__):
            raise RuntimeError(
                "events() requires rubicon.objc.eventloop.RubiconEventLoop"
            )
        queue = asyncio.Queue()

        def forward(event):
            def callback(_self, paths):
                for path in paths:
                    queue.put_nowait((event, path))

            return callback

        class Receiver:
            on_path_match = forward("match")
            on_path_terminate = forward("terminate")

        iterators = self.addMatchingNotifications(matching, Receiver())
        run_loop = CFRunLoopGetCurrent()  # the thread running `loop`
        source = self.getRunLoopSource()
        CFRunLoopAddSource(run_loop, source, kCFRunLoopDefaultMode)
        try:
            while True:
                yield await queue.get()
        finally:
            CFRunLoopRemoveSource(run_loop, source, kCFRunLoopDefaultMode)
            for iterator in iterators.values():
                iterator.release()


if __name__ == "__main__":
    port = IONotificationPort()

    matching = IOServiceMatching()
    matching[kUSBVendorID] = 0x0451
    matching[kUSBProductID] = 0xF432

    class Receiver(object):
        def on_path_match(self, paths):
            for path in paths:
                print(path, "matched")

        #                self.serial = serial.serial_for_url(port, baudrate=9600, parity=serial.PARITY_EVEN, stopbits=serial.STOPBITS_TWO, timeout=1)

        def on_path_terminate(self, paths):
            for path in paths:
                print(path, "terminated")

    receiver = Receiver()
    iterator = port.addMatchingNotifications(matching, receiver)

    CFRunLoopAddSource(
        CFRunLoopGetCurrent(), port.getRunLoopSource(), kCFRunLoopDefaultMode
    )
    CFRunLoopRun()
