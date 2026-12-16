'会话事件的运行时校验：信封、消息形、请求头形态。外来事件或日志在进入内核前都在这里核一次'
from ....基础设施.通用工具 import 是否非负安全整数
from .类型 import 会话事件信封字段,消息角色按类型,是否普通记录
from ..异常 import 会话错误
from .表面 import 校验会话事件数据

__all__=[
    '允许适配器键','是否普通记录','是否有提供方模型','断言支持的请求头','是否消息事件类型',
    '断言消息事件形','断言适配器默认','断言助手落定形','断言当前llm形','断言会话事件信封',
]

允许适配器键=frozenset(('reasoningEffort','maxTokens'))


def 是否有提供方模型(来源记录):
    '未知值是否携带当前的提供方/模型对'
    if not 是否普通记录(来源记录):
        return False
    提供方=来源记录.get('provider')
    模型=来源记录.get('model')
    return isinstance(提供方,str) and len(提供方)>0 and isinstance(模型,str) and len(模型)>0


def 断言支持的请求头(类型,数据,位置):
    '拒绝随旧增量编码一起移除的请求头词汇'
    if 类型=='request/header-delta':
        raise 会话错误(位置+' 使用了已不支持的旧版 request/header-delta 格式')
    if 类型=='request/header' and 是否普通记录(数据) and 数据.get('reason')=='fallback':
        raise 会话错误(位置+' 使用了已不支持的旧版 request/header 原因 "fallback"')


def 是否消息事件类型(类型):
    '五种携带已标识消息的事件类型'
    return 类型 in 消息角色按类型


def 断言消息事件形(事件,主题):
    '只校验安全回放一条消息所需的事件特有不变量'
    # 不是消息事件就跳过。消息必须有 id、角色、来源和内容
    类型=事件.get('type')
    if not 是否消息事件类型(类型):
        return
    数据=事件.get('data')
    载荷=数据 if 是否普通记录(数据) else None
    消息=载荷 if 类型=='user/message' else (载荷.get('message') if 载荷 is not None else None)
    if not 是否普通记录(消息) or not isinstance(消息.get('id'),str) or 消息['id']=='':
        raise 会话错误(主题+' 缺少已标识的消息')
    期望角色=消息角色按类型[类型]
    if 消息.get('role')!=期望角色:
        raise 会话错误(主题+' 消息角色必须是 "'+期望角色+'"')
    来源=消息.get('source')
    if not 是否普通记录(来源) or not isinstance(来源.get('kind'),str) or 来源['kind']=='':
        raise 会话错误(主题+' 消息来源非法')
    if not isinstance(消息.get('content'),list):
        raise 会话错误(主题+' 消息内容非法')
    # system、assistant、tool 再各自对来源种类
    if 类型=='system/message':
        if 来源['kind']!='system-prompt':
            raise 会话错误(主题+' 消息必须有 system-prompt 来源')
        return
    if 类型=='assistant/message':
        if 来源['kind']!='model' or not 是否有提供方模型(来源):
            raise 会话错误(主题+' 消息必须有模型来源')
        return
    if 类型!='tool/result':
        return
    调用号=来源.get('callId')
    if 来源['kind']!='tool' or not isinstance(调用号,str) or 调用号=='':
        raise 会话错误(主题+' 消息必须有工具来源')
    if 消息.get('toolCallId')!=调用号:
        raise 会话错误(主题+' 消息的工具调用 id 不一致')


def 断言适配器默认(默认标记,配置,下标,已给出):
    '校验从耐久请求头导入的适配器默认标记'
    if not 已给出:
        return
    位置=f'种子 request/header 下标 {下标} 的 adapterDefaults'
    合法=是否普通记录(默认标记)
    if 合法:
        for 键,标记 in 默认标记.items():
            合法=键 in 允许适配器键 and 标记 is True and (配置 or {}).get(键) is not None
            if not 合法:
                break
    if not 合法:
        raise 会话错误(f'{位置} 非法')


def 断言助手落定形(数据,类型,下标):
    '校验恢复会话生命周期逻辑直接使用的字段，不回放嵌入流'
    合法=(数据 is not None
        and 是否非负安全整数(数据.get('turn'))
        and 是否非负安全整数(数据.get('step'))
        and isinstance(数据.get('stream'),list))
    if not 合法:
        raise 会话错误(f'种子 {类型} 下标 {下标} 的落定字段非法')


def 断言当前llm形(事件,下标):
    '在种子/加载边界拒绝过时请求头与畸形消息'
    数据=事件.get('data')
    载荷=数据 if 是否普通记录(数据) else None
    if 事件.get('type')=='request/header':
        位置=f'种子 request/header 下标 {下标}'
        头表=载荷.get('header') if 载荷 is not None and 是否普通记录(载荷.get('header')) else None
        配置=头表.get('config') if 头表 is not None else None
        if not 是否有提供方模型(配置):
            raise 会话错误(f'{位置} 缺少 provider/model')
        推理力度=配置.get('reasoningEffort')
        if 推理力度 is not None and (not isinstance(推理力度,str) or len(推理力度)==0):
            raise 会话错误(f'{位置} 的 reasoningEffort 非法')
        断言适配器默认(
            头表.get('adapterDefaults') if 头表 is not None else None,
            配置,下标,
            'adapterDefaults' in 头表 if 头表 is not None else False)
        if 载荷.get('reason') not in ('initial','resume','change','series'):
            raise 会话错误(f'{位置} 的 reason 非法')
        if 'startsSeries' in 载荷 and 载荷['startsSeries'] is not True:
            raise 会话错误(f'{位置} 的 startsSeries 标记非法')
    类型=事件.get('type')
    if 类型=='assistant/attempt':
        断言助手落定形(载荷,类型,下标)
        return
    if not 是否消息事件类型(类型):
        return
    断言消息事件形(事件,f'种子 {类型} 下标 {下标}')
    if 类型=='assistant/message':
        断言助手落定形(载荷,类型,下标)


def 断言会话事件信封(事件信封,下标):
    '在一次 JSON 物化之后校验固定事件信封'
    位置=f'种子事件下标 {下标}'
    if not 是否普通记录(事件信封):
        raise 会话错误(f'{位置} 的事件信封非法')
    类型=事件信封.get('type')
    if 类型=='request/header-delta':
        raise 会话错误(f'{位置} 使用了已不支持的旧版 request/header-delta 格式')
    if any(字段名 not in 会话事件信封字段 for 字段名 in 事件信封):
        raise 会话错误(f'{位置} 的事件信封非法')
    合法=(isinstance(类型,str)
        and 是否非负安全整数(事件信封.get('seq'))
        and 是否非负安全整数(事件信封.get('time'))
        and 'data' in 事件信封
        and ('ignorable' not in 事件信封 or 事件信封['ignorable'] is True))
    if not 合法:
        raise 会话错误(f'{位置} 的事件信封非法')
    校验会话事件数据(事件信封,f'种子 {类型} 下标 {下标}')
    if 类型 in ('request/header','developer/message','system/message','user/message','assistant/attempt','assistant/message','tool/result'):
        断言当前llm形(事件信封,下标)
