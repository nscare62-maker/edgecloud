import React, { useState, useEffect } from 'react';
import { Radio, Wifi, Code, Send, CheckCircle2, Cpu, Copy, Check, AlertCircle, HelpCircle, Activity } from 'lucide-react';
import { sendDirectHardwareSample } from '../services/api';

export const HardwareConnector: React.FC = () => {
  const [copied, setCopied] = useState(false);
  const [customTemp, setCustomTemp] = useState('27.4');
  const [customHum, setCustomHum] = useState('49.1');
  const [customPress, setCustomPress] = useState('101.4');
  const [customVib, setCustomVib] = useState('0.29');
  const [deviceId, setDeviceId] = useState('esp32-factory-node-01');
  const [sendSuccess, setSendSuccess] = useState(false);
  const [hardwareInfo, setHardwareInfo] = useState<{
    is_connected: boolean;
    device_id: string | null;
    last_seen: number | null;
    seconds_ago: number | null;
    packet_count: number;
  }>({
    is_connected: false,
    device_id: null,
    last_seen: null,
    seconds_ago: null,
    packet_count: 0,
  });

  // Poll hardware status every 2 seconds
  useEffect(() => {
    const fetchStatus = () => {
      fetch('/api/hardware/status')
        .then((res) => res.json())
        .then((data) => setHardwareInfo(data))
        .catch(() => {});
    };
    fetchStatus();
    const timer = setInterval(fetchStatus, 2000);
    return () => clearInterval(timer);
  }, []);

  const sampleFirmwareSnippet = `#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>
#include <Adafruit_MPU6050.h>
#include <ArduinoJson.h>

const char* WIFI_SSID      = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD  = "YOUR_WIFI_PASSWORD";
const char* GATEWAY_URL    = "http://192.168.1.100:8000/api/telemetry"; // Use https:// on cloud
const char* DEVICE_ID      = "esp32-factory-node-01";
const char* DEVICE_API_KEY = ""; // Set to VORTEX_DEVICE_KEY when auth enabled

#define PIN_LED 2 // Onboard LED flashes on packet TX

void loop() {
  // Read physical sensors & send JSON
  HTTPClient http;
  http.begin(GATEWAY_URL);
  http.addHeader("Content-Type", "application/json");
  if (strlen(DEVICE_API_KEY) > 0) http.addHeader("X-Device-Key", DEVICE_API_KEY);
  int code = http.POST(payload);
  if (code == 200) {
    digitalWrite(PIN_LED, LOW); delay(40); digitalWrite(PIN_LED, HIGH);
    Serial.println("[TX OK] Sent packet -> HTTP 200");
  }
  http.end();
}`;

  const copyCode = () => {
    navigator.clipboard.writeText(sampleFirmwareSnippet);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleManualSend = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await sendDirectHardwareSample({
        device_id: deviceId,
        temperature: parseFloat(customTemp),
        humidity: parseFloat(customHum),
        pressure: parseFloat(customPress),
        vibration: parseFloat(customVib),
      });
      setSendSuccess(true);
      setTimeout(() => setSendSuccess(false), 2500);
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-6">
      {/* 1. Live Hardware Verification Banner */}
      <div className={`p-5 rounded-lg border shadow-2xs transition-all ${
        hardwareInfo.is_connected
          ? 'bg-emerald-50/70 border-emerald-300'
          : 'bg-white border-stone-200'
      }`}>
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex items-center space-x-3">
            <div className={`p-2.5 rounded-lg ${
              hardwareInfo.is_connected ? 'bg-emerald-600 text-white radar-live' : 'bg-stone-100 text-stone-500'
            }`}>
              <Radio className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h3 className="text-sm font-bold text-stone-900 tracking-tight">
                  {hardwareInfo.is_connected
                    ? 'PHYSICAL HARDWARE LINK: CONNECTED & STREAMING'
                    : 'HARDWARE LINK STATUS: STANDBY / WAITING FOR PACKET'}
                </h3>
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold font-mono ${
                  hardwareInfo.is_connected
                    ? 'bg-emerald-200 text-emerald-900'
                    : 'bg-stone-200 text-stone-700'
                }`}>
                  {hardwareInfo.is_connected ? 'LIVE HARDWARE' : 'SOFTWARE SIMULATOR'}
                </span>
              </div>
              <p className="text-xs text-stone-500 mt-0.5">
                {hardwareInfo.is_connected
                  ? `Active Microcontroller: ${hardwareInfo.device_id} • Total Packets: ${hardwareInfo.packet_count} • Last Heartbeat: ${hardwareInfo.seconds_ago}s ago`
                  : 'Currently receiving synthetic industrial telemetry. Connect an ESP32 to switch automatically to physical hardware stream.'}
              </p>
            </div>
          </div>

          <div className="text-right text-xs font-mono">
            {hardwareInfo.is_connected ? (
              <span className="text-emerald-700 font-bold flex items-center space-x-1.5 justify-end">
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 radar-live" />
                <span>HTTP 200 OK (2.0 Hz)</span>
              </span>
            ) : (
              <span className="text-stone-500">Listening on :8000/api/telemetry</span>
            )}
          </div>
        </div>
      </div>

      {/* 2. Three Easy Verification Checks Guide */}
      <div className="bg-white rounded-lg border border-stone-200 p-6 shadow-2xs">
        <h3 className="text-xs font-bold text-stone-900 tracking-wider uppercase font-mono mb-3 flex items-center space-x-2">
          <HelpCircle className="w-4 h-4 text-stone-600" />
          <span>How to Know If Your Hardware Is Connected (3 Instant Checks)</span>
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 rounded-lg border border-stone-200 bg-stone-50/50">
            <div className="flex items-center space-x-2 mb-1.5">
              <span className="w-5 h-5 rounded-full bg-stone-900 text-white font-mono text-xs flex items-center justify-center font-bold">1</span>
              <span className="text-xs font-bold text-stone-800">Check Onboard LED</span>
            </div>
            <p className="text-[11px] text-stone-600 leading-relaxed">
              When your ESP32 is powered and connected to WiFi, the onboard blue status LED (GPIO 2) stays ON and blinks briefly every 500ms as each packet transmits.
            </p>
          </div>

          <div className="p-4 rounded-lg border border-stone-200 bg-stone-50/50">
            <div className="flex items-center space-x-2 mb-1.5">
              <span className="w-5 h-5 rounded-full bg-stone-900 text-white font-mono text-xs flex items-center justify-center font-bold">2</span>
              <span className="text-xs font-bold text-stone-800">Serial Monitor Output</span>
            </div>
            <p className="text-[11px] text-stone-600 leading-relaxed">
              Open Serial Monitor at 115200 baud in Arduino IDE. You will see: <br />
              <code className="text-stone-900 text-[10px] font-mono">{"[TX OK] Sent packet -> HTTP 200"}</code>
            </p>
          </div>

          <div className="p-4 rounded-lg border border-stone-200 bg-stone-50/50">
            <div className="flex items-center space-x-2 mb-1.5">
              <span className="w-5 h-5 rounded-full bg-stone-900 text-white font-mono text-xs flex items-center justify-center font-bold">3</span>
              <span className="text-xs font-bold text-stone-800">Live Dashboard Indicator</span>
            </div>
            <p className="text-[11px] text-stone-600 leading-relaxed">
              The banner above automatically turns emerald green with the device ID (<code className="text-stone-900 font-mono">esp32-factory-node-01</code>). If you blow on the sensor, the dashboard gauge responds live!
            </p>
          </div>
        </div>
      </div>

      {/* 3. Manual Injection Test & Arduino Firmware Preview */}
      <div className="bg-white rounded-lg border border-stone-200 p-6 shadow-2xs">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Left: Manual Hardware Injection Simulator Form */}
          <div className="p-5 rounded-lg border border-stone-200 bg-stone-50/50">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-xs font-bold text-stone-900 flex items-center space-x-2">
                <Cpu className="w-4 h-4 text-stone-700" />
                <span>Simulate / Test Hardware Packet Manually</span>
              </h3>
              {sendSuccess && (
                <span className="flex items-center space-x-1 text-[11px] font-mono text-emerald-700 font-bold bg-emerald-100 px-2 py-0.5 rounded">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                  <span>Transmitted HTTP 200!</span>
                </span>
              )}
            </div>

            <form onSubmit={handleManualSend} className="space-y-3 font-mono text-xs">
              <div>
                <label className="block text-stone-500 text-[11px] mb-1">DEVICE ID</label>
                <input
                  type="text"
                  value={deviceId}
                  onChange={(e) => setDeviceId(e.target.value)}
                  className="w-full px-3 py-1.5 rounded border border-stone-300 bg-white text-stone-900 focus:outline-none focus:border-stone-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-stone-500 text-[11px] mb-1">TEMPERATURE (°C)</label>
                  <input
                    type="number"
                    step="0.1"
                    value={customTemp}
                    onChange={(e) => setCustomTemp(e.target.value)}
                    className="w-full px-3 py-1.5 rounded border border-stone-300 bg-white text-stone-900 focus:outline-none focus:border-stone-500"
                  />
                </div>
                <div>
                  <label className="block text-stone-500 text-[11px] mb-1">HUMIDITY (%)</label>
                  <input
                    type="number"
                    step="0.1"
                    value={customHum}
                    onChange={(e) => setCustomHum(e.target.value)}
                    className="w-full px-3 py-1.5 rounded border border-stone-300 bg-white text-stone-900 focus:outline-none focus:border-stone-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-stone-500 text-[11px] mb-1">PRESSURE (kPa)</label>
                  <input
                    type="number"
                    step="0.1"
                    value={customPress}
                    onChange={(e) => setCustomPress(e.target.value)}
                    className="w-full px-3 py-1.5 rounded border border-stone-300 bg-white text-stone-900 focus:outline-none focus:border-stone-500"
                  />
                </div>
                <div>
                  <label className="block text-stone-500 text-[11px] mb-1">VIBRATION RMS (g)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={customVib}
                    onChange={(e) => setCustomVib(e.target.value)}
                    className="w-full px-3 py-1.5 rounded border border-stone-300 bg-white text-stone-900 focus:outline-none focus:border-stone-500"
                  />
                </div>
              </div>

              <button
                type="submit"
                className="w-full mt-2 py-2 rounded bg-stone-900 hover:bg-black text-white font-sans font-semibold text-xs flex items-center justify-center space-x-2 transition cursor-pointer shadow-xs"
              >
                <Send className="w-3.5 h-3.5" />
                <span>Transmit Hardware Packet</span>
              </button>
            </form>
          </div>

          {/* Right: Arduino C++ Firmware Code Preview */}
          <div className="p-5 rounded-lg border border-stone-200 bg-stone-900 text-stone-100 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center space-x-2">
                  <Code className="w-4 h-4 text-emerald-400" />
                  <span className="text-xs font-mono font-bold text-stone-200">
                    ESP32 Firmware Location
                  </span>
                </div>
                <button
                  onClick={copyCode}
                  className="px-2.5 py-1 rounded bg-stone-800 hover:bg-stone-700 text-stone-300 text-[11px] font-mono flex items-center space-x-1 transition cursor-pointer"
                >
                  {copied ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                  <span>{copied ? 'Copied' : 'Copy'}</span>
                </button>
              </div>
              <p className="text-[11px] text-stone-400 mb-3">
                File located at: <code className="text-emerald-400">simulator/esp32_firmware.ino</code>
              </p>
              <pre className="text-[10px] font-mono bg-stone-950 p-3 rounded border border-stone-800 overflow-x-auto text-stone-300 max-h-52">
                {sampleFirmwareSnippet}
              </pre>
            </div>

            <div className="text-[11px] text-stone-400 font-mono mt-3 pt-3 border-t border-stone-800 flex items-center justify-between">
              <span>Endpoint: POST /api/telemetry</span>
              <span className="text-emerald-400">JSON 256 bytes payload</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
