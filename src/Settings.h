#ifndef SETTINGS_H
#define SETTINGS_H

#include <Arduino.h>
#include <Preferences.h>

// Number of calibration points
const int NUM_CALIBRATION_POINTS = 10;

// Structure to hold a calibration point
typedef struct {
    float voltage;
    float pressure;
} CalibrationPoint;

class Settings {
private:
    Preferences preferences;
    bool initialized;
    
    // Default values
    static constexpr float DEFAULT_BACKFLUSH_THRESHOLD = 2.0f;
    static constexpr unsigned int DEFAULT_BACKFLUSH_DURATION = 30;
    static constexpr unsigned int DEFAULT_PUMP_OFF_TIME = 5;
    static constexpr bool DEFAULT_BACKFLUSH_ENABLED = true;
    static constexpr float DEFAULT_SENSOR_MAX_PRESSURE = 4.0f;
    static constexpr unsigned int DEFAULT_DATA_RETENTION_DAYS = 7;
    static constexpr float DEFAULT_PRESSURE_CHANGE_THRESHOLD = 0.17f; // Default threshold for pressure change logging (bar)
    static constexpr unsigned int DEFAULT_PRESSURE_CHANGE_MAX_INTERVAL = 10; // Default max interval for pressure change logging (minutes)
    
    // Default calibration points (voltage, pressure)
    static const CalibrationPoint DEFAULT_CALIBRATION[NUM_CALIBRATION_POINTS];
    
    // Namespace and keys
    static constexpr const char* NAMESPACE = "poolfilter";
    static constexpr const char* KEY_THRESHOLD = "threshold";
    static constexpr const char* KEY_DURATION = "duration";
    static constexpr const char* KEY_PUMP_OFF_TIME = "pumpoff";
    static constexpr const char* KEY_BACKFLUSH_ENABLED = "bfenabled";
    static constexpr const char* KEY_SENSOR_MAX = "sensormax";
    static constexpr const char* KEY_RETENTION_DAYS = "retdays";
    static constexpr const char* KEY_PRESSURE_CHANGE_THRESHOLD = "pcthresh";
    static constexpr const char* KEY_PRESSURE_CHANGE_MAX_INTERVAL = "pcmaxinterval";
    static constexpr const char* KEY_CALIBRATION = "cal";
    
    void setDefaults();

public:
    // Current calibration table
    CalibrationPoint calibrationTable[NUM_CALIBRATION_POINTS];
    
    Settings();
    
    void begin();
    void reset();
    
    // Getters and setters
    float getBackflushThreshold();
    unsigned int getBackflushDuration();
    unsigned int getPumpOffTime();
    bool getBackflushEnabled();
    
    // Getters and setters
    float getSensorMaxPressure();
    unsigned int getDataRetentionDays();
    
    // Calibration methods
    const CalibrationPoint* getCalibrationTable() const { return calibrationTable; }
    bool setCalibrationPoint(int index, float voltage, float pressure);
    bool saveCalibration();
    bool loadCalibration();
    
    void setBackflushThreshold(float threshold);
    void setBackflushDuration(unsigned int duration);
    void setPumpOffTime(unsigned int minutes);
    void setBackflushEnabled(bool enabled);
    void setSensorMaxPressure(float maxPressure);
    void setDataRetentionDays(unsigned int days);
    
    // Pressure change threshold methods
    float getPressureChangeThreshold();
    void setPressureChangeThreshold(float threshold);
    unsigned int getPressureChangeMaxInterval();
    void setPressureChangeMaxInterval(unsigned int interval);
};

#endif // SETTINGS_H
