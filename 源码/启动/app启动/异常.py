from __future__ import annotations
__all__=('启动错误',)#仅中文公开名

class 启动错误(Exception):
    '应用启动粘合层失败；可附带未激活条目元数据'

    def __init__(自身,消息:str,条目表:list|None=None):
        '记下消息与可选条目；失败 outcome 挂为 cause'
        条目表=条目表 if 条目表 is not None else []
        失败值=[]
        for 条目项 in 条目表:
            结果=条目项.get('outcome') if isinstance(条目项,dict) else None
            if isinstance(结果,dict) and 结果.get('kind')=='failed':
                错=结果.get('error')
                if isinstance(错,BaseException):
                    失败值.append(错)
        if len(失败值)>0:
            super().__init__(消息)
            if len(失败值)==1:
                自身.__cause__=失败值[0]
            else:
                自身.__cause__=ExceptionGroup('Plugin activation failures',失败值)
        else:
            super().__init__(消息)
        自身.entries=条目表
        自身.startup=None#启动日志切片
