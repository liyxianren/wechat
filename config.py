import os

class Config:
    SECRET_KEY = 'your-secret-key-here'
    DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', 'sk-d6f1e21b9c14466f916839ccff593d42')
    DEEPSEEK_BASE_URL = 'https://api.deepseek.com/v1'
    CHATLOG_API_V1 = 'http://localhost:5030/api/v1'
    
    # Flask应用配置
    APP_HOST = '127.0.0.1'
    APP_PORT = 5000
    DEBUG = True

# 支持多个微信账号
ACCOUNTS = {
    '6lwof2u1u46j22_5112': {
        'name': 'wxid_6lwof2u1u46j22_5112',
        'data_dir': r'C:\Users\Administrator\xwechat_files\wxid_6lwof2u1u46j22_5112',
        'work_dir': r'C:\Users\Administrator\Desktop\wechat_log\data\wxid_6lwof2u1u46j22_5112',
        'key': '007cfaadff5f40ba8f8f53b6ca7b9c2773b1262cc2e04f3583aa330eaac64b10'
    },
}

# 当前激活的账号
Config.CURRENT_ACCOUNT = None
Config.ACCOUNTS = ACCOUNTS

# 动态账号管理器
class AccountManager:
    @staticmethod
    def get_current_account():
        """获取当前激活的账号，如果没有则返回第一个可用账号"""
        if Config.CURRENT_ACCOUNT:
            return Config.CURRENT_ACCOUNT
        
        # 如果没有当前账号，尝试使用第一个可用账号
        if Config.ACCOUNTS:
            first_account_key = list(Config.ACCOUNTS.keys())[0]
            Config.CURRENT_ACCOUNT = Config.ACCOUNTS[first_account_key]
            return Config.CURRENT_ACCOUNT
        
        return None
    
    @staticmethod
    def has_accounts():
        """检查是否有配置的账号"""
        return len(Config.ACCOUNTS) > 0
    
    @staticmethod
    def switch_account(account_key):
        if account_key in Config.ACCOUNTS:
            Config.CURRENT_ACCOUNT = Config.ACCOUNTS[account_key]
            return True
        return False
    
    @staticmethod
    def get_all_accounts():
        return Config.ACCOUNTS
    
    @staticmethod
    def add_account(account_key, name, data_dir, work_dir, key):
        """添加新账号，如果是第一个账号则自动设为当前账号"""
        Config.ACCOUNTS[account_key] = {
            'name': name,
            'data_dir': data_dir,
            'work_dir': work_dir,
            'key': key
        }
        
        # 如果是第一个账号，自动设为当前账号
        if Config.CURRENT_ACCOUNT is None:
            Config.CURRENT_ACCOUNT = Config.ACCOUNTS[account_key]
        
        return True