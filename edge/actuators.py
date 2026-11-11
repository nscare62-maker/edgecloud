"""
Edge Gateway Physical Actuators & Safety Relays
Simulates real-world industrial actuators (emergency cutoffs, coolant pumps, dampers, sirens)
that trigger instantaneously at the edge node with zero cloud latency.
"""

import time
from typing import Dict, Any, List

class EdgeActuatorManager:
    def __init__(self):
        # Actuator States
        self.states = {
            "EMERGENCY_SHUTOFF_VALVE": {
                "active": False,
                "name": "Main Pneumatic Emergency Shutoff Valve",
                "triggered_by": None,
                "last_activated": None,
                "type": "SAFETY_INTERLOCK"
            },
            "AUX_COOLANT_PUMP": {
                "active": False,
                "name": "Auxiliary High-Flow Coolant Pump",
                "triggered_by": None,
                "last_activated": None,
                "type": "THERMAL_CONTROL"
            },
            "VIBRATION_DAMPER_RELAY": {
                "active": False,
                "name": "Magnetic Active Vibration Damper",
                "triggered_by": None,
                "last_activated": None,
                "type": "MECHANICAL_STABILIZER"
            },
            "AUDIBLE_SIREN_BEACON": {
                "active": False,
                "name": "High-Decibel Siren & Strobe Alarm Beacon",
                "triggered_by": None,
                "last_activated": None,
                "type": "ALARM_SIGNAL"
            }
        }
        self.action_log: List[Dict[str, Any]] = []

    def evaluate_and_trigger(self, tier1_result: Dict[str, Any], tier2_result: Dict[str, Any], sample: Dict[str, Any]) -> List[str]:
        """
        Evaluates safety logic and trips appropriate physical actuators locally.
        Runs entirely on the edge gateway with sub-millisecond response.
        """
        actions_taken = []
        now = time.time()
        temp = sample.get("temperature", 0.0)
        press = sample.get("pressure", 0.0)
        vib = sample.get("vibration", 0.0)

        # 1. Critical Tier 1 High Temp (>40°C) or Extreme Pressure (>125 kPa)
        if temp > 40.0 or press > 125.0:
            if not self.states["EMERGENCY_SHUTOFF_VALVE"]["active"]:
                self.states["EMERGENCY_SHUTOFF_VALVE"]["active"] = True
                self.states["EMERGENCY_SHUTOFF_VALVE"]["triggered_by"] = f"Tier 1 Breach: T={temp}°C, P={press}kPa"
                self.states["EMERGENCY_SHUTOFF_VALVE"]["last_activated"] = now
                actions_taken.append("EMERGENCY_SHUTOFF_TRIPPED")
                self._log_action("EMERGENCY_SHUTOFF_VALVE", "ACTIVATED", f"T={temp}°C, P={press}kPa")

        # 2. High Temperature Coolant Trigger (Temp > 35°C or Tier 1/2 thermal alerts)
        if temp > 35.0:
            if not self.states["AUX_COOLANT_PUMP"]["active"]:
                self.states["AUX_COOLANT_PUMP"]["active"] = True
                self.states["AUX_COOLANT_PUMP"]["triggered_by"] = f"Thermal Elevated: T={temp}°C"
                self.states["AUX_COOLANT_PUMP"]["last_activated"] = now
                actions_taken.append("COOLANT_PUMP_ENGAGED")
                self._log_action("AUX_COOLANT_PUMP", "ACTIVATED", f"T={temp}°C")
        elif temp < 30.0 and self.states["AUX_COOLANT_PUMP"]["active"]:
            # Auto-disengage coolant when temperature normalizes
            self.states["AUX_COOLANT_PUMP"]["active"] = False
            self.states["AUX_COOLANT_PUMP"]["triggered_by"] = None
            self._log_action("AUX_COOLANT_PUMP", "DEACTIVATED", f"Temperature normalized to {temp}°C")

        # 3. Vibration Damper (Tier 2 spike or vibration > 0.8g)
        if vib > 0.80 or (tier2_result.get("triggered") and "vibration" in str(tier2_result.get("violations", []))):
            if not self.states["VIBRATION_DAMPER_RELAY"]["active"]:
                self.states["VIBRATION_DAMPER_RELAY"]["active"] = True
                self.states["VIBRATION_DAMPER_RELAY"]["triggered_by"] = f"Vibration Surge: {vib}g"
                self.states["VIBRATION_DAMPER_RELAY"]["last_activated"] = now
                actions_taken.append("VIBRATION_DAMPER_ENGAGED")
                self._log_action("VIBRATION_DAMPER_RELAY", "ACTIVATED", f"Vibration={vib}g")
        elif vib < 0.40 and self.states["VIBRATION_DAMPER_RELAY"]["active"]:
            self.states["VIBRATION_DAMPER_RELAY"]["active"] = False
            self.states["VIBRATION_DAMPER_RELAY"]["triggered_by"] = None
            self._log_action("VIBRATION_DAMPER_RELAY", "DEACTIVATED", f"Vibration normalized to {vib}g")

        # 4. Siren & Strobe Alarm Beacon on any Tier 1 condition
        if tier1_result.get("triggered"):
            if not self.states["AUDIBLE_SIREN_BEACON"]["active"]:
                self.states["AUDIBLE_SIREN_BEACON"]["active"] = True
                self.states["AUDIBLE_SIREN_BEACON"]["triggered_by"] = "Tier 1 Safety Alert Active"
                self.states["AUDIBLE_SIREN_BEACON"]["last_activated"] = now
                actions_taken.append("SIREN_ALARM_ACTIVATED")
                self._log_action("AUDIBLE_SIREN_BEACON", "ACTIVATED", "Tier 1 Safety Alert")
        elif not tier1_result.get("triggered") and self.states["AUDIBLE_SIREN_BEACON"]["active"]:
            self.states["AUDIBLE_SIREN_BEACON"]["active"] = False
            self.states["AUDIBLE_SIREN_BEACON"]["triggered_by"] = None
            self._log_action("AUDIBLE_SIREN_BEACON", "DEACTIVATED", "Alert resolved")

        return actions_taken

    def reset_emergency_shutoff(self):
        """Operator manual reset of the emergency shutoff valve."""
        self.states["EMERGENCY_SHUTOFF_VALVE"]["active"] = False
        self.states["EMERGENCY_SHUTOFF_VALVE"]["triggered_by"] = None
        self._log_action("EMERGENCY_SHUTOFF_VALVE", "MANUAL_RESET", "Operator cleared latch")

    def _log_action(self, actuator_id: str, event: str, reason: str):
        self.action_log.append({
            "timestamp": time.time(),
            "actuator": actuator_id,
            "event": event,
            "reason": reason
        })
        if len(self.action_log) > 200:
            self.action_log.pop(0)

    def get_status(self) -> Dict[str, Any]:
        """Returns snapshot of all actuator states and recent trip logs."""
        return {
            "actuators": self.states,
            "recent_actions": self.action_log[-10:]
        }

