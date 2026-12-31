'撰写器上的模型座位。根菜单再钻进模型列表或推理等级'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,span
lazy from ..ui_基础界面组件 import 组件
lazy from .目录 import 目录变了
lazy from .渲染 import 触发按钮,菜单层,所有样式
lazy from .派生 import 模型选择派生
lazy from .规格 import (
    模型选择份额,
    选定失败,
    选定成功,
    选择规格,
)
lazy from .样式_模型选择 import 样式模块

__all__=['模型选择']

序号=0


################################ 座位 ################################

class 模型选择(模型选择派生,组件):
    '撰写器模型座位：触发钮与菜单列在同一棵描述里，位置由样式表相对根算'
    __样式表__=所有样式
    必需份额=('目录','load','select')
    __监听事件__=(目录变了,)

    def __init__(自身,属性:dict):
        '只记本地状态。份额与目录每次渲染时重读'
        super().__init__(属性)
        global 序号
        序号=序号+1
        自身.标识='dsh-model-'+str(序号)
        自身.打开=False
        自身.面板='root'
        自身.查询=''
        自身.高亮下标=None
        自身.选定焦点=False
        自身.吐司文字=None
        自身.行可点=[]

    def 读当前(自身)->tuple:
        '这一轮的份额、目录与派生'
        份额=模型选择份额.从属性(自身.属性)
        状态=份额.目录.存储.读快照()
        return 份额,状态,自身.算派生(状态)

    def 渲染(自身)->object:
        '不可用时留空壳；其余是触发钮，打开时再接菜单列'
        份额,状态,派生=自身.读当前()
        自身.份额=份额
        if 份额.可用 is not True:
            return span({'style':'display:contents'})
        子=[触发按钮(自身,派生)]
        if 自身.打开 is True:
            子.append(菜单层(自身,状态,派生))
        if 自身.吐司文字 is not None:
            子.append(div({
                'class':'error','data-dsh-css':样式模块,'role':'alert',
            },span({},自身.吐司文字)))
        return div({'class':'root','data-dsh-css':样式模块},*子)

    ################################ 动作 ################################

    def 重载(自身):
        '再拉一次目录'
        份额,_,_=自身.读当前()
        份额.加载目录()

    def 显示(自身):
        '打开菜单。没有当前模型就直接进入模型列表'
        _份额,_状态,派生=自身.读当前()
        自身.选定焦点=False
        自身.查询=''
        自身.高亮下标=None
        if 派生.当前选择 == None:
            自身.面板='model'
        else:
            自身.面板='root'
        自身.打开=True
        自身.重载()
        自身.刷新()

    def 点击_触发按钮(自身,_事件:object|None=None):
        '再点一次就关闭，否则打开'
        if 自身.打开:
            自身.关闭()
        else:
            自身.显示()

    def 查询改了(自身,事件:object):
        '搜索框的文字变了'
        自身.改查询(事件.target.value)

    def 改查询(自身,下一:str):
        '换搜索词，并把高亮放回第一行'
        自身.查询=下一
        自身.高亮下标=0
        自身.刷新()

    def 关闭(自身):
        '关掉菜单并回到根面板'
        自身.打开=False
        自身.面板='root'
        自身.刷新()

    def 选定后关闭(自身):
        '选中后关掉，清掉旧错误'
        自身.选定焦点=True
        自身.吐司文字=None
        自身.关闭()

    def 钻入(自身,下一:str):
        '从根行进入模型列表或推理等级'
        自身.查询=''
        自身.高亮下标=None
        自身.面板=下一
        自身.刷新()

    def 返回根(自身,_来自:object):
        '从钻入的面板回到根行'
        自身.面板='root'
        自身.刷新()

    def 点击_重试按钮(自身,_事件:object|None=None):
        '再拉一次目录'
        自身.重载()
        自身.刷新()

    def 清空搜索(自身,_事件:object|None=None):
        '清空搜索'
        自身.改查询('')

    def 钻模型(自身,_事件:object|None=None):
        '钻进模型列表'
        自身.钻入('model')

    def 钻力度(自身,_事件:object|None=None):
        '钻进推理等级'
        自身.钻入('effort')

    def 聚焦行(自身,下标:int)->可调用:
        '给一行造聚焦回调。高亮跟着键盘落到这一行'
        def 被聚焦(_事件:object|None=None):
            '焦点落到这一行时把高亮移过来'
            if 自身.高亮下标==下标:
                return
            自身.高亮下标=下标
            自身.刷新()
        return 被聚焦

    def 移到行(自身,下标:int,要搜索:bool)->可调用:
        '给一行造指针移动回调'
        def 被移动(_事件:object|None=None):
            '搜索时只改高亮，不搜索时把焦点送到这一行'
            if 要搜索:
                if 自身.高亮下标!=下标:
                    自身.高亮下标=下标
                    自身.刷新()
                return
            根=自身.根
            if 根 is None:
                return
            行们=根.查询全部元素('[data-菜单行]')
            if 下标<len(行们):
                行们[下标].focus()
        return 被移动

    def 点击_模型项(自身,提供方:str,模型标识:str)->可调用:
        '给一个模型选项造点击回调'
        def 被点击(_事件:object|None=None):
            '点到这一行就选定这个模型'
            自身.选定模型(提供方,模型标识)
        return 被点击

    def 点击_等级项(自身,力度:str|None)->可调用:
        '给一档推理等级造点击回调'
        def 被点击(_事件:object|None=None):
            '点到这一行就选定这一档力度'
            自身.选定等级(力度)
        return 被点击

    def 按查询键(自身,事件:object):
        '搜索框里的按键：上下移高亮，回车选当前高亮项'
        派生=自身.算派生(自身.读当前()[1])
        if 事件.key in ('ArrowDown','ArrowUp'):
            事件.preventDefault()
            if 派生.是否忙碌 is not True and len(派生.可见)>0:
                方向=1 if 事件.key=='ArrowDown' else -1
                自身.高亮下标=((派生.活跃+方向+len(派生.可见))
                    %len(派生.可见))
                自身.刷新()
            return
        if 事件.key=='Enter':
            事件.preventDefault()
            if (派生.是否忙碌 is not True and 派生.活跃>=0
                    and 派生.活跃<len(派生.可见)):
                选中=派生.可见[派生.活跃]
                自身.选定模型(选中.提供方,选中.模型)

    def 按菜单键(自身,事件:object):
        '菜单里的按键：方向键移高亮，Escape 退回上一层面板'
        if 事件.key=='Escape':
            事件.preventDefault()
            if 自身.面板!='root':
                自身.返回根(自身.面板)
            else:
                自身.关闭()
            return
        派生=自身.算派生(自身.读当前()[1])
        if 事件.key in ('ArrowDown','ArrowUp'):
            事件.preventDefault()
            行数=len(自身.行可点)
            if 行数==0:
                return
            当前=-1 if 自身.高亮下标 is None else 自身.高亮下标
            偏移=1 if 事件.key=='ArrowDown' else -1
            自身.高亮下标=(当前+偏移+行数)%行数
            自身.刷新()

    def 提交选定(自身,选定:选择规格):
        '提交选定。成功关掉，失败留一条错误文字'
        份额,_,_=自身.读当前()
        自身.选定焦点=True
        结果=份额.选定模型(选定)
        if 结果 is None:
            自身.刷新()
            return
        if isinstance(结果,选定成功):
            自身.选定后关闭()
            return
        if not isinstance(结果,选定失败):
            raise TypeError('模型选择的结果必须是 选定成功 或 选定失败')
        自身.吐司文字=结果.吐司文本()
        自身.刷新()

    def 选定模型(自身,提供方:str,模型标识:str):
        '点的就是当前模型则只关闭，否则提交'
        _份额,状态,_派生=自身.读当前()
        当前=状态.当前
        if 当前 is not None and 当前.同路由(提供方,模型标识):
            自身.选定后关闭()
            return
        自身.提交选定(选择规格(提供方=提供方,模型=模型标识,力度=None))

    def 选定等级(自身,力度:str|None):
        '改推理等级。没变就只关闭'
        _份额,状态,_派生=自身.读当前()
        if 状态.当前 is None:
            return
        现派生=自身.算派生(状态)
        if 现派生.有效力度==力度:
            自身.选定后关闭()
            return
        自身.提交选定(选择规格(
            提供方=状态.当前.提供方,
            模型=状态.当前.模型,
            力度=力度,
        ))

    def 拆除(自身):
        '关掉菜单再走外壳'
        自身.打开=False
        super().拆除()
