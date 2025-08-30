#include <Servo.h>

const int trigPin = 9;            // Pin for the ultrasonic trigger
const int echoPin = 8;            // Pin for the ultrasonic echo
const int greenLEDPin = 5;        // Pin for the green LED
const int redLEDPin = 6;          // Pin for the red LED (ADDED)
const int thresholdDistance = 20; // Distance threshold in cm (adjust this value based on your needs)

Servo gateServo;                  // Create a servo object for controlling the gate
const int servoPin = 7;           // Pin for the servo motor (typically connected to PWM pin)

void setup() {
  Serial.begin(9600);              // Start serial communication
  pinMode(trigPin, OUTPUT);        // Set trigPin as an output
  pinMode(echoPin, INPUT);         // Set echoPin as an input
  pinMode(greenLEDPin, OUTPUT);    // Set greenLEDPin as an output
  pinMode(redLEDPin, OUTPUT);      // Set redLEDPin as an output (ADDED)

  gateServo.attach(servoPin);      // Attach the servo motor to the correct pin
  gateServo.write(150);            // Ensure the gate starts in the "open" position (180 degrees)

  digitalWrite(greenLEDPin, LOW);  // Ensure LEDs are off initially
  digitalWrite(redLEDPin, LOW);    // (ADDED)
}

void slowMoveServo(int startPos, int endPos) {
  int stepDelay = 15;  // Time between each movement (adjust this for desired speed)
  int stepSize = (startPos < endPos) ? 1 : -1;  // Determine direction of movement

  for (int pos = startPos; pos != endPos; pos += stepSize) {
    gateServo.write(pos);   // Move the servo one step
    delay(stepDelay);       // Add a delay to slow down the movement
  }
}

void loop() {
  // Measure distance using the ultrasonic sensor
  long duration, distance;
  
  digitalWrite(trigPin, LOW);     // Ensure trigger is low
  delayMicroseconds(2);           // Short delay to ensure accurate readings
  digitalWrite(trigPin, HIGH);    // Send the trigger pulse
  delayMicroseconds(10);          // Keep the pulse high for 10 microseconds
  digitalWrite(trigPin, LOW);     // Turn off the trigger

  duration = pulseIn(echoPin, HIGH); // Read the duration of the pulse
  distance = duration * 0.034 / 2;   // Calculate the distance in cm

  // Check if the distance is less than or equal to the threshold
  if (distance > 0 && distance <= thresholdDistance) {
    // If an object is detected within the threshold distance, send a capture command to Python
    Serial.println("capture");

    // Wait for a response from Python
    while (!Serial.available()) {
      // Wait for response from Python
    }

    String response = Serial.readStringUntil('\n');
    response.trim(); // Remove any extra whitespace

    if (response == "valid") {
      // If license plate is verified, light up the green LED and open the gate gradually
      digitalWrite(redLEDPin, LOW);    // Ensure red is off (ADDED)
      digitalWrite(greenLEDPin, HIGH); // Turn on the green LED
      slowMoveServo(150, 90);          // Slowly move the servo to 90 degrees (closed position)
      
      delay(5000);  // Keep the LED and servo in this state for 5 seconds

      digitalWrite(greenLEDPin, LOW);  // Turn off the green LED after 5 seconds
      slowMoveServo(90, 150);          // Slowly move the servo back to the open position (180 degrees)
    } else {
      // If license plate is invalid, turn on red LED (denied access)
      digitalWrite(greenLEDPin, LOW);  // Ensure green is off (ADDED)
      digitalWrite(redLEDPin, HIGH);   // Turn on the red LED (ADDED)
      Serial.println("License plate is invalid. Access denied.");
      delay(5000);                     // Keep red LED on for 5 seconds (ADDED)
      digitalWrite(redLEDPin, LOW);    // Turn off the red LED (ADDED)
    }
  }

  delay(500);  // Short delay to avoid too frequent checks
}