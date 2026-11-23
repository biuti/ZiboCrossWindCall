"""
ZiboCrossWindCall
X-Plane plugin

Copyright (c) 2026, Antonio Golfari
All rights reserved.

This source code is licensed under the BSD-style license found in the
LICENSE file in the root directory of this source tree. 
"""

from datetime import datetime
from time import perf_counter
from pathlib import Path

try:
    from XPPython3 import xp
    from XPPython3.utils.datarefs import find_dataref
except ImportError:
    print('xp module not found')
    pass


# Version
__VERSION__ = 'v1.0'

# debug 
DEBUG = any(tag in __VERSION__.lower() for tag in ("alpha", "beta"))


def log(msg: str) -> None:
    xp.log(msg)

def debug(msg: str, tag: str = "DEBUG") -> None:
    if DEBUG:
        xp.log(f"[{tag}] {msg}")


# Plugin parameters required from XPPython3
plugin_name = 'ZiboCrossWindCall'
plugin_sig = 'xppython3.zibocrosswindcall'
plugin_desc = 'Simple Python script to get crosswind component called during approach'

# Other parameters
DEFAULT_SCHEDULE = 10  # positive numbers are seconds, 0 disabled, negative numbers are cycles
DEFAULT_DELTA_TIME = 30  # how often a message can repeat, seconds
SHORT_APPROACH_DELTA_TIME = 10 # how often a message can repeat in short final, seconds
MIN_COMPONENT = 6  # minimum crosswind component to trigger aural message
MIN_CROSSWIND_DELTA = 3  # minimum crosswind difference to make a new report

# Aural messages
RIGHT_MESSAGE = "from the right"
LEFT_MESSAGE = "from the left"

# Aircrafts
AIRCRAFTS = [
    ('Zibo', 'B737-800X'),
    ('LevelUp', 'LevelUp')
]

# widget parameters
try:
    FONT = xp.Font_Proportional
    FONT_WIDTH, FONT_HEIGHT, _ = xp.getFontDimensions(FONT) or (10, 10, 0)
except NameError:
    FONT_WIDTH, FONT_HEIGHT = 10, 10

LINE = FONT_HEIGHT + 4
WIDTH = 280
HEIGHT = 200
HEIGHT_MIN = 100
MARGIN = 10
HEADER = 12


def time_passed(event: float) -> bool:
    return perf_counter() - event > DEFAULT_DELTA_TIME * 60


class Dref:

    def __init__(self) -> None:
        self._crosswind_dref = find_dataref('laminar/B738/fms/cross_wind')  # in knots
        self._burning_fuel = find_dataref('sim/flightmodel2/engines/engine_is_burning_fuel')  # array(16): 0 off, 1 burning fuel
        self._thrust_set_dref = find_dataref('laminar/B738/engine/thrust12_leveler')  # 0.0 - 1.0 | 50% thrust ~ 0.2 
        self._gears_on_ground_dref = find_dataref('sim/flightmodel2/gear/on_ground')  # array[3]
        self._gear_handle_dref = find_dataref('laminar/B738/controls/gear_handle_down')  # 0.0 - 1.0 | 1.0 = down
        self._flaps_dref = find_dataref('laminar/B738/flt_ctrls/flap_lever')  # 0.0 - 1.0 | flap 15 = 0.625
        self._autopilot_dref = find_dataref('laminar/autopilot/ap_on')  # 0 or 1

    @property
    def crosswind_component(self) -> int | bool:
        """ current crosswind component in knots """
        try:
            return round(self._crosswind_dref.value)
        except SystemError as e:
            log(f"ERROR: {e}")
            return False

    @property
    def burning_fuel(self) -> list[int]:
        try:
            return self._burning_fuel.value
        except SystemError:
            return []

    @property
    def thrust_set(self) -> float:
        """ current thrust set """
        try:
            return round(self._thrust_set_dref.value, 2)
        except SystemError:
            return 0

    @property
    def on_ground(self) -> bool:
        """ gears on ground """
        try:
            return any(self._gears_on_ground_dref.value)
        except SystemError:
            return False

    @property
    def gears_down(self) -> bool:
        """ gear handle down """
        try:
            return self._gear_handle_dref.value == 1.0
        except SystemError:
            return False

    @property
    def flaps_set(self) -> float:
        """ flaps setting """
        try:
            return round(self._flaps_dref.value, 2)
        except SystemError:
            return False

    @property
    def autopilot_on(self) -> bool:
        """ autopilot status """
        try:
            return bool(self._autopilot_dref.value)
        except SystemError:
            return False

class PythonInterface:

    def __init__(self) -> None:
        self.plugin_name = f"{plugin_name} - {__VERSION__}"
        self.plugin_sig = plugin_sig
        self.plugin_desc = plugin_desc

        # folders init
        self.prefs = Path(xp.getPrefsPath()).parent

        # Dref init
        self.dref = False

        # app init
        self.latest_call_time = None
        # self.config_file = Path(self.prefs, 'ZiboCrossWindCall.prf')
        self.enabled: bool = True
        self.aircraft: str | None = None
        self.acf_path: str | None  = None
        self.min_crosswind: int = MIN_COMPONENT
        self.approach_component: int = 0
        self.departure_component: int = 0
        self.approach_last_time: float | None = None
        self.approach_last_crosswind: int = 0
        self.departure_start_time: float | None = None
        self.autopilot_disconnected: bool = False

        # widget
        self.settings_widget = None

    @property
    def aircraft_path(self) -> str:
        _, acf_path = xp.getNthAircraftModel(0)
        return acf_path

    @property
    def aircraft_detected(self) -> bool:
        self.check_aircraft()
        return bool(self.aircraft)

    @property
    def time_to_check(self) -> bool:
        return False if self.latest_call_time is None else time_passed(self.latest_call_time)

    @property
    def on_ground(self) -> bool:
        if self.dref:
            return self.dref.on_ground
        return False

    @property
    def flaps_set(self) -> float:
        if self.dref and self.dref.flaps_set:
            return self.dref.flaps_set
        return 0

    @property
    def gears_down(self) -> bool:
        if self.dref:
            return self.dref.gears_down
        return False

    @property
    def thrust_set(self) -> bool:
        if self.dref and any(self.dref.burning_fuel):
            return self.dref.thrust_set > 0.15
        return False

    @property
    def autopilot_on(self) -> bool:
        if self.dref:
            return self.dref.autopilot_on
        return False

    @property
    def crosswind(self) -> int:
        if self.dref and self.dref.crosswind_component:
            return self.dref.crosswind_component
        return 0

    @property
    def abs_crosswind(self) -> int:
        return abs(self.crosswind)

    @property
    def component_message(self) -> str:
        component = self.abs_crosswind
        if component < MIN_COMPONENT:
            debug(f"*** crosswing component: {component} - no message to say", "MESSAGE")
            return ''
        self.approach_last_crosswind = self.crosswind
        self.approach_last_time = perf_counter()
        if self.approach_last_crosswind < 0:
            d = RIGHT_MESSAGE
        else:
            d = LEFT_MESSAGE
        message = f'we have {component} knots {d}'
        debug(f"*** crosswing component: {component} - message: {message}", "MESSAGE")
        return message

    # ---- flight situation detections ----
    @property
    def is_approach(self) -> bool:
        """ detect approach phase:
            - in air
            - flaps extended >= 15
            - gears down
        """
        if not self.dref:
            return False
        # approach conditions
        # in air
        if self.on_ground:
            debug("aircraft on ground", "APP_DET")
            return False
        # flaps extended
        if self.flaps_set is False or self.flaps_set < 0.6:
            debug(f"flaps not extended enough: {self.flaps_set}", "APP_DET")
            return False
        # gears down
        if not self.gears_down:
            debug("gears not down", "APP_DET")
            return False
        return True

    @property
    def is_departure(self) -> bool:
        """ detect departure phase:
            - on ground
            - flap extended
            - thrust > 50%
        """
        if not self.dref:
            return False
        # on ground
        if not self.on_ground:
            debug("aircraft in air", "DEP_DET")
            return False
        # flaps extended
        if self.flaps_set is False or self.flaps_set < 0.1:
            debug(f"flaps not extended enough: {self.dref.flaps_set}", "DEP_DET")
            return False
        # thrust set
        if self.thrust_set is False or self.thrust_set < 0.2:
            debug(f"thrust not set for takeoff", "DEP_DET")
            return False
        return True

    def check_aircraft(self) -> None:
        _, acf_path = xp.getNthAircraftModel(0)

        if acf_path ==self.acf_path:
            return

        self.acf_path = acf_path
        aircraft = next((p[0] for p in AIRCRAFTS if p[1] in self.acf_path), None)

        if aircraft != self.aircraft:
            self.aircraft = aircraft
            self.dref = Dref() if aircraft is not None else None
            log('No useful aircraft detected' if aircraft is None else f'Aircraft detected: {aircraft}')

    def manage_approach_message(self) -> str:
        if not self.approach_last_time:
            # approach phase just began
            debug("*** Approach Phase detected", "APP")
            self.autopilot_disconnected = not self.autopilot_on
            return self.component_message
        elif not self.autopilot_on and not self.autopilot_disconnected:
            # AP disconnected
            debug("*** AP disconnected", "APP")
            self.autopilot_disconnected = True
            return self.component_message
        elif self.autopilot_disconnected and (self.approach_last_crosswind - self.crosswind >= MIN_CROSSWIND_DELTA) and (perf_counter() - self.approach_last_time > SHORT_APPROACH_DELTA_TIME):
            debug(f"*** Crosswind component changed more than {MIN_CROSSWIND_DELTA}", "APP")
            return self.component_message
        # if self.approach_last_time - perf_counter() < DEFAULT_DELTA_TIME:
        #     return ''
        return ''

    def manage_departure_message(self) -> str:
        return self.component_message

    def loopCallback(self, lastCall, elapsedTime, counter, refCon) -> int:
        """Loop Callback"""
        t = datetime.now()
        start = perf_counter()
        message = ""
        debug(f"Aircraft loaded: {self.aircraft_detected}", "LOOP_CB")
        if self.aircraft_detected and self.dref:
            debug(f"Aircraft detected: {self.aircraft}", "LOOP_CB")
            if self.is_approach:
                message = self.manage_approach_message()
            # elif self.is_departure:
            #     message = self.manage_departure_message()
            elif self.approach_last_time:
                # reset situation timers
                self.approach_last_time = None
                # self.departure_start_time = None

            if message:
                xp.speakString(message)

        debug(f" {t.strftime('%H:%M:%S')} - loopCallback() ended after {round(perf_counter() - start, 3)} sec | schedule = {DEFAULT_SCHEDULE} sec", "LOOP_CB")
        return DEFAULT_SCHEDULE

    def XPluginStart(self) -> tuple[str, str, str]:
        return self.plugin_name, self.plugin_sig, self.plugin_desc

    def XPluginEnable(self) -> int:
        # loopCallback
        self.loop = self.loopCallback
        self.loop_id = xp.createFlightLoop(self.loop, phase=1)
        log(f" - {datetime.now().strftime('%H:%M:%S')} Flightloop created, ID {self.loop_id}")
        xp.scheduleFlightLoop(self.loop_id, interval=DEFAULT_SCHEDULE)
        return 1

    def XPluginDisable(self) -> None:
        pass

    def XPluginStop(self) -> None:
        # Called once by X-Plane on quit (or when plugins are exiting as part of reload)
        xp.destroyFlightLoop(self.loop_id)
        log("settings saved, flightloop destroyed, exiting ...")
