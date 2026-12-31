#include <Arduino.h>
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SH110X.h>
#include <Fonts/FreeMonoBold9pt7b.h>>
#include "digital_718pt7b.h"
#include "digital_714pt7b.h"
#include "specialElite_24.h"
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>



Adafruit_BME280 bme; // I2C

#define SCREEN_WIDTH 128  // OLED display width, in pixels
#define SCREEN_HEIGHT 128 // OLED display height, in pixels
#define OLED_RESET -1     // can set an oled reset pin if desired
#define OLED_VCCpin D2  //to prevent current loss during sleep will provide power with GPIO
#define TouchPin D1  //capacitive touch on D0 (GPIO 2). Deep sleep wake only works on GPIO 0-5 (D0-D3)
#define SEALEVELPRESSURE_HPA (1013.25)




Adafruit_SH1107 display = Adafruit_SH1107(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET, 1000000, 100000);

ulong readingInterval=1000; // 1 second
ulong lastReading=millis();

ulong lastSleep=millis();
ulong sleepInterval=120000;


struct BME_readings{
  float tempF, Humid, Press;
};

BME_readings BME_Data;

//--------------------------------------------------------
BME_readings readSensor()
{
  BME_readings NewReading;
  NewReading.Humid=bme.readHumidity();
  NewReading.tempF=bme.readTemperature()*9/5+32;
  NewReading.Press=bme.readPressure();

  NewReading.Press=(NewReading.Press/100)* 0.02953; //convert to inches of mercury; 


  return(NewReading);

}
//--------------------------------------------------------
void update_display()
{
  display.clearDisplay();
 //display.drawRoundRect(0,0,128,128,3,SH110X_WHITE);
  //display.drawRoundRect(1,1,126,126,3,SH110X_WHITE);

  display.setFont(&FreeMonoBold9pt7b);
  display.setCursor(0,35);
  display.print("TMP:");
  display.setCursor(0,85);
  display.print("HUM:");
  display.setFont(&SpecialElite_Regular24pt7b);
  display.setCursor(5,50);
  display.printf("   %.0f\n",BME_Data.tempF);
  display.setCursor(18,95);
  display.printf("  %.0f",BME_Data.Humid);
  display.drawCircle(104,14,5,SH110X_WHITE);
  display.drawCircle(104,14,4,SH110X_WHITE);


  display.drawCircle(110,70,5,SH110X_WHITE);
  display.drawCircle(110,70,4,SH110X_WHITE);
  display.drawCircle(122,90,5,SH110X_WHITE);
  display.drawCircle(122,90,4,SH110X_WHITE);
  display.drawLine(108,85,124,70,SH110X_WHITE);

  display.display();


}


//--------------------------------------------------------


void setup() {
  Serial.begin(115200);

  pinMode(TouchPin, INPUT_PULLDOWN);   // must be an input before deep sleep, or it can't wake the chip
  pinMode(OLED_VCCpin, OUTPUT);
  digitalWrite(OLED_VCCpin, HIGH);  //power up the oled and BME chips
  delay(200);   // wait before initializing display


  Serial.println("We are in business!");

  Wire.begin(D4,D5);
  display.begin(0x3C, true); // Address 0x3D default
  display.setContrast (0); // dim display---max dimming

  // Rotation only affects things drawn AFTER this call.
  // 0 = 0, 1 = 90, 2 = 180, 3 = 270 degrees
  display.setRotation(1);
  display.clearDisplay(); // remove the splash logo drawn by begin()

  //display.setTextSize(2);
  display.setFont(&FreeMonoBold9pt7b);
  display.setTextColor(SH110X_WHITE);

  display.display(); // push the buffer to the screen


//-------------------------------------
//            I2C Scanner
Serial.println(F("BME280 test"));

    // I2C scan: list every device that answers on the bus
    for (uint8_t a = 1; a < 127; a++) {
      Wire.beginTransmission(a);
      if (Wire.endTransmission() == 0) Serial.printf("Found device at 0x%02X\n", a);
    }
    Serial.println("Scan done");

    if (! bme.begin(0x76, &Wire)) {
        Serial.println("Could not find a valid BME280 sensor, check wiring!");
        Serial.printf("Sensor ID: 0x%02X (0x60 = BME280, 0x58 = BMP280)\n", (unsigned)bme.sensorID());
        while (1);
    }

    Serial.println("-- Default Test --");
    Serial.println("normal mode, 16x oversampling for all, filter off,");
    Serial.println("0.5ms standby period");
    
  

}

void loop() {

if(digitalRead(TouchPin) == HIGH) lastSleep=millis();  //touching restarts the awake timer

if(millis()-lastSleep < sleepInterval)  //if awake for less than the sleep interval check temps
{

  if(millis()-lastReading>readingInterval)
  {
    BME_Data=readSensor();
    Serial.println(BME_Data.tempF);

    lastReading=millis();

    update_display();

  }

  //Serial.println(digitalRead(TouchPin));

}
else
{
  Serial.println("Going to Sleep.......");

  bme.setSampling(Adafruit_BME280::MODE_SLEEP);   // otherwise it keeps measuring; bme.begin() restarts it on wake
  display.oled_command(SH110X_DISPLAYOFF);   // otherwise the OLED stays lit
  
  Wire.end();

  //setting SDA/SCL to input stopping current from returning from the 
  //sensor and screen to the pin. Removes the voltage gradient. A transistor would elimate any
  //voltage going to the breakout boards by cutting VCC completely.

  pinMode(SDA, INPUT);
  pinMode(SCL,INPUT);
  digitalWrite(OLED_VCCpin, LOW);
  

  while (digitalRead(TouchPin) == HIGH) delay(10);   // wait for release, or it wakes instantly

  esp_deep_sleep_enable_gpio_wakeup(1ULL << TouchPin, ESP_GPIO_WAKEUP_GPIO_HIGH);
  esp_deep_sleep_start();



}

}