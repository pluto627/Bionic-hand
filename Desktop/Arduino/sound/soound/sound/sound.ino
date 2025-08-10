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
const int OPEN_ANGLE = 180;    // 手指张开角度
const int CLOSED_ANGLE = 60;   // 手指收拢角度
const int HALF_ANGLE = 120;    // 半开角度

// 当前角度记录
int currentAngle[SERVO_COUNT] = {180, 180, 180, 180, 180, 90};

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

// 数字6手势：伸出大拇指和小拇指（打电话手势）
void makeSix() {
  Serial.println("Gesture: 6 (Phone)");
  setFinger(PINKY_INDEX, true);   // 小拇指张开
  setFinger(RING_INDEX, false);   // 无名指收拢
  setFinger(MIDDLE_INDEX, false); // 中指收拢
  setFinger(INDEX_INDEX, false);  // 食指收拢
  setFinger(THUMB_INDEX, true);   // 大拇指张开
}

// 数字7手势：伸出食指、中指和大拇指
void makeSeven() {
  Serial.println("Gesture: 7");
  setFinger(PINKY_INDEX, false);  // 小拇指收拢
  setFinger(RING_INDEX, false);   // 无名指收拢
  setFinger(MIDDLE_INDEX, true);  // 中指张开
  setFinger(INDEX_INDEX, true);   // 食指张开
  setFinger(THUMB_INDEX, true);   // 大拇指张开
}

// 数字8手势：伸出食指、中指、无名指和大拇指
void makeEight() {
  Serial.println("Gesture: 8");
  setFinger(PINKY_INDEX, false);  // 小拇指收拢
  setFinger(RING_INDEX, true);    // 无名指张开
  setFinger(MIDDLE_INDEX, true);  // 中指张开
  setFinger(INDEX_INDEX, true);   // 食指张开
  setFinger(THUMB_INDEX, true);   // 大拇指张开
}

// 数字9手势：伸出除无名指外的所有手指
void makeNine() {
  Serial.println("Gesture: 9");
  setFinger(PINKY_INDEX, true);   // 小拇指张开
  setFinger(RING_INDEX, false);   // 无名指收拢
  setFinger(MIDDLE_INDEX, true);  // 中指张开
  setFinger(INDEX_INDEX, true);   // 食指张开
  setFinger(THUMB_INDEX, true);   // 大拇指张开
}

// 根据数字执行对应手势
void makeGesture(char digit) {
  switch(digit) {
    case '0': makeZero(); break;
    case '1': makeOne(); break;
    case '2': makeTwo(); break;
    case '3': makeThree(); break;
    case '4': makeFour(); break;
    case '5': makeFive(); break;
    case '6': makeSix(); break;
    case '7': makeSeven(); break;
    case '8': makeEight(); break;
    case '9': makeNine(); break;
    default:
      Serial.println("Unknown command");
      break;
  }
}

void loop() {
  // 检查串口是否有数据
  if (Serial.available() > 0) {
    char command = Serial.read();
    
    // 忽略换行符和回车符
    if (command == '\n' || command == '\r') {
      return;
    }
    
    Serial.print("Received: ");
    Serial.println(command);
    
    // 执行对应的手势
    makeGesture(command);
  }
  
  delay(50);
}