'''TUI 内建斜杠命令。认不出的一律交给 commands 服务'''
from __future__ import annotations
__all__=['命令工具']

class 命令工具:
    '斜杠命令的识别与派发'
    @staticmethod
    def 执行(应用:object,行:str)->bool:
        '处理一条内建命令；不是斜杠命令就交回 False'
        # 斜杠才是命令，否则交回让撰写器发送
        文本=行.strip()
        if not 文本.startswith('/'):
            return False
        片=文本.split(' ',1)
        名=片[0]
        参数=片[1].strip() if len(片)>1 else ''
        # 退出、帮助、会话和模型
        if 名 in ('/quit','/q'):
            应用.请求退出()
        elif 名 in ('/help','/?'):
            应用.打开帮助()
        elif 名=='/new':
            应用.新建会话()
        elif 名=='/resume':
            应用.打开恢复()
        elif 名=='/model':
            应用.切换模型(参数)
        # on、off 直接设，别的参数就翻转
        elif 名=='/plan':
            if 参数 in ('on','开','启用'):
                应用.设计划模式(True)
            elif 参数 in ('off','关','关闭'):
                应用.设计划模式(False)
            else:
                应用.切换计划()
        # 界面动作；不认识的名字交给 commands
        elif 名=='/clear':
            应用.清空转录()
        elif 名=='/status':
            应用.打开状态()
        elif 名=='/detail':
            if 参数=='':
                应用.通知('用法：/detail <调用号>','警告')
            else:
                应用.展开详情(参数)
        elif 名=='/density':
            应用.切换密度(参数)
        elif 名=='/reasoning':
            应用.切换推理()
        elif 名=='/history':
            应用.打开历史()
        else:
            return 应用.发命令给服务(文本)
        return True
