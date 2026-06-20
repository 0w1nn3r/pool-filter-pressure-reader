#include "PressureLogger.h"

const char* PressureLogger::LOG_FILE = "/pressure_history.json";
 
PressureLogger::PressureLogger(TimeManager& tm, Settings& settings) 
    : timeManager(tm), settings(&settings), initialized(false), lastRecordedPressure(0), lastSaveTime(0) {
}

void PressureLogger::begin() {
    Serial.print("[Memory] PressureLogger begin() start: ");
    Serial.print(ESP.getFreeHeap());
    Serial.println(" bytes free");
    
    // Initialize file system if not already initialized
    if (!LittleFS.begin()) {
        Serial.println("Failed to mount file system in PressureLogger");
        return;
    }
    
    Serial.print("[Memory] after LittleFS.begin(): ");
    Serial.print(ESP.getFreeHeap());
    Serial.println(" bytes free");
    
    // Load existing readings
    if (loadReadings()) {
        Serial.println("Pressure readings loaded successfully");
        Serial.print("Number of readings: ");
        Serial.println(readings.size());
        
        // If we have readings, set the last recorded pressure
        if (!readings.empty()) {
            lastRecordedPressure = readings.back().pressure;
        }
    } else {
        Serial.println("No pressure readings found or error loading readings");
        readings.clear();
    }
    
    Serial.print("[Memory] after loadReadings(): ");
    Serial.print(ESP.getFreeHeap());
    Serial.println(" bytes free");
    
    initialized = true;
    
    // Check space and trim if needed
    checkSpaceAndTrim();
    
    Serial.print("[Memory] PressureLogger begin() end: ");
    Serial.print(ESP.getFreeHeap());
    Serial.println(" bytes free");
}

bool PressureLogger::loadReadings() {
    Serial.print("[Memory] loadReadings() start: ");
    Serial.print(ESP.getFreeHeap());
    Serial.println(" bytes free");
    
    // Check if file exists
    if (!LittleFS.exists(LOG_FILE)) {
        return false;
    }
    
    File file = LittleFS.open(LOG_FILE, "r");
    if (!file) {
        Serial.println("Failed to open pressure log file for reading");
        return false;
    }

    // Check file size first (safety check)
    const size_t MAX_FILE_SIZE = 4096; // Reduced from 16KB to 4KB
    size_t fileSize = file.size();
    Serial.print("[Debug] Pressure log file size: ");
    Serial.print(fileSize);
    Serial.println(" bytes");
    
    if (fileSize > MAX_FILE_SIZE) {
        Serial.printf("Error: Log file too large (%d bytes > %d max), clearing file\n", fileSize, MAX_FILE_SIZE);
        file.close();
        clearReadings(); // Clear the oversized file
        return false;
    }
    
    Serial.print("[Memory] before buffer allocation: ");
    Serial.print(ESP.getFreeHeap());
    Serial.println(" bytes free");
    
    // Allocate much smaller buffer for reading
    const size_t capacity = (fileSize + 512 > 2048) ? 2048 : fileSize + 512; // Max 2KB buffer
    std::unique_ptr<char[]> buffer(new char[capacity]);
    
    Serial.print("[Memory] after buffer allocation: ");
    Serial.print(ESP.getFreeHeap());
    Serial.println(" bytes free");
    
    // Read file into buffer
    size_t bytesRead = file.readBytes(buffer.get(), capacity - 1);
    buffer[bytesRead] = '\0'; // Null-terminate the string
    file.close();
    
    if (bytesRead == 0) {
        Serial.println("Error: Failed to read from log file");
        return false;
    }
    
    Serial.print("[Memory] after file read: ");
    Serial.print(ESP.getFreeHeap());
    Serial.println(" bytes free");
    
    // Parse JSON with size limit
    JsonDocument doc;
    DeserializationError error = deserializeJson(doc, buffer.get(), DeserializationOption::NestingLimit(10));
    
    Serial.print("[Memory] after JSON parsing: ");
    Serial.print(ESP.getFreeHeap());
    Serial.println(" bytes free");
    
    if (error) {
        Serial.print("Failed to parse pressure log JSON: ");
        Serial.println(error.c_str());
        Serial.println("Clearing corrupted pressure log file");
        clearReadings();
        return false;
    }
    
    // Clear existing readings
    readings.clear();
    Serial.print("[Memory] after readings.clear(): ");
    Serial.print(ESP.getFreeHeap());
    Serial.println(" bytes free");
    
    // Load readings from JSON with limit
    JsonArray readingsArray = doc["readings"].as<JsonArray>();
    Serial.print("[Debug] JSON readings array size: ");
    Serial.println(readingsArray.size());
    
    int readingCount = 0;
    for (JsonObject readingObj : readingsArray) {
        if (readingCount >= MAX_READINGS) {
            break; // Don't load more than MAX_READINGS
        }
        
        Serial.print("[Memory] before reading ");
        Serial.print(readingCount);
        Serial.print(" creation: ");
        Serial.print(ESP.getFreeHeap());
        Serial.println(" bytes free");
        
        PressureReading reading;
        reading.timestamp = readingObj["time"].as<time_t>();
        reading.pressure = readingObj["pressure"].as<float>();
        readings.push_back(reading);
        readingCount++;
        
        Serial.print("[Memory] after reading ");
        Serial.print(readingCount);
        Serial.print(" push_back: ");
        Serial.print(ESP.getFreeHeap());
        Serial.println(" bytes free");
    }
    
    Serial.print("Loaded ");
    Serial.print(readingCount);
    Serial.println(" pressure readings");
    
    Serial.print("[Memory] loadReadings() end: ");
    Serial.print(ESP.getFreeHeap());
    Serial.println(" bytes free");
    
    return true;
}

bool PressureLogger::saveReadings() {
    // Check if initialized
    if (!initialized) {
        return false;
    }
    
    // Create JSON document
    JsonDocument doc;
    JsonArray readingsArray = doc["readings"].to<JsonArray>();
    
    // Add readings to JSON
    for (const PressureReading& reading : readings) {
        JsonObject readingObj = readingsArray.add<JsonObject>();
        readingObj["time"] = reading.timestamp;
        readingObj["pressure"] = reading.pressure;
    }
    
    // Open file for writing
    File file = LittleFS.open(LOG_FILE, "w");
    if (!file) {
        Serial.println("Failed to open pressure log file for writing");
        return false;
    }
    
    // Write JSON to file
    if (serializeJson(doc, file) == 0) {
        Serial.println("Failed to write pressure log to file");
        file.close();
        return false;
    }
    
    file.close();
    lastSaveTime = millis();
    return true;
}

void PressureLogger::addReading(float pressure, bool force) {
    // Check if initialized and time is properly initialized
    if (!initialized || !timeManager.isTimeInitialized()) {
        return;
    }
    
    // Get current GMT time
    time_t currentGMTTime = timeManager.getCurrentGMTTime();
    static time_t lastRecordedTime = 0;
    
    // Only record if pressure has changed significantly or it's the first reading
    if (readings.empty() 
        || abs(pressure - lastRecordedPressure) >= settings->getPressureChangeThreshold()
        || (currentGMTTime - lastRecordedTime) >= (settings->getPressureChangeMaxInterval() * 60)
        || force) {
        // Ensure we have a valid timestamp (after Jan 1, 2021)
        if (currentGMTTime < 1609459200) { // Jan 1, 2021 timestamp
            Serial.println("Invalid timestamp for pressure reading");
            return;
        }
        
        PressureReading reading;
        reading.timestamp = currentGMTTime; // Store in GMT
        reading.pressure = pressure;
        
        readings.push_back(reading);
        lastRecordedPressure = pressure;
        lastRecordedTime = currentGMTTime;
        
        // Trim old readings if we exceed maximum
        if (readings.size() > MAX_READINGS) {
            trimOldReadings(MAX_READINGS);
        }
        
        // Save immediately if this is the first reading or save interval has passed
        unsigned long currentMillis = millis();
        if (readings.size() == 1 || currentMillis - lastSaveTime >= saveInterval) {
            saveReadings();
        }
    }
}

void PressureLogger::addReadingWithTimestamp(const PressureReading& reading) {
    // Check if initialized
    if (!initialized) {
        return;
    }
    
    // Add the reading with the provided timestamp
    readings.push_back(reading);
    lastRecordedPressure = reading.pressure;
    
    // Trim old readings if we exceed maximum
    if (readings.size() > MAX_READINGS) {
        trimOldReadings(MAX_READINGS);
    }
    
    // Save readings periodically in the update() function
}

void PressureLogger::update() {
    // Check if we need to save readings
    if (initialized && !readings.empty()) {
        unsigned long currentTime = millis();
        if (currentTime - lastSaveTime >= saveInterval) {
            // Prune old data based on retention period
            pruneOldData();
            
            // Save readings to file
            saveReadings();
        }
    }
}

void PressureLogger::pruneOldData() {
    if (!initialized || readings.empty() || !settings) {
        return;
    }
    
    // Get current time
    time_t currentTime = timeManager.getCurrentTime();
    if (currentTime < 1609459200) { // Jan 1, 2021 timestamp
        // Invalid time, don't prune
        return;
    }
    
    // Get retention period in days
    unsigned int retentionDays = settings->getDataRetentionDays();
    
    // Calculate cutoff time (current time - retention days)
    time_t cutoffTime = currentTime - (retentionDays * 24 * 60 * 60);
    
    // Count readings to remove
    size_t removeCount = 0;
    for (const PressureReading& reading : readings) {
        if (reading.timestamp < cutoffTime) {
            removeCount++;
        } else {
            // Readings are assumed to be in chronological order
            break;
        }
    }
    
    // Remove old readings
    if (removeCount > 0) {
        readings.erase(readings.begin(), readings.begin() + removeCount);
        Serial.print("Pruned ");
        Serial.print(removeCount);
        Serial.println(" old readings based on retention period");
    }
}

String PressureLogger::getReadingsAsJson() {
    // For backward compatibility, return all readings
    int totalPages = 1;
    return getPaginatedReadingsAsJson(1, readings.size(), totalPages);
}

String PressureLogger::getPaginatedReadingsAsJson(int page, int limit, int& totalPages) {
    // Create JSON document
    JsonDocument doc;
    JsonArray readingsArray = doc["readings"].to<JsonArray>();
    
    // Calculate pagination values
    int totalReadings = readings.size();
    totalPages = (totalReadings + limit - 1) / limit; // Ceiling division
    
    // Ensure page is within valid range
    page = max(1, min(page, totalPages));
    
    // Calculate start and end indices
    int startIdx = (page - 1) * limit;
    int endIdx = min(startIdx + limit, totalReadings);
    
    // Add paginated readings to JSON
    for (int i = startIdx; i < endIdx; i++) {
        const PressureReading& reading = readings[i];
        JsonObject readingObj = readingsArray.add<JsonObject>();
        readingObj["time"] = reading.timestamp;
        readingObj["pressure"] = reading.pressure;
    }
    
    // Add pagination info
    doc["currentPage"] = page;
    doc["totalPages"] = totalPages;
    doc["totalReadings"] = totalReadings;
    
    String jsonString;
    serializeJson(doc, jsonString);
    return jsonString;
}

bool PressureLogger::clearReadings() {
    // Clear readings
    readings.clear();
    lastRecordedPressure = 0;
    
    // Delete file
    if (LittleFS.exists(LOG_FILE)) {
        if (!LittleFS.remove(LOG_FILE)) {
            Serial.println("Failed to delete pressure log file");
            return false;
        }
    }
    
    return true;
}

void PressureLogger::trimOldReadings(size_t maxEntries) {
    if (readings.size() <= maxEntries) {
        return;
    }
    
    // Calculate how many entries to remove
    size_t entriesToRemove = readings.size() - maxEntries;
    
    // Remove oldest entries
    readings.erase(readings.begin(), readings.begin() + entriesToRemove);
    
    Serial.print("Trimmed ");
    Serial.print(entriesToRemove);
    Serial.println(" old pressure readings");
}

bool PressureLogger::checkSpaceAndTrim() {
    // Check if filesystem space is low
    if (checkFileSystemSpace()) {
        Serial.println("Low space detected, trimming pressure logs");
        
        // Trim pressure readings if they exist
        if (!readings.empty()) {
            // Keep only half of the readings
            size_t keepEntries = readings.size() / 2;
            if (keepEntries < 100) {
                keepEntries = 100; // Keep at least 100 entries
            }
            trimOldReadings(keepEntries);
            saveReadings();
        }
        
        return true;
    }
    
    return false;
}

String PressureLogger::getReadingsAsCsv() {
    String csv = F("Timestamp,Date,Time,Pressure (bar)\r\n");
    
    for (const auto& reading : readings) {
        // Format date and time
        struct tm* timeinfo = gmtime(&reading.timestamp);
        char dateStr[11];
        char timeStr[9];
        strftime(dateStr, sizeof(dateStr), "%Y-%m-%d", timeinfo);
        strftime(timeStr, sizeof(timeStr), "%H:%M:%S", timeinfo);
        
        // Add row to CSV
        csv += String(reading.timestamp);
        csv += F(",");
        csv += dateStr;
        csv += F(",");
        csv += timeStr;
        csv += F(",");
        csv += String(reading.pressure, 2);
        csv += F("\r\n");
    }
    
    return csv;
}

bool PressureLogger::checkFileSystemSpace() {
    FSInfo fs_info;
    if (!LittleFS.info(fs_info)) {
        Serial.println("Failed to get filesystem info");
        return false;
    }
    
    // Calculate available space in KB
    size_t freeSpace = fs_info.totalBytes - fs_info.usedBytes;
    size_t freeSpaceKB = freeSpace / 1024;
    
    Serial.print("LittleFS: ");
    Serial.print(fs_info.usedBytes / 1024);
    Serial.print("KB used, ");
    Serial.print(freeSpaceKB);
    Serial.print("KB free, ");
    Serial.print(fs_info.totalBytes / 1024);
    Serial.println("KB total");
    
    // Return true if free space is less than 10% of total
    return (freeSpace < (fs_info.totalBytes / 10));
}
