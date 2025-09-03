@echo off
echo Starting Chatlog Server...

REM Try method 1: Use decrypted db_storage directory
echo Trying method 1: Using decrypted data directory...
chatlog server --work-dir "C:\Users\Administrator\xwechat_files\wxid_6lwof2u1u46j22_5112\db_storage"

if errorlevel 1 (
    echo.
    echo Method 1 failed, trying method 2: Using full data directory...
    chatlog server --work-dir "C:\Users\Administrator\xwechat_files\wxid_6lwof2u1u46j22_5112"
)

if errorlevel 1 (
    echo.
    echo All methods failed. Please check your data paths.
    echo Press any key to exit...
    pause > nul
)