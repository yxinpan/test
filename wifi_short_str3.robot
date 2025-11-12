*** Settings ***
Library           WindowsSerialLibrary.py
Library           Collections
*** Variables ***
${COM_PORT}       COM3
${BAUDRATE}       115200
${USERNAME}       root
${PASSWORD}       123456
${LOGIN_PROMPT}    login:
${PASSWORD_PROMPT}    Password:
${SUCCESS_PROMPT}    root@
${TIMEOUT}        15
${LOG_FILE}       serial_output.log
# 增加串口超时和缓冲区设置
${READ_TIMEOUT}   30
${WRITE_TIMEOUT}  30
${RX_BUFFER_SIZE}  10240
${TX_BUFFER_SIZE}  10240

*** Test Cases ***
wifi短连接压测
    open_serial_port   ${COM_PORT}    ${BAUDRATE}

    ${login_result}=    debian_login
    ...    username=${USERNAME}
    ...    password=${PASSWORD}
    ...    login_prompt=${LOGIN_PROMPT}
    ...    password_prompt=${PASSWORD_PROMPT}
    ...    success_prompt=${SUCCESS_PROMPT}
    ...    timeout=${TIMEOUT}

    Should Be True    ${login_result.success}    ${login_result.error}
    
    FOR    ${i}    IN RANGE    1000
        Log    开始第${i+1}次循环测试
        
        TRY
            execute_command    command=ip link set wlan0 up    timeout=10
            Sleep    3s

            execute_command    command=nmcli dev wifi connect "TEST-h" password "12345678"    timeout=45
            Sleep    5s

            执行并验证Ping    8.8.8.8

            execute_command    command=ip link set wlan0 down    timeout=10
            Sleep    3s
            
            Log    第${i+1}次测试成功完成
        EXCEPT    AS    ${error}
            Log    第${i+1}次测试失败: ${error}
            Run Keyword And Ignore Error    execute_command    command=nmcli connection delete "TEST-h"
            Run Keyword And Ignore Error    execute_command    command=ip link set wlan0 down
            Sleep    5s
        END
        IF    ${i} > 0 and ${i} % 50 == 0
            Sleep    10s
        ELSE
            Sleep    2s
        END
    END   
    close_serial_port
    
*** Keywords ***
检查系统状态
    [Arguments]    ${iteration}
    IF    ${iteration} % 10 == 0
        execute_command    command=free -h    timeout=10
        execute_command    command=ps aux | grep -E "(nmcli|NetworkManager)" | head -5    timeout=10
        execute_command    command=journalctl -n 10 --no-pager    timeout=15
    END
执行并验证Ping
    [Arguments]    ${host}     ${count}=3    ${timeout}=5
    ${result}=    execute_command    
    ...    command=ping -c ${count} -W ${timeout} ${host}
    ...    timeout=${${count} * ${timeout} + 10}
    
    Should Be True    ${result.success}    Ping命令执行失败: ${result.error}
    Should Contain    ${result.output}    64 bytes from    Ping未收到响应
    RETURN    ${result}