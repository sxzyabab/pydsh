'设置里的取值字段与密钥字段。份额在构造时归一成规格，渲染只读规格，值每轮写进描述'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge import JavaScript对象
lazy from pywebbridge.元素 import button,div,元素,label,p,span
lazy from ..icons import 描边图标集
lazy from ..原语控件.按钮 import 只读标签,标签所有样式 as 标签样式表
lazy from ..组件 import 组件
lazy from .输入 import 受控输入规格,受控输入
lazy from .设置表单 import 设置表单变了
lazy from .样式_字段 import 样式模块,所有样式 as 字段样式表

__all__=['取值字段','密钥字段','取值字段规格','密钥字段规格','所有样式']

所有样式=(*字段样式表,*标签样式表)


class 字段标签(label):
    '字段的标题标签，绑定到输入框的 id'
    def __init__(自身,标识:str,标题:str):
        super().__init__({'class':'label','data-dsh-css':样式模块,'htmlFor':标识},标题)


class 帮助按钮(button):
    '展开或收起字段说明的按钮。展开态写在 aria-expanded 上'
    def __init__(自身,字段标识:str,标题:str,展开:bool,点击:可调用):
        super().__init__({
            'type':'button',
            'class':'helpButton',
            'data-dsh-css':样式模块,
            'aria-expanded':'true' if 展开 else 'false',
            'aria-controls':字段标识+'-help',
            'aria-label':标题,
            '被点击时':点击,
        },描边图标集.信息描边({'size':12}))


class 覆盖标记(span):
    '字段已被覆盖时的徽章与复位按钮。字段禁用时复位按钮跟着禁用'
    def __init__(自身,覆盖文字:str,复位文字:str,禁用:bool,复位回调:可调用|None):
        super().__init__({'class':'badges','data-dsh-css':样式模块},
            只读标签(语气='neutral',子=覆盖文字),
            复位按钮(复位文字,禁用,复位回调),
        )


class 复位按钮(button):
    '把字段恢复到宿主默认值。没有复位回调时不可点'
    def __init__(自身,复位文字:str,禁用:bool,复位回调:可调用|None):
        属性={'type':'button','class':'reset','data-dsh-css':样式模块}
        if 禁用:
            属性['disabled']=True
        if 复位回调 is not None:
            属性['被点击时']=复位回调
        super().__init__(属性,复位文字)


class 提示行(p):
    '字段下方的提示或非法说明，id 与输入框的 aria-describedby 成对'
    def __init__(自身,字段标识:str,类名:str,文字:str):
        super().__init__({
            'id':字段标识+'-message',
            'class':类名,
            'data-dsh-css':样式模块,
        },文字)


class 帮助区(div):
    '展开后的字段说明区。没有内容时是空区'
    def __init__(自身,字段标识:str,标题:str,内容:元素|None):
        属性={
            'id':字段标识+'-help',
            'class':'help',
            'data-dsh-css':样式模块,
            'role':'region',
            'aria-label':标题,
        }
        if 内容 is None:
            super().__init__(属性)
            return
        super().__init__(属性,内容)


@dataclass(frozen=True)
class 取值字段规格:
    '''一个取值字段这一轮要显示的全部东西。构造时定下，渲染期不做任何缺键判断。
    校验回调是份额里已有的键，本组件不调用它：逐键校验要在输入中途只换提示行。'''
    标识:str
    标题:str
    文本:str
    已覆盖:bool=False
    非法:bool=False
    禁用:bool=False
    数字:bool=False
    提示:str|None=None
    覆盖文字:str='已覆盖'
    复位文字:str='恢复默认'
    非法说明:str=''
    帮助标题:str|None=None
    帮助内容:元素|None=None
    编辑回调:可调用|None=None
    复位回调:可调用|None=None
    校验回调:可调用|None=None

    @classmethod
    def 从份额(类,份额:dict)->取值字段规格:
        '份额的键就是这个规格的字段名，多一个少一个都当场失败'
        return 类(**份额)

    def 有帮助(自身)->bool:
        '有标题才算有帮助区可开合'
        return 自身.帮助标题 is not None

    def 框规格(自身,帮助展开:bool)->受控输入规格:
        '这一轮的输入框规格。提示行与展开的帮助区把 id 挂到描述上'
        指向=[]
        if 自身.非法 or 自身.提示:
            指向.append(自身.标识+'-message')
        if 帮助展开 and 自身.有帮助():
            指向.append(自身.标识+'-help')
        附加={'data-dsh-css':样式模块}
        if 自身.数字:
            附加['inputMode']='numeric'
        return 受控输入规格(
            标识=自身.标识,文本=自身.文本,类名='input',
            禁用=自身.禁用,无效=自身.非法,
            描述于=' '.join(指向) if 指向 else None,
            附加属性=附加,
        )


@dataclass(frozen=True)
class 密钥字段规格:
    '一个只写密钥框这一轮要显示的全部东西'
    标识:str
    标题:str
    文本:str
    提示:str|None=None
    已配置:bool=False
    状态文字:str=''
    禁用:bool=False
    编辑回调:可调用|None=None

    @classmethod
    def 从份额(类,份额:dict)->密钥字段规格:
        '份额的键就是这个规格的字段名，多一个少一个都当场失败'
        return 类(**份额)

    def 框规格(自身)->受控输入规格:
        '密码框规格。永远不回填已配置的密钥'
        return 受控输入规格(
            标识=自身.标识,文本=自身.文本,类型='password',类名='input',
            禁用=自身.禁用,自动完成='new-password',
            附加属性={'data-dsh-css':样式模块},
        )

    def 状态标签(自身)->str:
        '已配置与未配置的徽章语气'
        return 'neutral' if 自身.已配置 else 'quiet'


class 取值字段(组件):
    '一个取值输入。值、非法与提示都来自这一轮的份额，草稿失焦才交给存储'
    __样式表__=所有样式
    __监听事件__=(设置表单变了,)#暂存、复位与丢弃都会换这一栏该显示的文本
    必需份额=('标识','标题','文本')

    def __init__(自身,属性:dict):
        '帮助区的开合是唯一留在实例上的状态'
        super().__init__(属性)
        自身.帮助展开=False

    def 渲染(自身)->元素:
        '标签行、输入框、提示行与帮助区。值、禁用与非法标记都直接写进描述'
        规格=取值字段规格.从份额(自身.属性)
        标签组=[字段标签(规格.标识,规格.标题)]
        if 规格.有帮助():
            标签组.append(帮助按钮(规格.标识,规格.帮助标题,自身.帮助展开,自身.点击帮助按钮))
        标题子=[div({'class':'labelGroup','data-dsh-css':样式模块},*标签组)]
        if 规格.已覆盖:
            标题子.append(覆盖标记(规格.覆盖文字,规格.复位文字,规格.禁用,自身.复位动作(规格)))
        变更时=None if 规格.编辑回调 is None else 受控输入.交给变更文本(规格.编辑回调)
        根子=[
            div({'class':'head','data-dsh-css':样式模块},*标题子),
            受控输入(规格.框规格(自身.帮助展开),变更时),
        ]
        if 规格.非法:
            根子.append(提示行(规格.标识,'invalid',规格.非法说明))
        elif 规格.提示:
            根子.append(提示行(规格.标识,'hint',规格.提示))
        if 自身.帮助展开 and 规格.有帮助():
            根子.append(帮助区(规格.标识,规格.帮助标题,规格.帮助内容))
        return div({'class':'field','data-dsh-css':样式模块},*根子)

    def 复位动作(自身,规格:取值字段规格)->可调用|None:
        '复位钮的回调。没有复位回调时按钮不可点，这里也就不给回调'
        if 规格.复位回调 is None:
            return None
        return 自身.点击复位按钮

    def 点击帮助按钮(自身,事件:JavaScript对象|None=None):
        '展开或收起这一栏的说明'
        自身.帮助展开=not 自身.帮助展开
        自身.刷新()

    def 点击复位按钮(自身,事件:JavaScript对象|None=None):
        '交回宿主默认值。复位后的文本由设置表单的广播带回这一轮的份额'
        取值字段规格.从份额(自身.属性).复位回调()


class 密钥字段(组件):
    '只写的密钥。空白草稿不写入存储，浏览器不自动填登录密码'
    __样式表__=所有样式
    __监听事件__=(设置表单变了,)#暂存与丢弃都会换这一栏该显示的文本
    必需份额=('标识','标题','文本')

    def 渲染(自身)->元素:
        '标签行、密码框与提示行。密码框永远不回填已配置的密钥'
        规格=密钥字段规格.从份额(自身.属性)
        标题行=div({'class':'head','data-dsh-css':样式模块},
            字段标签(规格.标识,规格.标题),
            span({'class':'badges','data-dsh-css':样式模块},
                只读标签(语气=规格.状态标签(),子=规格.状态文字),
            ),
        )
        变更时=None if 规格.编辑回调 is None else 受控输入.交给变更文本(规格.编辑回调)
        根子=[标题行,受控输入(规格.框规格(),变更时)]
        if 规格.提示 is not None:
            根子.append(提示行(规格.标识,'hint',规格.提示))
        return div({'class':'field','data-dsh-css':样式模块},*根子)
