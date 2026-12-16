'按会话的沙箱模式覆盖：会话日志即存储'
沙盒模式表=('read-only','workspace-write','danger-full-access')

def 折叠沙盒模式(状态,事件):
    '最后一条 sandbox/mode 覆盖之前的折叠结果。事件字典只在这里读'
    if 事件['type']!='sandbox/mode':
        return 状态
    return 事件['data']['mode']

def 生效沙盒模式(事件列表):
    '会话的沙箱模式覆盖。日志里没有 sandbox/mode 则为 None，调用方再应用部署默认'
    if 事件列表 is None:
        return None
    状态=None
    for 事件 in 事件列表:
        状态=折叠沙盒模式(状态,事件)
    return 状态

def 设沙盒模式(会话,模式):
    '会话沙箱模式覆盖的唯一写入：追加一条 sandbox/mode'
    会话.追加('sandbox/mode',{'mode':模式})
