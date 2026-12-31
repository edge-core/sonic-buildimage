#############################################################################
# Edgecore
#
# Module contains an implementation of SONiC Platform Base API and
# provides the Chassis information which are available in the platform
#
#############################################################################

import os
import time
import sys

try:
    from sonic_platform_base.chassis_base import ChassisBase
    from .helper import APIHelper
    from .thermal import logger
except ImportError as e:
    raise ImportError(str(e) + "- required module not found")

NUM_FAN_TRAY = 6
NUM_FAN = 2
NUM_PSU = 2
PORT_END = 32
NUM_COMPONENT = 6
POSITION_INDEX = 1
HOST_REBOOT_CAUSE_PATH = "/host/reboot-cause/"
PMON_REBOOT_CAUSE_PATH = "/usr/share/sonic/platform/api_files/reboot-cause/"
REBOOT_CAUSE_FILE = "reboot-cause.txt"
PREV_REBOOT_CAUSE_FILE = "previous-reboot-cause.txt"
HOST_CHK_CMD = "docker > /dev/null 2>&1"
SYSLED_FNODE= "/sys/class/leds/as9647_32d_led::diag/brightness"
SYSLED_MODES = {
    "0" : "STATUS_LED_COLOR_OFF",
    "1" : "STATUS_LED_COLOR_GREEN",
    "2" : "STATUS_LED_COLOR_GREEN_BLINK",
    "3" : "STATUS_LED_COLOR_AMBER"
    }
FAN_LED_FNODE = "/sys/class/leds/as9647_32d_led::fan/brightness"
PSULED_FNODES = ["/sys/class/leds/as9647_32d_led::psu1/brightness",
                 "/sys/class/leds/as9647_32d_led::psu2/brightness"]

class Chassis(ChassisBase):
    """Platform-specific Chassis class"""

    # Front panel fan LED. Unlike SYSLED_MODES above, which maps to the
    # STATUS_LED_COLOR_* constant names that healthd passes in, this maps to
    # the constant values, as used by the platform API.
    FAN_LED_MODES = {
        "0" : ChassisBase.STATUS_LED_COLOR_OFF,
        "1" : ChassisBase.STATUS_LED_COLOR_GREEN,
        "3" : ChassisBase.STATUS_LED_COLOR_AMBER
    }

    def __init__(self):
        ChassisBase.__init__(self)
        self._api_helper = APIHelper()
        self.is_host = self._api_helper.is_host()
        self._watchdog = None
        self._fan_watchdog = None

        self.config_data = {}

        self.__initialize_fan()
        self.__initialize_psu()
        self.__initialize_thermals()
        self.__initialize_components()
        self.__initialize_sfp()
        self.__initialize_eeprom()

    def __initialize_sfp(self):
        from sonic_platform.sfp import Sfp
        for index in range(0, PORT_END):
            sfp = Sfp(index)
            self._sfp_list.append(sfp)
        self.sfp_module_initialized = True

    def __initialize_fan(self):
        from sonic_platform.fan_drawer import FanDrawer
        for fant_index in range(NUM_FAN_TRAY):
            fandrawer = FanDrawer(fant_index)
            for fan in fandrawer._fan_list:
                fan._chassis = self
            self._fan_drawer_list.append(fandrawer)
            self._fan_list.extend(fandrawer._fan_list)

    def __initialize_psu(self):
        from sonic_platform.psu import Psu
        for index in range(0, NUM_PSU):
            psu = Psu(index)
            self._psu_list.append(psu)

    def __initialize_thermals(self):
        from sonic_platform.thermal import Thermal
        for index in range(0, Thermal.NUMBER_OF_THERMALS):
            thermal = Thermal(index)
            self._thermal_list.append(thermal)

    def __initialize_eeprom(self):
        from sonic_platform.eeprom import Tlv
        self._eeprom = Tlv()

    def __initialize_components(self):
        from sonic_platform.component import Component
        for index in range(0, NUM_COMPONENT):
            component = Component(index)
            self._component_list.append(component)

    def __is_host(self):
        return os.system(HOST_CHK_CMD) == 0

    def get_name(self):
        """
        Retrieves the name of the device
            Returns:
            string: The name of the device
        """

        return self._eeprom.get_model()

    def get_presence(self):
        """
        Retrieves the presence of the Chassis
        Returns:
            bool: True if Chassis is present, False if not
        """
        return True

    def get_status(self):
        """
        Retrieves the operational status of the device
        Returns:
            A boolean value, True if device is operating properly, False if not
        """
        return True

    def get_base_mac(self):
        """
        Retrieves the base MAC address for the chassis
        Returns:
            A string containing the MAC address in the format
            'XX:XX:XX:XX:XX:XX'
        """
        return self._eeprom.get_mac()

    def get_serial(self):
        """
        Retrieves the hardware serial number for the chassis
        Returns:
            A string containing the hardware serial number for this chassis.
        """
        return self._eeprom.get_serial()

    def get_system_eeprom_info(self):
        """
        Retrieves the full content of system EEPROM information for the chassis
        Returns:
            A dictionary where keys are the type code defined in
            OCP ONIE TlvInfo EEPROM format and values are their corresponding
            values.
        """
        return self._eeprom.get_eeprom()

    def get_reboot_cause(self):
        """
        Retrieves the cause of the previous reboot

        Returns:
            A tuple (string, string) where the first element is a string
            containing the cause of the previous reboot. This string must be
            one of the predefined strings in this class. If the first string
            is "REBOOT_CAUSE_HARDWARE_OTHER", the second string can be used
            to pass a description of the reboot cause.
        """
        retval = (self.REBOOT_CAUSE_NON_HARDWARE, None)

        reboot_cause_path = (HOST_REBOOT_CAUSE_PATH + REBOOT_CAUSE_FILE)
        sw_reboot_cause = self._api_helper.read_txt_file(reboot_cause_path) or "Unknown"
        if sw_reboot_cause != "Unknown":
            return retval

        try:
            cmd = "i2cget -f -y 0 0x21 0x30"
            sts, res = self._api_helper.run_command(cmd)
            if sts:
                if res == '0x01':
                    retval = (self.REBOOT_CAUSE_POWER_LOSS, "Power On Reset")
                elif res == '0x02':
                    retval = (self.REBOOT_CAUSE_WATCHDOG, "EC Watchdog Reset")
                elif res == '0x04':
                    retval = (self.REBOOT_CAUSE_HARDWARE_BUTTON, "Power Button Reset")
                elif res == '0x08':
                    retval = (self.REBOOT_CAUSE_HARDWARE_BUTTON, "Reset Button Reset")
                elif res == '0x10':
                    retval = (self.REBOOT_CAUSE_HARDWARE_OTHER, "CPU Warm Reset")
                elif res == '0x20':
                    retval = (self.REBOOT_CAUSE_HARDWARE_OTHER, "CPU Cold Reset")
                elif res == '0x40':
                    retval = (self.REBOOT_CAUSE_WATCHDOG, "CPU Watchdog Reset")
                elif res == '0x80':
                    retval = (self.REBOOT_CAUSE_THERMAL_OVERLOAD_OTHER, "EC DIMM Critical Threshold Reset")
        except Exception:
            pass

        return retval

    def get_sfp(self, index):
        """
        Retrieves sfp represented by (1-based) index <index>
        Args:
            index: An integer, the index (1-based) of the sfp to retrieve.
            The index should be the sequence of a physical port in a chassis,
            starting from 1.
            For example, 1 for Ethernet0, 2 for Ethernet4 and so on.
        Returns:
            An object dervied from SfpBase representing the specified sfp
        """
        sfp = None
        if not self.sfp_module_initialized:
            self.__initialize_sfp()

        try:
            sfp = self._sfp_list[index-1]
        except IndexError:
            sys.stderr.write("SFP index {} out of range (1-{})\n".format(
                             index, len(self._sfp_list)))
        return sfp

    def get_thermal_manager(self):
        """
        Returns:
            ThermalManager
        """
        from .thermal_manager import ThermalManager
        return ThermalManager

    def get_change_event(self, timeout=0):
        """
        Args:
            timeout: Timeout in milliseconds. If timeout == 0, block until
                a change is detected.

        Returns:
            Change events
        """
        if not self.sfp_module_initialized:
            self.__initialize_sfp()

        poll_interval = 1
        end = time.monotonic() + (timeout / 1000.0) if timeout > 0 else None
        while True:
            sfp_dict = {}
            for index in range(PORT_END):
                ev = self._sfp_list[index].get_transceiver_change_event()
                if ev is not None:
                    sfp_dict[index + 1] = ev
            if sfp_dict:
                return True, {'sfp': sfp_dict}
            if end is not None and time.monotonic() >= end:
                return True, {'sfp': {}}
            time.sleep(poll_interval)

    def is_replaceable(self):
        """
        Indicates whether this device is replaceable.
        Returns:
            bool: True if it is replaceable.
        """
        return False

    def get_model(self):
        """
        Retrieves the model number (or part number) of the device
        Returns:
            string: Model/part number of device
        """
        return self._eeprom.get_pn()

    def get_num_fans(self):
        """
        Retrieves number of chassis fans
        Returns:
            integer: Number of fans
        """
        return len(self._fan_list)

    def get_all_fans(self):
        """
        Retrieves list of fans
        Returns:
            list: List of fans
        """
        return self._fan_list

    def get_num_fan_drawers(self):
        """
        Retrieves number of fan drawers
        Returns:
            integer: Number of fan drawers
        """
        return len(self._fan_drawer_list)

    def get_revision(self):
        """
        Retrieves the hardware revision number for the chassis
        Returns:
            A string containing the hardware revision number for this chassis.
        """
        return self._eeprom.get_revision()

    def get_num_components(self):
        """
        Retrieves number of components
        Returns:
            integer: Number of components
        """
        return NUM_COMPONENT

    def get_status_led(self):
        val = self._api_helper.read_txt_file(SYSLED_FNODE)
        return SYSLED_MODES[val] if val in SYSLED_MODES else "UNKNOWN"

    def set_status_led(self, color):
        mode = None
        for key, val in SYSLED_MODES.items():
            if val == color:
                mode = key
                break
        if mode is None:
            return False
        else:
            return self._api_helper.write_txt_file(SYSLED_FNODE, mode)

    def update_fan_status_led(self):
        """
        Updates the front panel fan LED based on the state of all fan tray fans.
        Failures are logged and not raised.
        Notes:
            This is a platform-specific function and does not belong to the
            base class.
            The front panel fan LED shows the overall state of all fans:
            * off if any fan is not present.
            * amber if all fans are present and any fan is faulty, under speed
              or over speed.
            * green otherwise.
        """
        try:
            color = self.STATUS_LED_COLOR_GREEN
            for fan in self.get_all_fans():
                if fan.is_psu_fan:
                    continue
                if not fan.get_presence():
                    color = self.STATUS_LED_COLOR_OFF
                    break
                if fan.is_faulty():
                    color = self.STATUS_LED_COLOR_AMBER

            if not self.set_fan_status_led(color):
                logger.log_error('Failed to update the front panel fan LED')
        except Exception as e:
            logger.log_error(
                'Failed to update the front panel fan LED: {}'.format(repr(e)))

    def set_fan_status_led(self, color):
        """
        Sets the state of the front panel fan LED
        Args:
            color: A string representing the color with which to set the
                   front panel fan LED
        Returns:
            bool: True if the LED state is set successfully, False if not
        Notes:
            This is a platform-specific function and does not belong to the
            base class.
        """
        for key, val in self.FAN_LED_MODES.items():
            if val == color:
                return self._api_helper.write_txt_file(FAN_LED_FNODE, key)
        return False

    def initizalize_system_led(self):
        return True

    def get_position_in_parent(self):
        return POSITION_INDEX

    def get_watchdog(self):
        """
        Retrieves hardware watchdog device on this chassis

        Returns:
            An object derived from WatchdogBase representing the hardware
            watchdog device
        """
        try:
            if self._watchdog is None:
                from sonic_platform.watchdog import WatchdogImplBase
                watchdog_device_path = "/dev/watchdog0"
                self._watchdog = WatchdogImplBase(watchdog_device_path)
        except Exception as e:
            logger.log_error("Failed to load watchdog: {}".format(e))

        return self._watchdog

    def get_fan_watchdog(self):
        """
        Retrieves fan watchdog class
        Returns:
            An object derived from WatchdogBase representing the fan watchdog device
        """
        try:
            if self._fan_watchdog is None:
                from .fan_watchdog import Watchdog
                self._fan_watchdog = Watchdog()
        except Exception as e:
            logger.log_error("Failed to load fan watchdog: {}".format(e))
            return None

        return self._fan_watchdog

