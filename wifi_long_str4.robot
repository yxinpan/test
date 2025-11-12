*** Settings ***
Library           WindowsSerialLibrary.py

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

*** Test Cases ***
wifi长连接压测
    open_serial_port   ${COM_PORT}    ${BAUDRATE}

    ${login_result}=    debian_login
    ...    username=${USERNAME}
    ...    password=${PASSWORD}
    ...    login_prompt=${LOGIN_PROMPT}
    ...    password_prompt=${PASSWORD_PROMPT}
    ...    success_prompt=${SUCCESS_PROMPT}
    ...    timeout=${TIMEOUT}

    Should Be True    ${login_result.success}    ${login_result.error}
    Should Contain    ${login_result.output}    ${SUCCESS_PROMPT}
 
        execute_command    command=ip link set wlan0 up
        execute_command    command=nmcli dev wifi list
        execute_command    command=nmcli dev wifi connect "TEST-h" password "12345678"
    FOR        ${i}       IN RANGE    1000
        execute_command    command=ping -c 2 -W 3 8.8.8.8   
        Log    ${i}    
    END
        ${status}=    execute_command    ip link set wlan0 down 
    close_serial_port