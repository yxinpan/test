import time
import serial
from collections import namedtuple
from typing import Dict, Any
from robot.utils import DotDict
import re
import subprocess
import logging
logger = logging.getLogger(__name__)

LoginState = namedtuple('LoginState', ['need_login', 'is_logged_in', 'output'])

class WindowsSerialLibrary:
    def __init__(self):
        self.serial_conn = None
    
    def open_serial_port(self, port, baudrate):
        try:
            self.serial_conn = serial.Serial(
                port=port,
                baudrate=baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=1,
                xonxoff=False,
                rtscts=False,
                dsrdtr=False
            )
            return True
        except Exception as e:
            print(f"Serial port error: {str(e)}")
            return False
    
    def check_login_state(self, login_prompt, success_prompt, timeout=5):
        self._write_serial('\r\n')
        self._write_serial('\r\n')
        output = self._read_serial_data(timeout)
        return LoginState(
            need_login=login_prompt in output,
            is_logged_in=success_prompt in output,
            output=output
        )
    
    def debian_login(self, username='root', password='', 
                    login_prompt='login:', 
                    password_prompt='Password:', 
                    success_prompt='root@',
                    timeout=30,
                    max_retries=3,
                    retry_delay=5):

        state = self.check_login_state(login_prompt, success_prompt, timeout)
        print("before state.is_login_in", state.is_logged_in)
        if state.is_logged_in:
            print("in state.is_login_in", state.is_logged_in)
            return self._create_result(
                success=True,
                output=f"Already logged in. Current state: {state.output}",
                error=None
            )
        attempt = 0
        last_error = None
        last_output = ""
        
        while attempt < max_retries:
            self.serial_conn.write(b'\x1A')
            self.serial_conn.flush()
            time.sleep(1)
            attempt += 1     
            output = ""
            try:
                self._write_serial('\r\n')
                time.sleep(1)
                output = self._wait_for_prompt(login_prompt, timeout)

                if login_prompt not in output:                  
                    return self._create_result(False, output, f"未收到登录提示 '{login_prompt}'")

                self._write_serial(username + '\r\n')
                time.sleep(1)
                
                pass_output = self._read_serial_data(5)
                print("pass_output is ", pass_output)
                if success_prompt in pass_output:
                    return self._create_result(True, pass_output)
                    
                if password_prompt in pass_output:
                    if not password:
                        return self._create_result(False, pass_output, "需要密码但未提供密码")
                    
                    self._write_serial(password + '\r\n')
                    final_output = self._wait_for_prompt(success_prompt, timeout-5)
                    
                    if success_prompt in final_output:
                        return self._create_result(True, final_output)
                    else:
                        return self._create_result(False, final_output, f"登录超时，未检测到 '{success_prompt}'")
                else:
                    return self._create_result(True, pass_output)
                    
            except Exception as e:
                return self._create_result(False, output, f"登录出错: {str(e)}")
            if attempt < max_retries:
                time.sleep(retry_delay)
        return self._create_result(
            success=False,
            output=last_output,
            error=f"登录失败(尝试 {max_retries} 次). 最后错误: {last_error}"
        )        
    def _write_serial(self, data):
        self.serial_conn.write(data.encode('utf-8'))
        self.serial_conn.flush()
    
    def _read_serial_data(self, timeout):
        output = ""
        start = time.time()
        while time.time() - start < timeout:
            if self.serial_conn.in_waiting:
                output += self.serial_conn.read(
                    self.serial_conn.in_waiting
                ).decode('utf-8', errors='ignore')
        return output
    
    def _wait_for_prompt(self, prompt, timeout):
        output = ""
        start = time.time()
        while time.time() - start < timeout:
            if self.serial_conn.in_waiting:
                output += self.serial_conn.read(
                    self.serial_conn.in_waiting
                ).decode('utf-8', errors='ignore')
                if prompt in output:
                    break
        return output
    
    def _create_result(self, success, output, error=None):
        return  DotDict({
            'success': success,
            'output': output,
            'error': error
        })

    def write_to_serial(self, data):
        try:
            self._write_serial(data)
            return True
        except Exception as e:
            logger.error(f"写入串口失败: {str(e)}")
            return False
              
    def execute_command(self, command=None, success_prompt="root@", timeout=20):
        if command is None:  
            return DotDict({'success': False, 'output': "", 'error': "未提供命令"})
        if not self.serial_conn:
            return DotDict({
                'success': False, 
                'output': "",
                'error': "串口未连接"
            })
        self.serial_conn.write(f"{command}\r\n".encode())
        time.sleep(5)
        self.serial_conn.write(b'\x1A')  
        self.serial_conn.flush()

        output = self._read_until(success_prompt, timeout)
        if not output:
            return DotDict({
                'success': False,
                'output': "",
                'error': f"等待提示符超时: {success_prompt}"
            })

        clean_output = re.sub(rf"{command}\r\n|\r\n{success_prompt}", "", output)
        return DotDict({
            'success': True,
            'output': clean_output.strip(),
            'error': None
        })
        self._write_serial('\r\n')
        
    def _read_until(self, expected_prompt, timeout):
        start_time = time.time()  # 初始化开始时间
        buffer = ""

        while time.time() - start_time < timeout:
            if self.serial_conn.in_waiting > 0:
                data = self.serial_conn.read(self.serial_conn.in_waiting).decode(
                    'utf-8', errors='replace'
                ).replace('\x00', '').replace('\xff', '')
                buffer += re.sub(r'\x1B\[[\d;]*[mGKH]', '', data) 
                if expected_prompt in buffer:
                    return buffer
            time.sleep(0.1)
        return None
    def close_serial_port(self):
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            logger.info("串口连接已关闭")



