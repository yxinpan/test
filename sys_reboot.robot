*** Settings ***
Library    Process  
Library    WindowsSerialLibrary  
Library    SerialLibrary    

*** Variables ***
${COM_PORT}         COM3
${BAUDRATE}         115200
${USERNAME}         root
${PASSWORD}         123456
${LOGIN_PROMPT}     login:
${PASSWORD_PROMPT}  Password:
${SUCCESS_PROMPT}   root@
${TIMEOUT}          15
${LOG_FILE}         serial_output.log
${TEST_CYCLES}      10000    
${REBOOT_DELAY}     1s  

*** Keywords ***
Initialize Serial Connection
    [Documentation]    初始化并保持串口连接
    ${status}=    open_serial_port    ${COM_PORT}    ${BAUDRATE}
    Should Be True    ${status}    无法初始化串口连接

Safe Reboot Device
    [Documentation]    安全执行重启命令（保持连接状态）
    ${result}=    execute_command    command=reboot    timeout=${TIMEOUT}
    [Return]    ${result}  

*** Test Cases ***
Loop Reboot Stress Test
    Initialize Serial Connection
    [Timeout]    24h             
    FOR    ${i}    IN RANGE    100   
        Log    ===== 第 ${i+1} 次重启测试 =====    console=True
        Safe Reboot Device
        Sleep    60s             
    END
    close_serial_port
