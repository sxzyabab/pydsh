'会话持久化失败'
from __future__ import annotations

__all__=[#仅中文公开名
    '持久化错误','会话持久化损坏错误','会话格式不支持错误',
    '会话持久化未找到错误','会话已存在错误','会话已有写主错误','会话只读错误',
    '会话句柄已关闭错误','会话删除不支持错误',
]

class 持久化错误(Exception):
    '会话持久化包的异常基类'

class 会话持久化损坏错误(持久化错误):
    '后端读取成功后，耐久会话内容未通过校验'
    def __init__(自身,消息:str,原因:object=None):
        '记下稳定损坏上下文与原始校验失败'
        super().__init__(消息)
        if 原因 is not None:
            自身.__cause__=原因
        自身.name='SessionPersistenceCorruptionError'#协议名，上层按它识别

class 会话格式不支持错误(持久化错误):
    '已存日志完好，但本运行时无法忠实解释'
    def __init__(自身,消息:str,位置:dict|None=None):
        '记下无法解释原因与可选产物位置'
        super().__init__(消息)
        自身.name='SessionFormatUnsupportedError'#协议名，上层按它识别
        自身.位置=位置

class 会话持久化未找到错误(持久化错误):
    '请求的已存会话不存在'
    def __init__(自身,标识:str):
        '记下缺失身份'
        自身.id=标识
        super().__init__(f'会话 {标识!r} 不存在')
        自身.name='SessionPersistenceNotFoundError'#协议名，上层按它识别

class 会话已存在错误(持久化错误):
    '创建时会话 id 已存在'
    def __init__(自身,标识:str):
        '记下冲突身份'
        自身.id=标识
        super().__init__(f'会话 {标识!r} 已经存在')
        自身.name='SessionAlreadyExistsError'#协议名，上层按它识别

class 会话已有写主错误(持久化错误):
    '写打开时所有权已被占用'
    def __init__(自身,标识:str):
        '记下被争用的会话身份'
        自身.id=标识
        super().__init__(f'会话 {标识!r} 已被另一个写者持有')
        自身.name='SessionAlreadyOwnedError'#协议名，上层按它识别

class 会话只读错误(持久化错误):
    '读句柄上拒绝变更操作'
    def __init__(自身,标识:str,操作:str):
        '记下会话与被拒操作'
        自身.id=标识
        自身.操作=操作
        super().__init__(f'会话 {标识!r} 的句柄是只读的，不能 {操作}')
        自身.name='SessionReadOnlyError'#协议名，上层按它识别

class 会话删除不支持错误(持久化错误):
    '后端报告 delete: false 时仍被要求预留删除'
    def __init__(自身,标识:str):
        '记下被拒的会话身份'
        自身.id=标识
        super().__init__(f'会话 {标识!r} 所在的后端不支持删除')
        自身.code='SESSION_DELETE_UNSUPPORTED'#协议码，上层按它识别

class 会话句柄已关闭错误(持久化错误):
    '已关闭句柄上的操作'
    def __init__(自身,标识:str,操作:str):
        '记下会话与被拒操作'
        自身.id=标识
        自身.操作=操作
        super().__init__(f'会话 {标识!r} 的句柄已关闭，不能 {操作}')
        自身.name='SessionHandleClosedError'#协议名，上层按它识别
