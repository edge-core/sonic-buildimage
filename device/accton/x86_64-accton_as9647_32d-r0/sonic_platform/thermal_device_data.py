DEVICE_DATA = {
    # Threshold definitions:
    # The `thresholds` is a list of lists.
    #   - Each element in the outer list corresponds to a sensor (by index).
    #   - Each inner list contains threshold pairs for different cooling levels.
    #     There are five threshold pairs per sensor. Each threshold pair is a string
    #     containing two values separated by a colon. The first value represents
    #     the low threshold, and the second represents the high threshold.
    #     When any sensor exceeds its high threshold, the cooling level for that
    #     sensor is increased. When the temperature falls below the low threshold,
    #     the cooling level for that sensor is decreased. Based on this logic,
    #     the cooling level for each sensor can range from 0 to 5.
    #
    # Notes:
    #   - The index order of `thresholds` must align with the sensor instances
    #     defined in `thermal.py`.
    #   - A threshold value of 'NA' indicates that the sensor is non-recoverable.
    #   - The values of the sensors used for thermal control follow
    #     "Xsight X2 QSFP system_thermal threshold and fan speed
    #     algorithm_20260504.xlsx" (attached to the AS9647-32D HW Programming
    #     Guide V02), sheet "Algorithm for 4 fan speeds", shown below.
    #     `thresholds` and `xcvr_thresholds` hold the values in use. Update this
    #     table together with them.
    #
    #     Temperature threshold (C)
    #     Tsensor                          idx  Te T0 Ta Tb Tn Tm Tr Tc Ts
    #     1 Top front LM75 0x4A (U45)        2  11 23 30 35 38 47 48 51 56
    #     2 Top front LM75 0x49 (U44)        1  26 32 42 45 48 55 58 61 66
    #     3 Bottom front LM75 0x4B (U149)    3  22 30 39 42 45 52 55 58 63
    #     4 X2 chip core 0/1/2            8~10  47 50 61 62 65 73 76 79 84
    #     5 All QSFP modules              (*1)  36 39 51 53 56 62 67 70 75
    #     6 CPU core 0/1/2/3                11  35 35 48 49 52 58 63 66 71
    #     7 DDR4 module 0/1               (*2)  27 32 42 44 47 54 57 60 65
    #     Expected ambient temperature           0  5 20 25 30 35 42 45 50
    #
    #     (*1) `xcvr_thresholds`, using the highest module temperature.
    #     (*2) Not implemented. There is no DDR4 temperature sensor.
    #     Each pair is "low:high" as Te:T0, Ta:Tb, Tn:Tm, Tr:Tc and NA:Ts.
    #     The sensors not in the table (index 0, 4~7) are not used for
    #     thermal control.
    'thresholds': [
        ["00:00", "00:00", "00:00", "65:70", "NA:80"],     #  0: PCB VDD_Core
        ["26:32", "42:45", "48:55", "58:61", "NA:66"],     #  1: PCB FP Hotspot
        ["11:23", "30:35", "38:47", "48:51", "NA:56"],     #  2: PCB Top Front
        ["22:30", "39:42", "45:52", "55:58", "NA:63"],     #  3: PCB Bottom Front
        ["00:00", "00:00", "00:00", "65:70", "NA:80"],     #  4: PCB Bottom Rear
        ["00:00", "00:00", "00:00", "65:70", "NA:80"],     #  5: PCB OCXO
        ["00:00", "00:00", "00:00", "65:70", "NA:80"],     #  6: PCB ASIC
        ["00:00", "00:00", "00:00", "65:70", "NA:80"],     #  7: PCB Top Rear
        ["47:50", "61:62", "65:73", "76:79", "NA:84"],     #  8: ASIC Temp 1
        ["47:50", "61:62", "65:73", "76:79", "NA:84"],     #  9: ASIC Temp 2
        ["47:50", "61:62", "65:73", "76:79", "NA:84"],     # 10: ASIC Temp 3
        ["35:35", "48:49", "52:58", "63:66", "NA:71"]      # 11: CPU Temp
    ],
    # Threshold pairs of the XCVR modules (xlsx Tsensor 5 "All QSFP modules").
    # The format is the same as `thresholds`. All the modules share these
    # fixed values, and the highest temperature among the modules is used.
    # The thresholds in the module EEPROM (DOM) are not used.
    'xcvr_thresholds': ["36:39", "51:53", "56:62", "67:70", "NA:75"],
    # List of fan speeds, where each index corresponds to a cooling level index
    'fan_speed': [
        "38", "60", "80", "100", "100", "100" # RPM percentage
    ]
}

