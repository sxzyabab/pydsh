from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ....ui_基础界面组件 import 结构化块
lazy from ....ui_基础界面组件 import 组件
lazy from .用户消息项 import (
    待插话泡,
    待提交泡,
    用户消息行,
    用户消息节点视图,
    所有样式,
)
lazy from .消息失败项 import 重试节点视图,回合错误节点视图,回合满令牌节点视图
lazy from .上下文注入行 import 上下文消息节点视图
lazy from .压缩项 import 压缩项
lazy from ..样式_消息项 import 样式模块
lazy from ..视图与流程.渲染条目 import 聊天变了,会话变了,投影变了

__all__=[
    '待插话泡','待提交泡','用户消息节点视图','用户消息行',
    '上下文消息节点视图','压缩节点视图','重试节点视图','回合错误节点视图',
    '回合满令牌节点视图','未知节点视图','所有样式',
]


class 压缩节点视图(压缩项):
    '自动压缩标记。节点数据在 compaction.data 上'

    def 规格源(自身)->dict:
        '从节点里取出压缩记录'
        属性=自身.属性
        节点=属性['node'] if 'node' in 属性 and type(属性['node']) is dict else {}
        return {'node':节点['data'] if 'data' in 节点 else None}


class 未知节点视图(组件):
    '不认识的表面。用 JSON 块留下原始数据'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#原始载荷从节点数据来

    def 子组件(自身)->tuple:
        '一个 JSON 块，载荷由这一轮的节点数据给出'
        节点=自身.属性['node'] if 'node' in 自身.属性 and type(自身.属性['node']) is dict else {}
        数据=节点['data'] if 'data' in 节点 and type(节点['data']) is dict else {}
        种类=数据['type'] if 'type' in 数据 else None

        def 截断(总:int)->str:
            '截断脚'
            return f'… 已截断，共 {总} 字符'

        return (('块',结构化块,{
            'label':f'未知 surface 事件：{种类}',
            'payload':数据['data'] if 'data' in 数据 else None,
            'truncatedLabel':截断,
        }),)

    def 渲染(自身)->object:
        '上下文行只是一层缩进容器，里面是那个 JSON 块'
        坑=自身.取坑('块')
        return div({'class':'contextRow','data-dsh-css':样式模块}) if 坑 == None else div(
            {'class':'contextRow','data-dsh-css':样式模块},坑)
