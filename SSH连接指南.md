# SSH连接树莓派指南

## 1. 在树莓派上启用SSH

### 方法1：通过图形界面
1. 连接键盘、鼠标、显示器到树莓派
2. 开机后打开终端
3. 运行：`sudo raspi-config`
4. 选择 "Interfacing Options" → "SSH" → "Enable"
5. 重启树莓派

### 方法2：通过命令行
```bash
sudo systemctl enable ssh
sudo systemctl start ssh
sudo reboot
```

## 2. 从Mac连接到树莓派

### 基本连接命令
```bash
ssh plutoguo@192.168.1.14
```

### 如果遇到权限问题
```bash
ssh -o PreferredAuthentications=password -o PubkeyAuthentication=no plutoguo@192.168.1.14
```

### 配置SSH密钥（推荐）
```bash
# 在Mac上生成密钥
ssh-keygen -t rsa -b 4096

# 复制公钥到树莓派
ssh-copy-id plutoguo@192.168.1.14

# 之后可以免密码登录
ssh plutoguo@192.168.1.14
```

## 3. 网络配置检查

### 确认树莓派IP地址
在树莓派上运行：
```bash
hostname -I
ifconfig
```

### 确认网络连通性
在Mac上运行：
```bash
ping 192.168.1.14
```

## 4. 故障排除

### SSH连接被拒绝
```bash
# 检查SSH服务状态
sudo systemctl status ssh

# 启动SSH服务
sudo systemctl start ssh

# 检查防火墙
sudo ufw status
```

### 权限问题
```bash
# 检查SSH配置
sudo nano /etc/ssh/sshd_config

# 确保以下设置：
PasswordAuthentication yes
PermitRootLogin no
PubkeyAuthentication yes
```

### 网络问题
- 确保Mac和树莓派在同一网络
- 检查路由器设置
- 尝试其他IP地址范围

## 5. 连接成功后的操作

```bash
# 进入项目目录
cd ~/Desktop/arm

# 运行部署脚本
chmod +x deploy_to_raspberry.sh
./deploy_to_raspberry.sh

# 检查硬件
./check_hardware.sh

# 启动系统
./start_system.sh
```