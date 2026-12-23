'卡片启动记住的命令解释器，菜单里可以另选'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import button,div,kbd,span,text
from pywebbridge.元素.SVG import svg
from ..ui_基础界面组件 import path
from ..ui_基础界面组件 import 菜单
from ..ui_基础界面组件 import 组件
from ..ui_侧边栏_右侧 import 页签变了,快捷键变了
from .终端图标 import 终端图形
from .样式_终端引导 import 样式模块,所有样式

__all__=[
    '终端引导','终端引导规格','解释器','解释器目录','菜单态',
    '读终端引导规格','读解释器目录','挑出新建终端','新建终端引导',
    '样式模块','所有样式',
]


################################ 份额 ################################

@数据类(frozen=True)
class 解释器:
    '一条可选命令解释器。路径是标识，名称给人看'
    路径:str
    名称:str


@数据类(frozen=True)
class 解释器目录:
    '一次读取的结果。选中为该目录里当前默认的路径'
    解释器列:tuple=()
    选中:str|None=None


@数据类(frozen=True)
class 菜单态:
    '菜单这一轮的内容。阶段是 loading、ready 或 failed'
    阶段:str='loading'
    解释器列:tuple=()
    选中:str|None=None
    消息:str|None=None


@数据类(frozen=True)
class 终端引导规格:
    '一张引导卡片的只读形状。渲染只读这里'
    标题:str=''
    说明:str|None=None
    种类:str=''
    快捷键:tuple=()
    无障碍快捷键:str|None=None
    页签:object=None
    载入解释器:object=None
    选择解释器:object=None


def 读终端引导规格(属性:dict)->终端引导规格:
    '''外部份额只在这里读一次。
    属性不是 dict 时抛 TypeError。
    title 缺席或为 None 时是空串，其余值转成字符串。
    description 缺席或为 None 时没有说明行。
    kind 缺席或为 None 时是空串，其余值转成字符串。
    快捷键 服务的目录里 terminal.new 那条只取 aria 与 keys；缺席或不是 dict 时没有快捷键。
    页签、载入命令解释器与选择命令解释器必需。
    window 与其余键忽略。
    '''
    #类型不对或四个必需份额缺席，就在这一下抛
    if type(属性) is not dict:
        raise TypeError('终端引导份额必须是 dict')
    标题=属性.get('title')
    标题='' if 标题 is None else str(标题)
    说明=属性.get('description')
    if 说明 is not None:
        说明=str(说明)
    种类=属性.get('kind')
    种类='' if 种类 is None else str(种类)
    无障碍=None
    键列=()
    if '页签' not in 属性 or 属性['页签'] is None:
        raise ValueError('终端引导缺少 页签')
    if '快捷键' not in 属性 or 属性['快捷键'] is None:
        raise ValueError('终端引导缺少 快捷键')
    if '载入命令解释器' not in 属性 or 属性['载入命令解释器'] is None:
        raise ValueError('终端引导缺少 载入命令解释器')
    if '选择命令解释器' not in 属性 or 属性['选择命令解释器'] is None:
        raise ValueError('终端引导缺少 选择命令解释器')
    行=挑出新建终端(属性['快捷键'].读目录())
    if 行 is not None and type(行) is dict:
        if 行.get('aria') is not None:
            无障碍=str(行['aria'])
        if 行.get('keys') is not None:
            键列=tuple(str(键) for 键 in 行['keys'])
    return 终端引导规格(
        标题=标题,
        说明=说明,
        种类=种类,
        快捷键=键列,
        无障碍快捷键=无障碍,
        页签=属性['页签'],
        载入解释器=属性['载入命令解释器'],
        选择解释器=属性['选择命令解释器'],
    )


def 读解释器目录(结果:dict)->解释器目录:
    '''命令解释器钩子的返回值只在这里读一次。
    结果不是 dict 时抛 TypeError。
    shells 缺席或为 None 时是空列，否则每项必须是带 path 与 name 的 dict。
    selectedShell 缺席或为 None 时没有默认项。
    '''
    if type(结果) is not dict:
        raise TypeError('命令解释器目录必须是 dict')
    解释器列=[]
    if 结果.get('shells') is not None:
        for 项 in 结果['shells']:
            if type(项) is not dict:
                raise TypeError('命令解释器目录的每项必须是 dict')
            路径=str(项['path'])
            名称=str(项['name'])
            解释器列.append(解释器(路径=路径,名称=名称))
    选中=结果.get('selectedShell')
    if 选中 is not None:
        选中=str(选中)
    return 解释器目录(解释器列=tuple(解释器列),选中=选中)


def 挑出新建终端(条目表:list)->dict|None:
    '目录里 id 为 terminal.new 的那一条。没有就返回 None'
    for 条目 in 条目表:
        if 条目['id']=='terminal.new':
            return 条目
    return None


################################ 卡片 ################################

class 终端引导(组件):
    '卡片启动记住的命令解释器，菜单里可以另选'
    必需份额=('页签','快捷键','载入命令解释器','选择命令解释器')
    __样式表__=所有样式
    __监听事件__=(页签变了,快捷键变了)#页签信息与快捷键变了都要重读

    def __init__(自身,属性:dict):
        '菜单默认合上，状态从读取中开始'
        super().__init__(属性)
        自身.菜单打开=False
        自身.菜单态=菜单态(阶段='loading')
        自身.尝试=0
        自身.已读取标记=None
        自身.规格=None
        自身.规格源=None

    def 取规格(自身)->终端引导规格:
        '份额整份换过才重读'
        if 自身.规格源 is 自身.属性:
            return 自身.规格
        自身.规格=读终端引导规格(自身.属性)
        自身.规格源=自身.属性
        return 自身.规格

    def 子组件(自身)->tuple:
        '菜单列。打开时由渲染器安放，位置在标题行里'
        条目=自身.计算菜单条目()
        return (('菜单',菜单,{
            'open':自身.菜单打开,
            'items':条目,
            'selectedId':自身.选中项(),
            'onSelect':自身.选中解释器,
            'onClose':自身.关上菜单,
            'align':'end',
            'side':'bottom',
            'compact':True,
        }),)

    def 读取命令解释器(自身):
        '菜单合上时不读。打开后同一钩子、同一次重试只读一遍'
        if 自身.菜单打开 is not True:
            自身.已读取标记=None
            return
        规格=自身.取规格()
        标记=(自身.尝试,id(规格.载入解释器))
        if 自身.已读取标记==标记:
            return
        自身.已读取标记=标记
        try:
            结果=规格.载入解释器(None)
        except Exception as 错误:
            自身.菜单态=菜单态(阶段='failed',消息=str(错误))
            return
        目录=读解释器目录(结果)
        自身.菜单态=菜单态(
            阶段='ready',
            解释器列=目录.解释器列,
            选中=目录.选中,
        )

    def 打开终端(自身,事件:object=None):
        '用记住的命令解释器替换当前页签'
        签=自身.取规格().页签.读()['tab']
        签['actions']['openTab']('terminal',{'replaceTab':True})

    def 切换菜单(自身,事件:object=None):
        '打开时先回到读取中'
        自身.菜单态=菜单态(阶段='loading')
        自身.菜单打开=not 自身.菜单打开
        自身.已读取标记=None
        自身.读取命令解释器()
        自身.刷新()

    def 关上菜单(自身):
        '点外面或选完之后把菜单合上'
        自身.菜单打开=False
        自身.刷新()

    def 选中解释器(自身,标识:str):
        '失败则重试。否则记住命令解释器并打开终端'
        态=自身.菜单态
        if 态.阶段=='failed':
            自身.菜单态=菜单态(阶段='loading')
            自身.尝试=自身.尝试+1
            自身.已读取标记=None
            自身.读取命令解释器()
            自身.刷新()
            return
        规格=自身.取规格()
        规格.选择解释器(标识)
        自身.菜单打开=False
        签=规格.页签.读()['tab']
        签['actions']['openTab']('terminal',{
            'replaceTab':True,
            'params':{'shellPath':标识},
        })
        自身.刷新()

    def 计算触发描述(自身)->object:
        '箭头按钮。展开状态与点击都写进描述'
        属性={
            'type':'button',
            'class':'按钮 ghost sm trigger',
            'data-dsh-css':样式模块,
            'aria-label':'选择命令解释器',
            'aria-haspopup':'menu',
            'aria-expanded':'true' if 自身.菜单打开 else 'false',
            '被点击时':自身.切换菜单,
        }
        return button(属性,svg({
            'width':'16',
            'height':'16',
            'viewBox':'0 0 16 16',
            'fill':'none',
            'aria-hidden':'true',
            'stroke-width':'1',
        },path({
            'd':'M4 6L7.29289 9.29289C7.68342 9.68342 '
                '8.31658 9.68342 8.70711 9.29289L12 6',
            'stroke':'currentColor',
        })))

    def 计算菜单条目(自身)->list:
        '阶段决定整批条目。空目录给一条停用说明'
        态=自身.菜单态
        if 态.阶段=='ready':
            条目=[]
            for 解释器项 in 态.解释器列:
                条目.append({
                    'id':解释器项.路径,
                    'label':解释器项.名称,
                })
        elif 态.阶段=='loading':
            条目=[{
                'id':'loading',
                'label':'正在读取命令解释器…',
                'disabled':True,
            }]
        else:
            消息=态.消息 if 态.消息 is not None else ''
            条目=[
                {'id':'error','label':'终端错误：'+消息,'disabled':True},
                {'id':'retry','label':'重试'},
            ]
        if len(条目)==0:
            条目=[{
                'id':'empty',
                'label':'没有可用的命令解释器',
                'disabled':True,
            }]
        return 条目

    def 选中项(自身)->str|None:
        '只有读取完成才有选中项'
        if 自身.菜单态.阶段!='ready':
            return None
        return 自身.菜单态.选中

    def 计算标题行(自身,规格:终端引导规格)->object:
        '标题与箭头并排。菜单列跟着菜单根一起进来'
        标题=span({
            'class':'title',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        },text(规格.标题))
        return span({'class':'titleRow','data-dsh-css':样式模块},
            标题,
            span({'class':'menu','data-dsh-css':样式模块},
                自身.计算触发描述(),
                自身.取坑('菜单'),
            ),
        )

    def 计算文字区(自身,规格:终端引导规格)->object:
        '标题行在前，说明行按需接上'
        子=[自身.计算标题行(规格)]
        if 规格.说明 is not None:
            子.append(span({
                'class':'description',
                'data-dsh-css':样式模块,
                'aria-hidden':'true',
            },text(规格.说明)))
        return span({'class':'text','data-dsh-css':样式模块},*子)

    def 计算快捷键(自身,规格:终端引导规格)->object|None:
        '没有新建终端这条快捷键时整块不出现'
        if len(规格.快捷键)==0:
            return None
        键帽=[]
        for 键 in 规格.快捷键:
            if 键=='+':
                类名='separator'
            else:
                类名='key'
            键帽.append(kbd({'class':类名},text(键)))
        return span({'class':'shortcut','data-dsh-css':样式模块},*键帽)

    def 渲染(自身)->object:
        '主按钮、字形、标题说明与快捷键'
        自身.读取命令解释器()
        规格=自身.取规格()
        if 规格.说明 is None:
            尺寸=22
            无障碍=规格.标题
        else:
            尺寸=26
            无障碍=规格.标题+' '+规格.说明
        主钮=button({
            'type':'button',
            'class':'按钮 ghost md main',
            'data-dsh-css':样式模块,
            'aria-label':无障碍,
            'aria-keyshortcuts':规格.无障碍快捷键,
            '被点击时':自身.打开终端,
        })
        图标位=span({
            'class':'icon',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        },终端图形(None,尺寸,None))
        子=[主钮,图标位,自身.计算文字区(规格)]
        快捷键=自身.计算快捷键(规格)
        if 快捷键 is not None:
            子.append(快捷键)
        属性={'class':'entry','data-dsh-css':样式模块}
        if 规格.种类!='':
            属性['data-sidebar-right-guide-entry']=规格.种类
        return div(属性,*子)


def 新建终端引导(属性:dict)->终端引导:
    '调用点入口：只按属性交回组件实例'
    if type(属性) is not dict:
        raise TypeError('终端引导份额必须是 dict')
    if '页面' not in 属性 or 属性['页面'] is None:
        raise ValueError('终端引导份额缺少 页面')
    return 终端引导(属性)
