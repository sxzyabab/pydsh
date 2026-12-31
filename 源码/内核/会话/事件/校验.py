'会话事件的运行时校验：数据形、消息形、请求头形态与表面数据。外来事件或日志在进入内核前都在这里核一次'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....基础设施.通用工具 import 是否整值数
lazy from .类型 import 消息角色按类型,会话词表工具
lazy from ..异常 import 会话错误,表面错误
lazy from .表面 import 表面查询工具
if 仅类型检查:
    from .信封 import 会话事件

__all__=['允许适配器键','事件校验工具']

允许适配器键=frozenset(('reasoningEffort','maxTokens'))

class 事件校验工具:
    '外来事件在进入日志前的一次校验。方法只读事件，不改任何状态'

    @staticmethod
    def 断言数据(事件:会话事件,主题:str):
        '拒绝非规范请求头字段、开发者角色与内容、以及自相矛盾的工具失败元数据'
        数据=事件.数据
        类型=事件.类型
        #表面上的消息：developer 角色要和 tool-change 成对，追加工具时才要 headerSeq
        if 表面查询工具.是否可进表面类型(类型) and 会话词表工具.是否普通记录(数据):
            消息=数据 if 类型=='user/message' else 数据.get('message')
            if 会话词表工具.是否普通记录(消息):
                if (类型=='developer/message')!=(消息.get('role')=='developer'):
                    raise 表面错误(主题+' developer/message 与 developer 角色必须同时出现')
                内容=消息.get('content')
                if 消息.get('role')!='developer' and isinstance(内容,list):
                    for 块 in 内容:
                        if 会话词表工具.是否普通记录(块) and 块.get('type') in ('tool-addition','tool-removal'):
                            raise 表面错误(主题+' tool-change 块要求 developer 角色')
                if 类型=='developer/message' and isinstance(内容,list):
                    有追加=False
                    for 块 in 内容:
                        if not 会话词表工具.是否普通记录(块):
                            continue
                        块类型=块.get('type')
                        if 块类型 not in ('tool-addition','tool-removal'):
                            continue
                        工具名=块.get('toolName')
                        if not isinstance(工具名,str) or len(工具名)==0:
                            raise 表面错误(f'{主题} {块类型} 需要非空 toolName')
                        if 块类型=='tool-addition':
                            有追加=True
                            if 'tool' in 块:
                                raise 表面错误(主题+' tool-addition 必须省略内联 tool 定义')
                    if 有追加:
                        头序号=数据.get('headerSeq')
                        if not (是否整值数(头序号) and 头序号>=0):
                            raise 表面错误(主题+' 恰好在存在工具追加时需要 headerSeq')
                    elif 'headerSeq' in 数据:
                        raise 表面错误(主题+' 恰好在存在工具追加时需要 headerSeq')
        #请求头不许带 system，也不许留空的 tools 或 adapterDefaults
        if 类型=='request/header':
            if not 会话词表工具.是否普通记录(数据):
                raise 表面错误(主题+' 的 data 必须是对象')
            头=数据.get('header')
            if not 会话词表工具.是否普通记录(头):
                raise 表面错误(主题+' 的 header 必须是对象')
            if 'system' in 头:
                raise 表面错误(主题+' 必须省略 header.system；改用 system/message')
            工具=头.get('tools')
            if isinstance(工具,list) and len(工具)==0:
                raise 表面错误(主题+' 必须省略空的 tools')
            默认=头.get('adapterDefaults')
            if 会话词表工具.是否普通记录(默认) and len(默认)==0:
                raise 表面错误(主题+' 必须省略空的 adapterDefaults')
        #工具结果一旦带 error，消息必须标成失败
        elif 类型=='tool/result':
            if not 会话词表工具.是否普通记录(数据):
                raise 表面错误(主题+' 的 data 必须是对象')
            if 'error' not in 数据:
                return
            消息=数据.get('message')
            if (not 会话词表工具.是否普通记录(消息)) or 消息.get('isError') is not True:
                raise 表面错误(主题+' 的 error 要求 message.isError === true')

    @staticmethod
    def 是否消息事件类型(类型:str)->bool:
        '五种携带已标识消息的事件类型'
        return 类型 in 消息角色按类型

    @staticmethod
    def 是否有提供方模型(来源记录:object)->bool:
        '未知值是否携带当前的提供方/模型对'
        if not 会话词表工具.是否普通记录(来源记录):
            return False
        提供方=来源记录.get('provider')
        模型=来源记录.get('model')
        return isinstance(提供方,str) and len(提供方)>0 and isinstance(模型,str) and len(模型)>0

    @staticmethod
    def 断言支持的请求头(类型:str,数据:object,位置:str):
        '拒绝随旧增量编码一起移除的请求头词汇'
        if 类型=='request/header-delta':
            raise 会话错误(位置+' 使用了已不支持的旧版 request/header-delta 格式')
        if 类型=='request/header' and 会话词表工具.是否普通记录(数据) and 数据.get('reason')=='fallback':
            raise 会话错误(位置+' 使用了已不支持的旧版 request/header 原因 "fallback"')

    @staticmethod
    def 断言消息事件形(事件:会话事件,主题:str):
        '只校验安全回放一条消息所需的事件特有不变量'
        #不是消息事件就跳过。消息必须有 id、角色、来源和内容
        类型=事件.类型
        if not 事件校验工具.是否消息事件类型(类型):
            return
        数据=事件.数据
        载荷=数据 if 会话词表工具.是否普通记录(数据) else None
        消息=载荷 if 类型=='user/message' else (载荷.get('message') if 载荷 is not None else None)
        if not 会话词表工具.是否普通记录(消息) or not isinstance(消息.get('id'),str) or 消息['id']=='':
            raise 会话错误(主题+' 缺少已标识的消息')
        期望角色=消息角色按类型[类型]
        if 消息.get('role')!=期望角色:
            raise 会话错误(主题+' 消息角色必须是 "'+期望角色+'"')
        来源=消息.get('source')
        if not 会话词表工具.是否普通记录(来源) or not isinstance(来源.get('kind'),str) or 来源['kind']=='':
            raise 会话错误(主题+' 消息来源非法')
        if not isinstance(消息.get('content'),list):
            raise 会话错误(主题+' 消息内容非法')
        #system、assistant、tool 再各自对来源种类
        if 类型=='system/message':
            if 来源['kind']!='system-prompt':
                raise 会话错误(主题+' 消息必须有 system-prompt 来源')
            return
        if 类型=='assistant/message':
            if 来源['kind']!='model' or not 事件校验工具.是否有提供方模型(来源):
                raise 会话错误(主题+' 消息必须有模型来源')
            return
        if 类型!='tool/result':
            return
        调用号=来源.get('callId')
        if 来源['kind']!='tool' or not isinstance(调用号,str) or 调用号=='':
            raise 会话错误(主题+' 消息必须有工具来源')
        if 消息.get('toolCallId')!=调用号:
            raise 会话错误(主题+' 的消息工具调用 id 不一致')

    @staticmethod
    def 断言适配器默认(默认标记:object,配置:dict|None,下标:int,已给出:bool):
        '校验从耐久请求头导入的适配器默认标记'
        if not 已给出:
            return
        位置=f'种子 request/header 下标 {下标} 的 adapterDefaults'
        合法=会话词表工具.是否普通记录(默认标记)
        if 合法:
            for 键,标记 in 默认标记.items():
                合法=键 in 允许适配器键 and 标记 is True and (配置 or {}).get(键) is not None
                if not 合法:
                    break
        if not 合法:
            raise 会话错误(f'{位置} 非法')

    @staticmethod
    def 断言助手落定形(数据:object,类型:str,下标:int):
        '校验恢复会话生命周期逻辑直接使用的字段，不回放嵌入流'
        回合=数据.get('turn') if 数据 is not None else None
        步骤=数据.get('step') if 数据 is not None else None
        合法=(数据 is not None
            and 是否整值数(回合) and 回合>=0
            and 是否整值数(步骤) and 步骤>=0
            and isinstance(数据.get('stream'),list))
        if not 合法:
            raise 会话错误(f'种子 {类型} 下标 {下标} 的落定字段非法')

    @staticmethod
    def 断言当前llm形(事件:会话事件,下标:int):
        '在种子/加载边界拒绝过时请求头与畸形消息'
        数据=事件.数据
        载荷=数据 if 会话词表工具.是否普通记录(数据) else None
        if 事件.类型=='request/header':
            位置=f'种子 request/header 下标 {下标}'
            头表=载荷.get('header') if 载荷 is not None and 会话词表工具.是否普通记录(载荷.get('header')) else None
            配置=头表.get('config') if 头表 is not None else None
            if not 事件校验工具.是否有提供方模型(配置):
                raise 会话错误(f'{位置} 缺少 provider/model')
            推理力度=配置.get('reasoningEffort')
            if 推理力度 is not None and (not isinstance(推理力度,str) or len(推理力度)==0):
                raise 会话错误(f'{位置} 的 reasoningEffort 非法')
            事件校验工具.断言适配器默认(
                头表.get('adapterDefaults') if 头表 is not None else None,
                配置,下标,
                'adapterDefaults' in 头表 if 头表 is not None else False)
            if 载荷.get('reason') not in ('initial','resume','change','series'):
                raise 会话错误(f'{位置} 的 reason 非法')
            if 'startsSeries' in 载荷 and 载荷['startsSeries'] is not True:
                raise 会话错误(f'{位置} 的 startsSeries 标记非法')
        类型=事件.类型
        if 类型=='assistant/attempt':
            事件校验工具.断言助手落定形(载荷,类型,下标)
            return
        if not 事件校验工具.是否消息事件类型(类型):
            return
        事件校验工具.断言消息事件形(事件,f'种子 {类型} 下标 {下标}')
        if 类型=='assistant/message':
            事件校验工具.断言助手落定形(载荷,类型,下标)

    @staticmethod
    def 断言信封与位置(事件:会话事件,下标:int):
        '在已由 从原始 造出对象之后，校验种子位置上的事件'
        位置=f'种子事件下标 {下标}'
        事件校验工具.断言数据(事件,位置)
        if 事件.类型 in ('request/header','developer/message','system/message','user/message','assistant/attempt','assistant/message','tool/result'):
            事件校验工具.断言当前llm形(事件,下标)
