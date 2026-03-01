// LuckyDucky - Processing Sketch for Arduino Serial Reading
// This reads water level from Arduino and writes it to water_level.json
// Flask will serve this JSON to the HTML dashboard
// Just run this in Processing IDE (sketch → run) alongside your Flask server

import processing.serial.*;

processing.serial.Serial myPort;
int waterLevel = 0;
String portName = "";
boolean connected = false;

void settings() {
  size(500, 200);
}

void setup() {
  frameRate(2);  // Check serial twice per second
  
  // Auto-detect Arduino on available COM ports
  String[] ports = Serial.list();
  println("=== Scanning for Arduino ===");
  for (int i = 0; i < ports.length; i++) {
    println("  [" + i + "] " + ports[i]);
  }
  
  // Try to find and connect to Arduino (usually the last COM port added)
  if (ports.length > 0) {
    // Try most recent ports first (Arduino often shows up as highest number)
    for (int i = ports.length - 1; i >= 0; i--) {
      try {
        println("\nTrying port: " + ports[i]);
        myPort = new Serial(this, ports[i], 9600);
        myPort.bufferUntil('\n');
        portName = ports[i];
        connected = true;
        println("✓ Successfully connected to " + ports[i]);
        break;
      } catch (Exception e) {
        println("✗ Failed on " + ports[i] + ": " + e.getMessage());
      }
    }
  }
  
  if (!connected) {
    println("\nERROR: Could not open any serial port!");
    println("Make sure your Arduino is connected and check Device Manager for the COM port.");
  }
}

void draw() {
  // Draw status window
  background(200, 220, 255);
  fill(0);
  textSize(16);
  
  text("LuckyDucky - Arduino to JSON", 20, 30);
  textSize(12);
  
  if (connected) {
    fill(0, 150, 0);
    text("Status: ✓ Connected to " + portName, 20, 60);
    fill(0);
    text("Water Level: " + waterLevel + " cm", 20, 85);
    text("Data saved to: water_level.json", 20, 110);
    text("(Flask server reads this and serves to /water-level)", 20, 130);
  } else {
    fill(200, 0, 0);
    text("Status: ✗ Not connected", 20, 60);
    fill(100);
    text("Waiting for Arduino on serial port...", 20, 85);
    text("(Restart this sketch if you just plugged in the board)", 20, 110);
  }
  
  // Save water level to JSON every frame so Flask can read it
  saveWaterLevelJSON();
}

void serialEvent(Serial p) {
  String inString = trim(p.readStringUntil('\n'));
  
  if (inString != null && inString.length() > 0) {
    // Parse "Water Level: 350" from Arduino
    if (inString.contains("Water Level:") || inString.contains("Water Level")) {
      try {
        String[] parts = split(inString, ":");
        if (parts.length > 1) {
          waterLevel = Integer.parseInt(trim(parts[1]));
        }
      } catch (Exception e) {
        // silently skip parse errors
      }
    }
  }
}

void saveWaterLevelJSON() {
  // Write current water level to JSON file so Flask can read it
  String json = "{\"water_level\": " + waterLevel + ", \"timestamp\": \"" + nf(hour(), 2) + ":" + nf(minute(), 2) + ":" + nf(second(), 2) + "\"}";
  
  try {
    PrintWriter writer = new PrintWriter("water_level.json", "UTF-8");
    writer.println(json);
    writer.close();
  } catch (Exception e) {
    // If we can't write, skip silently
  }
}

