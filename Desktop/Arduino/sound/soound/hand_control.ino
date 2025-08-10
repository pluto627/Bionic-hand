#include <Servo.h>

Servo myservo[6];

// 舵机配置（根据您的说明）
const int SERVO_COUNT = 6;
const int PINKY_INDEX = 0;      // 小拇指 - 接口3
const int RING_INDEX = 1;       // 无名指 - 接口4  
const int MIDDLE_INDEX = 2;     // 中指 - 接口5
const int INDEX_INDEX = 3;      // 食指 - 接口6
const int THUMB_INDEX = 4;      // 大拇指 - 接口7
const int WRIST_INDEX = 5;      // 手腕 - 接口8

// 角度配置
const int OPEN_ANGLE = 0;      // 手指完全张开角度（最大张开）
const int CLOSED_ANGLE = 180;  // 手指完全收拢角度（最紧闭合）
const int HALF_ANGLE = 90;     // 半开角度

// 当前角度记录
int currentAngle[SERVO_COUNT] = {-180, -180, -180, -180, -180, -90};

// 新增：手势组合和动画功能
const int ANIMATION_SPEED = 15;  // 动画速度（毫秒）
const int MAX_ANIMATION_STEPS = 50;  // 最大动画步数

// 新增：手势组合模式
bool combinationMode = false;
String gestureSequence = "";

// 新增：错误处理和状态监控
struct ServoStatus {
  bool isConnected;
  int lastCommand;
  unsigned long lastMoveTime;
  int errorCount;
};

ServoStatus servoStatus[SERVO_COUNT];

// 新增：初始化舵机状态监控
void initServoMonitoring() {
  for (int i = 0; i < SERVO_COUNT; i++) {
    servoStatus[i].isConnected = true;
    servoStatus[i].lastCommand = -1;
    servoStatus[i].lastMoveTime = 0;
    servoStatus[i].errorCount = 0;
  }
}

// 新增：检查舵机状态
bool checkServoHealth(int servoIndex) {
  if (servoIndex < 0 || servoIndex >= SERVO_COUNT) return false;
  
  unsigned long currentTime = millis();
  if (currentTime - servoStatus[servoIndex].lastMoveTime > 30000) { // 30秒无活动
    servoStatus[servoIndex].errorCount++;
    if (servoStatus[servoIndex].errorCount > 3) {
      servoStatus[servoIndex].isConnected = false;
      Serial.print("Servo ");
      Serial.print(servoIndex);
      Serial.println(" may be disconnected!");
      return false;
    }
  }
  return true;
}

// 新增：高级平滑移动（带加速度控制）
void moveServoAdvanced(int servoIndex, int targetAngle, int speed = 2) {
  if (!checkServoHealth(servoIndex)) return;
  
  int start = currentAngle[servoIndex];
  int distance = abs(targetAngle - start);
  
  if (distance == 0) return;
  
  // 计算加速度和减速度
  int acceleration = speed;
  int deceleration = speed;
  int maxSpeed = speed * 2;
  
  int currentSpeed = 0;
  int step = (targetAngle > start) ? 1 : -1;
  
  for (int angle = start; (step > 0) ? (angle <= targetAngle) : (angle >= targetAngle); angle += step) {
    // 计算当前速度
    int remainingDistance = abs(targetAngle - angle);
    if (remainingDistance < distance / 3) {
      // 减速阶段
      currentSpeed = max(1, currentSpeed - deceleration);
    } else if (currentSpeed < maxSpeed) {
      // 加速阶段
      currentSpeed = min(maxSpeed, currentSpeed + acceleration);
    }
    
    myservo[servoIndex].write(angle);
    delay(ANIMATION_SPEED / currentSpeed);
  }
  
  myservo[servoIndex].write(targetAngle);
  currentAngle[servoIndex] = targetAngle;
  servoStatus[servoIndex].lastCommand = targetAngle;
  servoStatus[servoIndex].lastMoveTime = millis();
  servoStatus[servoIndex].errorCount = 0;
}

// 新增：手势组合模式
void enableCombinationMode() {
  combinationMode = true;
  gestureSequence = "";
  Serial.println("Combination mode enabled. Enter gesture sequence (e.g., 1234)");
}

void disableCombinationMode() {
  combinationMode = false;
  gestureSequence = "";
  Serial.println("Combination mode disabled");
}

// 新增：执行手势组合
void executeGestureSequence(String sequence) {
  Serial.print("Executing sequence: ");
  Serial.println(sequence);
  
  for (int i = 0; i < sequence.length(); i++) {
    String gesture = String(sequence.charAt(i));
    makeGesture(gesture);
    delay(1000); // 每个手势间隔1秒
  }
  
  // 序列完成后重置为张开状态
  resetToOpen();
}

// 新增：波浪手势动画
void makeWaveGesture() {
  Serial.println("Gesture: Wave");
  
  // 先设置基本手势（除小拇指外全部张开）
  setFinger(PINKY_INDEX, false);
  setFinger(RING_INDEX, true);
  setFinger(MIDDLE_INDEX, true);
  setFinger(INDEX_INDEX, true);
  setFinger(THUMB_INDEX, true);
  
  delay(300);
  
  // 波浪动画：依次弯曲和伸直手指
  for (int cycle = 0; cycle < 3; cycle++) {
    // 无名指弯曲
    moveServoAdvanced(RING_INDEX, 120, 3);
    delay(200);
    moveServoAdvanced(RING_INDEX, OPEN_ANGLE, 3);
    delay(200);
    
    // 中指弯曲
    moveServoAdvanced(MIDDLE_INDEX, 120, 3);
    delay(200);
    moveServoAdvanced(MIDDLE_INDEX, OPEN_ANGLE, 3);
    delay(200);
    
    // 食指弯曲
    moveServoAdvanced(INDEX_INDEX, 120, 3);
    delay(200);
    moveServoAdvanced(INDEX_INDEX, OPEN_ANGLE, 3);
    delay(200);
  }
}

// 新增：鼓掌手势
void makeClapGesture() {
  Serial.println("Gesture: Clap");
  
  // 设置手指为半握状态
  for (int i = 0; i < 5; i++) {
    moveServoAdvanced(i, 90, 2);
  }
  
  delay(300);
  
  // 鼓掌动画：手腕快速左右摆动
  for (int i = 0; i < 5; i++) {
    moveServoAdvanced(WRIST_INDEX, 30, 5);
    delay(100);
    moveServoAdvanced(WRIST_INDEX, 150, 5);
    delay(100);
  }
  
  // 返回中心
  moveServoAdvanced(WRIST_INDEX, 90, 2);
}

// 新增：OK手势
void makeOKGesture() {
  Serial.println("Gesture: OK");
  
  // 大拇指和食指形成圆圈
  setFinger(PINKY_INDEX, false);
  setFinger(RING_INDEX, false);
  setFinger(MIDDLE_INDEX, false);
  moveServoAdvanced(INDEX_INDEX, 60, 2);  // 食指弯曲
  moveServoAdvanced(THUMB_INDEX, 120, 2); // 大拇指弯曲
  
  delay(1000);
  
  // 保持2秒后恢复
  resetToOpen();
}

// 新增：系统状态报告
void reportSystemStatus() {
  Serial.println("=== System Status ===");
  Serial.print("Combination Mode: ");
  Serial.println(combinationMode ? "ON" : "OFF");
  
  if (combinationMode) {
    Serial.print("Current Sequence: ");
    Serial.println(gestureSequence);
  }
  
  Serial.println("Servo Status:");
  for (int i = 0; i < SERVO_COUNT; i++) {
    Serial.print("  Servo ");
    Serial.print(i);
    Serial.print(": ");
    Serial.print(servoStatus[i].isConnected ? "OK" : "ERROR");
    Serial.print(" (Angle: ");
    Serial.print(currentAngle[i]);
    Serial.print(", Errors: ");
    Serial.print(servoStatus[i].errorCount);
    Serial.println(")");
  }
  Serial.println("===================");
}

void setup() {
  Serial.begin(9600);
  
  // 连接舵机到对应接口
  myservo[PINKY_INDEX].attach(3);   // 小拇指
  myservo[RING_INDEX].attach(4);    // 无名指
  myservo[MIDDLE_INDEX].attach(5);  // 中指
  myservo[INDEX_INDEX].attach(6);   // 食指
  myservo[THUMB_INDEX].attach(7);   // 大拇指
  myservo[WRIST_INDEX].attach(8);   // 手腕
  
  // 初始化状态监控
  initServoMonitoring();
  
  // 初始化：所有手指张开
  resetToOpen();
  
  Serial.println("Advanced Hand Control Ready!");
  Serial.println("Commands: 0-10, M:..., WAVE, CLAP, OK, STATUS, COMBO");
  Serial.println("Waiting for commands...");
}

// 将所有手指重置为张开状态
void resetToOpen() {
  for (int i = 0; i < 5; i++) {
    moveServoSmooth(i, OPEN_ANGLE);
  }
  // 手腕保持中立位置
  moveServoSmooth(WRIST_INDEX, 90);
}

// 平滑移动舵机到目标角度
void moveServoSmooth(int servoIndex, int targetAngle) {
  if (servoIndex < 0 || servoIndex >= SERVO_COUNT) return;
  
  int start = currentAngle[servoIndex];
  int step = (targetAngle > start) ? 2 : -2;
  
  if (start == targetAngle) return;
  
  for (int angle = start; (step > 0) ? (angle <= targetAngle) : (angle >= targetAngle); angle += step) {
    myservo[servoIndex].write(angle);
    delay(10);
  }
  myservo[servoIndex].write(targetAngle);
  currentAngle[servoIndex] = targetAngle;
}

// 设置手指状态（true=张开，false=收拢）
void setFinger(int fingerIndex, bool isOpen) {
  moveServoSmooth(fingerIndex, isOpen ? OPEN_ANGLE : CLOSED_ANGLE);
}

// 数字0手势：握拳
void makeZero() {
  Serial.println("Gesture: 0 (Fist)");
  setFinger(PINKY_INDEX, false);
  setFinger(RING_INDEX, false);
  setFinger(MIDDLE_INDEX, false);
  setFinger(INDEX_INDEX, false);
  setFinger(THUMB_INDEX, false);
}

// 数字1手势：只伸出食指
void makeOne() {
  Serial.println("Gesture: 1 (Index)");
  setFinger(PINKY_INDEX, false);
  setFinger(RING_INDEX, false);
  setFinger(MIDDLE_INDEX, false);
  setFinger(INDEX_INDEX, true);   // 食指张开
  setFinger(THUMB_INDEX, false);
}

// 数字2手势：伸出食指和中指（剪刀手）
void makeTwo() {
  Serial.println("Gesture: 2 (Peace)");
  setFinger(PINKY_INDEX, false);
  setFinger(RING_INDEX, false);
  setFinger(MIDDLE_INDEX, true);  // 中指张开
  setFinger(INDEX_INDEX, true);   // 食指张开
  setFinger(THUMB_INDEX, false);
}

// 数字3手势：伸出食指、中指和无名指
void makeThree() {
  Serial.println("Gesture: 3");
  setFinger(PINKY_INDEX, false);
  setFinger(RING_INDEX, true);    // 无名指张开
  setFinger(MIDDLE_INDEX, true);  // 中指张开
  setFinger(INDEX_INDEX, true);   // 食指张开
  setFinger(THUMB_INDEX, false);
}

// 数字4手势：伸出除大拇指外的四指
void makeFour() {
  Serial.println("Gesture: 4");
  setFinger(PINKY_INDEX, true);   // 小拇指张开
  setFinger(RING_INDEX, true);    // 无名指张开
  setFinger(MIDDLE_INDEX, true);  // 中指张开
  setFinger(INDEX_INDEX, true);   // 食指张开
  setFinger(THUMB_INDEX, false);  // 大拇指收拢
}

// 数字5手势：五指全部张开
void makeFive() {
  Serial.println("Gesture: 5 (Open Hand)");
  setFinger(PINKY_INDEX, true);   // 小拇指张开
  setFinger(RING_INDEX, true);    // 无名指张开
  setFinger(MIDDLE_INDEX, true);  // 中指张开
  setFinger(INDEX_INDEX, true);   // 食指张开
  setFinger(THUMB_INDEX, true);   // 大拇指张开
}

// 数字6手势：伸出大拇指和小拇指（打电话手势）- 普通模式
void makeSix() {
  Serial.println("Gesture: 6 (Phone gesture)");
  
  // 设置手指位置（电话手势）
  setFinger(PINKY_INDEX, true);   // 小拇指张开
  setFinger(RING_INDEX, false);   // 无名指收拢
  setFinger(MIDDLE_INDEX, false); // 中指收拢
  setFinger(INDEX_INDEX, false);  // 食指收拢
  setFinger(THUMB_INDEX, true);   // 大拇指张开
  
  // 保持手腕在中立位置
  moveServoSmooth(WRIST_INDEX, 90);
}

// 数字6手势带旋转：电话手势 + 快速旋转手腕
void makeSixWithRotation() {
  Serial.println("Gesture: 6 with rotation (Phone with fast wrist rotation)");
  
  // 设置手指位置（电话手势）
  setFinger(PINKY_INDEX, true);   // 小拇指张开
  setFinger(RING_INDEX, false);   // 无名指收拢
  setFinger(MIDDLE_INDEX, false); // 中指收拢
  setFinger(INDEX_INDEX, false);  // 食指收拢
  setFinger(THUMB_INDEX, true);   // 大拇指张开
  
  // 等待手指到位
  delay(200);
  
  // 快速连续旋转手腕（更大角度）
  for (int i = 0; i < 5; i++) {  // 增加旋转次数
    // 快速向左转（更大角度）
    for (int angle = 90; angle >= 10; angle -= 5) {  // 从90度转到10度
      myservo[WRIST_INDEX].write(angle);
      delay(5);  // 减少延迟，加快速度
    }
    
    // 快速向右转（更大角度）
    for (int angle = 10; angle <= 170; angle += 5) {  // 从10度转到170度
      myservo[WRIST_INDEX].write(angle);
      delay(5);  // 减少延迟，加快速度
    }
    
    // 快速回到中心
    for (int angle = 170; angle >= 90; angle -= 5) {
      myservo[WRIST_INDEX].write(angle);
      delay(5);
    }
  }
  
  // 最终返回中心位置
  moveServoSmooth(WRIST_INDEX, 90);
  currentAngle[WRIST_INDEX] = 90;
}

// 数字7手势：大拇指、食指、中指三指捏合 + 动态变化
void makeSeven() {
  Serial.println("Gesture: 7 (Three fingers pinch with animation)");
  
  // 先设置基本手势
  setFinger(PINKY_INDEX, false);  // 小拇指收拢
  setFinger(RING_INDEX, false);   // 无名指收拢
  
  // 动态捏合动画
  for (int i = 0; i < 3; i++) {
    // 张开三指
    moveServoSmooth(MIDDLE_INDEX, 30);   // 中指张开
    moveServoSmooth(INDEX_INDEX, 30);    // 食指张开
    moveServoSmooth(THUMB_INDEX, 30);    // 大拇指张开
    delay(200);
    
    // 捏合三指
    moveServoSmooth(MIDDLE_INDEX, 150);  // 中指捏合
    moveServoSmooth(INDEX_INDEX, 150);   // 食指捏合
    moveServoSmooth(THUMB_INDEX, 150);   // 大拇指捏合
    delay(200);
  }
  
  // 最终保持捏合状态
  moveServoSmooth(MIDDLE_INDEX, 120); // 中指保持捏合
  moveServoSmooth(INDEX_INDEX, 120);  // 食指保持捏合
  moveServoSmooth(THUMB_INDEX, 120);  // 大拇指保持捏合
}

// 数字8手势：伸出大拇指和食指（手枪手势）
void makeEight() {
  Serial.println("Gesture: 8 (Gun gesture)");
  setFinger(PINKY_INDEX, false);  // 小拇指收拢
  setFinger(RING_INDEX, false);   // 无名指收拢
  setFinger(MIDDLE_INDEX, false); // 中指收拢
  setFinger(INDEX_INDEX, true);   // 食指张开
  setFinger(THUMB_INDEX, true);   // 大拇指张开
}

// 数字9手势：食指弯曲成钩状，其他手指张开
void makeNine() {
  Serial.println("Gesture: 9 (Index hook)");
  setFinger(PINKY_INDEX, false);  // 小拇指收拢
  setFinger(RING_INDEX, false);   // 无名指收拢
  setFinger(MIDDLE_INDEX, false); // 中指收拢
  moveServoSmooth(INDEX_INDEX, HALF_ANGLE); // 食指弯曲成钩状
  setFinger(THUMB_INDEX, false);  // 大拇指收拢
}

// 数字10手势：握拳（中国手势）
void makeTen() {
  Serial.println("Gesture: 10 (Fist)");
  setFinger(PINKY_INDEX, false);
  setFinger(RING_INDEX, false);
  setFinger(MIDDLE_INDEX, false);
  setFinger(INDEX_INDEX, false);
  setFinger(THUMB_INDEX, false);
}

// 根据数字执行对应手势
void makeGesture(String command) {
  if (command == "0") makeZero();
  else if (command == "1") makeOne();
  else if (command == "2") makeTwo();
  else if (command == "3") makeThree();
  else if (command == "4") makeFour();
  else if (command == "5") makeFive();
  else if (command == "6") makeSix();  // 普通数字6
  else if (command == "6R") makeSixWithRotation();  // 数字6带旋转
  else if (command == "7") makeSeven();
  else if (command == "8") makeEight();
  else if (command == "9") makeNine();
  else if (command == "10") makeTen();
  else if (command == "WAVE") makeWaveGesture();
  else if (command == "CLAP") makeClapGesture();
  else if (command == "OK") makeOKGesture();
  else if (command == "STATUS") reportSystemStatus();
  else if (command == "COMBO") enableCombinationMode();
  else if (command == "COMBO_OFF") disableCombinationMode();
  else Serial.println("Unknown command: " + command);
}

// 实时模仿模式 - 直接控制每个手指
void mimicMode(String command) {
  // 格式: M:小指,无名指,中指,食指,大拇指,手腕
  // 例如: M:1,0,1,0,1,90 表示小指开,无名指闭,中指开,食指闭,大拇指开,手腕90度
  
  if (command.startsWith("M:")) {
    command = command.substring(2); // 移除 "M:"
    
    int values[6];
    int index = 0;
    
    // 解析逗号分隔的值
    while (command.length() > 0 && index < 6) {
      int commaPos = command.indexOf(',');
      String value;
      
      if (commaPos != -1) {
        value = command.substring(0, commaPos);
        command = command.substring(commaPos + 1);
      } else {
        value = command;
        command = "";
      }
      
      values[index++] = value.toInt();
    }
    
    // 设置每个手指的状态
    if (index >= 5) {
      Serial.println("Mimic mode - setting fingers");
      setFinger(PINKY_INDEX, values[0] == 1);    // 小拇指
      setFinger(RING_INDEX, values[1] == 1);     // 无名指
      setFinger(MIDDLE_INDEX, values[2] == 1);   // 中指
      setFinger(INDEX_INDEX, values[3] == 1);    // 食指
      setFinger(THUMB_INDEX, values[4] == 1);    // 大拇指
      
      // 如果有手腕角度
      if (index == 6) {
        moveServoSmooth(WRIST_INDEX, values[5]);
      }
    }
  }
}

void loop() {
  // 检查串口是否有数据
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim(); // 移除前后空白字符
    
    if (command.length() > 0) {
      Serial.print("Received: ");
      Serial.println(command);
      
      // 检查是否是模仿模式命令
      if (command.startsWith("M:")) {
        mimicMode(command);
      }
      // 检查是否是组合模式
      else if (combinationMode && command.length() > 0) {
        gestureSequence += command;
        Serial.print("Sequence: ");
        Serial.println(gestureSequence);
        
        // 如果序列长度达到4或收到执行命令
        if (gestureSequence.length() >= 4 || command == "EXECUTE") {
          if (command == "EXECUTE") {
            gestureSequence = gestureSequence.substring(0, gestureSequence.length() - 7);
          }
          executeGestureSequence(gestureSequence);
          gestureSequence = "";
        }
      }
      else {
        // 执行对应的手势
        makeGesture(command);
      }
    }
  }
  
  // 定期检查舵机状态
  static unsigned long lastHealthCheck = 0;
  if (millis() - lastHealthCheck > 10000) { // 每10秒检查一次
    for (int i = 0; i < SERVO_COUNT; i++) {
      checkServoHealth(i);
    }
    lastHealthCheck = millis();
  }
  
  delay(50);
}