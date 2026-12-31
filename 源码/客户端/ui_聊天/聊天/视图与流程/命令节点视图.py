'命令节点。普通命令优先走专用视图，没有专用视图就退回泛型卡'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_渲染器 import 页面节点工具
lazy from ..卡片.压缩命令卡 import 压缩命令卡
lazy from ..卡片.泛型命令卡 import 泛型命令卡
lazy from .渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_聊天视图 import 样式模块,所有样式

__all__=['命令节点视图','手动压缩节点视图','所有样式']


@数据类(frozen=True)
class 命令规格:
    'node 非记录当空。data 可空，name 非字符串当空串。无 renderSlot 只用泛型卡。'
    命令:object=None
    名称:str=''
    翻译:object=None
    渲染槽:object=None


@数据类(frozen=True)
class 压缩命令规格:
    'node 非记录当空。data 可空。compaction 缺席不画检查点。'
    命令:object=None
    压缩:object=None
    翻译:object=None


class 命令规格读取:
    '命令份额的归一'
    @staticmethod
    def 读命令规格(属性:dict)->命令规格:
        '份额只在这里读一次，渲染只读字段'
        节点=属性['node'] if 'node' in 属性 else None
        if type(节点) is not dict:
            节点={}
        命令=节点['data'] if 'data' in 节点 else None
        if type(命令) is not dict:
            命令={}
        原名=命令['name'] if 'name' in 命令 else None
        名称=原名 if type(原名) is str else ''
        槽=属性['renderSlot'] if 'renderSlot' in 属性 else None
        return 命令规格(
            命令=命令,
            名称=名称,
            翻译=属性['t'] if 't' in 属性 else None,
            渲染槽=槽 if callable(槽) else None,
        )

    @staticmethod
    def 读压缩命令规格(属性:dict)->压缩命令规格:
        '份额只在这里读一次，渲染只读字段'
        节点=属性['node'] if 'node' in 属性 else None
        if type(节点) is not dict:
            节点={}
        数据=节点['data'] if 'data' in 节点 else None
        if type(数据) is not dict:
            数据={}
        return 压缩命令规格(
            命令=数据['command'] if 'command' in 数据 else None,
            压缩=数据['compaction'] if 'compaction' in 数据 else None,
            翻译=属性['t'] if 't' in 属性 else None,
        )


class 命令节点视图(组件):
    '普通命令。有同名专用视图时让给槽位'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#命令载荷与专用视图都在节点数据里

    def 子组件(自身)->tuple:
        '没有专用视图时画这一张泛型卡'
        规格=命令规格读取.读命令规格(自身.属性)
        return (('卡',泛型命令卡,{
            'node':规格.命令,
            't':规格.翻译,
        }),)

    def 渲染(自身)->object:
        '槽位节点优先。槽位没画出来时用泛型卡的坑顶上'
        规格=命令规格读取.读命令规格(自身.属性)
        节点=[]
        if 规格.渲染槽 is not None:
            节点=页面节点工具.收集节点(规格.渲染槽(
                'conversation.chat.commandview',
                {'node':规格.命令,'t':规格.翻译},
                {'entryKey':规格.名称},
            ))
        if len(节点)==0:
            回退=自身.取坑('卡')
            if 回退 != None:
                节点=[回退]
        return div({'class':'callRow','data-dsh-css':样式模块},*节点)


class 手动压缩节点视图(组件):
    '手动压缩命令和它的检查点画在一起'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#命令与检查点都在节点数据里

    def 子组件(自身)->tuple:
        '一张压缩命令卡。检查点有没有由份额决定'
        规格=命令规格读取.读压缩命令规格(自身.属性)
        属性={'node':规格.命令,'t':规格.翻译}
        if 规格.压缩 is not None:
            属性['compaction']=规格.压缩
        return (('卡',压缩命令卡,属性),)

    def 渲染(自身)->object:
        '命令行里只放压缩命令卡的坑'
        坑=自身.取坑('卡')
        子=[] if 坑 == None else [坑]
        return div({'class':'callRow','data-dsh-css':样式模块},*子)
