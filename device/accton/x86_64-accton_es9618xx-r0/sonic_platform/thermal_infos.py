from sonic_platform_base.sonic_thermal_control.thermal_info_base import ThermalPolicyInfoBase
from sonic_platform_base.sonic_thermal_control.thermal_json_object import thermal_json_object
from .thermal import logger, get_pair_high_threshold, WARNING_TH_PAIR_IDX, CRITICAL_TH_PAIR_IDX
from enum import Enum

@thermal_json_object('fan_info')
class FanInfo(ThermalPolicyInfoBase):
    """
    Fan information needed by thermal policy
    """

    # Fan information name
    INFO_NAME = 'fan_info'

    def __init__(self):
        self._absence_fans = set()
        self._presence_fans = set()
        self._fault_fans = set()
        self._status_changed = False

    def collect(self, chassis):
        """
        Collect absence and presence fans.
        :param chassis: The chassis object
        :return:
        """
        self._status_changed = False
        for fan in chassis.get_all_fans():
            presence = fan.get_presence()
            status = fan.get_status()
            if presence and fan not in self._presence_fans:
                self._presence_fans.add(fan)
                self._status_changed = True
                if fan in self._absence_fans:
                    self._absence_fans.remove(fan)
            elif not presence and fan not in self._absence_fans:
                self._absence_fans.add(fan)
                self._status_changed = True
                if fan in self._presence_fans:
                    self._presence_fans.remove(fan)

            if not status and fan not in self._fault_fans:
                self._fault_fans.add(fan)
                self._status_changed = True
            elif status and fan in self._fault_fans:
                self._fault_fans.remove(fan)
                self._status_changed = True

    def get_absence_fans(self):
        """
        Retrieves absence fans
        :return: A set of absence fans
        """
        return self._absence_fans

    def get_presence_fans(self):
        """
        Retrieves presence fans
        :return: A set of presence fans
        """
        return self._presence_fans

    def get_fault_fans(self):
        """
        Retrieves fault fans
        :return: A set of fault fans
        """
        return self._fault_fans

    def is_status_changed(self):
        """
        Retrieves if the status of fan information changed
        :return: True if status changed else False
        """
        return self._status_changed


@thermal_json_object('psu_info')
class PsuInfo(ThermalPolicyInfoBase):
    """
    PSU information needed by thermal policy
    """
    INFO_NAME = 'psu_info'

    def __init__(self):
        self._absence_psus = set()
        self._presence_psus = set()
        self._status_changed = False

    def collect(self, chassis):
        """
        Collect absence and presence PSUs.
        :param chassis: The chassis object
        :return:
        """
        self._status_changed = False
        for psu in chassis.get_all_psus():
            if psu.get_presence() and psu.get_powergood_status() and psu not in self._presence_psus:
                self._presence_psus.add(psu)
                self._status_changed = True
                if psu in self._absence_psus:
                    self._absence_psus.remove(psu)
            elif (not psu.get_presence() or not psu.get_powergood_status()) and psu not in self._absence_psus:
                self._absence_psus.add(psu)
                self._status_changed = True
                if psu in self._presence_psus:
                    self._presence_psus.remove(psu)

    def get_absence_psus(self):
        """
        Retrieves presence PSUs
        :return: A set of absence PSUs
        """
        return self._absence_psus

    def get_presence_psus(self):
        """
        Retrieves presence PSUs
        :return: A set of presence fans
        """
        return self._presence_psus

    def is_status_changed(self):
        """
        Retrieves if the status of PSU information changed
        :return: True if status changed else False
        """
        return self._status_changed


@thermal_json_object('thermal_info')
class ThermalInfo(ThermalPolicyInfoBase):
    """
    Thermal information needed by thermal policy
    """
    from .thermal import Thermal
    from .chassis import PORT_END

    # Thermal information name
    INFO_NAME = 'thermal_info'

    class CoolingLevel(Enum):
        LEVEL_0 = 0
        LEVEL_1 = 1
        LEVEL_2 = 2
        LEVEL_3 = 3
        LEVEL_4 = 4
        LEVEL_5 = 5

    # Temperature deviation tolerance in degrees Celsius
    THERMAL_FAULT_SENSOR_TOLERANCE = 15

    # Valid range of an XCVR module temperature in degrees Celsius. A reading
    # out of this range (for example, 128 C from a bad EEPROM read) is invalid
    # and is not used, so that a bad reading does not reboot the device.
    # The upper limit is well above the XCVR critical threshold (75 C). A
    # module that really overheats crosses 75 C in an earlier poll before it
    # reaches the upper limit.
    XCVR_TEMP_VALID_MIN = -40
    XCVR_TEMP_VALID_MAX = 100

    NUM_CHASSIS_THERMALS = Thermal.NUMBER_OF_THERMALS
    NUM_XCVR_THERMALS = PORT_END
    NUM_THERMALS = NUM_CHASSIS_THERMALS + NUM_XCVR_THERMALS

    # Indices of `Thermal.py` instances corresponding to PCB temperature sensors.
    PCB_SENSOR_IDX_LIST = [0, 1, 2, 3, 4, 5, 6, 7]
    # Indices of `Thermal.py` instances corresponding to ASIC temperature sensors.
    ASIC_SENSOR_IDX_LIST = [8, 9, 10]
    # Indices of `Thermal.py` instances corresponding to CPU temperature sensors.
    CPU_SENSOR_IDX_LIST = [11]

    # Indices of `Thermal.py` instances used for detecting faulty sensor by average.
    AVG_SENSOR_IDX_LIST = [1, 2, 3]
    # Indices of `Thermal.py` instances used for thermal control (fan speed control and overheat detection).
    TC_SENSOR_IDX_LIST = AVG_SENSOR_IDX_LIST + ASIC_SENSOR_IDX_LIST + CPU_SENSOR_IDX_LIST

    # Indices of XCVR `Thermal.py` instances, starting after the PCB, ASIC, and CPU sensor indices.
    # Note: This list is not used in this file, it is used for testing purposes.
    XCVR_SENSOR_IDX_LIST = list(range(NUM_CHASSIS_THERMALS, NUM_THERMALS))

    class HysteresisMonitor:
        """
        A class per sensor to manage and update its hysteresis state

        Attributes:
            thresholds: This is a list containing 5 string elements, where each
                        element follows this format:
                        "low hysteresis threshold : high hysteresis threshold"
                        For example:
                            thresholds = ["19:31", "37:48", "45:53", "56:59", "NA:64"]
                            parameter                       value
                            ---------                       -----
                            low hysteresis threshold 1      19
                            high hysteresis threshold 1     31
                            low hysteresis threshold 2      37
                            high hysteresis threshold 2     48
                            low hysteresis threshold 3      45
                            high hysteresis threshold 3     53
                            low hysteresis threshold 4      56
                            high hysteresis threshold 4     59
                            low hysteresis threshold 5      NA
                            high hysteresis threshold 5     64
        """
        LOW_TH_IDX = 0
        HIGH_TH_IDX = 1

        def __init__(self, thresholds):
            self.thresholds = []
            for threshold in thresholds:
                low = threshold.split(':')[self.LOW_TH_IDX]
                if low != "NA":
                    low = int(low)

                high = threshold.split(':')[self.HIGH_TH_IDX]
                if high != "NA":
                    high = int(high)

                self.thresholds.append([low, high])

            self.cool_lvl_idx = 0

            # Track the current hysteresis state of each instance (True = high hyst, False = low hyst)
            self.hyst_state_list = [False] * len(thresholds)

        def get_cool_level(self):
            return self.cool_lvl_idx

        def update(self, value):
            """Update the hysteresis state based on the new input temperature value

            Args:
                value: integer value of the input temperature used to update the hysteresis state

            Returns:
                An integer representing the cool level index used to determine the actual fan speed
            """
            cool_lvl_idx = 0
            for idx, threshold in enumerate(self.thresholds):
                low = threshold[self.LOW_TH_IDX]
                high = threshold[self.HIGH_TH_IDX]

                # If the sensor is in the low state and the value crosses the high threshold
                if not self.hyst_state_list[idx] and isinstance(high, int) and value > high:
                    self.hyst_state_list[idx] = True
                # If the sensor is in the high state and the value falls below the low threshold.
                # The HW thermal policy decreases the fan speed only when the
                # temperature is lower than the low threshold, not equal to it.
                elif self.hyst_state_list[idx] and isinstance(low, int) and value < low:
                    self.hyst_state_list[idx] = False

                # Record the highest index crossed, which represents the cool level
                if self.hyst_state_list[idx]:
                    cool_lvl_idx = idx + 1

            self.cool_lvl_idx = cool_lvl_idx
            return cool_lvl_idx

    def __init__(self):
        from .thermal_device_data import DEVICE_DATA

        self._cool_lvl_idx = self.CoolingLevel.LEVEL_0.value

        self._thermal_list = None
        self._temp_list = None

        self._tc_temps_changed = False

        self._faulty_sensor_average_detected = False
        self._faulty_sensor_invalid_detected = False
        self._faulty_sensors = []
        self._faulty_average = None

        self._warn_oh = False
        self._warn_oh_data = []

        self._crit_oh = False
        self._crit_oh_data = []

        self._xcvr_warn_oh = False
        self._xcvr_warn_oh_data = []

        self._xcvr_crit_oh = False
        self._xcvr_crit_oh_data = []

        # Highest temperature among the XCVR modules and the name of that module
        self._xcvr_max_temp = None
        self._xcvr_max_name = None

        # XCVR module states, keyed by the port index in chassis.get_all_sfps():
        # - _xcvr_last_valid: (last valid temperature, module name) of each
        #   present module.
        # - _xcvr_invalid_ports: module name of each module whose temperature
        #   is out of the valid range.
        # - _xcvr_held_ports: module name of each module that uses its last
        #   valid temperature because its temperature cannot be read.
        # The invalid and held states are used to log only when a module
        # enters or leaves the state.
        self._xcvr_last_valid = {}
        self._xcvr_invalid_ports = {}
        self._xcvr_held_ports = {}

        # Create a list of HysteresisMonitor classes, one per sensor, to track
        # the threshold state of each sensor.
        self.hyst_monitor_list = []
        for idx in self.TC_SENSOR_IDX_LIST:
            self.hyst_monitor_list.append(self.HysteresisMonitor(DEVICE_DATA['thresholds'][idx]))

        # All the XCVR modules are handled as one sensor (xlsx Tsensor 5
        # "All OSFP modules"), using the highest module temperature and the
        # fixed thresholds in DEVICE_DATA['xcvr_thresholds'].
        self._xcvr_thresholds = DEVICE_DATA['xcvr_thresholds']
        self.xcvr_hyst_monitor = self.HysteresisMonitor(self._xcvr_thresholds)

    def collect(self, chassis):
        """
        Collect thermal sensor temperature change status
        :param chassis: The chassis object
        :return:
        """
        self._tc_temps_changed = False

        self._faulty_sensor_average_detected = False
        self._faulty_sensor_invalid_detected = False
        self._faulty_average = None

        self._warn_oh = False
        self._warn_oh_data = []

        self._crit_oh = False
        self._crit_oh_data = []

        # Collect all thermal class instances and temperature samples
        self._thermal_list = chassis.get_all_thermals()
        temp_list = [thermal.get_temperature() for thermal in self._thermal_list]
        xcvr_max_temp, xcvr_max_name = self._collect_xcvr_max_temp(chassis)

        # Check whether the temperature values used for cooling level calculation have changed
        if self._temp_list is None:
            self._tc_temps_changed = True
        else:
            for idx in self.TC_SENSOR_IDX_LIST:
                if self._temp_list[idx] != temp_list[idx]:
                    self._tc_temps_changed = True
        if xcvr_max_temp != self._xcvr_max_temp:
            self._tc_temps_changed = True
        self._xcvr_max_temp = xcvr_max_temp
        self._xcvr_max_name = xcvr_max_name

        # Detect thermal faulty sensor based on invalid-sample condition.
        # Check on every cycle, not only when a TC temperature changes, so that
        # a sensor that stays unreadable stays faulty. Otherwise a fan status
        # change runs update.cooling.level with the old cooling level and
        # lowers the fans while the sensor is still unreadable.
        self._faulty_sensors = []
        for idx in self.TC_SENSOR_IDX_LIST:
            if not isinstance(temp_list[idx], float):
                self._faulty_sensor_invalid_detected = True
                self._faulty_sensors.append(idx)

        if self._tc_temps_changed:
            try:
                # Determine the maximum cooling level index among all HysteresisMonitor instances.
                # A faulty (unreadable) sensor keeps its previous hysteresis
                # state and does not stop the update of the other sensors,
                # so that an overheat on another sensor is still detected.
                # The fans are set to 100% by the faulty sensor policy.
                cool_lvl_idx = self.CoolingLevel.LEVEL_0.value
                for idx, sensor_idx in enumerate(self.TC_SENSOR_IDX_LIST):
                    if isinstance(temp_list[sensor_idx], float):
                        self.hyst_monitor_list[idx].update(temp_list[sensor_idx])
                    cool_lvl_idx = max(cool_lvl_idx, self.hyst_monitor_list[idx].get_cool_level())

                # XCVR modules. Without any module temperature (no module, or
                # modules without temperature monitoring such as DAC cables),
                # the XCVR does not affect the cooling level, and its
                # hysteresis state is cleared.
                if self._xcvr_max_temp is None:
                    self.xcvr_hyst_monitor = self.HysteresisMonitor(self._xcvr_thresholds)
                else:
                    cool_lvl_idx = max(cool_lvl_idx, self.xcvr_hyst_monitor.update(self._xcvr_max_temp))

                # Log and save the cooling level index
                if cool_lvl_idx != self._cool_lvl_idx:
                    logger.log_notice("Cooling level index has changed from {} to {}".format(
                        self._cool_lvl_idx, cool_lvl_idx))
                    self._cool_lvl_idx = cool_lvl_idx
            except Exception as e:
                logger.log_error("Failure in cooling level index calculation: {}".format(str(e)))

        # Detect thermal warning/critical overheat from the hysteresis state
        # of each sensor. Check on every cycle, not only when a TC temperature
        # changes, so that the warning keeps being reported while a sensor
        # stays above Tc, the same as the XCVR modules.
        try:
            for idx, sensor_idx in enumerate(self.TC_SENSOR_IDX_LIST):
                cool_level = self.hyst_monitor_list[idx].get_cool_level()
                if cool_level == self.CoolingLevel.LEVEL_5.value:
                    thermal = self._thermal_list[sensor_idx]
                    self._crit_oh_data.append((thermal.get_name(), temp_list[sensor_idx],
                                               thermal.get_high_critical_threshold()))
                    self._crit_oh = True
                elif cool_level == self.CoolingLevel.LEVEL_4.value:
                    thermal = self._thermal_list[sensor_idx]
                    self._warn_oh_data.append((thermal.get_name(), temp_list[sensor_idx],
                                               thermal.get_high_threshold()))
                    self._warn_oh = True
        except Exception as e:
            logger.log_error("Failure in thermal overheat detection: {}".format(str(e)))

        # Detect thermal faulty sensor based on average-value condition.
        # Check on every cycle for the same reason as the invalid-sample check,
        # so that an outlier that does not change stays faulty.
        if not self._faulty_sensor_invalid_detected:
            try:
                avg_temp_list = [temp_list[idx] for idx in self.AVG_SENSOR_IDX_LIST]
                avg_temp = round(sum(avg_temp_list) / len(avg_temp_list), 1)
                self._faulty_sensors = []
                for idx in self.AVG_SENSOR_IDX_LIST:
                    if abs(temp_list[idx] - avg_temp) > self.THERMAL_FAULT_SENSOR_TOLERANCE:
                        self._faulty_sensor_average_detected = True
                        self._faulty_sensors.append(idx)
                        self._faulty_average = avg_temp
            except Exception as e:
                logger.log_error("Failure in average temperature calculation: {}".format(str(e)))

        self._temp_list = temp_list

        # Detect XCVR warning/critical overheat from the hysteresis state of
        # the XCVR modules, the same way as the chassis sensors.
        self._xcvr_warn_oh = False
        self._xcvr_warn_oh_data = []
        self._xcvr_crit_oh = False
        self._xcvr_crit_oh_data = []
        xcvr_cool_level = self.xcvr_hyst_monitor.get_cool_level()
        if xcvr_cool_level == self.CoolingLevel.LEVEL_5.value:
            self._xcvr_crit_oh = True
            self._xcvr_crit_oh_data.append((self._xcvr_max_name, self._xcvr_max_temp,
                                            get_pair_high_threshold(self._xcvr_thresholds, CRITICAL_TH_PAIR_IDX)))
        elif xcvr_cool_level == self.CoolingLevel.LEVEL_4.value:
            self._xcvr_warn_oh = True
            self._xcvr_warn_oh_data.append((self._xcvr_max_name, self._xcvr_max_temp,
                                            get_pair_high_threshold(self._xcvr_thresholds, WARNING_TH_PAIR_IDX)))

    def _collect_xcvr_max_temp(self, chassis):
        """
        Retrieves the highest temperature among the present XCVR modules.
        Each module is read in its own try/except, so that a failure on one
        port does not stop reading the remaining ports.
        A temperature out of the valid range (XCVR_TEMP_VALID_MIN ~
        XCVR_TEMP_VALID_MAX) is invalid. The invalid state is cleared only
        when a valid temperature is read or the module is removed, not when
        the temperature cannot be read.
        Fail-safe: if the temperature of a present module cannot be read
        (no reading, invalid value or exception in any step), the last valid
        temperature of that port is used, so that a read failure on the
        hottest module is not taken as a temperature drop. The last valid
        temperature is cleared when the module is removed. A presence read
        failure is not taken as a removal. A module that never
        has a valid temperature (for example, a DAC cable) is not used.
        If the module list cannot be retrieved, the previous result is kept.
        :param chassis: The chassis object
        :return: A tuple of (temperature, module name). (None, None) if no
                 module temperature is available.
        """
        try:
            sfp_list = chassis.get_all_sfps()
        except Exception as e:
            logger.log_error("Failure in XCVR temperature collection: {}".format(str(e)))
            return self._xcvr_max_temp, self._xcvr_max_name

        max_temp = None
        max_name = None
        invalid_ports = {}
        held_ports = {}
        for port_idx, sfp in enumerate(sfp_list):
            last = self._xcvr_last_valid.get(port_idx)
            name = last[1] if last else "XCVR port {}".format(port_idx + 1)
            temp = None
            try:
                # None means the presence cannot be read. It is not taken as a
                # removal, and the last valid temperature is used below.
                present = sfp.get_presence_status()
                if present is False:
                    self._xcvr_last_valid.pop(port_idx, None)
                    continue
                sfp_thermal = sfp.get_thermal(0) if present else None
                if sfp_thermal is not None:
                    name = sfp_thermal.get_name()
                    temp = sfp_thermal.get_temperature()
                    if isinstance(temp, bool) or not isinstance(temp, (int, float)):
                        temp = None
                    elif not self.XCVR_TEMP_VALID_MIN <= temp <= self.XCVR_TEMP_VALID_MAX:
                        invalid_ports[port_idx] = name
                        if port_idx not in self._xcvr_invalid_ports:
                            logger.log_error("Invalid XCVR temperature on '{}': {}, valid range is {} ~ {}".format(
                                name, temp, self.XCVR_TEMP_VALID_MIN, self.XCVR_TEMP_VALID_MAX))
                        temp = None
            except Exception as e:
                temp = None
                logger.log_error("Failure in XCVR temperature collection on '{}': {}".format(name, str(e)))

            # Keep the invalid state when the temperature was not read, since
            # it is not known whether the temperature is in the valid range.
            if temp is None and port_idx not in invalid_ports and port_idx in self._xcvr_invalid_ports:
                invalid_ports[port_idx] = self._xcvr_invalid_ports[port_idx]

            if temp is not None:
                self._xcvr_last_valid[port_idx] = (temp, name)
            elif last is not None:
                temp = last[0]
                held_ports[port_idx] = name
                if port_idx not in self._xcvr_held_ports:
                    logger.log_warning("XCVR temperature on '{}' cannot be read, using the last valid "
                                       "temperature {}".format(name, temp))
            else:
                continue

            if max_temp is None or temp > max_temp:
                max_temp = temp
                max_name = name

        # Log once when a module leaves the invalid or held state (valid again
        # or removed), instead of logging on every cycle.
        for port_idx in sorted(set(self._xcvr_invalid_ports) - set(invalid_ports)):
            logger.log_notice("XCVR temperature on '{}' is no longer out of the valid range".format(
                self._xcvr_invalid_ports[port_idx]))
        for port_idx in sorted(set(self._xcvr_held_ports) - set(held_ports)):
            logger.log_notice("XCVR temperature on '{}' no longer uses the last valid temperature".format(
                self._xcvr_held_ports[port_idx]))
        self._xcvr_invalid_ports = invalid_ports
        self._xcvr_held_ports = held_ports

        return max_temp, max_name

    def get_critical_overheat_data(self):
        """
        Retrieves a list of (name, temp, threshold) tuples for chassis sensors
        that caused the critical overheat.
        """
        return self._crit_oh_data

    def is_critical_overheat(self):
        """
        Get an indication if a critical overheat condition has occurred.
        :return: True if a critical overheat was detected, otherwise False
        """
        return self._crit_oh

    def get_warning_overheat_data(self):
        """
        Retrieves a list of (name, temp, threshold) tuples for chassis sensors
        that caused the warning overheat.
        """
        return self._warn_oh_data

    def is_warning_overheat(self):
        """
        Get an indication if a warning overheat condition has occurred.
        :return: True if a warning overheat was detected, otherwise False
        """
        return self._warn_oh

    def is_xcvr_warning_overheat(self):
        """
        Get an indication if an XCVR warning overheat condition has occurred.
        :return: True if an XCVR warning overheat was detected, otherwise False
        """
        return self._xcvr_warn_oh

    def get_xcvr_warning_overheat_data(self):
        """
        Retrieves a list of (name, temp, threshold) tuples for XCVR modules
        that exceeded their warning threshold.
        """
        return self._xcvr_warn_oh_data

    def is_xcvr_critical_overheat(self):
        """
        Get an indication if an XCVR critical overheat condition has occurred.
        :return: True if an XCVR critical overheat was detected, otherwise False
        """
        return self._xcvr_crit_oh

    def get_xcvr_critical_overheat_data(self):
        """
        Retrieves a list of (name, temp, threshold) tuples for XCVR modules
        that exceeded their critical threshold.
        """
        return self._xcvr_crit_oh_data

    def is_tc_temperatures_changed(self):
        """
        Get an indication of whether thermal sensor samples have changed among
        the sensors involved in the fan speed control logic.
        :return: True if any temperatures have changed, otherwise False
        """
        return self._tc_temps_changed

    def get_thermal_list(self):
        """
        Retrieves a list of thermal.
        :return: List of thermal class instances.
        """
        return self._thermal_list

    def get_temperatures(self):
        """
        Retrieves a list of all temperature samples.
        :return: List of all temperature samples.
        """
        return self._temp_list

    def get_cooling_level_idx(self):
        """
        Retrieves the cooling level index.
        :return: Integer of cooling level index.
        """
        return self._cool_lvl_idx

    def is_faulty_sensor_invalid_detected(self):
        """
        Get an indication if a faulty sensor has been detected based on invalid-sample condition.
        :return: True if a faulty sensor is found, otherwise False
        """
        return self._faulty_sensor_invalid_detected

    def is_faulty_sensor_average_detected(self):
        """
        Get an indication if a faulty sensor has been detected based on average-value condition.
        :return: True if a faulty sensor is found, otherwise False
        """
        return self._faulty_sensor_average_detected

    def get_faulty_sensors(self):
        """
        Retrieves a list of all faulty sensor indices.
        :return: List of all faulty sensor indices.
        """
        return self._faulty_sensors

    def get_faulty_average(self):
        """
        Retrieves the average temperature of the faulty sensors.
        :return: The average temperature of the faulty sensors.
        """
        return self._faulty_average

@thermal_json_object('chassis_info')
class ChassisInfo(ThermalPolicyInfoBase):
    """
    Chassis information needed by thermal policy
    """
    INFO_NAME = 'chassis_info'

    def __init__(self):
        self._chassis = None

    def collect(self, chassis):
        """
        Collect platform chassis.
        :param chassis: The chassis object
        :return:
        """
        self._chassis = chassis

    def get_chassis(self):
        """
        Retrieves platform chassis object
        :return: A platform chassis object.
        """
        return self._chassis
