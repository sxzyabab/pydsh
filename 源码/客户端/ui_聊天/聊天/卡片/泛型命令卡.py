'''泛型命令卡：命令摘要。多行结果才展开正文'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,pre,span,text
lazy from ....ui_基础界面组件 import 具名图标
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_基础界面组件 import 披露行样式模块 as 披露模块,披露行样式表 as 披露样式
lazy from ..样式_无障碍 import 样式模块 as 无障碍模块,所有样式 as 无障碍样式
lazy from ..样式_泛型命令卡 import 样式模块,所有样式 as 命令卡样式

__all__=[
    '泛型命令卡','命令卡规格','命令卡规格读取','命令态判定','所有样式',
]

所有样式=[*命令卡样式,*披露样式,*无障碍样式]


class 命令态判定:
    '命令结局的态判定'
    @staticmethod
    def 命令态(结局:object)->str:
        '未结算是 running，出错是 error，其余是 ok'
        if 结局 is None:
            return 'running'
        if type(结局) is dict and 'kind' in 结局 and 结局['kind']=='error':
            return 'error'
        return 'ok'


class 命令卡规格读取:
    '泛型命令卡份额的归一'
    @staticmethod
    def 读命令卡规格(属性:dict)->命令卡规格:
        '份额只在这里读一次，渲染只读字段'
        #节点收成结局和文本后，按空、字符串、出错、其余四档写摘要
        节点=属性['node'] if 'node' in 属性 and type(属性['node']) is dict else {}
        结局=节点.get('outcome')
        文本=结局['text'] if type(结局) is dict and 'text' in 结局 else None
        运行摘要=属性.get('runningSummary')
        if type(运行摘要) is not str:
            运行摘要='执行中…'
        if 结局 is None:
            摘要=运行摘要
        elif type(文本) is str:
            摘要=文本
        elif type(结局) is dict and 'kind' in 结局 and 结局['kind']=='error':
            摘要='指令失败'
        else:
            摘要='已完成'

        #名称空用「指令」；只有带换行的文本放进正文
        原题=节点.get('name')
        标题=原题 if type(原题) is str and 原题!='' else '指令'
        态=命令态判定.命令态(结局)
        正文=None
        if type(文本) is str and '\n' in 文本:
            正文=文本
        return 命令卡规格(
            标题=标题,
            摘要=摘要,
            结局状态=态,
            正文=正文,
            运行中=态=='running',
            出错=态=='error',
            可展=正文 is not None,
        )


@数据类(frozen=True)
class 命令卡规格:
    'node 非记录标题为「指令」。outcome 空用 runningSummary，缺省「执行中…」。字符串 text 当摘要。error 标红并写「指令失败」。含换行才可展。'
    标题:str='指令'
    摘要:str='已完成'
    结局状态:str='ok'
    正文:object=None
    运行中:bool=False
    出错:bool=False
    可展:bool=False


class 泛型命令卡(组件):
    '命令摘要。多行结果才展开正文'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，展开留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.展开=False

    def 渲染(自身)->object:
        '状态播报、披露头和可展开正文'
        规格=命令卡规格读取.读命令卡规格(自身.属性)
        子=[]
        if 规格.运行中:
            子.append(span({
                'class':'visuallyHidden',
                'data-dsh-css':无障碍模块,
                'role':'status',
            },text('运行中')))
        if 规格.出错:
            子.append(span({
                'class':'visuallyHidden',
                'data-dsh-css':无障碍模块,
                'role':'status',
            },text('失败')))
        子.append(自身.计算披露(规格))
        if 自身.展开 and 规格.正文 is not None:
            体属性={'class':'body','data-dsh-css':样式模块}
            if 规格.出错:
                体属性['data-error']='true'
            子.append(pre(体属性,text(规格.正文)))
        return div({
            'class':'root',
            'data-dsh-css':样式模块,
            'data-variant':'others',
            'data-state':规格.结局状态,
        },*子)

    def 计算披露(自身,规格:命令卡规格)->object:
        '前导图标、分隔点和摘要'
        前导=span({
            'class':'leading',
            'data-dsh-css':披露模块,
        },具名图标.接口14({}))
        摘要属性={
            'class':'summary',
            'data-dsh-css':样式模块,
        }
        if 规格.出错:
            摘要属性['data-error']='true'

        #可展时这一行才可点，展开状态写在 aria-expanded
        行属性={
            'class':'row',
            'data-dsh-css':披露模块,
            'data-disclosure-row':'',
        }
        if 规格.可展:
            行属性['role']='button'
            行属性['tabIndex']=0
            行属性['aria-expanded']='true' if 自身.展开 else 'false'
            行属性['被点击时']=自身.切换
            行属性['键按下时']=自身.键按下
        行=div(
            行属性,
            前导,
            span({
                'class':'title',
                'data-dsh-css':披露模块,
            },
                span({
                    'class':'separator',
                    'data-dsh-css':样式模块,
                    'data-shimmer-decoration':'',
                    'aria-hidden':'true',
                }),
                span(摘要属性,text(规格.摘要))),
        )
        return div({
            'class':'header',
            'data-dsh-css':披露模块,
            'data-disclosure-header':'',
        },行)

    def 切换(自身,事件:object=None):
        '有多行结果才翻转'
        if not 命令卡规格读取.读命令卡规格(自身.属性).可展:
            return
        自身.展开=not 自身.展开
        自身.刷新()

    def 键按下(自身,事件:object):
        '回车和空格也切换'
        if 事件 == None:
            return
        键=事件.key
        if 键!='Enter' and 键!=' ':
            return
        if 事件.preventDefault != None:
            事件.preventDefault()
        自身.切换()
