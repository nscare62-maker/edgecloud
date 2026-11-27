#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>
#include <Adafruit_MPU6050.h>
#include <ArduinoJson.h>

// ------------------- NETWORK CONFIGURATION -------------------
const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// IP Address / HTTPS endpoint of the server running this platform
const char* GATEWAY_URL    = "http://192.168.1.100:8000/api/telemetry"; // Use https:// + WiFiClientSecure for cloud deployments
const char* DEVICE_ID      = "esp32-factory-node-01";
const char* DEVICE_API_KEY = ""; // Set to VORTEX_DEVICE_KEY / VORTEX_API_KEY when server auth is enabled

// ------------------- PIN ASSIGNMENTS -------------------
#define PIN_LED           2   // Onboard Blue Status LED (Blinks on telemetry transmission)
#define PIN_RELAY_VALVE   25
#define PIN_RELAY_COOLANT 26
#define PIN_RELAY_DAMPER  27
#define PIN_RELAY_SIREN   33

// Sensor Objects
Adafruit_BME280 bme;
Adafruit_MPU6050 mpu;

unsigned long lastSampleTime = 0;
const unsigned long SAMPLE_INTERVAL_MS = 500; // 2.0 Hz sampling
unsigned long tickCount = 0;

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.println("\n[VORTEX-EDGE] Booting Industrial ESP32 Node...");

  // Initialize Status LED
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);

  // Initialize Relay GPIOs (Normally OFF)
  pinMode(PIN_RELAY_VALVE, OUTPUT);
  pinMode(PIN_RELAY_COOLANT, OUTPUT);
  pinMode(PIN_RELAY_DAMPER, OUTPUT);
  pinMode(PIN_RELAY_SIREN, OUTPUT);
  digitalWrite(PIN_RELAY_VALVE, HIGH); // Active LOW relay boards
  digitalWrite(PIN_RELAY_COOLANT, HIGH);
  digitalWrite(PIN_RELAY_DAMPER, HIGH);
  digitalWrite(PIN_RELAY_SIREN, HIGH);

  // Initialize I2C (SDA=21, SCL=22)
  Wire.begin(21, 22);

  // Initialize BME280
  if (!bme.begin(0x76, &Wire) && !bme.begin(0x77, &Wire)) {
    Serial.println("[ERROR] BME280 not found! Check wiring at GPIO 21/22.");
  } else {
    Serial.println("[OK] BME280 initialized (Temp, Hum, Pressure).");
  }

  // Initialize MPU6050
  if (!mpu.begin(0x68, &Wire)) {
    Serial.println("[ERROR] MPU6050 not found! Check wiring at GPIO 21/22.");
  } else {
    Serial.println("[OK] MPU6050 initialized (Vibration Accelerometer).");
    mpu.setAccelerometerRange(MPU6050_RANGE_4_G);
    mpu.setFilterBandwidth(MPU6050_BAND_44_HZ);
  }

  // Connect to WiFi
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("[WIFI] Connecting");
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 25) {
    delay(400);
    Serial.print(".");
    attempts++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    digitalWrite(PIN_LED, HIGH); // Solid ON when connected
    Serial.printf("\n[WIFI] Connected! Node IP: %s\n", WiFi.localIP().toString().c_str());
  } else {
    Serial.println("\n[WIFI] Warning: Offline. Edge gateway will buffer locally.");
  }
}

// Compute 3-axis RMS vibration in g
float readVibrationRMS() {
  sensors_event_t a, g, temp;
  mpu.getEvent(&a, &g, &temp);
  
  // Acceleration in m/s^2 converted to g (1g = 9.80665 m/s^2)
  float ax_g = a.acceleration.x / 9.80665;
  float ay_g = a.acceleration.y / 9.80665;
  float az_g = (a.acceleration.z / 9.80665) - 1.0; // Subtract static 1g gravity

  float rms = sqrt((ax_g * ax_g + ay_g * ay_g + az_g * az_g) / 3.0);
  return max(0.01f, rms);
}

void loop() {
  unsigned long now = millis();
  if (now - lastSampleTime >= SAMPLE_INTERVAL_MS) {
    lastSampleTime = now;
    tickCount++;

    // Read Physical Sensors
    float temperature = bme.readTemperature();       // °C
    float humidity    = bme.readHumidity();          // %RH
    float pressure    = bme.readPressure() / 1000.0; // Pa to kPa
    float vibration   = readVibrationRMS();          // g RMS

    // Fallbacks if sensor disconnected
    if (isnan(temperature)) temperature = 26.5;
    if (isnan(humidity)) humidity = 48.0;
    if (isnan(pressure)) pressure = 101.3;

    // Construct Telemetry JSON Payload
    StaticJsonDocument<256> doc;
    doc["device_id"]   = DEVICE_ID;
    doc["timestamp"]   = (double)now / 1000.0;
    doc["tick"]        = tickCount;
    doc["temperature"] = round(temperature * 100.0) / 100.0;
    doc["humidity"]    = round(humidity * 100.0) / 100.0;
    doc["pressure"]    = round(pressure * 100.0) / 100.0;
    doc["vibration"]   = round(vibration * 1000.0) / 1000.0;
    doc["battery"]     = 99.2;
    doc["firmware"]    = "v1.4.0";

    String jsonString;
    serializeJson(doc, jsonString);

    // Transmit to Edge Gateway / Cloud Backend
    if (WiFi.status() == WL_CONNECTED) {
      HTTPClient http;
      http.begin(GATEWAY_URL);
      http.addHeader("Content-Type", "application/json");
      if (strlen(DEVICE_API_KEY) > 0) {
        http.addHeader("X-Device-Key", DEVICE_API_KEY);
      }

      int httpCode = http.POST(jsonString);
      if (httpCode == 200) {
        // Heartbeat flash onboard LED
        digitalWrite(PIN_LED, LOW);
        delay(40);
        digitalWrite(PIN_LED, HIGH);

        Serial.printf("[TX OK] Sent packet #%lu | Temp: %.1f°C | Hum: %.1f%% | Press: %.1fkPa | Vib: %.3fg -> HTTP 200\n",
                      tickCount, temperature, humidity, pressure, vibration);

        String response = http.getString();
        
        // Parse Edge Response to drive Physical Relays directly
        StaticJsonDocument<512> respDoc;
        deserializeJson(respDoc, response);
        bool t1 = respDoc["record"]["tier1"]["triggered"];
        
        if (t1) {
          digitalWrite(PIN_RELAY_VALVE, LOW); // Trip Emergency Cutoff Valve
          digitalWrite(PIN_RELAY_SIREN, LOW); // Sound Audible Siren
          Serial.println("  [!] TIER 1 SAFETY BREACH DETECTED: Emergency valve latched!");
        } else {
          digitalWrite(PIN_RELAY_SIREN, HIGH);
        }
      } else {
        Serial.printf("[TX FAIL] Error sending packet #%lu -> HTTP %d\n", tickCount, httpCode);
      }
      http.end();
    } else {
      Serial.println("[WIFI OFFLINE] Network lost. Waiting for connection...");
    }
  }
}
