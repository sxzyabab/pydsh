'回合触发节点。非人类回合触发的一张可展开说明'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from datetime import datetime as 日期时间,timezone as 时区
lazy from pywebbridge.元素 import button,div,p,section,span,text,time
lazy from ....ui_基础界面组件 import 图标,具名图标
lazy from ....ui_基础界面组件 import 组件
lazy from .上下文体 import 正文画法,所有样式 as 上下文体样式
lazy from ..行与项.回合触发 import 回合触发来源
lazy from ..卡片.消息铬 import 消息时钟
lazy from .渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_回合触发节点视图 import 样式模块,所有样式 as 触发样式

__all__=['回合触发节点视图','所有样式']

所有样式=[*触发样式,*上下文体样式]


class 图标位(span):
    '触发节点的图标位。没有图标时留空座，保持缩进对齐'
    def __init__(自身,图标:object=None):
        super().__init__({'class':'icon','data-dsh-css':样式模块,'aria-hidden':'true'},图标)

图标名表=frozendict({
    'request':'browse-16',
    'goal':'goal-16',
    'agent':'send-14',
    'team':'agent-preset-16',
    'subagent':'agent-preset-16',
    'github':'branch-16',
    'webhook':'globe-14',
    'schedule':'queue-14',
    'job':'queue-14',
    'plugin':'cordis-plugin-14',
})


@数据类(frozen=True)
class 回合触发规格:
    'node 非记录当空，time 非数字当 0。content 缺席则正文空，icon 未知回落 browse-16。'
    标题:str=''
    图标名:str='browse-16'
    时钟:str=''
    时刻:str=''
    材料:object=None


class 回合触发规格读取:
    '回合触发份额与时刻文字的归一'
    @staticmethod
    def 时刻文本(毫秒:int|float)->str:
        '非法时间留空，不把整条触发画崩'
        try:
            return 日期时间.fromtimestamp(毫秒/1000,时区.utc).isoformat()
        except (OverflowError,OSError,ValueError):
            return ''

    @staticmethod
    def 读回合触发规格(属性:dict)->回合触发规格:
        '份额只在这里读一次，渲染只读字段'
        节点=属性['node'] if 'node' in 属性 else None
        if type(节点) is not dict:
            节点={}
        数据=节点['data'] if 'data' in 节点 else None
        if type(数据) is not dict:
            数据={}
        详情=回合触发来源.回合触发详情(数据)
        图标代码=详情['icon'] if 'icon' in 详情 else None
        图标名=图标名表[图标代码] if 图标代码 in 图标名表 else 'browse-16'
        原毫秒=数据['time'] if 'time' in 数据 else 0
        if type(原毫秒) not in (int,float) or type(原毫秒) is bool:
            毫秒=0
        else:
            毫秒=原毫秒
        材料=数据['content'] if 'content' in 数据 else None
        return 回合触发规格(
            标题=详情['title'] if 'title' in 详情 else '',
            图标名=图标名,
            时钟=消息时钟.格式化消息时钟(毫秒),
            时刻=回合触发规格读取.时刻文本(毫秒),
            材料=材料,
        )


class 回合触发节点视图(组件):
    '非人类回合触发的可展开说明'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#触发来源与内容从节点数据来

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，开合留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False

    def 体号(自身)->str:
        '展开正文的 id。按实例身份算，跨轮稳定'
        return 'trigger-body-'+str(id(自身))

    def 切换(自身,事件:object=None):
        '翻转说明'
        自身.打开=not 自身.打开
        自身.刷新()

    def 渲染(自身)->object:
        '标题、时间、箭头与展开正文'
        规格=回合触发规格读取.读回合触发规格(自身.属性)
        #这一轮把头绑上开合，展开才指向正文
        头属性={
            'class':'header',
            'data-dsh-css':样式模块,
            'type':'button',
            'aria-expanded':'true' if 自身.打开 else 'false',
            '被点击时':自身.切换,
        }
        if 自身.打开:
            头属性['aria-controls']=自身.体号()
        图=图标(规格.图标名,{})
        座=图标位(图)
        箭头=具名图标.下chevron14({
            'class':'openChevron' if 自身.打开 else 'chevron',
        })
        头=button(头属性,
            座,
            span({'class':'title','data-dsh-css':样式模块},
                text(规格.标题)),
            time({
                'class':'time',
                'data-dsh-css':样式模块,
                'dateTime':规格.时刻,
            },text(规格.时钟)),
            箭头)
        子=[头]
        #打开后才把说明和须知正文接上
        if 自身.打开:
            子.append(div({
                'id':自身.体号(),
                'class':'body',
                'data-dsh-css':样式模块,
            },
                p({
                    'class':'explanation',
                    'data-dsh-css':样式模块,
                },text('这条通知触发了本轮回复。')),
                div({'class':'content','data-dsh-css':样式模块},
                    *正文画法.须知体(None,None,None,规格.材料))))
        return section({
            'class':'root',
            'data-dsh-css':样式模块,
            'data-turn-trigger':'',
        },*子)
