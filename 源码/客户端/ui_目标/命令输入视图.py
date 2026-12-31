'右对齐的 /goal 输入气泡。开头的命令画成引用框，后面的陈述保持原文'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_渲染器 import 页面节点工具
lazy from .命令输入 import 目标命令
lazy from .样式_命令输入视图 import 样式模块,所有样式

__all__=['命令输入视图','命令输入规格','所有样式']

命令片段起点=0#斜杠在最前
命令片段终点=len(目标命令)+1#斜杠加命令名，不含后面的空格


@数据类(frozen=True)
class 命令输入规格:
    '气泡这一轮要读的字段。可见命令行已经去掉参数尾随空白'
    文本:str

    @classmethod
    def 从属性(类,属性:dict)->命令输入规格:
        '''原文节点收成气泡规格。
        node、node.data、node.data.text 缺席时抛 KeyError，聊天节点保证都给。
        text 是命令行原文，包含 /goal 与参数。
        '''
        return 类(文本=属性['node']['data']['text'])

    def 命令事实(自身)->dict:
        '交给用户文本工厂的已确认命令区间。这一段原文只认开头那个 /goal'
        return {'commands':({
            'start':命令片段起点,
            'end':命令片段终点,
            'name':目标命令,
        },)}


class 命令输入视图(组件):
    'command-input 节点的文本气泡。命令行交给用户文本工厂画引用框'
    __样式表__=所有样式
    必需份额=('node','renderFactorySlot')

    def 渲染(自身)->object:
        '泡里放用户文本工厂这一轮给出的节点'
        规格=命令输入规格.从属性(自身.属性)
        节点=自身.取工厂节点(规格)
        return div({
            'class':'row',
            'data-dsh-css':样式模块,
            'data-command-input':'',
            'role':'group',
            'aria-label':'指令输入',
        },div({'class':'stack','data-dsh-css':样式模块},
            div({'class':'bubble','data-dsh-css':样式模块},*节点)))

    def 取工厂节点(自身,规格:命令输入规格)->list:
        '开头那段 /goal 按已确认的命令画成引用框，其余保持原文'
        return 页面节点工具.收集节点(自身.属性['renderFactorySlot']('conversation.user.text',{
            'text':规格.文本,
            'facts':规格.命令事实(),
        }))
