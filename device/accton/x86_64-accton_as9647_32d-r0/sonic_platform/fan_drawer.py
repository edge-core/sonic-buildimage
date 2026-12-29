#!/usr/bin/env python

########################################################################
#
# Module contains an implementation of SONiC Platform Base API and
# provides the Fan-Drawers' information available in the platform.
#
########################################################################

try:
    from sonic_platform_base.fan_drawer_base import FanDrawerBase
    from sonic_platform.fan import Fan, CPLD_I2C_PATH
    from .helper import APIHelper
except ImportError as e:
    raise ImportError(str(e) + "- required module not found")

FANS_PER_FANTRAY = 2

class FanDrawer(FanDrawerBase):
    """Platform-specific Fan class"""

    def __init__(self, fantray_index):

        FanDrawerBase.__init__(self)
        # FanTray is 0-based in platforms
        self._api_helper=APIHelper()
        self.fantrayindex = fantray_index
        for i in range(FANS_PER_FANTRAY):
            self._fan_list.append(Fan(fantray_index, i))

    def get_name(self):
        """
        Retrieves the fan drawer name
        Returns:
            string: The name of the device
        """
        return "FanTray {}".format(self.fantrayindex)

    def is_replaceable(self):
        """
        Indicate whether this device is replaceable.
        Returns:
            bool: True if it is replaceable.
        """
        return True

    def get_presence(self):
        """
        Indicate presence of the device.
        Returns:
            bool: True if it is presented.
        Notes:
            Reads the fan drawer presence from the fan CPLD (fanN_present,
            N = fantrayindex + 1). Both fans in a drawer share this value.
            Returns False if the value cannot be read.
        """
        filename = "{}{}{}".format(CPLD_I2C_PATH, self.fantrayindex + 1, '_present')
        val = self._api_helper.read_txt_file(filename)
        if val is None:
            return False
        try:
            return int(val, 10) == 1
        except ValueError:
            return False

    def get_model(self):
        """
        Retrieves the fan_draver model
        Returns:
            string: The model of the device

        """
        return "R40W12BGNL9-07T17"

    def get_serial(self):
        """
        Retrieves the fan_draver serial
        Returns:
            string: The serial of the device

        """
        return "N/A"

    def get_status(self):
        """
        Returns Fan Status.
        Returns:
            bool: True if status Ok, False if not
        """
        return True

    def get_maximum_consumed_power(self):
        """
        Returns the maximum power could be consumed by fans in drawer.
        Returns:
            flat: maximum power

        """
        return 46.4 * FANS_PER_FANTRAY

    def get_position_in_parent(self):
        """
        Retrieves 1-based relative physical position in parent device.
        Returns:
            integer: The 1-based relative physical position in parent device
        """
        return (self.fantrayindex + 1)

    def set_status_led(self, color):
        """
        Sets the state of the fan drawer status LED
        Args:
            color: A string representing the color with which to set the
                   fan drawer status LED
        Returns:
            bool: Always False, since this is not supported
        Notes:
            Not supported. The fan drawer LED is controlled by the fan CPLD,
            so this function does not write it.
        """
        return False

    def get_status_led(self):
        """
        Gets the state of the fan drawer LED

        Returns:
            A string, one of the predefined STATUS_LED_COLOR_* strings above,
            or None if the LED state cannot be read
        Notes:
            Reads the fan drawer LED state that the fan CPLD is driving.
        """
        filename = "{}{}{}".format(CPLD_I2C_PATH, self.fantrayindex + 1, '_led')
        key = self._api_helper.read_txt_file(filename)
        return {
            "3": self.STATUS_LED_COLOR_OFF,
            "2": self.STATUS_LED_COLOR_GREEN,
            "1": self.STATUS_LED_COLOR_RED
        }.get(key)

