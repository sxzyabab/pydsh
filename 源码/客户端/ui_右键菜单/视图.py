'共享弹窗与一条会留下来的提示。菜单和吐司都由这一棵描述交出去'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span
lazy from ..ui_基础界面组件 import 菜单
lazy from ..ui_基础界面组件 import 吐司
lazy from ..ui_基础界面组件 import 组件
lazy from .存储 import 菜单变了,菜单状态
lazy from .触发 import 菜单位置

__all__=[
    '菜单浮层','菜单条目工具',
    '弹窗快照','弹窗通知','通知动作',
]

快捷键变了='shortcuts/changed'#快捷键服务广播


@数据类(frozen=True)
class 通知动作:
    '一条提示上的文字动作。回调缺席就不响应'
    标签:str
    回调:object=None


@数据类(frozen=True)
class 弹窗通知:
    '一条提示。编号变了就换一条新的'
    编号:int
    文字:str=''
    成功:bool=False
    动作:通知动作|None=None


@数据类(frozen=True)
class 弹窗快照:
    '一轮共享弹窗的只读形状。渲染只读这里'
    出现:int=0
    目标:object=None
    位置:菜单位置=菜单位置(0,0)
    条目:tuple=()
    通知:弹窗通知|None=None


class 菜单条目工具:
    '把展示动作收成菜单条目'

    @staticmethod
    def 菜单条目(动作列:object,目录:object,渲染槽:可调用)->list:
        '把展示动作收成菜单条目。分隔线单独成行'
        结果=[]
        for 动作 in 动作列:
            条={'id':动作['id'],'label':动作['label']}
            命令=动作.get('commandId')
            if 命令 is not None:
                for 项 in 目录:
                    if 项['id']==命令:
                        条['shortcut']=项
                        break
            if 'disabled' in 动作:
                条['disabled']=动作['disabled']
            if 'danger' in 动作:
                条['danger']=动作['danger']
            图标=动作.get('icon')
            if 图标 is not None:
                条['icon']=渲染槽(
                    'contextMenu.icon',
                    {'icon':图标},
                    {'entryKey':图标['key']},
                )
            子=动作.get('children')
            if 子 is not None:
                条['submenu']=菜单条目工具.菜单条目(子,目录,渲染槽)
            if 'separatorBefore' in 动作 and 动作['separatorBefore']:
                结果.append({'type':'separator','id':动作['id']+':separator'})
            结果.append(条)
        return 结果


class 菜单浮层(组件):
    '共享弹窗加一条会留下来的提示。两者都是一棵描述里的子组件'
    __监听事件__=(菜单变了,快捷键变了)
    必需份额=('存储','快捷键','renderSlot')

    def 读快照(自身)->弹窗快照:
        '当前存储快照'
        值=自身.属性['存储'].读快照()
        出现=值.出现
        目标=值.目标
        位置=值.位置
        if 位置 is None:
            位置=菜单位置(0,0)
        条目=值.条目
        if 条目 is None:
            条目=()
        else:
            条目=tuple(条目)
        通知=值.通知
        return 弹窗快照(
            出现=出现,
            目标=目标,
            位置=位置,
            条目=条目,
            通知=通知,
        )

    def 菜单标识(自身,快照:弹窗快照)->str:
        '这一轮菜单实例的身份。条目换过就换实例，列才不会停在上一份'
        痕=[]
        for 条 in 快照.条目:
            痕.append(str(条.get('id')))
        return '菜单'+str(快照.出现)+'-'+'|'.join(痕)

    def 子组件(自身)->tuple:
        '开着的菜单与还留着的那条提示。两者各按自己的标识进坑'
        快照=自身.读快照()
        声明=[]
        if 快照.目标 is not None:
            声明.append((自身.菜单标识(快照),菜单,自身.菜单份额(快照)))
        通知=快照.通知
        if 通知 is not None:
            声明.append(('提示'+str(通知.编号),吐司,自身.提示份额(通知)))
        return tuple(声明)

    def 渲染(自身)->object:
        '菜单盒按点钉在覆盖层上，提示盒留在自己那一层。两者都由 取坑 放进这一棵'
        快照=自身.读快照()
        子=[]
        if 快照.目标 is not None:
            坑=自身.取坑(自身.菜单标识(快照))
            if 坑 != None:
                左=str(快照.位置.横坐标)+'px'
                上=str(快照.位置.纵坐标)+'px'
                子.append(div({},坑,样式={'定位':'fixed','左':左,'上':上}))
        通知=快照.通知
        if 通知 is not None:
            提示坑=自身.取坑('提示'+str(通知.编号))
            if 提示坑 != None:
                子.append(提示坑)
        return span({'style':'display:contents'},*子)

    def 菜单份额(自身,快照:弹窗快照)->dict:
        '一次菜单份额。脚条目单独成一组'
        目录=自身.属性['快捷键'].读目录()
        普通=[]
        脚=[]
        for 动作 in 快照.条目:
            if 'afterContent' in 动作 and 动作['afterContent']:
                脚.append(动作)
            else:
                普通.append(动作)
        渲染槽=自身.属性['renderSlot']
        return {
            'open':True,
            'items':菜单条目工具.菜单条目(普通,目录,渲染槽),
            'footer':菜单条目工具.菜单条目(脚,目录,渲染槽),
            'onSelect':自身.选中,
            'onClose':自身.关上,
        }

    def 提示份额(自身,通知:弹窗通知)->dict:
        '一条吐司份额。动作按通知自带的那一条给'
        动作=[]
        if 通知.动作 is not None:
            动作.append({
                'label':通知.动作.标签,
                'onClick':通知.动作.回调,
            })
        return {
            'text':通知.文字,
            'tone':'success' if 通知.成功 else None,
            'actions':动作,
            'onDone':自身.提示完,
        }

    def 选中(自身,号:object):
        '交给这次出现'
        自身.属性['select'](号)

    def 关上(自身):
        '关掉这次出现'
        自身.属性['close']()

    def 提示完(自身):
        '到时清掉这一条提示'
        自身.属性['清提示']()
