'每个被关注会话的面板流和可见来源'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .挂载公共 import 获取会话
lazy from ..会话与工作树.来源 import 创建面板来源,创建可见来源
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[]


def 创建会话存储(上下文:上下文,存储表:dict)->tuple:
    '建每个会话共用的面板流缓存，以及卸载时关流的副作用'
    def 清流()->可调用:
        '卸下时关掉每一条面板流'
        def 关掉面板流():
            '逐个释放'
            for 存储项 in list(存储表.values()):
                存储项['release']()
            存储表.clear()
        return 关掉面板流

    def 会话存储(会话标识:str)->dict:
        '标签页、标题栏、新会话选项和创建卡片共用这一份'
        现有存储=存储表.get(会话标识)
        if 现有存储 is not None:
            return 现有存储
        范围=上下文.sessions.scope(会话标识)
        if 范围 is None:
            raise RuntimeError('forge-panel: Session '+str(会话标识)+' is not retained')

        def 打开(信号:object)->object:
            '打开这一会话的面板流'
            return 上下文.forgePanel.跟随(获取会话(上下文,会话标识),信号)

        面板=创建面板来源({'open':打开},上下文,会话标识)
        可见=创建可见来源(上下文,会话标识)

        def 释放效果()->可调用:
            '范围结束时关掉流并忘掉缓存'
            def 关掉会话流():
                '关流'
                面板.关闭()
                存储表.pop(会话标识,None)
            return 关掉会话流

        拆除=范围.副作用(释放效果,'forge-panel: release Session state')
        存储项={
            'panel':面板,
            'visibility':可见,
            'reviews':{},
            'release':拆除,
        }
        存储表[会话标识]=存储项
        return 存储项

    return 清流,会话存储
