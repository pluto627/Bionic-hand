// 简单测试程序 - 验证Arduino和舵机连接
// 上传这个程序来测试舵机是否正常工作

#include <Servo.h>

Servo testServo;
int servoPin = 3; // 从接口3开始测试

void setup() {
  Serial.begin(9600);
  Serial.println("=== 舵机测试程序 ===");
  Serial.println("输入 1-6 测试对应接口的舵机");
  Serial.println("输入 a 测试所有舵机");
  Serial.println("准备就绪！");
}

void loop() {
  if (Serial.available() > 0) {
    char cmd = Serial.read();
    
    if (cmd >= '1' && cmd <= '6') {
      int pin = 2 + (cmd - '0'); // 转换为引脚号 3-8
      testSingleServo(pin, cmd - '0');
    } else if (cmd == 'a' || cmd == 'A') {
      testAllServos();
    }
  }
}

void testSingleServo(int pin, int num) {
  Serial.print("测试舵机 ");
  Serial.print(num);
  Serial.print(" (接口");
  Serial.print(pin);
  Serial.println(")");
  
  testServo.attach(pin);
  
  // 移动到180度
  Serial.println("  -> 180度");
  testServo.write(180);
  delay(1000);
  
  // 移动到0度
  Serial.println("  -> 0度");
  testServo.write(0);
  delay(1000);
  
  // 移动到90度
  Serial.println("  -> 90度");
  testServo.write(90);
  delay(1000);
  
  testServo.detach();
  Serial.println("  完成！");
}

void testAllServos() {
  Serial.println("测试所有舵机...");
  for (int i = 1; i <= 6; i++) {
    testSingleServo(i + 2, i);
    delay(500);
  }
  Serial.println("全部测试完成！");
}