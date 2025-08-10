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

void setup() {
  Serial.begin(9600);
  
  // 连接舵机到对应接口
  myservo[PINKY_INDEX].attach(3);   // 小拇指
  myservo[RING_INDEX].attach(4);    // 无名指
  myservo[MIDDLE_INDEX].attach(5);  // 中指
  myservo[INDEX_INDEX].attach(6);   // 食指
  myservo[THUMB_INDEX].attach(7);   // 大拇指
  myservo[WRIST_INDEX].attach(8);   // 手腕
  
  // 初始化：所有手指张开
  resetToOpen();
  
  Serial.println("Hand Control Ready!");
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
  
  // 快速连续旋转手腕
  for (int i = 0; i < 5; i++) {  // 增加旋转次数
    // 快速向左转
    for (int angle = 90; angle >= 30; angle -= 5) {
      myservo[WRIST_INDEX].write(angle);
      delay(5);  // 减少延迟，加快速度
    }
    
    // 快速向右转
    for (int angle = 30; angle <= 150; angle += 5) {
      myservo[WRIST_INDEX].write(angle);
      delay(5);  // 减少延迟，加快速度
    }
    
    // 快速回到中心
    for (int angle = 150; angle >= 90; angle -= 5) {
      myservo[WRIST_INDEX].write(angle);
      delay(5);
    }
  }
  
  // 最终返回中心位置
  moveServoSmooth(WRIST_INDEX, 90);
  currentAngle[WRIST_INDEX] = 90;
}

// 数字7手势：大拇指、食指、中指三指捏在一起（中国手势）
void makeSeven() {
  Serial.println("Gesture: 7 (Three fingers pinch)");
  setFinger(PINKY_INDEX, false);  // 小拇指收拢
  setFinger(RING_INDEX, false);   // 无名指收拢
  moveServoSmooth(MIDDLE_INDEX, HALF_ANGLE); // 中指半弯（捏合）
  moveServoSmooth(INDEX_INDEX, HALF_ANGLE);  // 食指半弯（捏合）
  moveServoSmooth(THUMB_INDEX, HALF_ANGLE);  // 大拇指半弯（捏合）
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
      } else {
        // 执行对应的手势
        makeGesture(command);
      }
    }
  }
  
  delay(50);
}