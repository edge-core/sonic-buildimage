#!/usr/bin/env python3

import os
import sys
import mmap


def devmem_memoryview_style(addr, val=None):
    """Read (and optionally write) a 32-bit register via /dev/mem.

    Returns 0 on success, non-zero on failure.
    """
    PAGE_SIZE = mmap.PAGESIZE

    # Page alignment and offset calculation
    target_aligned = addr & ~(PAGE_SIZE - 1)
    offset = addr & (PAGE_SIZE - 1)

    try:
        flags = os.O_RDWR | os.O_SYNC
        fd = os.open("/dev/mem", flags)
    except PermissionError:
        print("Error: Permission denied. Please run with sudo.")
        return 1
    except OSError as e:
        print(f"Error: failed to open /dev/mem: {e}")
        return 1

    mm = None
    mv = None
    try:
        # Map two pages to avoid out-of-bounds 32-bit access when the
        # target register sits near a page boundary.
        mm = mmap.mmap(fd, PAGE_SIZE * 2, mmap.MAP_SHARED,
                       mmap.PROT_READ | mmap.PROT_WRITE,
                       offset=target_aligned)

        mv = memoryview(mm).cast('I')
        reg_index = offset // 4

        print(f"Read at 0x{addr:08X}: 0x{mv[reg_index]:08X}")

        if val is not None:
            if not (0 <= val <= 0xFFFFFFFF):
                raise ValueError(f"Value 0x{val:X} is out of 32-bit range")
            mv[reg_index] = val
            print(f"Wrote 0x{val:08X}, Verified new value: 0x{mv[reg_index]:08X}")
    except (OSError, ValueError) as e:
        print(f"Error: register access failed: {e}")
        return 1
    finally:
        try:
            if mv is not None:
                mv.release()
            if mm is not None:
                mm.close()
        finally:
            os.close(fd)

    return 0


if __name__ == "__main__":
    # ETH0 (management port) LED control register on the as7647-32x
    # (the same hardware as the as9647-32d).
    # Writing VALUE_TO_WRITE configures the management-port LED so that it
    # also lights up when the link negotiates down to 10M speed.
    TARGET_REG = 0xb2200e00
    VALUE_TO_WRITE = 0x00028402

    sys.exit(devmem_memoryview_style(TARGET_REG, VALUE_TO_WRITE))
