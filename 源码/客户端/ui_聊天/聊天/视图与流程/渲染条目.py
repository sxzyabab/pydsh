'渲染条目的身份。与呈现模式无关，只认节点键、组键与组内部分'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .....基础设施.通用工具 import 紧凑json编码
lazy from .....工具.值 import 带值弱映射

__all__=[
    '渲染条目','渲染条目读取',
    '聊天行锚','聊天锚表','聊天锚表页状态',
    '聊天变了','会话变了','投影变了','呈现变了','会话列表变了',
]

聊天锚表页状态='聊天行锚表'

#聊天快照会变的事实名。发布方是对话绑定、界面会话、投影集合与转录视图策略
聊天变了='conversation/session-changed'#对话绑定广播
会话变了='session/view-invalidated'#界面会话广播
投影变了='session/projections-invalidated'#投影集合广播
呈现变了='chat/transcript-changed'#转录视图策略广播
会话列表变了='session/list-changed'#会话列表适配层广播


class 聊天行锚:
    'DOM 只留空标记，锚值与回合号在这张记录上'
    def __init__(自身,元素:object):
        '先绑行根，其余字段由所属座位每次提交时写入'
        自身.元素=元素
        自身.锚键=None
        自身.键=None
        自身.组键=None
        自身.种类=''
        自身.组分=None
        自身.回合号=None
        自身.成组=False


class 聊天锚表:
    '行根到行记录的映射，按登记顺序。桥保证同一节点返回同一句柄，所以根本身就是身份'
    def __init__(自身):
        '还没有行'
        自身.行=带值弱映射()

    def 登记(自身,行记录:聊天行锚):
        '登记或就地换掉同一元素上的记录。值仍是同一条时映射自己会跳过'
        自身.行.set(行记录.元素,行记录)

    def 注销(自身,行记录:聊天行锚):
        '座位拆除时撤掉自己那一行'
        if 自身.行.get(行记录.元素) is 行记录:
            自身.行.delete(行记录.元素)

    def 取(自身,元素:object)->聊天行锚|None:
        '按行根取记录。没有就是 None'
        return 自身.行.get(元素)

    def 全部(自身)->object:
        '按登记顺序交出全部记录'
        return 自身.行.values


@数据类(frozen=True)
class 渲染条目:
    '仅 node 或 group。key、groupPart 可空。group 无组分。'
    种类:str
    条目键:object=None
    组内部分:object=None


class 渲染条目读取:
    '外部渲染条目的收窄'
    @staticmethod
    def 读渲染条目(条目:object)->渲染条目:
        '外部条目只在这里读一次。形状不对由断言指出'
        if type(条目) is not dict:
            raise ValueError('渲染条目必须是 dict，收到：'+repr(条目))
        if 'kind' not in 条目:
            raise ValueError('渲染条目缺 kind 键：'+repr(条目))
        种类=条目['kind']
        if 种类=='node':
            键=条目['key'] if 'key' in 条目 else None
            组分=条目['groupPart'] if 'groupPart' in 条目 else None
            return 渲染条目(种类='node',条目键=键,组内部分=组分)
        if 种类=='group':
            键=条目['key'] if 'key' in 条目 else None
            return 渲染条目(种类='group',条目键=键)
        raise ValueError('渲染条目的 kind 不认识：'+repr(条目))

    @staticmethod
    def 聊天渲染键(条目:object)->str:
        '渲染位置身份。同一位置跨轮保持同一个键'
        规格=渲染条目读取.读渲染条目(条目)
        if 规格.种类=='node':
            return 紧凑json编码(['node',规格.条目键,规格.组内部分])
        return 紧凑json编码(['group',规格.条目键])
